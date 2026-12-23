#include "Combat/PestEnemyBody.h"

#include "Animation/AnimSequence.h"
#include "Combat/PestEnemyLook.h"
#include "Combat/PestTacticsSubsystem.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EnemyTuning.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"
#include "PestReflect.h"

namespace PestEnemyBody
{
	struct FStrikeArgs { AActor* Player; double Damage; };
	struct FShootArgs { FVector From, Direction; double Damage; };
	struct FSummonArgs { int32 Count; };

	static const TCHAR* ActNames[] = {TEXT("None"), TEXT("Bite"), TEXT("Leap"), TEXT("Spit"), TEXT("Charge"), TEXT("Cleave"), TEXT("Slam"), TEXT("Summon"), TEXT("Traverse"), TEXT("Stagger")};
	static_assert(UE_ARRAY_COUNT(ActNames) == size_t(pest::Act::Count));

	static double Total(const pest::ActData& D) { return D.windup + D.active + D.recover; }

	/** Bone transform in the bind pose, in the mesh's space. */
	static bool BindPose(const USkeletalMesh* Mesh, FName Bone, FTransform& Out)
	{
		const FReferenceSkeleton& Bones = Mesh->GetRefSkeleton();
		int32 Index = Bones.FindBoneIndex(Bone);
		if (Index == INDEX_NONE) return false;
		Out = Bones.GetRefBonePose()[Index];
		for (Index = Bones.GetParentIndex(Index); Index != INDEX_NONE; Index = Bones.GetParentIndex(Index)) Out = Out * Bones.GetRefBonePose()[Index];
		return true;
	}

	/** Attack lengths the clips were animated to. Tuned attacks play the clip faster or slower to fit. */
	static double ClipTime(pest::Kind Kind, pest::Act Act, const pest::ActData& Tuned, double Time)
	{
		static const auto Authored = []
		{
			TArray<pest::ActData> Out;
			Out.SetNum(int32(pest::Act::Count));
			Out[int32(pest::Act::Bite)] = {0.28, 0.12, 0.45};
			Out[int32(pest::Act::Leap)] = {0.42, 0.55, 0.55};
			Out[int32(pest::Act::Spit)] = {0.65, 0.05, 0.60};
			Out[int32(pest::Act::Charge)] = {0.80, 1.40, 0.90};
			Out[int32(pest::Act::Cleave)] = {0.55, 0.15, 0.70};
			Out[int32(pest::Act::Slam)] = {0.75, 0.10, 0.90};
			Out[int32(pest::Act::Summon)] = {1.20, 0.10, 0.80};
			Out[int32(pest::Act::Stagger)] = {0.0, 0.0, 0.70};
			return Out;
		}();
		pest::ActData Made = Authored[int32(Act)];
		if (Kind == pest::Kind::Tyrant && Act == pest::Act::Spit) Made = {0.80, 0.05, 0.80};
		if (Time < Tuned.windup) return Time / Tuned.windup * Made.windup;
		Time -= Tuned.windup;
		if (Time < Tuned.active) return Made.windup + Time / Tuned.active * Made.active;
		Time -= Tuned.active;
		return Made.windup + Made.active + (Tuned.recover > 0 ? FMath::Min(Time / Tuned.recover, 1.0) * Made.recover : 0);
	}
}

UPestEnemyBody::UPestEnemyBody()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
	SetIsReplicatedByDefault(true);
}

void UPestEnemyBody::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UPestEnemyBody, Action);
	DOREPLIFETIME(UPestEnemyBody, Focus);
	DOREPLIFETIME(UPestEnemyBody, bDead);
	DOREPLIFETIME(UPestEnemyBody, BornAt);
	DOREPLIFETIME(UPestEnemyBody, DiedAt);
}

void UPestEnemyBody::Cue(const FString& Name) const
{
	const FPestEnemySound* Found = Look ? Look->Sounds.Find(FName(*Name)) : nullptr;
	if (Found && Found->Sound) UGameplayStatics::PlaySoundAtLocation(this, Found->Sound, Owner->GetActorLocation(), Found->Volume, Found->Pitch * FMath::FRandRange(0.88f, 1.12f));
}

double UPestEnemyBody::ServerNow() const
{
	const AGameStateBase* State = GetWorld()->GetGameState();
	return State ? State->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}
double UPestEnemyBody::Since(double Start) const { return GetWorld()->GetTimeSeconds() - Start; }

FVector UPestEnemyBody::GetFeet() const
{
	return Owner ? Owner->GetActorLocation() - FVector(0, 0, Owner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) : FVector::ZeroVector;
}

float UPestEnemyBody::GetCorpseTime() const
{
	if (!Look) return 0.6f;
	const UAnimSequence* Clip = Look->Clip(TEXT("Death"));
	return (Clip ? Clip->GetPlayLength() : 0.6f) + PestEnemyExtras().CorpseSeconds;
}

// --- Setting up ----------------------------------------------------------------------------------

void UPestEnemyBody::BeginPlay()
{
	Super::BeginPlay();
	Owner = Cast<ACharacter>(GetOwner());
	if (!Owner) { UE_LOG(LogPest, Error, TEXT("PestEnemyBody needs a Character, not %s"), *GetNameSafe(GetOwner())); return; }
	Kind = pest::Kind(FMath::Clamp(int32(PestReflect::Number(Owner, TEXT("Kind"), 0)), 0, int32(pest::Kind::Count) - 1));
	Look = Looks.IsValidIndex(int32(Kind)) ? Looks[int32(Kind)] : nullptr;
	if (Look && !Look->Mesh) Look = nullptr;

	// The capsule has the size the squad's map was made for. Keep the feet where they are.
	const pest::KindData& Body = pest::kindData(Kind);
	UCapsuleComponent* Capsule = Owner->GetCapsuleComponent();
	const FVector Feet = GetFeet();
	const float OldHalf = Capsule->GetUnscaledCapsuleHalfHeight();
	Capsule->SetCapsuleSize(Body.radius, FMath::Max(Body.radius, Body.height / 2));
	if (!Look)
		for (USceneComponent* Part : Capsule->GetAttachChildren())
			if (Part) Part->AddRelativeLocation(FVector(0, 0, OldHalf - Capsule->GetUnscaledCapsuleHalfHeight()));   // the static model stands on the floor too
	Capsule->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	if (Owner->HasAuthority()) Owner->SetActorLocation(Feet + FVector(0, 0, Capsule->GetScaledCapsuleHalfHeight()), false, nullptr, ETeleportType::TeleportPhysics);

	UCharacterMovementComponent* Move = Owner->GetCharacterMovement();
	Move->bRunPhysicsWithNoController = true;
	Move->bOrientRotationToMovement = false;
	Move->bUseControllerDesiredRotation = false;
	Move->bUseRVOAvoidance = false;
	Move->bCanWalkOffLedges = false;                 // it leaves a ledge only by a planned drop
	Move->MaxStepHeight = pest::Map::StepUp;
	Move->SetWalkableFloorAngle(46.f);
	Move->MaxAcceleration = 2600.f;
	Move->BrakingDecelerationWalking = 2200.f;
	Move->AirControl = 0.f;
	Move->FallingLateralFriction = 0.f;
	Move->BrakingDecelerationFalling = 0.f;
	Owner->bUseControllerRotationYaw = false;
	Move->AddTickPrerequisiteComponent(this);

	if (Owner->HasAuthority()) BornAt = ServerNow();
	LastYaw = Owner->GetActorRotation().Yaw;
	SeenSerial = Action.Serial;
	SetUpSkin();
	bReady = true;
	if (Owner->HasAuthority())
		if (UPestTacticsSubsystem* Squad = GetWorld()->GetSubsystem<UPestTacticsSubsystem>()) Squad->Register(this);
}

void UPestEnemyBody::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UWorld* World = GetWorld())
		if (UPestTacticsSubsystem* Squad = World->GetSubsystem<UPestTacticsSubsystem>()) Squad->Unregister(this);
	Super::EndPlay(Reason);
}

void UPestEnemyBody::SetUpSkin()
{
	if (!Look) { UE_LOG(LogPest, Warning, TEXT("%s has no rigged look for kind %d, keeping its static model"), *Owner->GetName(), int32(Kind)); return; }
	Skin = Owner->GetMesh();
	Skin->SetSkeletalMeshAsset(Look->Mesh);

	// Which way the mesh faces depends on the importer, so read it from the skeleton: the head is in front.
	FTransform Head;
	if (Look->LookBones.Num() && PestEnemyBody::BindPose(Look->Mesh, Look->LookBones.Last(), Head))
		SkinYaw = FMath::GridSnap(float(-FMath::RadiansToDegrees(FMath::Atan2(Head.GetLocation().Y, Head.GetLocation().X))), 90.f);
	const FVector Place(0, 0, -Owner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FRotator Turn(0, SkinYaw, 0);
	Skin->SetRelativeLocationAndRotation(Place, Turn);
	Owner->CacheInitialMeshOffset(Place, Turn);       // so network smoothing keeps this offset

	Skin->SetAnimInstanceClass(UPestEnemyAnim::StaticClass());
	Skin->VisibilityBasedAnimTickOption = Owner->HasAuthority() ? EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones : EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	Skin->bEnableUpdateRateOptimizations = !Owner->HasAuthority();     // the server tests hits on these bones
	Skin->AddTickPrerequisiteComponent(this);
	// Bullets hit the body and not the capsule round it.
	Skin->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Skin->SetCollisionObjectType(ECC_WorldDynamic);
	Skin->SetCollisionResponseToAllChannels(ECR_Ignore);
	Skin->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);

	Materials.Reset();
	for (int32 i = 0; i < Skin->GetNumMaterials(); ++i) Materials.Add(Skin->CreateAndSetMaterialInstanceDynamic(i));

	// The first version's static model and its weak spots step aside.
	TArray<USceneComponent*> Old;
	Owner->GetComponents(Old);
	for (USceneComponent* Part : Old)
	{
		Part->ComponentTags.Remove(TEXT("Weak"));
		if (UStaticMeshComponent* Model = Cast<UStaticMeshComponent>(Part))
		{
			Model->SetVisibility(false);
			Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}

	auto InBone = [this](FName Bone, const FVector& FromFeet, FVector& Out)
	{
		FTransform At;
		if (!PestEnemyBody::BindPose(Look->Mesh, Bone, At)) { UE_LOG(LogPest, Warning, TEXT("%s has no bone %s"), *Look->GetName(), *Bone.ToString()); return false; }
		Out = At.InverseTransformPosition(FRotator(0, SkinYaw, 0).UnrotateVector(FromFeet));
		return true;
	};
	for (const FPestWeakSpot& Spot : Look->WeakSpots)
	{
		FVector At;
		if (!InBone(Spot.Bone, Spot.Centre, At)) continue;
		// The Blueprint's IsWeakSpot looks for this tag and reads the radius from the scale.
		USceneComponent* Marker = NewObject<USceneComponent>(Owner);
		Marker->ComponentTags.Add(TEXT("Weak"));
		Marker->SetUsingAbsoluteScale(true);
		Marker->SetupAttachment(Skin, Spot.Bone);
		Marker->RegisterComponent();
		Marker->SetRelativeLocation(At);
		Marker->SetWorldScale3D(FVector(Spot.Radius + 4));       // hits land on simple shapes a little off the skin
	}
	InBone(Look->Muzzle.Bone, Look->Muzzle.Centre, MuzzleInBone);

	LegForward.Reset();
	for (const FPestLeg& Leg : Look->Legs)
	{
		FTransform At;
		LegForward.Add(PestEnemyBody::BindPose(Look->Mesh, Leg.Foot, At) ? FRotator(0, SkinYaw, 0).RotateVector(At.GetLocation()).X : 0.f);
	}
}

// --- Orders from the squad (server) --------------------------------------------------------------

pest::AgentIn UPestEnemyBody::Report() const
{
	pest::AgentIn In;
	In.id = int(GetUniqueID());
	In.kind = Kind;
	In.pos = ToPest(GetFeet());
	In.vel = ToPest(Owner->GetVelocity());
	In.yaw = FMath::DegreesToRadians(Owner->GetActorRotation().Yaw);
	const double Most = PestReflect::Number(Owner, TEXT("MaxHealth"), 1);
	In.health = Most > 0 ? FMath::Clamp(PestReflect::Number(Owner, TEXT("Health"), Most) / Most, 0.0, 1.0) : 1.0;
	return In;
}

void UPestEnemyBody::Obey(const pest::AgentOut& NewOrder, ACharacter* Target)
{
	if (bDead || NewOrder.id < 0) return;
	Focus = Target;
	const bool bNew = NewOrder.act != Order.act || (NewOrder.act != pest::Act::None && NewOrder.actSerial != Order.actSerial);
	if (bNew) { End(); Begin(NewOrder); return; }
	const pest::Vec From = Order.actFrom, To = Order.actTo;
	Order = NewOrder;
	if (bActive) { Order.actFrom = From; Order.actTo = To; }      // no changing aim once the attack is under way
}

void UPestEnemyBody::Begin(const pest::AgentOut& NewOrder)
{
	Order = NewOrder;
	ActTime = NewOrder.actTime;
	bActive = bFinished = false;
	Blocked = 0.f;
	Struck.Reset();
	Action.Act = uint8(Order.act);
	++Action.Serial;
	Action.Rate = float(Order.actRate);
	Action.Start = ServerNow() - ActTime / FMath::Max(Order.actRate, 0.01);
	Action.From = GetFeet();
	Action.To = ToUE(Order.actTo);
	if (Order.act == pest::Act::Stagger && Owner->GetCharacterMovement()->IsMovingOnGround()) Owner->GetCharacterMovement()->StopMovementImmediately();
	Tell(TEXT("winds up"));
}

void UPestEnemyBody::Tell(const TCHAR* What) const
{
#if !UE_BUILD_SHIPPING
	if (!UPestTacticsSubsystem::IsWatched() || Order.act == pest::Act::None || Order.act == pest::Act::Traverse || Order.act == pest::Act::Stagger) return;
	const double Away = Focus ? FVector::Dist2D(Focus->GetActorLocation(), Owner->GetActorLocation()) : -1;
	UE_LOG(LogPest, Log, TEXT("Enemy attack: t %.2f, %s, %s %s, %.2f s into it, player %.0f cm away"), ServerNow(), *Owner->GetName(),
		UPestTacticsSubsystem::ActName(Order.act), What, ActTime, Away);
#endif
}

void UPestEnemyBody::End()
{
	if (Order.act != pest::Act::None && !bActive) Tell(TEXT("was cut short"));
	UCharacterMovementComponent* Move = Owner->GetCharacterMovement();
	if (bOnLedge) { bOnLedge = false; Move->SetMovementMode(MOVE_Falling); }
	Move->MaxAcceleration = 2600.f;
}

void UPestEnemyBody::FaceTowards(const FVector& Point, float DeltaTime, float Haste)
{
	const FVector To = Point - Owner->GetActorLocation();
	if (To.SizeSquared2D() < 1) return;
	const double Yaw = Owner->GetActorRotation().Yaw, Step = FMath::RadiansToDegrees(pest::kindData(Kind).turnRate) * Haste * DeltaTime;
	Owner->SetActorRotation(FRotator(0, Yaw + FMath::Clamp(FMath::FindDeltaAngleDegrees(Yaw, To.Rotation().Yaw), -Step, Step), 0));
}

void UPestEnemyBody::Walk(float DeltaTime)
{
	UCharacterMovementComponent* Move = Owner->GetCharacterMovement();
	const FVector Want = ToUE(Order.move), Feet = Owner->GetActorLocation();
	const float Speed = Want.Size2D();
	if (!Move->IsMovingOnGround()) return;
	const FVector Ahead = Want.GetSafeNormal2D(), ToLook = (ToUE(Order.look) - Feet).GetSafeNormal2D();
	if (Speed < 60)
	{
		bBacking = false;
		Move->MaxWalkSpeed = FMath::Max(Speed, 1.f);
		if (Speed > 5) Owner->AddMovementInput(Ahead);
		FaceTowards(Feet + ToLook * 100, DeltaTime, 1.f);
		return;
	}
	// Bodies walk where they point. Backing away is the one exception: eyes stay on the player.
	bBacking = FVector::DotProduct(Ahead, ToLook) < (bBacking ? -0.2 : -0.5);
	const FVector Point = bBacking ? -Ahead : Ahead;
	FaceTowards(Feet + Point * 100, DeltaTime, 1.f);
	// Turn first, then pick up speed, or a heavy body would slide sideways through every corner.
	const double Lined = FVector::DotProduct(Owner->GetActorForwardVector(), Point);
	Move->MaxWalkSpeed = FMath::Max(20.f, Speed * float(FMath::Lerp(0.12, 1.0, FMath::SmoothStep(0.0, 0.85, Lined))));
	Owner->AddMovementInput(Ahead);
}

void UPestEnemyBody::ServerTick(float DeltaTime)
{
	if (Order.act == pest::Act::None) { Walk(DeltaTime); return; }
	const pest::ActData& Data = pest::actData(Kind, Order.act);
	UCharacterMovementComponent* Move = Owner->GetCharacterMovement();
	ActTime += DeltaTime * Order.actRate;
	const double T = ActTime - Data.windup;
	if (T < 0) { FaceTowards(ToUE(Order.actTo), DeltaTime, 1.8f); return; }
	if (Order.act == pest::Act::Traverse) FaceTowards(ToUE(Order.actTo), DeltaTime, 2.5f);
	const bool bFirst = !bActive;
	if (bFirst) { bActive = true; Tell(TEXT("strikes")); OnActive(Data); }
	if (T < Data.active || bFirst)
	{
		switch (Order.act)
		{
		case pest::Act::Charge:
		{
			const FVector Ahead = (ToUE(Order.actTo) - ToUE(Order.actFrom)).GetSafeNormal2D();
			Owner->AddMovementInput(Ahead);
			FaceTowards(Owner->GetActorLocation() + Ahead * 100, DeltaTime, 2.f);
			Strike(Data);
			Blocked = T > 0.25 && Owner->GetVelocity().Size2D() < Data.speed * 0.3 ? Blocked + DeltaTime : 0.f;
			if (Blocked > 0.08f)
				if (UPestTacticsSubsystem* Squad = GetWorld()->GetSubsystem<UPestTacticsSubsystem>()) Squad->GetBrain().onBlocked(int(GetUniqueID()));
			break;
		}
		case pest::Act::Traverse: MoveAlongLedge(Data.active > 0 ? FMath::Clamp(T / Data.active, 0.0, 1.0) : 1.0); break;
		case pest::Act::Bite:
		case pest::Act::Leap:
		case pest::Act::Cleave:
		case pest::Act::Slam: Strike(Data); break;
		default: break;
		}
		return;
	}
	if (!bFinished)
	{
		bFinished = true;
		if (Struck.IsEmpty() && Data.reach > 0 && Order.act != pest::Act::Spit) Tell(TEXT("missed"));
		if (bOnLedge) { MoveAlongLedge(1); bOnLedge = false; Move->SetMovementMode(MOVE_Falling); }
		if (Order.act == pest::Act::Charge) { Move->MaxWalkSpeed = 1.f; Move->MaxAcceleration = 2600.f; }
	}
}

void UPestEnemyBody::OnActive(const pest::ActData& Data)
{
	UCharacterMovementComponent* Move = Owner->GetCharacterMovement();
	const FVector Feet = GetFeet(), To = ToUE(Order.actTo);
	Order.actFrom = ToPest(Feet);
	Action.From = Feet;
	Action.To = To;
	switch (Order.act)
	{
	case pest::Act::Leap:
	{
		// A thrown arc that comes down just short of the target after exactly the time the squad planned with.
		const double T = FMath::Max(Data.active, 0.1), Gap = pest::kindData(Kind).radius + 40;
		FVector Launch = (To - Feet).GetSafeNormal2D() * FMath::Max(0.0, (To - Feet).Size2D() - Gap) / T;
		Launch.Z = (To.Z - Feet.Z) / T - 0.5 * Move->GetGravityZ() * T;
		Owner->LaunchCharacter(Launch, true, true);
		break;
	}
	case pest::Act::Charge:
		Move->MaxAcceleration = 6000.f;
		Move->MaxWalkSpeed = Data.speed;
		break;
	case pest::Act::Traverse:
	{
		bOnLedge = true;
		LedgeFrom = LedgeWall = Feet;
		Move->StopMovementImmediately();
		Move->SetMovementMode(MOVE_Flying);
		if (To.Z > Feet.Z)
		{
			// Climb on the wall itself, not in front of it.
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(PestLedge), false, Owner);
			const FVector Chest = Feet + FVector(0, 0, 70), Ahead = (To - Feet).GetSafeNormal2D();
			if (GetWorld()->LineTraceSingleByObjectType(Hit, Chest, Chest + Ahead * 220, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
				LedgeWall = FVector(Hit.ImpactPoint.X, Hit.ImpactPoint.Y, Feet.Z) - Ahead * 4;
		}
		break;
	}
	case pest::Act::Spit: Fire(Data); break;
	case pest::Act::Summon: PestReflect::Call(Owner, TEXT("BodySummon"), PestEnemyBody::FSummonArgs{PestEnemyExtras().SummonCount}); break;
	default: break;
	}
}

void UPestEnemyBody::MoveAlongLedge(double U)
{
	const FVector To = ToUE(Order.actTo);
	const double Rise = To.Z - LedgeFrom.Z;
	FVector At;
	if (Rise > 0)
	{
		const FVector Side = U < 0.2 ? FMath::Lerp(LedgeFrom, LedgeWall, U / 0.2) : FMath::Lerp(LedgeWall, To, FMath::SmoothStep(0.75, 1.0, U));
		At = FVector(Side.X, Side.Y, LedgeFrom.Z + Rise * FMath::SmoothStep(0.1, 0.85, U));
	}
	else
	{
		const FVector Side = FMath::Lerp(LedgeFrom, To, FMath::Min(U / 0.6, 1.0));
		At = FVector(Side.X, Side.Y, LedgeFrom.Z + Rise * FMath::Square(FMath::Max(0.0, (U - 0.2) / 0.8)));
	}
	Owner->SetActorLocation(At + FVector(0, 0, Owner->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2));
}

void UPestEnemyBody::Strike(const pest::ActData& Data)
{
	const UPestTacticsSubsystem* Squad = GetWorld()->GetSubsystem<UPestTacticsSubsystem>();
	if (!Squad) return;
	const FVector Feet = GetFeet(), Ahead = (ToUE(Order.actTo) - Feet).GetSafeNormal2D();
	const bool bContact = Order.act == pest::Act::Leap || Order.act == pest::Act::Charge, bAround = Order.act == pest::Act::Slam;
	for (const FPestPrey& P : Squad->GetPrey())
	{
		ACharacter* Player = P.Pawn.Get();
		if (!Player || P.In.downed || Struck.Contains(P.Pawn)) continue;
		// Height counts: someone on a rampart is out of reach from below, and walls stop claws.
		const FVector To = ToUE(P.In.pos) - Feet;
		if (FMath::Abs(To.Z) > (bContact ? 200 : 130)) continue;
		if (To.Size2D() > Data.reach + (bContact ? FMath::Max(0.0, pest::kindData(Kind).radius - 60) : bAround ? 0.0 : 60.0)) continue;
		if (!bContact && !bAround && To.Size2D() > 50 && FVector::DotProduct(To.GetSafeNormal2D(), Ahead) < 0.5) continue;
		const FVector Chest(0, 0, 90);
		if (!Squad->GetProbe().clear(ToPest(Feet + Chest), ToPest(ToUE(P.In.pos) + Chest))) continue;
		Struck.Add(P.Pawn);
		if (UPestTacticsSubsystem* Counter = GetWorld()->GetSubsystem<UPestTacticsSubsystem>()) Counter->NoteHit(Order.act);
		Tell(TEXT("hit"));
		if (Order.act == pest::Act::Leap)
		{
			// The pounce ends on the player instead of carrying the body through them.
			UCharacterMovementComponent* Move = Owner->GetCharacterMovement();
			Move->Velocity = FVector(Move->Velocity.X * 0.15, Move->Velocity.Y * 0.15, FMath::Min(Move->Velocity.Z, 0.0));
		}
		PestReflect::Call(Owner, TEXT("BodyStrike"), PestEnemyBody::FStrikeArgs{Player, Data.damage});
	}
}

void UPestEnemyBody::Fire(const pest::ActData& Data)
{
	const FVector From = Look ? Skin->GetSocketTransform(Look->Muzzle.Bone).TransformPosition(MuzzleInBone) : GetFeet() + FVector(0, 0, pest::kindData(Kind).height * 0.75);
	const FVector Aim = (ToUE(Order.actTo) + FVector(0, 0, 90) - From).GetSafeNormal();
	const int32 Shots = Kind == pest::Kind::Tyrant ? PestEnemyExtras().TyrantShots : 1;
	for (int32 i = 0; i < Shots; ++i)
	{
		const float Side = (i - (Shots - 1) * 0.5f) * PestEnemyExtras().TyrantSpread;
		PestReflect::Call(Owner, TEXT("BodyShoot"), PestEnemyBody::FShootArgs{From, Aim.RotateAngleAxis(Side, FVector::UpVector), Data.damage});
	}
}

void UPestEnemyBody::NotifyHit(float Part, AActor* Shooter, FVector HitLocation)
{
	if (bDead || !bReady) return;
	const AController* AsController = Cast<AController>(Shooter);
	const AActor* Pawn = AsController ? AsController->GetPawn() : Shooter;
	if (UPestTacticsSubsystem* Squad = GetWorld()->GetSubsystem<UPestTacticsSubsystem>()) Squad->GetBrain().onDamaged(int(GetUniqueID()), Part, Pawn ? int(Pawn->GetUniqueID()) : -1);
	MulticastFlinch(HitLocation, uint8(FMath::Clamp(FMath::RoundToInt32(Part * 255), 8, 255)));
}

void UPestEnemyBody::NotifyDied()
{
	if (bDead || !bReady) return;
	End();
	bDead = true;
	DiedAt = ServerNow();
	Order = {};
	if (UPestTacticsSubsystem* Squad = GetWorld()->GetSubsystem<UPestTacticsSubsystem>())
	{
		Squad->GetBrain().onDied(int(GetUniqueID()), ToPest(GetFeet()));
		Squad->Unregister(this);
	}
	Owner->GetCharacterMovement()->MaxWalkSpeed = 0.f;
	Owner->ForceNetUpdate();
}

void UPestEnemyBody::MulticastFlinch_Implementation(FVector_NetQuantize At, uint8 Strength)
{
	if (!Owner) return;
	Flash = 1.f;
	const float Force = FMath::GetMappedRangeValueClamped(FVector2f(0.f, 0.5f), FVector2f(60.f, 320.f), Strength / 255.f) / FMath::Sqrt(FMath::Max(1.f, float(pest::kindData(Kind).radius) / 38.f));
	const FVector Local = Owner->GetActorTransform().InverseTransformPosition(At);
	FlinchVel += FVector2D(Force, Local.Y > 0 ? -Force * 0.7 : Force * 0.7);
}

// --- What it looks like (every machine) ----------------------------------------------------------

void UPestEnemyBody::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Function)
{
	Super::TickComponent(DeltaTime, TickType, Function);
	if (!bReady || DeltaTime <= 0) return;
	if (Owner->HasAuthority() && !bDead) ServerTick(DeltaTime);
	UpdateGhost();
	if (Look) VisualTick(DeltaTime);
}

double UPestEnemyBody::ActionTime() const
{
	return Action.Act == uint8(pest::Act::None) ? 0 : FMath::Max(0.0, (ServerNow() - Action.Start) * Action.Rate);
}

void UPestEnemyBody::UpdateGhost()
{
	// Leaping, charging and dead bodies pass through others on every machine. Afterwards they turn solid once
	// nobody stands inside them, so no one gets shoved or stuck.
	const pest::Act Act = pest::Act(Action.Act);
	const pest::ActData& Data = pest::actData(Kind, Act);
	const double Time = ActionTime();
	const bool bWant = bDead || ((Act == pest::Act::Leap || Act == pest::Act::Charge) && Time >= Data.windup && Time < Data.windup + Data.active);
	if (bWant == bGhost) return;
	UCapsuleComponent* Capsule = Owner->GetCapsuleComponent();
	if (!bWant)
	{
		const FCollisionQueryParams Params(SCENE_QUERY_STAT(PestGhost), false, Owner);
		if (GetWorld()->OverlapAnyTestByObjectType(Owner->GetActorLocation(), FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), Capsule->GetCollisionShape(), Params)) return;
	}
	bGhost = bWant;
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, bGhost ? ECR_Ignore : ECR_Block);
}

void UPestEnemyBody::Play(FPestAnimFrame& Frame, FName Name, double Time, bool bLoop, float Fade) const
{
	const UAnimSequence* Clip = Look->Clip(Name);
	if (!Clip) return;
	Time = bLoop ? Time : FMath::Clamp(Time, 0.0, double(Clip->GetPlayLength()));
	FPestEnemyAnimLayer* Top = Frame.Layers.Num() ? &Frame.Layers.Last() : nullptr;
	const bool bRestart = Top && Top->Name == Name && !bLoop && Time < Top->Time - 0.15;
	if (!Top || Top->Name != Name || bRestart)
	{
		if (Frame.Layers.Num() >= 5) Frame.Layers.RemoveAt(0);
		FPestEnemyAnimLayer Layer;
		Layer.Clip = Clip; Layer.Name = Name; Layer.bLoop = bLoop; Layer.FadeTime = Fade;
		Layer.Weight = Frame.Layers.Num() ? 0.f : 1.f;
		Frame.Layers.Add(Layer);
		Top = &Frame.Layers.Last();
	}
	Top->Time = Time;
}

void UPestEnemyBody::PickClip(float DeltaTime, FPestAnimFrame& Frame, const pest::ActData& Data, double Time)
{
	const pest::Act Act = pest::Act(Action.Act);
	const bool bActing = Act != pest::Act::None && Time < PestEnemyBody::Total(Data);
	const bool bFalling = Owner->GetCharacterMovement()->IsFalling();
	if (bActing && Act == pest::Act::Charge)
	{
		if (Time < Data.windup) { Play(Frame, TEXT("ChargeWindup"), PestEnemyBody::ClipTime(Kind, Act, Data, Time), false, 0.10f); return; }
		if (Time < Data.windup + Data.active)
		{
			const UAnimSequence* Clip = Look->Clip(TEXT("Charge"));
			const double Length = Clip ? Clip->GetPlayLength() : 1;
			LocoPhase = FMath::Frac(LocoPhase + DeltaTime * SmoothVel.Size2D() / FMath::Max(1.f, Look->ClipSpeed(TEXT("Charge"))) / Length);
			Play(Frame, TEXT("Charge"), LocoPhase * Length, true, 0.12f);
			return;
		}
		// Skids to a stop. The dip of a landing reads as braking.
		if (Look->Clip(TEXT("Land"))) { Play(Frame, TEXT("Land"), Time - Data.windup - Data.active, false, 0.18f); return; }
	}
	else if (bActing && Act == pest::Act::Traverse)
	{
		const double U = Data.active > 0 ? (Time - Data.windup) / Data.active : 1;
		if (Action.To.Z > Action.From.Z)
		{
			if (U > 0 && U < 0.95) { const UAnimSequence* Clip = Look->Clip(TEXT("Climb")); Play(Frame, TEXT("Climb"), Clip ? FMath::Fmod(Time / Action.Rate, double(Clip->GetPlayLength())) : 0, true, 0.10f); return; }
		}
		else if (Look->Clip(TEXT("Leap"))) { Play(Frame, TEXT("Leap"), PestEnemyBody::ClipTime(Kind, pest::Act::Leap, pest::actData(Kind, pest::Act::Leap), 0.3 + FMath::Max(U, 0.0) * 0.67), false, 0.10f); return; }
		else { Play(Frame, TEXT("Land"), FMath::Max(0.0, Time - Data.windup - Data.active), false, U >= 1 ? 0.06f : 0.12f); return; }      // braced on the way down
	}
	else if (bActing)
	{
		Play(Frame, PestEnemyBody::ActNames[int32(Act)], PestEnemyBody::ClipTime(Kind, Act, Data, Time), false, Act == pest::Act::Stagger ? 0.05f : 0.10f);
		return;
	}
	if (!bFalling && Since(LandTime) < 0.45 && Look->Clip(TEXT("Land"))) { Play(Frame, TEXT("Land"), Since(LandTime), false, 0.06f); return; }

	// Walking and running. The clip advances with the ground covered, so the feet hold their place.
	const float WalkSpeed = FMath::Max(1.f, Look->ClipSpeed(TEXT("Walk"))), RunSpeed = FMath::Max(1.f, Look->ClipSpeed(TEXT("Run")));
	const float Ground = SmoothVel.Size2D(), Pivot = FMath::DegreesToRadians(FMath::Abs(YawRate)) * float(pest::kindData(Kind).radius);
	const float Speed = FMath::Max(Ground, Pivot > 40 ? Pivot : 0.f);
	const FName Before = LocoClip;
	const double PhaseBefore = LocoPhase;
	if (Speed < (LocoClip == TEXT("Idle") ? 18.f : 10.f)) LocoClip = TEXT("Idle");
	else LocoClip = Speed > FMath::Lerp(WalkSpeed, RunSpeed, LocoClip == TEXT("Run") ? 0.15f : 0.35f) ? TEXT("Run") : TEXT("Walk");
	const UAnimSequence* Clip = Look->Clip(LocoClip);
	const double Length = Clip ? FMath::Max(0.05f, Clip->GetPlayLength()) : 1;
	if (LocoClip == TEXT("Idle"))
	{
		IdleTime = FMath::Fmod(IdleTime + DeltaTime, Length);
		Play(Frame, LocoClip, IdleTime, true, 0.25f);
		return;
	}
	const bool bBack = Ground > 20 && FVector::DotProduct(SmoothVel.GetSafeNormal2D(), Owner->GetActorForwardVector()) < -0.3;
	const double Rate = FMath::Clamp(Speed / (LocoClip == TEXT("Run") ? RunSpeed : WalkSpeed), 0.3f, 1.9f) * (bBack ? -1 : 1);
	const double Next = LocoPhase + DeltaTime * Rate / Length;
	if (FMath::FloorToInt(Next * 2) != FMath::FloorToInt(LocoPhase * 2) && !bFalling) Cue(TEXT("Step"));
	LocoPhase = Next - FMath::FloorToDouble(Next);
	// The gait that fades out keeps stepping, so its feet don't drag.
	for (FPestEnemyAnimLayer& Layer : Frame.Layers)
		if (Layer.Clip && Layer.Name != LocoClip && (Layer.Name == TEXT("Walk") || Layer.Name == TEXT("Run")))
			Layer.Time = FMath::Frac(Layer.Time / Layer.Clip->GetPlayLength() + LocoPhase - PhaseBefore) * Layer.Clip->GetPlayLength();
	Play(Frame, LocoClip, LocoPhase * Length, true, Before == TEXT("Idle") ? 0.15f : 0.22f);
}

void UPestEnemyBody::AimHead(float DeltaTime, FPestAnimFrame& Frame, float Amount) const
{
	float Yaw = 0.f, Pitch = 0.f;
	if (const ACharacter* Who = Focus)
	{
		const FVector Eyes = GetFeet() + FVector(0, 0, pest::kindData(Kind).height * 0.8);
		const FRotator To = (Who->GetPawnViewLocation() - Eyes).Rotation();
		Yaw = float(FMath::FindDeltaAngleDegrees(Owner->GetActorRotation().Yaw, To.Yaw));
		Pitch = FMath::Clamp(float(FRotator::NormalizeAxis(To.Pitch)), -30.f, 40.f);
		if (FMath::Abs(Yaw) > 130) Yaw = Pitch = 0.f;           // behind it: look ahead instead of twisting the neck
		Yaw = FMath::Clamp(Yaw, -70.f, 70.f);
	}
	Frame.LookYaw = FMath::FInterpTo(Frame.LookYaw, Yaw * Amount, DeltaTime, 7.f);
	Frame.LookPitch = FMath::FInterpTo(Frame.LookPitch, Pitch * Amount, DeltaTime, 7.f);
}

void UPestEnemyBody::PlantFeet(float DeltaTime, FPestAnimFrame& Frame, bool bPlant) const
{
	const int32 Count = Look->Legs.Num();
	if (Frame.Legs.Num() != Count)
	{
		Frame.Legs.Reset();
		for (const FPestLeg& Leg : Look->Legs) { FPestAnimLeg L; L.Upper = Leg.Upper; L.Lower = Leg.Lower; L.Foot = Leg.Foot; Frame.Legs.Add(L); }
	}
	const APlayerController* Local = GetWorld()->GetFirstPlayerController();
	const APawn* Viewer = Local ? Local->GetPawn() : nullptr;
	const FVector Feet = GetFeet();
	const bool bTrace = bPlant && Viewer && FVector::DistSquared(Viewer->GetActorLocation(), Feet) < FMath::Square(4000.0);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(PestFeet), false, Owner);
	const float Most = pest::kindData(Kind).height * 0.18f;
	float Lowest = 0.f, Sum = 0.f, Front = 0.f, Back = 0.f, FrontAt = 0.f, BackAt = 0.f;
	int32 Fronts = 0, Backs = 0;
	for (int32 i = 0; i < Count; ++i)
	{
		float Want = 0.f;
		if (bTrace)
		{
			const FVector At = Skin->GetSocketLocation(Frame.Legs[i].Foot);
			FHitResult Hit;
			if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(At.X, At.Y, Feet.Z + Most + 10), FVector(At.X, At.Y, Feet.Z - Most - 10), FCollisionObjectQueryParams(ECC_WorldStatic), Params) && !Hit.bStartPenetrating)
				Want = FMath::Clamp(float(Hit.ImpactPoint.Z - Feet.Z), -Most, Most);
		}
		float& Lift = Frame.Legs[i].Lift;
		Lift = FMath::FInterpTo(Lift, Want, DeltaTime, 14.f);
		Lowest = FMath::Min(Lowest, Lift);
		Sum += Lift;
		if (LegForward[i] > 0) { Front += Lift; FrontAt += LegForward[i]; ++Fronts; } else { Back += Lift; BackAt += LegForward[i]; ++Backs; }
	}
	Frame.Drop = Count ? (Look->bTilts ? Sum / Count : Lowest) : 0.f;
	if (Look->bTilts && Fronts && Backs)
		Frame.LeanPitch -= FMath::RadiansToDegrees(FMath::Atan2(Front / Fronts - Back / Backs, FrontAt / Fronts - BackAt / Backs));
}

void UPestEnemyBody::DuckUnder(float DeltaTime, FPestAnimFrame& Frame)
{
	// Horns that would scrape an arch make the body crouch and lower its head.
	const FVector Feet = GetFeet(), Head = Skin->GetSocketLocation(Look->LookBones.Last()), Side = Owner->GetActorRightVector() * pest::kindData(Kind).radius * 0.55;
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(PestDuck), false, Owner);
	float Room = Look->Height;
	for (int32 i = -1; i <= 1; ++i)
	{
		const FVector At(Head.X + Side.X * i, Head.Y + Side.Y * i, Feet.Z + Look->Height * 0.55);
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, At, FVector(At.X, At.Y, Feet.Z + Look->Height + 10), FCollisionObjectQueryParams(ECC_WorldStatic), Params) && !Hit.bStartPenetrating)
			Room = FMath::Min(Room, float(Hit.ImpactPoint.Z - Feet.Z) - 6.f);
	}
	Duck = FMath::FInterpTo(Duck, FMath::Min(Look->Height - Room, Look->Height * 0.2f), DeltaTime, 6.f);
	Frame.Drop -= Duck;
}

void UPestEnemyBody::VisualTick(float DeltaTime)
{
	UPestEnemyAnim* Anim = Cast<UPestEnemyAnim>(Skin->GetAnimInstance());
	if (!Anim) return;
	FPestAnimFrame& Frame = Anim->Frame;
	if (Frame.LookBones.IsEmpty())
	{
		for (const FName& Bone : Look->LookBones) Frame.LookBones.Add(Bone);
		Frame.Pelvis = Look->Pelvis;
		Frame.Forward = FRotator(0, SkinYaw, 0).UnrotateVector(FVector::ForwardVector);
		Frame.Right = FRotator(0, SkinYaw, 0).UnrotateVector(FVector::RightVector);
	}

	// Speed, turning and weight shift, smoothed the same way on every machine.
	const FVector Before = SmoothVel;
	SmoothVel = FMath::VInterpTo(SmoothVel, Owner->GetVelocity(), DeltaTime, 14.f);
	SmoothAcc = FMath::VInterpTo(SmoothAcc, (SmoothVel - Before) / DeltaTime, DeltaTime, 8.f);
	const float Yaw = Owner->GetActorRotation().Yaw;
	YawRate = FMath::FInterpTo(YawRate, float(FMath::FindDeltaAngleDegrees(LastYaw, Yaw)) / DeltaTime, DeltaTime, 10.f);
	LastYaw = Yaw;

	const pest::Act Act = pest::Act(Action.Act);
	const pest::ActData& Data = pest::actData(Kind, Act);
	const double Time = ActionTime(), Born = FMath::Max(0.0, ServerNow() - BornAt);
	const bool bActing = Act != pest::Act::None && Time < PestEnemyBody::Total(Data);
	const bool bFalling = Owner->GetCharacterMovement()->IsFalling();
	if (bWasFalling && !bFalling && Born > 0.5 && Act != pest::Act::Leap) { LandTime = GetWorld()->GetTimeSeconds(); Cue(TEXT("Land")); }
	bWasFalling = bFalling;

	if (Action.Serial != SeenSerial) { SeenSerial = Action.Serial; CuedPhase = 0; }
	if (bActing && CuedPhase == 0) { CuedPhase = 1; if (Data.windup > 0) Cue(FString(TEXT("Windup.")) + PestEnemyBody::ActNames[int32(Act)]); }
	if (bActing && CuedPhase == 1 && Time >= Data.windup) { CuedPhase = 2; Cue(FString(TEXT("Act.")) + PestEnemyBody::ActNames[int32(Act)]); }

	// The body leans into turns and speed changes.
	const FVector Ahead = Owner->GetActorForwardVector();
	Frame.LeanPitch = FMath::Clamp(float(FVector::DotProduct(SmoothAcc, Ahead)) * 0.006f, -9.f, 9.f);
	Frame.LeanRoll = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan(FMath::DegreesToRadians(YawRate) * float(FVector::DotProduct(SmoothVel, Ahead)) / 980.f)) * 0.5f, -14.f, 14.f);

	// A damped spring turns each hit into a flinch.
	FlinchVel += (Flinch * -190.0 - FlinchVel * 15.0) * FMath::Min(DeltaTime, 0.033f);
	Flinch += FlinchVel * FMath::Min(DeltaTime, 0.033f);
	Frame.Flinch = bDead ? FVector2D::ZeroVector : Flinch;

	if (bDead)
	{
		if (!bSeenDeath)
		{
			bSeenDeath = true;
			if (ServerNow() - DiedAt < 1) Cue(TEXT("Death"));
			Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		const UAnimSequence* Clip = Look->Clip(TEXT("Death"));
		const double Dead = FMath::Max(0.0, ServerNow() - DiedAt), Lies = (Clip ? Clip->GetPlayLength() : 0.6) + PestEnemyExtras().CorpseSeconds - 1.2;
		Play(Frame, TEXT("Death"), Dead, false, 0.08f);
		Frame.Legs.Reset();
		Frame.LeanPitch = Frame.LeanRoll = 0.f;
		Frame.Drop = Dead > Lies ? -float((Dead - Lies) / 1.2 * pest::kindData(Kind).height * 0.6) : 0.f;
		AimHead(DeltaTime, Frame, 0.f);
	}
	else
	{
		PickClip(DeltaTime, Frame, Data, Time);
		const bool bClimbing = bActing && Act == pest::Act::Traverse && Action.To.Z > Action.From.Z;
		if (bClimbing)
		{
			const double U = Data.active > 0 ? (Time - Data.windup) / Data.active : 1;
			Frame.Legs.Reset();
			Frame.Drop = 0.f;
			Frame.LeanPitch = -82.f * float(FMath::SmoothStep(0.0, 0.2, U) * (1 - FMath::SmoothStep(0.78, 1.0, U)));
		}
		else if (Born < 0.5)
		{
			// Claws its way out of the ground.
			Frame.Legs.Reset();
			Frame.Drop = -float((1 - FMath::SmoothStep(0.0, 0.5, Born)) * pest::kindData(Kind).height);
			Frame.LeanPitch = -25.f * float(1 - FMath::SmoothStep(0.2, 0.5, Born));
		}
		else
		{
			PlantFeet(DeltaTime, Frame, !bFalling && !(bActing && (Act == pest::Act::Leap || Act == pest::Act::Traverse)));
			if (Look->LookBones.Num()) DuckUnder(DeltaTime, Frame);
		}
		AimHead(DeltaTime, Frame, bClimbing ? 0.f : bActing ? 0.35f : 1.f);
	}

	for (int32 i = 1; i < Frame.Layers.Num(); ++i)
		Frame.Layers[i].Weight = FMath::Min(1.f, Frame.Layers[i].Weight + DeltaTime / FMath::Max(0.01f, Frame.Layers[i].FadeTime));
	for (int32 i = Frame.Layers.Num() - 1; i > 0; --i)
		if (Frame.Layers[i].Weight >= 1.f) { Frame.Layers.RemoveAt(0, i); break; }

	// Hits flash, and the green glow swells before an attack lands.
	Flash = FMath::FInterpConstantTo(Flash, 0.f, DeltaTime, 8.f);
	const float Swell = bDead ? 0.f : bActing && Act != pest::Act::Traverse && Act != pest::Act::Stagger && Time < Data.windup ? 1.f + 3.f * float(Time / Data.windup) : 1.f;
	Glow = FMath::FInterpTo(Glow, Swell, DeltaTime, bDead ? 2.f : 12.f);
	for (UMaterialInstanceDynamic* Material : Materials)
		if (Material) { Material->SetScalarParameterValue(TEXT("Flash"), Flash); Material->SetScalarParameterValue(TEXT("Glow"), Glow); }
}
