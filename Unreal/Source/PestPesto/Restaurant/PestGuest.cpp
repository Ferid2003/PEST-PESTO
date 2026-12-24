#include "Restaurant/PestGuest.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "Net/UnrealNetwork.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Player/PestPlayerLook.h"
#include "Restaurant/PestRestaurant.h"

APestGuest::APestGuest()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetNetUpdateFrequency(20.f);
	AutoPossessAI = EAutoPossessAI::Disabled;
	bUseControllerRotationYaw = false;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(24.f, 86.f);
	// Guests never block players or each other in a doorway.
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Capsule->SetCanEverAffectNavigation(false);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bRunPhysicsWithNoController = true;
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0.f, 420.f, 0.f);
	Move->MaxWalkSpeed = 150.f;
	Move->MaxAcceleration = 600.f;
	Move->BrakingDecelerationWalking = 700.f;
	Move->MaxStepHeight = 45.f;
	Move->bEnablePhysicsInteraction = false;

	GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -86.f), FRotator(0.f, -90.f, 0.f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->SetAnimInstanceClass(UPestGuestAnim::StaticClass());

	HeadMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Head"));
	HeadMesh->SetupAttachment(GetMesh());
	HeadMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void APestGuest::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(APestGuest, Party, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(APestGuest, Seat, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(APestGuest, Look, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(APestGuest, Tint, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(APestGuest, bGolden, COND_InitialOnly);
	DOREPLIFETIME(APestGuest, Mood);
	DOREPLIFETIME(APestGuest, bSeated);
	DOREPLIFETIME(APestGuest, bGhost);
}

void APestGuest::Setup(int32 InParty, int32 InSeat, UPestPlayerLook* InLook, uint8 InTint, bool bInGolden)
{
	Party = InParty;
	Seat = static_cast<uint8>(InSeat);
	Look = InLook;
	Tint = InTint;
	bGolden = bInGolden;
	// Nobody walks in step.
	GetCharacterMovement()->MaxWalkSpeed = FMath::FRandRange(135.f, 165.f);
	OnRep_Look();
}

void APestGuest::BeginPlay()
{
	Super::BeginPlay();
	OnRep_Look();
	OnRep_Ghost();
}

void APestGuest::OnRep_Look()
{
	if (!Look) { return; }
	GetMesh()->SetSkeletalMeshAsset(Look->Body);
	GetMesh()->SetRelativeScale3D(FVector(Look->Scale));
	HeadMesh->SetSkeletalMeshAsset(Look->Head);
	HeadMesh->SetLeaderPoseComponent(GetMesh());

	// The players' models dye their apron and scarf with Tint. Guests do the same, so a room isn't full of twins.
	static const FLinearColor Cloth[] = { FLinearColor(.45f, .12f, .08f), FLinearColor(.06f, .24f, .22f), FLinearColor(.62f, .36f, .10f), FLinearColor(.12f, .18f, .34f), FLinearColor(.34f, .40f, .20f), FLinearColor(.52f, .44f, .34f) };
	for (USkeletalMeshComponent* Part : { GetMesh(), HeadMesh.Get() })
	{
		const TArray<FName> Slots = Part->GetMaterialSlotNames();
		for (int32 Slot = 0; Slot < Slots.Num(); ++Slot)
		{
			const FString Name = Slots[Slot].ToString();
			if (!Name.Contains(TEXT("Apron")) && !Name.Contains(TEXT("Scarf")) && !Name.Contains(TEXT("Shirt"))) { continue; }
			if (UMaterialInstanceDynamic* Skin = Part->CreateDynamicMaterialInstance(Slot)) { Skin->SetVectorParameterValue(TEXT("Tint"), Cloth[(Tint + Slot) % UE_ARRAY_COUNT(Cloth)]); }
		}
		const APestRestaurant* Room = APestRestaurant::Get(this);
		if (bGolden && Room && Room->GoldenOverlay) { Part->SetOverlayMaterial(Room->GoldenOverlay); }
	}
}

FVector APestGuest::GetHead() const
{
	static const FName Bone(TEXT("head"));
	return GetMesh()->DoesSocketExist(Bone) ? GetMesh()->GetSocketLocation(Bone) + FVector(0.f, 0.f, 30.f) : GetActorLocation() + FVector(0.f, 0.f, bSeated ? 60.f : 110.f);
}

void APestGuest::SetMood(EPestGuestMood NewMood) { Mood = NewMood; }

// ---------------------------------------------------------------- walking, server only

void APestGuest::Walk(TArray<FVector> Points, float WaitSeconds)
{
	// A chair and its table stand closer than two people could pass, so the first steps ignore them.
	SetGhost(bSeated);
	bSeated = false;
	Route = MoveTemp(Points);
	Leg.Reset();
	Wait = WaitSeconds;
	Stuck = 0.f;
	bPlanned = bWantsChair = bWantsFacing = false;
}

void APestGuest::SitWhenThere(const FTransform& Chair)
{
	Seating = Chair;
	bWantsChair = true;
}

void APestGuest::FaceWhenThere(const FRotator& Direction)
{
	Facing = Direction;
	bWantsFacing = true;
}

void APestGuest::Tick(float Seconds)
{
	Super::Tick(Seconds);
	if (!HasAuthority()) { return; }
	if (Wait > 0.f) { Wait -= Seconds; return; }
	if (!Route.IsEmpty()) { Follow(Seconds); }
	else if (bWantsChair) { SitDown(Seconds); }
	else if (bWantsFacing && !bSeated)
	{
		const FRotator Now = FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.f, Facing.Yaw, 0.f), Seconds, 240.f);
		SetActorRotation(Now);
		if (FMath::Abs(FRotator::NormalizeAxis(Now.Yaw - Facing.Yaw)) < 1.f) { bWantsFacing = false; }
	}
}

void APestGuest::PlanLeg()
{
	bPlanned = true;
	Leg.Reset();
	const float Feet = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	if (FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()))
	{
		const UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(this, GetActorLocation() - FVector(0.f, 0.f, Feet), Route[0], this);
		if (Path && Path->IsValid() && !Path->IsPartial())
		{
			for (int32 Corner = 1; Corner + 1 < Path->PathPoints.Num(); ++Corner) { Leg.Add(Path->PathPoints[Corner]); }
		}
	}
	Leg.Add(Route[0]);
}

void APestGuest::Follow(float Seconds)
{
	if (!bPlanned) { PlanLeg(); LastSpot = GetActorLocation(); Stuck = 0.f; }
	const FVector Here = GetActorLocation();
	const FVector Goal = Leg[0];
	const FVector Way = FVector(Goal.X - Here.X, Goal.Y - Here.Y, 0.0);
	const float Speed = GetCharacterMovement()->MaxWalkSpeed;

	if (bGhost)
	{
		// Something stood in the way for too long. Walk through it rather than let a table wait forever.
		const FVector Target = Goal + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		SetActorLocationAndRotation(FMath::VInterpConstantTo(Here, Target, Seconds, Speed), FMath::RInterpConstantTo(GetActorRotation(), FRotator(0.f, Way.Rotation().Yaw, 0.f), Seconds, 420.f));
		// Clients see the walk, because the animation follows the speed.
		GetCharacterMovement()->Velocity = Way.GetSafeNormal() * Speed;
	}
	else { AddMovementInput(Way.GetSafeNormal(), 1.f, true); }

	const bool bLastPoint = Leg.Num() == 1 && Route.Num() == 1;
	if (Way.SizeSquared() < FMath::Square(bLastPoint ? 18.f : 45.f))
	{
		SetGhost(false);
		Leg.RemoveAt(0);
		Stuck = 0.f;
		LastSpot = Here;
		if (Leg.IsEmpty()) { Route.RemoveAt(0); bPlanned = false; }
		return;
	}

	if (FVector::DistSquared2D(Here, LastSpot) > FMath::Square(25.f)) { LastSpot = Here; Stuck = 0.f; }
	else { Stuck += Seconds; }
	if (Stuck > 1.2f) { SetGhost(true); }
}

/** Slides from beside the chair onto it while the clip sits down. */
void APestGuest::SitDown(float Seconds)
{
	bSeated = true;
	SetGhost(true);
	GetCharacterMovement()->Velocity = FVector::ZeroVector;
	const FVector Goal = Seating.GetLocation() + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FRotator Turn(0.f, Seating.Rotator().Yaw, 0.f);
	const FVector Now = FMath::VInterpConstantTo(GetActorLocation(), Goal, Seconds, 130.f);
	const FRotator Face = FMath::RInterpConstantTo(GetActorRotation(), Turn, Seconds, 360.f);
	SetActorLocationAndRotation(Now, Face);
	bWantsChair = FVector::DistSquared(Now, Goal) > 1.0 || FMath::Abs(FRotator::NormalizeAxis(Face.Yaw - Turn.Yaw)) > 1.0;
}

void APestGuest::SetGhost(bool bOn)
{
	if (bGhost == bOn) { return; }
	bGhost = bOn;
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->SetMovementMode(bOn ? MOVE_None : MOVE_Walking);
	OnRep_Ghost();
}

void APestGuest::OnRep_Ghost() { SetActorEnableCollision(!bGhost); }

// ---------------------------------------------------------------- animation

void UPestGuestAnim::Play(TArray<FTrack>& Tracks, FName Name, const UAnimSequence* Clip, bool bLoop, float Legs, double From)
{
	if (!Clip) { return; }
	FTrack& New = Tracks.AddDefaulted_GetRef();
	New.Name = Name;
	New.Clip = Clip;
	New.bLoop = bLoop;
	New.Legs = Legs;
	New.Time = From;
	if (Tracks.Num() > 4) { Tracks.RemoveAt(0); }
}

void UPestGuestAnim::Run(TArray<FTrack>& Tracks, float Seconds, float Rate, FPestAnimPose& Out)
{
	for (int32 Index = 0; Index < Tracks.Num(); ++Index)
	{
		FTrack& Track = Tracks[Index];
		const UAnimSequence* Clip = Track.Clip.Get();
		if (!Clip) { continue; }
		const double Length = Clip->GetPlayLength();
		Track.Time += Seconds * (Index == Tracks.Num() - 1 ? Rate : 1.f);
		if (Track.bLoop && Length > 0.0) { Track.Time = FMath::Fmod(Track.Time, Length); }
		else { Track.Time = FMath::Min(Track.Time, Length); }
		Track.Weight = FMath::Min(1.f, Track.Weight + Seconds / .25f);
		FPestAnimLayer& Layer = Out.Layers.AddDefaulted_GetRef();
		Layer.Clip = Clip;
		Layer.Time = Track.Time;
		Layer.Weight = FMath::SmoothStep(0.f, 1.f, Track.Weight);
		Layer.Legs = Track.Legs;
	}
	// Everything below a full-weight track is hidden by it.
	for (int32 Index = Tracks.Num() - 1; Index > 0; --Index)
	{
		if (Tracks[Index].Weight >= 1.f) { Tracks.RemoveAt(0, Index); break; }
	}
}

void UPestGuestAnim::NativeUpdateAnimation(float Seconds)
{
	Super::NativeUpdateAnimation(Seconds);
	const APestGuest* Guest = Cast<APestGuest>(GetOwningActor());
	const UPestPlayerLook* Look = Guest ? Guest->GetLook() : nullptr;
	if (!Look) { return; }

	const float Speed = static_cast<float>(Guest->GetVelocity().Size2D());
	const bool bSeated = Guest->IsSeated();
	FName Wanted = bSeated ? FName("Sit_Idle") : Speed > 12.f ? FName("Walk_F") : FName("Idle");
	float Rate = 1.f;
	if (Wanted == FName("Walk_F"))
	{
		const float* Natural = Look->ClipSpeed.Find(Wanted);
		Rate = FMath::Clamp(Speed / (Natural && *Natural > 1.f ? *Natural : 140.f), .4f, 1.8f);
	}
	const bool bJustSat = bSeated && !bWasSeated;
	bWasSeated = bSeated;
	const FName Now = Body.IsEmpty() ? NAME_None : Body.Last().Name;
	if (bJustSat && !Body.IsEmpty()) { Play(Body, "Sit_Down", Look->Clip("Sit_Down"), false, 1.f); }
	else if (Now == FName("Sit_Down") && bSeated)
	{
		const UAnimSequence* Clip = Body.Last().Clip.Get();
		if (!Clip || Body.Last().Time >= Clip->GetPlayLength() - .1) { Play(Body, Wanted, Look->Clip(Wanted), true, 1.f); }
	}
	else if (Now != Wanted) { Play(Body, Wanted, Look->Clip(Wanted), true, 1.f, Wanted == FName("Walk_F") ? 0.0 : FMath::FRandRange(0.0, 2.0)); }

	// Hands: a bite now and then, a wave for the waiter, a cheer for a great meal.
	GestureWait -= Seconds;
	const UAnimSequence* Playing = Arms.IsEmpty() ? nullptr : Arms.Last().Clip.Get();
	if (Playing && Arms.Last().Time >= Playing->GetPlayLength() - .01) { Arms.Reset(); }
	if (GestureWait <= 0.f && Arms.IsEmpty())
	{
		FName Gesture;
		switch (Guest->GetMood())
		{
		case EPestGuestMood::Asking: Gesture = "Wave"; GestureWait = FMath::FRandRange(4.f, 8.f); break;
		case EPestGuestMood::Eating: Gesture = "Use_Eat"; GestureWait = FMath::FRandRange(1.8f, 3.5f); break;
		case EPestGuestMood::Happy: Gesture = "Cheer"; GestureWait = FMath::FRandRange(6.f, 10.f); break;
		default: GestureWait = .3f; break;
		}
		if (!Gesture.IsNone()) { Play(Arms, Gesture, Look->Clip(Gesture), false, 0.f); }
	}

	FPestAnimPose Pose;
	Run(Body, Seconds, Rate, Pose);
	const int32 FirstArm = Pose.Layers.Num();
	Run(Arms, Seconds, 1.f, Pose);
	// Gestures start and end at rest, so they also fade out at their end.
	for (int32 Index = FirstArm; Index < Pose.Layers.Num(); ++Index)
	{
		FPestAnimLayer& Layer = Pose.Layers[Index];
		Layer.Weight *= FMath::Clamp(static_cast<float>((Layer.Clip->GetPlayLength() - Layer.Time) / .25), 0.f, 1.f);
	}
	GetProxyOnGameThread<FPestPlayerAnimProxy>().Pose = MoveTemp(Pose);
}
