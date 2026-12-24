#include "Player/PestPlayerMoveComponent.h"

#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Effects/PestEffects.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Player/PestPlayerBodyComponent.h"
#include "Player/PestPlayerTuning.h"

UPestPlayerMoveComponent::UPestPlayerMoveComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	SetIsReplicatedByDefault(true);
}

UPestPlayerMoveComponent* UPestPlayerMoveComponent::Of(const AActor* Player)
{
	return Player ? Player->FindComponentByClass<UPestPlayerMoveComponent>() : nullptr;
}

void UPestPlayerMoveComponent::BeginPlay()
{
	Super::BeginPlay();
	Character = Cast<ACharacter>(GetOwner());
	if (!Character) { SetComponentTickEnabled(false); return; }
	WalkSpeed = Character->GetCharacterMovement()->MaxWalkSpeed;
	Gravity = Character->GetCharacterMovement()->GravityScale;
	// speed and gravity must be set before the character moves this frame
	Character->GetCharacterMovement()->PrimaryComponentTick.AddPrerequisite(this, PrimaryComponentTick);
}

bool UPestPlayerMoveComponent::IsSprinting() const
{
	return bSprint && Character && Character->GetVelocity().SizeSquared2D() > FMath::Square(WalkSpeed * 0.3f);
}

bool UPestPlayerMoveComponent::IsJumping() const
{
	return Character && Character->JumpCurrentCount > 0;
}

void UPestPlayerMoveComponent::SetSprint(bool bOn)
{
	if (bOn == bSprint) return;
	bSprint = bOn;
	if (GetOwner() && !GetOwner()->HasAuthority()) ServerSetSprint(bOn);
}

void UPestPlayerMoveComponent::ServerSetSprint_Implementation(bool bOn) { bSprint = bOn; }

void UPestPlayerMoveComponent::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt, Type, Tick);
	// other players' characters only play back what the server sends
	if (!Character || !(Character->HasAuthority() || Character->IsLocallyControlled())) return;
	const FPestPlayerTuning& T = FPestPlayerTuning::Get();
	UCharacterMovementComponent* Move = Character->GetCharacterMovement();
	const UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(Character);

	float Speed = WalkSpeed * UPestEffects::StatMult(this, "Player.MoveSpeed", Character);
	if (Body && !Body->GetWorkAction().IsNone()) Speed *= T.WorkFactor;
	else if (Body && Body->IsUsing()) Speed *= T.UseFactor;
	else if (bSprint) Speed *= T.SprintFactor * UPestEffects::StatMult(this, "Player.SprintSpeed", Character);
	if (Body && Body->IsCarrying()) Speed *= T.CarryFactor;
	Move->MaxWalkSpeed = Speed;

	Character->JumpMaxCount = 1 + FMath::Max(0, FMath::RoundToInt(UPestEffects::StatAdd(this, "Player.Jumps", Character)));
	const bool bFalling = Move->IsFalling();
	if (!bFalling)
	{
		HangLeft = T.HangSeconds;
		bWallUsed = false;
		SeenJumps = 0;
	}
	else if (Character->JumpCurrentCount > SeenJumps)
	{
		// an air jump costs some speed until Light Step
		if (SeenJumps > 0 && !UPestEffects::HasFlag(this, "Player.LightStep", Character)) Move->Velocity *= FVector(0.75, 0.75, 1.0);
		SeenJumps = Character->JumpCurrentCount;
	}
	const bool bFloat = bFalling && Character->bPressedJump && HangLeft > 0.f && Move->Velocity.Z < 60.0 && UPestEffects::HasFlag(this, "Player.HangTime", Character);
	if (bFloat)
	{
		HangLeft -= Dt;
		Move->Velocity.Z = FMath::Max(Move->Velocity.Z, -90.0);
	}
	Move->GravityScale = bFloat ? Gravity * T.HangGravity : Gravity;

	DashDebt = FMath::Max(DashDebt - Dt, 0.f);
}

// ---------------------------------------------------------------- dash

static float PestDashWait(const UPestPlayerMoveComponent* Move)
{
	return FMath::Max(FPestPlayerTuning::Get().DashCooldown * UPestEffects::StatMult(Move, "Player.DashCooldown", Move->GetOwner()), 0.3f);
}

int32 UPestPlayerMoveComponent::MaxDashes() const
{
	return FMath::Max(0, FMath::RoundToInt(UPestEffects::StatAdd(this, "Player.DashCharges", GetOwner())));
}

int32 UPestPlayerMoveComponent::GetDashes() const
{
	return FMath::Max(0, MaxDashes() - FMath::CeilToInt(DashDebt / PestDashWait(this)));
}

float UPestPlayerMoveComponent::GetDashRecharge() const
{
	return DashDebt <= 0.f ? 1.f : 1.f - FMath::Frac(DashDebt / PestDashWait(this));
}

void UPestPlayerMoveComponent::DoDash(const FVector& Way)
{
	const FPestPlayerTuning& T = FPestPlayerTuning::Get();
	DashDebt += PestDashWait(this);
	Character->LaunchCharacter(Way * T.DashSpeed + FVector(0, 0, T.DashLift), true, true);
}

void UPestPlayerMoveComponent::Dash()
{
	const UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(GetOwner());
	if (!Character || GetDashes() < 1 || (Body && (Body->IsCarrying() || !Body->GetWorkAction().IsNone()))) return;
	FVector Way = Character->GetLastMovementInputVector().GetSafeNormal2D();
	if (Way.IsNearlyZero()) Way = Character->GetActorForwardVector().GetSafeNormal2D();
	DoDash(Way);
	if (!Character->HasAuthority()) ServerDash(Way);
}

void UPestPlayerMoveComponent::ServerDash_Implementation(FVector_NetQuantizeNormal Way)
{
	// the client's clock runs a little ahead of the server's
	DashDebt = FMath::Max(DashDebt - 0.15f, 0.f);
	const UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(GetOwner());
	if (Character && GetDashes() > 0 && !(Body && Body->IsCarrying())) DoDash(FVector(Way).GetSafeNormal2D());
}

// ---------------------------------------------------------------- wall jump

bool UPestPlayerMoveComponent::FindWall(FVector& Wall) const
{
	const float Reach = Character->GetCapsuleComponent()->GetScaledCapsuleRadius() + FPestPlayerTuning::Get().WallJumpReach;
	FCollisionQueryParams Skip(SCENE_QUERY_STAT(PestWall), false, Character);
	const FVector From = Character->GetActorLocation();
	double Best = Reach;
	bool bFound = false;
	for (int32 I = 0; I < 8; ++I)
	{
		FHitResult Hit;
		const FVector To = From + FVector(Reach, 0, 0).RotateAngleAxis(I * 45.0, FVector::UpVector);
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, Skip) || FMath::Abs(Hit.ImpactNormal.Z) > 0.35 || Hit.Distance >= Best) continue;
		Best = Hit.Distance;
		Wall = FVector(Hit.ImpactNormal).GetSafeNormal2D();
		bFound = true;
	}
	return bFound;
}

void UPestPlayerMoveComponent::DoWallJump(const FVector& Wall)
{
	const FPestPlayerTuning& T = FPestPlayerTuning::Get();
	bWallUsed = true;
	const FVector Along = FVector::VectorPlaneProject(Character->GetVelocity(), Wall);
	Character->LaunchCharacter(Along * FVector(0.7, 0.7, 0) + Wall * T.WallJumpPush + FVector(0, 0, T.WallJumpUp), true, true);
}

/** The jump key itself is handled by the character. This only adds the wall jump once the normal jumps are spent. */
void UPestPlayerMoveComponent::PressJump()
{
	FVector Wall;
	if (!Character || bWallUsed || !Character->GetCharacterMovement()->IsFalling() || Character->JumpCurrentCount < Character->JumpMaxCount) return;
	if (!UPestEffects::HasFlag(this, "Player.WallJump", Character) || !FindWall(Wall)) return;
	DoWallJump(Wall);
	if (!Character->HasAuthority()) ServerWallJump(Wall);
}

void UPestPlayerMoveComponent::ServerWallJump_Implementation(FVector_NetQuantizeNormal)
{
	FVector Wall;
	if (Character && !bWallUsed && Character->GetCharacterMovement()->IsFalling() && UPestEffects::HasFlag(this, "Player.WallJump", Character) && FindWall(Wall)) DoWallJump(Wall);
}

void UPestPlayerMoveComponent::BindKeys(UInputComponent& Input)
{
	Input.BindKey(EKeys::LeftShift, IE_Pressed, this, &UPestPlayerMoveComponent::PressSprint).bConsumeInput = false;
	Input.BindKey(EKeys::LeftShift, IE_Released, this, &UPestPlayerMoveComponent::ReleaseSprint).bConsumeInput = false;
	Input.BindKey(EKeys::LeftControl, IE_Pressed, this, &UPestPlayerMoveComponent::PressDash).bConsumeInput = false;
	Input.BindKey(EKeys::SpaceBar, IE_Pressed, this, &UPestPlayerMoveComponent::PressJump).bConsumeInput = false;
}
