// Sprint, jumps, dash, float and wall jump, with the upgrades applied. Add it to BP_Farmer beside the body component.
// The owning client moves at once and the server repeats it, so the character movement stays in step.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PestPlayerMoveComponent.generated.h"

class ACharacter;
class UInputComponent;

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestPlayerMoveComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestPlayerMoveComponent();

	static UPestPlayerMoveComponent* Of(const AActor* Player);

	/** Owning client: Left Shift. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Move") void SetSprint(bool bOn);
	/** Owning client: a burst in the direction you move. Needs the Dash upgrade. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Move") void Dash();
	/** Sprinting and actually moving. */
	UFUNCTION(BlueprintPure, Category = "Pest|Move") bool IsSprinting() const;
	bool IsJumping() const;
	/** Dashes ready now, and how far the next one is, 0 to 1. */
	UFUNCTION(BlueprintPure, Category = "Pest|Move") int32 GetDashes() const;
	float GetDashRecharge() const;

	void BindKeys(UInputComponent& Input);
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick) override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION(Server, Reliable) void ServerSetSprint(bool bOn);
	UFUNCTION(Server, Reliable) void ServerDash(FVector_NetQuantizeNormal Way);
	UFUNCTION(Server, Reliable) void ServerWallJump(FVector_NetQuantizeNormal Wall);

	void PressSprint() { SetSprint(true); }
	void ReleaseSprint() { SetSprint(false); }
	void PressDash() { Dash(); }
	void PressJump();
	int32 MaxDashes() const;
	void DoDash(const FVector& Way);
	void DoWallJump(const FVector& Wall);
	bool FindWall(FVector& Wall) const;

	UPROPERTY(Transient) TObjectPtr<ACharacter> Character;
	bool bSprint = false, bWallUsed = false;
	float WalkSpeed = 450.f, Gravity = 1.f, HangLeft = 0.f;
	/** Seconds until all dashes are back. */
	float DashDebt = 0.f;
	int32 SeenJumps = 0;
};
