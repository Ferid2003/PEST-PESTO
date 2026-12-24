#include "Player/PestPlayerAnimInstance.h"

#include "Animation/AnimationPoseData.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Effects/PestEffects.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Player/PestInventoryComponent.h"
#include "Player/PestPlayerBodyComponent.h"
#include "Player/PestPlayerLook.h"

static constexpr double PestRunPhase = 0.1364;          // the running clip starts this much later in its step than the walking clip
static constexpr float PestMaxHipYaw = 62.f;            // further than this, the legs walk backwards instead
static constexpr float PestTurnAt = 58.f;               // how far a standing player looks round before the feet follow
static const FName PestSpine[] = {"spine_01", "spine_02", "spine_03", "spine_04", "spine_05"};

/** Clips are 30 fps; looping ones end on their first frame. */
static double PestWrap(double Time, double Length)
{
	return Length > 0.0 ? FMath::Fmod(FMath::Fmod(Time, Length) + Length, Length) : 0.0;
}

// ---------------------------------------------------------------- game thread

void UPestPlayerAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	BodyPtr = UPestPlayerBodyComponent::Of(GetOwningActor());
	bStarted = false;
	Hands.Reset();
	Gestures.Reset();
}

void UPestPlayerAnimInstance::Switch(TArray<FTrack>& Tracks, FName Name, const UAnimSequence* Clip, float Rate, bool bLoop)
{
	for (FTrack& T : Tracks) T.bLeaving = true;
	if (!Clip) return;
	if (Tracks.Num() > 3) Tracks.RemoveAt(0);
	FTrack& New = Tracks.AddDefaulted_GetRef();
	New.Name = Name;
	New.Clip = Clip;
	New.Rate = Rate;
	New.bLoop = bLoop;
}

void UPestPlayerAnimInstance::Run(TArray<FTrack>& Tracks, float Dt, float FadeIn, float FadeOut, float Legs)
{
	for (int32 I = Tracks.Num() - 1; I >= 0; --I)
	{
		FTrack& T = Tracks[I];
		const UAnimSequence* Clip = T.Clip.Get();
		const double Length = Clip ? Clip->GetPlayLength() : 0.0;
		T.Time += Dt * T.Rate;
		if (!T.bLoop && T.Time > Length - FadeOut * T.Rate) T.bLeaving = true;
		// a track that is replaced stays under the new one until that has faded in
		const bool bCovered = T.bLeaving && I + 1 < Tracks.Num() && !Tracks.Last().bLeaving;
		if (!bCovered) T.Weight = FMath::FInterpConstantTo(T.Weight, T.bLeaving ? 0.f : 1.f, Dt, 1.f / (T.bLeaving ? FadeOut : FadeIn));
		if (!Clip || (T.bLeaving && T.Weight <= 0.f) || (bCovered && Tracks.Last().Weight >= 1.f)) Tracks.RemoveAt(I);
	}
	for (const FTrack& T : Tracks)
	{
		const double Length = T.Clip->GetPlayLength();
		FPestAnimLayer& Layer = Next.Layers.AddDefaulted_GetRef();
		Layer.Clip = T.Clip.Get();
		Layer.Time = T.bLoop ? PestWrap(T.Time, Length) : FMath::Clamp(T.Time, 0.0, Length);
		Layer.Weight = FMath::SmoothStep(0.f, 1.f, T.Weight);
		Layer.Legs = Legs;
	}
}

/** Standing, walking, running, falling and turning on the spot. */
void UPestPlayerAnimInstance::Walk(const ACharacter& Character, const UPestPlayerBodyComponent& Body, float Dt)
{
	const UPestPlayerLook& Look = *Body.GetLook();
	const double Size = FMath::Max(Character.GetActorScale3D().Z * Look.Scale, 0.1);
	const FVector Velocity = Character.GetVelocity();
	const double Speed = Velocity.Size2D() / Size;
	const float Yaw = Character.GetActorRotation().Yaw;
	const bool bFalling = Character.GetCharacterMovement()->IsFalling();
	const bool bMoving = Speed > 12.0;

	if (!bStarted)
	{
		BodyYaw = LastYaw = Yaw;
		bStarted = true;
	}

	// which way the legs go: forward clips turned toward the movement, or the backward clip
	float Goal = 0.f;
	bool bBack = Backward > 0.5f;
	if (bMoving)
	{
		const float Side = FMath::FindDeltaAngleDegrees(Yaw, static_cast<float>(Velocity.ToOrientationRotator().Yaw));
		const float Limit = bBack ? 80.f : 100.f;      // different limits, so that walking sideways doesn't flicker
		bBack = FMath::Abs(Side) > Limit;
		Goal = bBack ? FMath::FindDeltaAngleDegrees(180.f, Side) : Side;
		Goal = FMath::Clamp(Goal, -PestMaxHipYaw - 20.f, PestMaxHipYaw + 20.f);
		BodyYaw = Yaw;
		bTurning = false;
	}
	else
	{
		// standing: the feet stay put until the view has turned far enough, then they step round
		const float Behind = FMath::FindDeltaAngleDegrees(BodyYaw, Yaw);
		if (FMath::Abs(Behind) > PestTurnAt || bFalling) bTurning = true;
		if (FMath::Abs(Behind) > 100.f) BodyYaw = Yaw - FMath::Sign(Behind) * 100.f;
		if (bTurning)
		{
			BodyYaw = FMath::FixedTurn(BodyYaw, Yaw, 230.f * Dt);
			if (FMath::Abs(FMath::FindDeltaAngleDegrees(BodyYaw, Yaw)) < 2.f) bTurning = false;
		}
		Goal = -FMath::FindDeltaAngleDegrees(BodyYaw, Yaw);
	}
	// while the feet are planted the hips must cancel the view exactly, or they slide
	HipYaw = bMoving || Moving > 0.05f ? FMath::FInterpTo(HipYaw, Goal, Dt, 11.f) : FMath::FInterpTo(HipYaw, Goal, Dt, 40.f);

	const auto Ease = [Dt](float& Value, bool bOn, float Rate) { Value = FMath::FInterpTo(Value, bOn ? 1.f : 0.f, Dt, Rate); };
	Ease(Moving, bMoving, 11.f);
	Ease(Backward, bBack && bMoving, 9.f);
	Ease(InAir, bFalling, 13.f);
	Ease(Stepping, bTurning && !bMoving, 10.f);

	const auto PaceOf = [&Look](const TCHAR* Name, float Else) { const float* Found = Look.ClipSpeed.Find(FName(Name)); return Found && *Found > 1.f ? *Found : Else; };
	const double WalkPace = PaceOf(TEXT("Walk_F"), 155.f), RunPace = PaceOf(TEXT("Run_F"), 364.f);
	// below 200 cm/s it is a walk, above 300 a run, and a mix between
	Running = FMath::FInterpTo(Running, bBack ? 0.f : FMath::GetMappedRangeValueClamped(FVector2f(200.f, 300.f), FVector2f(0.f, 1.f), static_cast<float>(Speed)), Dt, 8.f);

	const UAnimSequence *Idle = Look.Clip("Idle"), *WalkF = Look.Clip("Walk_F"), *WalkB = Look.Clip("Walk_B"), *RunF = Look.Clip("Run_F"),
		*Air = Look.Clip("Jump_Loop"), *Turn = Look.Clip("Turn_Step");
	if (WalkF && RunF)
	{
		// both clips share one step cycle; its length and the stride follow the mix. There is no backward run, so walking backwards may step faster
		const double Cycle = FMath::Lerp(WalkF->GetPlayLength(), RunF->GetPlayLength(), Running);
		const double Pace = FMath::Lerp(WalkPace, RunPace, static_cast<double>(Running));
		Phase = PestWrap(Phase + Dt / Cycle * FMath::Clamp(Speed / Pace, 0.5, FMath::Lerp(1.75, 2.9, static_cast<double>(Backward))), 1.0);
	}
	if (Moving < 0.02f) Phase = 0.0;
	IdleTime += Dt;
	AirTime += Dt;
	StepTime = Stepping > 0.05f ? StepTime + Dt : 0.0;

	const auto Put = [this](const UAnimSequence* Clip, double Time, float Weight)
	{
		if (!Clip || Weight < 0.005f) return;
		FPestAnimLayer& Layer = Next.Layers.AddDefaulted_GetRef();
		Layer.Clip = Clip;
		Layer.Time = PestWrap(Time, Clip->GetPlayLength());
		Layer.Weight = FMath::Min(Weight, 1.f);
	};
	Put(Idle, IdleTime, 1.f);
	Put(Turn, StepTime, Stepping);
	if (Moving > 0.005f)
	{
		// each covers the one before it, so together they mix to the right shares
		if (WalkF) Put(WalkF, Phase * WalkF->GetPlayLength(), Moving);
		if (RunF) Put(RunF, (Phase + PestRunPhase) * RunF->GetPlayLength(), Moving * Running);
		if (WalkB) Put(WalkB, Phase * WalkB->GetPlayLength(), Moving * Backward);
	}
	Put(Air, AirTime, InAir);

	const float Turned = FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / FMath::Max(Dt, 0.001f);
	LastYaw = Yaw;
	Lean = FMath::FInterpTo(Lean, FMath::Clamp(Turned * static_cast<float>(Speed) * 0.00009f, -7.f, 7.f), Dt, 6.f);
}

void UPestPlayerAnimInstance::NativeUpdateAnimation(float Dt)
{
	Super::NativeUpdateAnimation(Dt);
	Next = FPestAnimPose();
	BuildPose(FMath::Min(Dt, 0.1f));
	GetProxyOnGameThread<FPestPlayerAnimProxy>().Pose = Next;
}

void UPestPlayerAnimInstance::BuildPose(float Dt)
{
	const ACharacter* Character = Cast<ACharacter>(GetOwningActor());
	const UPestPlayerBodyComponent* Body = BodyPtr.Get();
	if (!Body) BodyPtr = UPestPlayerBodyComponent::Of(Character);
	if (!Character || !Body || !Body->GetLook()) return;
	const UPestPlayerLook& Look = *Body->GetLook();
	Walk(*Character, *Body, Dt);

	// a landing bends the knees when it was a real fall
	const bool bFalling = Character->GetCharacterMovement()->IsFalling();
	if (!bFalling && FallTime > 0.35f && Moving < 0.5f) Switch(Gestures, "Jump_Land", Look.Clip("Jump_Land"), 1.f, false);
	FallTime = bFalling ? FallTime + Dt : 0.f;

	// what the hands do
	FName Loop;
	float Rate = 1.f;
	if (!Body->GetWorkAction().IsNone())
	{
		Loop = Look.Clip(Body->GetWorkAction()) ? Body->GetWorkAction() : FName("Stir");
		Rate = FMath::Clamp(UPestEffects::StatMult(Character, "Player.InteractSpeed", Character), 0.6f, 1.8f);
	}
	else if (Body->IsCarrying())
	{
		static const FName Styles[] = {NAME_None, "Idle_Plates", "Idle_Tray", "Idle_Crate", "Idle_Tub"};
		Loop = Styles[FMath::Min(static_cast<int32>(Body->GetCarry().Style), 4)];
	}
	else
	{
		const UPestInventoryComponent* Bag = UPestInventoryComponent::Of(Character);
		if (Body->HasHandProp() || (Bag && Bag->GetShownItem() >= 0 && Bag->MeshOf(Bag->GetShownItem()))) Loop = "Idle_Item";
	}
	const FName Now = Hands.IsEmpty() || Hands.Last().bLeaving ? NAME_None : Hands.Last().Name;
	if (Loop != Now) Switch(Hands, Loop, Look.Clip(Loop), Rate, true);
	if (!Hands.IsEmpty()) Hands.Last().Rate = Rate;
	// standing work moves the whole body; on the move, or for carrying, only the upper half
	const float Whole = Body->GetWorkAction().IsNone() ? 0.f : 1.f - FMath::Clamp(Moving + InAir, 0.f, 1.f);
	Run(Hands, Dt, 0.18f, 0.2f, Whole);

	const FPestGesture& Gesture = Body->GetGesture();
	if (Gesture.Serial != SeenGesture)
	{
		SeenGesture = Gesture.Serial;
		const UAnimSequence* Clip = Look.Clip(Gesture.Name);
		Switch(Gestures, Gesture.Name, Clip, Clip && Gesture.Seconds > 0.f ? Clip->GetPlayLength() / Gesture.Seconds : 1.f, false);
	}
	Run(Gestures, Dt, 0.1f, 0.18f, 1.f - FMath::Clamp(Moving + InAir, 0.f, 1.f));

	// hips and head
	const float Aim = FMath::ClampAngle(Character->GetBaseAimRotation().Pitch, -75.f, 75.f);
	Pitch = FMath::FInterpTo(Pitch, Aim, Dt, 14.f);
	Next.HipYaw = HipYaw;
	Next.LookPitch = Body->GetWorkAction().IsNone() ? Pitch : Pitch * 0.3f;      // at work, look at the hands
	Next.Lean = Lean;
	Next.bFirstPerson = Body->IsFirstPerson();
	if (Next.bFirstPerson) Next.Eyes = Character->GetMesh()->GetComponentTransform().InverseTransformPosition(Character->GetPawnViewLocation());
}

// ---------------------------------------------------------------- worker thread

bool FPestPlayerAnimProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const FReferenceSkeleton& Names = Bones.GetReferenceSkeleton();

	// how much of an upper-body layer each bone takes: hips and legs none, rising up the spine
	TArray<float, TInlineAllocator<128>> Upper;
	Upper.SetNumZeroed(Output.Pose.GetNumBones());
	for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
	{
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
		const FName Name = Names.GetBoneName(Bones.MakeMeshPoseIndex(Bone).GetInt());
		if (Name == PestSpine[0]) Upper[Bone.GetInt()] = 0.35f;
		else if (Name == PestSpine[1]) Upper[Bone.GetInt()] = 0.75f;
		else if (Name == PestSpine[2]) Upper[Bone.GetInt()] = 1.f;
		else if (Parent != INDEX_NONE) Upper[Bone.GetInt()] = Upper[Parent.GetInt()];
	}

	for (const FPestAnimLayer& Layer : Pose.Layers)
	{
		if (!Layer.Clip || Layer.Weight <= 0.f) continue;
		FPoseContext Sample(Output);
		FAnimationPoseData Data(Sample);
		Layer.Clip->GetAnimationPose(Data, FAnimExtractContext(Layer.Time, false, FDeltaTimeRecord(), false));
		for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
		{
			const float Alpha = Layer.Weight * FMath::Lerp(Upper[Bone.GetInt()], 1.f, Layer.Legs);
			if (Alpha >= 0.999f) Output.Pose[Bone] = Sample.Pose[Bone];
			else if (Alpha > 0.001f) Output.Pose[Bone].BlendWith(Sample.Pose[Bone], Alpha);
		}
	}
	Bend(Output);
	Output.Pose.NormalizeRotations();
	return true;
}

/** Turns the hips under the chest, looks up and down, and leans into turns. */
void FPestPlayerAnimProxy::Bend(FPoseContext& Output) const
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	const auto Find = [&Bones](FName Name)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(Name);
		return Index == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	};
	// mesh space: the character faces +Y, X is its left side, Z is up
	const auto RotationOf = [&Output, &Bones](FCompactPoseBoneIndex Bone)
	{
		FQuat Sum = FQuat::Identity;
		for (; Bone != INDEX_NONE; Bone = Bones.GetParentBoneIndex(Bone)) Sum = Output.Pose[Bone].GetRotation() * Sum;
		return Sum;
	};
	const auto Turn = [&](FCompactPoseBoneIndex Bone, const FQuat& By)
	{
		if (Bone == INDEX_NONE) return;
		const FQuat Parent = RotationOf(Bones.GetParentBoneIndex(Bone));
		FTransform& Local = Output.Pose[Bone];
		Local.SetRotation((Parent.Inverse() * By * Parent * Local.GetRotation()).GetNormalized());
	};
	const auto Yaw = [](float Degrees) { return FQuat(FVector::UpVector, FMath::DegreesToRadians(Degrees)); };
	const auto Nod = [](float Degrees) { return FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Degrees)); };

	const FCompactPoseBoneIndex Hips = Find("pelvis");
	if (Hips == INDEX_NONE) return;
	Turn(Hips, Yaw(Pose.HipYaw) * FQuat(FVector::RightVector, FMath::DegreesToRadians(Pose.Lean)));
	const float Share = 1.f / UE_ARRAY_COUNT(PestSpine);
	const float Stoop = Pose.LookPitch * (Pose.bFirstPerson ? 0.f : 0.35f);      // the back follows a third of the look
	for (const FName Name : PestSpine) Turn(Find(Name), Yaw(-Pose.HipYaw * Share) * Nod(Stoop * Share));
	Turn(Find("neck_01"), Nod(Pose.LookPitch * 0.2f));
	Turn(Find("head"), Nod(Pose.LookPitch * 0.3f));

	if (!Pose.bFirstPerson) return;
	// first person: keep the collar just behind and below the camera, whatever the back does
	FTransform Neck = FTransform::Identity;
	for (FCompactPoseBoneIndex Bone = Find("neck_01"); Bone != INDEX_NONE; Bone = Bones.GetParentBoneIndex(Bone)) Neck *= Output.Pose[Bone];
	const FVector Wanted = Pose.Eyes + FVector(0, -17, -14);
	FVector Shift = Wanted - Neck.GetLocation();
	Shift.Z = FMath::Min(Shift.Z, 0.0);
	const FQuat Root = RotationOf(Bones.GetParentBoneIndex(Hips));
	Output.Pose[Hips].AddToTranslation(Root.UnrotateVector(Shift.GetClampedToMaxSize(60.0)));
}
