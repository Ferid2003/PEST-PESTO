// Keeps every player's bag, matched to the player and not to the order they joined in.
// It lives as long as the game runs, so bags survive map travel, arena trips, and leaving and coming back. On disk: slot PestPestoBags.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "PestBagSave.generated.h"

class APlayerController;
class UPestInventoryComponent;
class UPlayer;

USTRUCT()
struct FPestBagStack
{
	GENERATED_BODY()

	/** Name of the item asset, so the list in DA_GameData may change order. */
	UPROPERTY() FName Item;
	UPROPERTY() int32 Count = 0;
	UPROPERTY() int32 Grade = 0;
};

USTRUCT()
struct FPestBag
{
	GENERATED_BODY()

	UPROPERTY() TArray<FPestBagStack> Slots;
	UPROPERTY() TArray<FPestBagStack> Quick;
	/** What was on the mouse. */
	UPROPERTY() FPestBagStack Cursor;
};

UCLASS()
class UPestBagSave : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() TMap<FString, FPestBag> Bags;
};

/** On every player's own machine: the name they are known by when nobody is signed in to an online account. */
UCLASS()
class UPestPlayerIdSave : public USaveGame
{
	GENERATED_BODY()
public:
	UPROPERTY() FString Id;
};

UCLASS()
class PESTPESTO_API UPestBagSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static UPestBagSubsystem* Get(const UObject* World);

	/** Server: stores all bags on disk. The farm save calls it, so both are from the same moment. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static void SaveBags(const UObject* World);

	/** Any machine: who sits here. Made once and kept in slot PestPestoPlayer. */
	FString MyId() const;

	/** Server: the name of this player's bag. Told is what a joining player answered. Empty = ask them first. */
	FString KeyFor(const APlayerController& Player, const FString& Told);

	/** Server: this bag is now in use by Bag. Whoever still held it, such as a lost connection, stores it and lets go. */
	const FPestBag* Claim(const FString& Key, UPestInventoryComponent& Bag);
	void Put(const FString& Key, FPestBag&& Bag);
	void Write();

private:
	UPestBagSave& Data();

	UPROPERTY() TObjectPtr<UPestBagSave> Save;
	TArray<TWeakObjectPtr<UPestInventoryComponent>> InUse;
	/** The local player and the connections live on through seamless travel; controllers and pawns don't. */
	TMap<TWeakObjectPtr<const UPlayer>, FString> Known;
};
