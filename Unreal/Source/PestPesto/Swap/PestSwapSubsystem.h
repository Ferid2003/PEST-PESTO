// Remembers which version of each swappable thing is in use. The choices live in the upgrade save (APestEffectsOwner).
// Other code uses UPestSwap.
#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "PestSwapSubsystem.generated.h"

class APestEffectsOwner;

UCLASS()
class PESTPESTO_API UPestSwapSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static UPestSwapSubsystem* Get(const UObject* World);

	// Server.
	void Add(UObject* Thing);
	void Choose(UObject* Thing, FName Variant, APestEffectsOwner& By);
	/** No player = the team. Waits until the save of that player is loaded. */
	void Unlock(FName Key, AActor* Player);
	/** Puts on the versions that Key has just opened. */
	void UseNew(FName Key);

	/** Whose choice counts: the player who carries the thing, otherwise the team. Null while a pawn has no player yet. */
	APestEffectsOwner* HolderOf(const UObject* Thing) const;
	bool IsUnlocked(const UObject* Thing, FName Variant) const;
	const TArray<TWeakObjectPtr<UObject>>& GetThings() const { return Things; }

	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FReward { FName Key; TWeakObjectPtr<AActor> Player; bool bTeam; };

	void Apply();
	void GiveRewards();

	TArray<FReward> Rewards;     // not given yet
	TArray<TWeakObjectPtr<UObject>> Things;
	int32 SeenVersion = -1;      // of the upgrade state
	float Wait = 0.f;
	bool bRetry = false;
};
