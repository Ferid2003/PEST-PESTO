#include "Combat/PestEnemyAnim.h"

#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "BonePose.h"

namespace PestEnemyAnim
{
	static FCompactPoseBoneIndex Find(const FCompactPose& Pose, FName Name)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(Name);
		return Index == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	}

	/** The bone in the mesh's space. The chains are short, so walking up is cheaper than converting the whole pose. */
	static FTransform InMesh(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
	{
		FTransform Out = Pose[Bone];
		for (FCompactPoseBoneIndex Up = Pose.GetParentBoneIndex(Bone); Up.IsValid(); Up = Pose.GetParentBoneIndex(Up)) Out = Out * Pose[Up];
		return Out;
	}

	static FQuat ParentTurn(const FCompactPose& Pose, FCompactPoseBoneIndex Bone)
	{
		const FCompactPoseBoneIndex Up = Pose.GetParentBoneIndex(Bone);
		return Up.IsValid() ? InMesh(Pose, Up).GetRotation() : FQuat::Identity;
	}

	/** Turns a bone about its own joint by a rotation given in the mesh's space. */
	static void Turn(FCompactPose& Pose, FCompactPoseBoneIndex Bone, const FQuat& By)
	{
		const FQuat Parent = ParentTurn(Pose, Bone);
		Pose[Bone].SetRotation((Parent.Inverse() * By * Parent * Pose[Bone].GetRotation()).GetNormalized());
	}

	static void SetTurn(FCompactPose& Pose, FCompactPoseBoneIndex Bone, const FQuat& InMeshSpace)
	{
		Pose[Bone].SetRotation((ParentTurn(Pose, Bone).Inverse() * InMeshSpace).GetNormalized());
	}

	/** Bends knee and hip so the foot joint reaches Target, then restores the way the foot points. */
	static void PlaceFoot(FCompactPose& Pose, const FPestAnimLeg& Leg, const FVector& Target, const FQuat& FootTurn)
	{
		const FCompactPoseBoneIndex Upper = Find(Pose, Leg.Upper), Lower = Find(Pose, Leg.Lower), Foot = Find(Pose, Leg.Foot);
		if (!Upper.IsValid() || !Lower.IsValid() || !Foot.IsValid()) return;
		const FVector Hip = InMesh(Pose, Upper).GetLocation(), Knee = InMesh(Pose, Lower).GetLocation(), Ankle = InMesh(Pose, Foot).GetLocation();
		if (Ankle.Equals(Target, 0.1)) return;
		const double A = (Knee - Hip).Size(), B = (Ankle - Knee).Size();
		if (A < 1 || B < 1) return;
		const double Want = FMath::Clamp((Target - Hip).Size(), FMath::Abs(A - B) + 1.0, (A + B) * 0.995);

		// Open or close the knee in the plane it already bends in.
		const FVector ToHip = (Hip - Knee) / A, ToAnkle = (Ankle - Knee) / B;
		const FVector Axis = FVector::CrossProduct(ToHip, ToAnkle).GetSafeNormal();
		if (!Axis.IsNearlyZero())
		{
			const double Now = FMath::Acos(FMath::Clamp(FVector::DotProduct(ToHip, ToAnkle), -1.0, 1.0));
			const double Then = FMath::Acos(FMath::Clamp((A * A + B * B - Want * Want) / (2 * A * B), -1.0, 1.0));
			Turn(Pose, Lower, FQuat(Axis, Then - Now));
		}
		// Swing the leg from the hip until the foot points at the target.
		const FVector Reached = InMesh(Pose, Foot).GetLocation();
		Turn(Pose, Upper, FQuat::FindBetweenVectors(Reached - Hip, Target - Hip));
		SetTurn(Pose, Foot, FootTurn);
	}
}

void FPestEnemyAnimProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	Frame = CastChecked<UPestEnemyAnim>(Instance)->Frame;
}

bool FPestEnemyAnimProxy::Evaluate(FPoseContext& Output)
{
	using namespace PestEnemyAnim;
	Output.ResetToRefPose();
	FCompactPose& Pose = Output.Pose;

	bool bFirst = true;
	for (const FPestEnemyAnimLayer& Layer : Frame.Layers)
	{
		if (!Layer.Clip || (Layer.Weight <= 0.f && !bFirst)) continue;
		FPoseContext Sample(this);
		Sample.ResetToRefPose();
		FAnimationPoseData Data(Sample);
		Layer.Clip->GetAnimationPose(Data, FAnimExtractContext(Layer.Time, false, FDeltaTimeRecord(), Layer.bLoop));
		const float Weight = bFirst ? 1.f : FMath::SmoothStep(0.f, 1.f, Layer.Weight);
		for (const FCompactPoseBoneIndex Bone : Pose.ForEachBoneIndex())
		{
			if (Weight >= 1.f) Pose[Bone] = Sample.Pose[Bone];
			else Pose[Bone].BlendWith(Sample.Pose[Bone], Weight);
		}
		bFirst = false;
	}
	if (bFirst) return true;

	// Where the clip puts each foot, before the body is moved about.
	TArray<FTransform, TInlineAllocator<4>> Feet;
	for (const FPestAnimLeg& Leg : Frame.Legs)
	{
		const FCompactPoseBoneIndex Foot = Find(Pose, Leg.Foot);
		Feet.Add(Foot.IsValid() ? InMesh(Pose, Foot) : FTransform::Identity);
	}

	const FCompactPoseBoneIndex Pelvis = Find(Pose, Frame.Pelvis);
	if (Pelvis.IsValid())
	{
		// Turning about Right by a positive angle puts the nose down.
		const FQuat Lean = FQuat(Frame.Right, FMath::DegreesToRadians(Frame.LeanPitch)) * FQuat(Frame.Forward, FMath::DegreesToRadians(-Frame.LeanRoll));
		const FTransform At = InMesh(Pose, Pelvis);
		const FVector Moved = Lean.RotateVector(At.GetLocation()) + FVector(0, 0, Frame.Drop);
		const FCompactPoseBoneIndex Up = Pose.GetParentBoneIndex(Pelvis);
		Turn(Pose, Pelvis, Lean);
		Pose[Pelvis].SetLocation(Up.IsValid() ? InMesh(Pose, Up).InverseTransformPosition(Moved) : Moved);
	}

	const int32 Count = Frame.LookBones.Num();
	for (int32 i = 0; i < Count; ++i)
	{
		const FCompactPoseBoneIndex Bone = Find(Pose, Frame.LookBones[i]);
		if (!Bone.IsValid()) continue;
		const double Yaw = FMath::DegreesToRadians((Frame.LookYaw + Frame.Flinch.Y) / Count), Pitch = FMath::DegreesToRadians((Frame.LookPitch + Frame.Flinch.X) / Count);
		Turn(Pose, Bone, FQuat(FVector::UpVector, Yaw) * FQuat(Frame.Right, -Pitch));
	}

	for (int32 i = 0; i < Frame.Legs.Num(); ++i)
		PlaceFoot(Pose, Frame.Legs[i], Feet[i].GetLocation() + FVector(0, 0, Frame.Legs[i].Lift), Feet[i].GetRotation());
	Pose.NormalizeRotations();
	return true;
}
