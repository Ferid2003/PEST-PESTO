// The one interface for everything that comes in several versions: guns, stoves, plots, outfits, signs, enemies.
// A version can bring its own look, stats and behaviour. Each class implements this in its own way and keeps its own code.
//
// How to implement it: Docs/Systems/Swappable.md. Things made of static meshes can use UPestModelVariants instead.
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "UObject/Interface.h"
#include "PestSwappable.generated.h"

class AActor;

/** What everyone may know about a version. How it looks and behaves stays with the class that owns it. */
USTRUCT(BlueprintType)
struct FPestVariant
{
	GENERATED_BODY()

	/** Saved, so don't rename it later. No spaces. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") FText Name;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") FText Description;
	/** What opens it: an upgrade from the catalogue, or a key given to UPestSwap::Unlock. None = always open. No spaces. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") FName Needs;
	/** The level that upgrade has to have. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") int32 NeedsLevel = 1;
	/** Multipliers that count while this version is in use, such as Damage 1.1. A stat that isn't listed is 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") TMap<FName, float> Stats;
};

UINTERFACE(BlueprintType, Blueprintable)
class PESTPESTO_API UPestSwappable : public UInterface
{
	GENERATED_BODY()
};

/** Put it on an actor or on one of its components. From C++, call these through IPestSwappable::Execute_. */
class PESTPESTO_API IPestSwappable
{
	GENERATED_BODY()

public:
	/** Name of the thing in the save, such as Gun.Maw. Things with the same name and the same holder swap together. No spaces. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Pest|Swap") FName GetSwapName() const;
	/** Every version, from the first to the best. The first must need nothing. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Pest|Swap") TArray<FPestVariant> GetVariants() const;
	/** The Id in use now. Every machine must know it. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Pest|Swap") FName GetVariant() const;
	/** Server: become this version. The class replicates it and changes its own look, stats and behaviour. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Pest|Swap") void SetVariant(FName Id);
};

/** Works on anything that implements IPestSwappable. */
UCLASS()
class PESTPESTO_API UPestSwap : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Call in BeginPlay of a thing whose version players choose. The server then loads, saves and sets its version.
	 *  Leave it out when the game decides, such as an elite enemy: the spawner calls SetVariant. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Swap") static void Register(UObject* Thing);

	/** Owning client or server: Player picks a version. The server checks that it's open and that the thing is theirs or the team's. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Swap") static void Choose(UObject* Thing, FName Variant, AActor* Player);

	/** Server: opens versions as a reward and puts them on. No player = for the whole team. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Swap", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static void Unlock(const UObject* World, FName Key, AActor* Player = nullptr);

	/** Same answer on server and clients. */
	UFUNCTION(BlueprintPure, Category = "Pest|Swap") static bool IsUnlocked(const UObject* Thing, FName Variant);

	/** Multiplier of the version in use: 1 when it doesn't list the stat. */
	UFUNCTION(BlueprintPure, Category = "Pest|Swap") static float GetStat(const UObject* Thing, FName Stat);

	/** The actor itself and its components, as far as they are swappable. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Swap") static TArray<UObject*> Find(AActor* Actor);
};
