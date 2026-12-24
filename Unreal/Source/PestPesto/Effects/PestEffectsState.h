// Connects the upgrade rules to the game: loading, saving, replication and buying.
// Nothing has to be placed in a map. The subsystem starts itself in every game world.
#pragma once

#include "CoreMinimal.h"
#include "Effects/EffectsCore.h"
#include "Effects/PestEffects.h"
#include "GameFramework/Info.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/WorldSubsystem.h"
#include "PestEffectsState.generated.h"

class APlayerController;
class FIntProperty;
class APlayerState;

UCLASS()
class UPestEffectsSave : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() FString Team;
	/** By online account, or by join order when nobody is signed in. */
	UPROPERTY() TMap<FString, FString> Players;
};

/** The state as text, with the server time it was written at. */
USTRUCT()
struct FPestOwnerText
{
	GENERATED_BODY()
	UPROPERTY() FString Text;
	UPROPERTY() double Time = 0;
};

/** Upgrades, levels and active effects of the team, or of one player. One of each is spawned by the server. */
UCLASS(NotPlaceable)
class PESTPESTO_API APestEffectsOwner : public AInfo
{
	GENERATED_BODY()
public:
	APestEffectsOwner();

	/** Null for the team. */
	UPROPERTY(Replicated) TObjectPtr<APlayerState> PlayerState;
	UPROPERTY(Replicated) bool bTeam = false;
	UPROPERTY(Replicated) bool bLastOrders = false;

	/** Name in the save game, server only. */
	FString SaveKey;
	PestFx::Owner Core;
	unsigned Conditions = 0;

	/** Server: send the state to everyone after a change. */
	void Publish();

	// Called by the upgrade board on the player's own machine.
	UFUNCTION(Server, Reliable) void ServerBuy(FName Upgrade);
	UFUNCTION(Server, Reliable) void ServerChoosePath(FName Upgrade, uint8 Index);
	UFUNCTION(Server, Reliable) void ServerChoosePerk(FName Job, uint8 AtLevel, uint8 Index);
	/** Called through UPestSwap::Choose. */
	UFUNCTION(Server, Reliable) void ServerChooseVariant(UObject* Thing, FName Variant);

	/** Shows the player what they got. Item is none for Essence. bWaits: it is handed over at home. */
	UFUNCTION(Client, Reliable) void ClientGift(const FString& From, FName Item, int32 Essence, bool bWaits);

protected:
	UPROPERTY(ReplicatedUsing = OnRep_State) FPestOwnerText State;
	UFUNCTION() void OnRep_State();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutProps) const override;
};

UCLASS()
class PESTPESTO_API UPestEffectsSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()
public:
	static UPestEffectsSubsystem* Get(const UObject* World);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

	bool IsReady() const { return bLoaded && Team != nullptr; }
	bool IsServer() const;
	double Now() const;
	const PestFx::Catalog& Catalog() const { return Data; }
	PestFx::Rules Rules() const { return PestFx::Rules(Data); }
	APestEffectsOwner* GetTeam() const { return Team; }
	APestEffectsOwner* FindPlayer(const AActor* Player) const;

	/** Adds the owner, or with false saves it and lets go of it. */
	void Register(APestEffectsOwner* Owner, bool bAdd);

	float Read(FName Stat, const AActor* Player, bool bMult);
	void Notify(FName Event, AActor* Player, const FVector& Location, AActor* Subject, FName Kind);
	bool UseConsumable(FName Id, AActor* Player, const FVector& Location, AActor* Target);
	void Buy(FName Upgrade, APestEffectsOwner& Player);
	void Changed(APestEffectsOwner& Owner);
	void ClearCache() { Cache.Reset(); ++Version; }
	/** Goes up with every change, so the board knows when to redraw. */
	int32 GetVersion() const { return Version; }

	int32 GetCoins() const;
	void AddCoins(int32 Amount);

	FPestEffectActionEvent OnAction;
	/** The same, for Blueprints. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Effects") FPestEffectActionBlueprintEvent OnActionEvent;

	/** The spelling the catalogue uses for a name. */
	PestFx::Str Spell(FName In) const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FStatKey
	{
		FName Stat;
		const APestEffectsOwner* Player;
		unsigned Conditions;
		bool bMult;
		bool operator==(const FStatKey& O) const { return Stat == O.Stat && Player == O.Player && Conditions == O.Conditions && bMult == O.bMult; }
		friend uint32 GetTypeHash(const FStatKey& K) { return HashCombine(HashCombine(GetTypeHash(K.Stat), PointerHash(K.Player)), K.Conditions * 2 + (K.bMult ? 1 : 0)); }
	};

	struct FWaiting { FName Event, Kind; TWeakObjectPtr<AActor> Player, Subject; FVector Location; };
	void StartDay(APestEffectsOwner& Player);
	/** Puts an item aside for the player, or adds Essence, and shows a note. */
	void Give(APestEffectsOwner& Player, const PestFx::Str& From, const PestFx::Str& Item, int32 Essence);
	/** The player's pawn when it has a backpack that takes items, else null, as in the arena. */
	APawn* Receiver(const APestEffectsOwner& Player) const;
	/** Gives a player the items that waited for a backpack. */
	void HandOver(APestEffectsOwner& Player);
	void SpawnMissingPlayers();
	void UpdateConditions();
	void Run(const std::vector<PestFx::Action>& Actions, AActor* Player, const FVector& Location, AActor* Subject);
	void Save();
	FIntProperty* CoinsProperty() const;

	PestFx::Catalog Data;
	bool bLoaded = false;
	bool bDirty = false;
	int32 Version = 0;
	float SinceUpdate = 0.f;
	float SinceSave = 0.f;
	TMap<FStatKey, float> Cache;
	TMap<FName, PestFx::Str> Spelling;
	TArray<FWaiting> Waiting;   // events from before the team state was ready

	UPROPERTY() TObjectPtr<APestEffectsOwner> Team;
	UPROPERTY() TArray<TObjectPtr<APestEffectsOwner>> Players;
	UPROPERTY() TObjectPtr<UPestEffectsSave> SaveGame;
};
