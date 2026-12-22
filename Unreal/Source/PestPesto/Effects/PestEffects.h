// The one hook other systems use for upgrades, consumables, tonics, job levels and rewards.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "PestEffects.generated.h"

class AActor;

/** A timed effect as the HUD shows it. */
USTRUCT(BlueprintType)
struct FPestActiveEffect
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") FName Id;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") FText Name;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") FName Rarity;
	/** Below 0: lasts until an event ends it, such as the next morning. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") float SecondsLeft = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") int32 Stacks = 1;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") bool bTeam = false;
};

/** Something an upgrade wants another system to do, such as growing plots. Server only. */
USTRUCT(BlueprintType)
struct FPestEffectAction
{
	GENERATED_BODY()

	/** GrowPlots, GrowField, GrowAll, HarvestPlots, WaterAll, AddPatience, RaiseGrade, SpawnGoldenGuest, CleanTables, GiveItem */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") FName Action;
	/** The player who caused it. Can be null. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") TObjectPtr<AActor> Player = nullptr;
	/** The plot, guest, table or dish the event was about. Can be null. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") TObjectPtr<AActor> Subject = nullptr;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") FVector Location = FVector::ZeroVector;
	/** Centimetres. 0 = only the Subject. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") float Radius = 0.f;
	/** 0 to 1: share of full growth or of full patience. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") float Percent = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") int32 Count = 0;
	/** guest, table or room for AddPatience. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") FName Scope;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Effects") FName Item;
};

DECLARE_MULTICAST_DELEGATE_OneParam(FPestEffectActionEvent, const FPestEffectAction&);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FPestEffectActionBlueprintEvent, const FPestEffectAction&, Action);

/**
 * Player can be a pawn, controller or player state; null reads team effects only.
 * World can be any object in the level. Everything here is safe to call before the effects have loaded.
 */
UCLASS()
class PESTPESTO_API UPestEffects : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Multiplier for a stat: 1 when nothing applies. Same answer on server and clients. */
	UFUNCTION(BlueprintPure, Category = "Pest|Effects", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static float StatMult(const UObject* World, FName Stat, const AActor* Player = nullptr);

	/** Flat bonus for a stat: 0 when nothing applies. */
	UFUNCTION(BlueprintPure, Category = "Pest|Effects", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static float StatAdd(const UObject* World, FName Stat, const AActor* Player = nullptr);

	UFUNCTION(BlueprintPure, Category = "Pest|Effects", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static bool HasFlag(const UObject* World, FName Flag, const AActor* Player = nullptr);

	/** Server: tell upgrades, Tips and job XP that something happened. Kind narrows it, such as "Bee" for Animal.Collected.
	 *  Day.Started: pass no player, once.
	 *  Don't call it for things you did because of OnAction: those must not trigger more upgrades. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Effects", meta = (WorldContext = "World", DefaultToSelf = "World", AdvancedDisplay = "Subject,Kind"))
	static void Notify(const UObject* World, FName Event, AActor* Player, FVector Location, AActor* Subject = nullptr, FName Kind = NAME_None);

	/** Server: two players clapped hands. Does nothing unless one of them owns High Five. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Effects")
	static void NotifyHighFive(AActor* PlayerA, AActor* PlayerB);

	/** Server: applies the item. True when it was used and should leave the inventory. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Effects", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static bool UseConsumable(const UObject* World, FName ItemId, AActor* Player, FVector Location, AActor* Target = nullptr);

	UFUNCTION(BlueprintPure, Category = "Pest|Effects", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static TArray<FPestActiveEffect> GetActiveEffects(const UObject* World, const AActor* Player);

	/** The shared bank. SpendCoins returns false and changes nothing when the bank is too small. Server only for changes. */
	UFUNCTION(BlueprintPure, Category = "Pest|Economy", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static int32 GetCoins(const UObject* World);
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Economy", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static void AddCoins(const UObject* World, int32 Amount);
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Economy", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static bool SpendCoins(const UObject* World, int32 Amount);

	/** Reputation is never spent. It opens area levels. */
	UFUNCTION(BlueprintPure, Category = "Pest|Economy", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static int32 GetReputation(const UObject* World);
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Economy", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static void AddReputation(const UObject* World, int32 Amount);

	/** Server: Tips for one player, such as what a guest leaves. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Economy", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static void AddTips(const UObject* World, AActor* Player, int32 Amount);
	/** Server: Essence from the arena for one player. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Economy", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static void AddEssence(const UObject* World, AActor* Player, int32 Amount);

	/** Server: call when last orders start and end. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Effects", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static void SetLastOrders(const UObject* World, bool bOn);

	/** Server: subscribe in BeginPlay to carry out the actions your system owns. Null when the world is not a game world.
	 *  Blueprints: bind OnActionEvent of the Pest Effects Subsystem. */
	static FPestEffectActionEvent* OnAction(const UObject* World);
};
