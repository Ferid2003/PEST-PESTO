// Data the farming system shares with Blueprints, saves and clients.
#pragma once

#include "CoreMinimal.h"
#include "Farm/FarmRules.h"
#include "PestFarmTypes.generated.h"

/** What the use key does on a plot. Same order as FarmRules::EAction; the ones from Refill on are extra. */
UENUM(BlueprintType)
enum class EPestFarmAction : uint8 { None, Harvest, Pest, Weed, Job, Compost, Till, Plant, Water, Refill, Machine, Collect, Feed, Pet };

/** One row of Content/Data/farm_crops.json. */
USTRUCT(BlueprintType)
struct FPestCrop
{
	GENERATED_BODY()

	/** Also the item id of the produce. The seed item is this name + "Seed". */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Name;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Family;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") float GrowSeconds = 240.f;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") float RegrowSeconds = 0.f;
	/** Harvests before the plant is spent. 0 = never (trees). */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") int32 Pickings = 1;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") int32 Yield = 1;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") float Thirst = 0.45f;
	/** Tie, Thin, Check, Mound, Pinch or None. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Job;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") int32 JobStage = 0;
	/** Pick, Pull, Cut or Dig. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Harvest;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") float PestChance = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bTree = false;
	/** Found in the woods: grows back by itself, needs no care. Also set bTree. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bWild = false;
	/** The team's Reputation from which the seed drawers have this seed. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") int32 Reputation = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") TArray<FName> Companions;

	FarmRules::FCrop ToRules() const
	{
		FarmRules::FCrop R;
		R.Grow = GrowSeconds; R.Regrow = RegrowSeconds; R.Pickings = Pickings; R.Yield = Yield; R.Thirst = Thirst;
		R.bHasJob = !Job.IsNone(); R.bJobClearsPest = Job == TEXT("Check"); R.JobStage = JobStage;
		R.PestChance = PestChance; R.bTree = bTree; R.bWild = bWild;
		return R;
	}
};

USTRUCT()
struct FPestFarmData
{
	GENERATED_BODY()
	UPROPERTY() TArray<FPestCrop> Crops;
};

USTRUCT(BlueprintType)
struct FPestAnimalProduct
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Item;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") int32 Count = 1;
};

/** One row of Content/Data/farm_animals.json. */
USTRUCT(BlueprintType)
struct FPestAnimal
{
	GENERATED_BODY()

	/** Also the Kind of the events. Bee Highway looks for "Bee". */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Name;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FString Plural;
	/** Between two rounds of products, at 60% happiness. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") float Seconds = 60.f;
	/** The animals BP_AnimalPen shows. Product counts are for this many. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") int32 Animals = 1;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") TArray<FPestAnimalProduct> Products;
	/** This crop makes them happiest. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Favourite;
	/** Bees: they get water instead of food, and nobody pets them. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bDrinks = false;
	/** How far from the middle of the pen added animals may stand, in cm. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") float Space = 120.f;
};

USTRUCT()
struct FPestAnimalData
{
	GENERATED_BODY()
	UPROPERTY() TArray<FPestAnimal> Animals;
};

/** What every player sees of a pen. */
USTRUCT(BlueprintType)
struct FPestPenView
{
	GENERATED_BODY()

	/** 0 to 100, in steps of 5. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Happy = 60;
	/** Share of the next round done, 0 to 100 in steps of 5. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Growth = 0;
	/** Rounds of products waiting. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Ready = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Animals = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bHungry = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bCanPet = false;

	bool operator==(const FPestPenView& O) const
	{
		return Happy == O.Happy && Growth == O.Growth && Ready == O.Ready && Animals == O.Animals && bHungry == O.bHungry && bCanPet == O.bCanPet;
	}
};

/** What every player sees of a plot. Small on purpose: it is sent whenever it changes. */
USTRUCT(BlueprintType)
struct FPestPlotView
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") FName Crop;
	/** 0 empty, 1 to 3 growing, 4 ripe, 5 withered. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Stage = 0;
	/** 0 to 100, in steps of 5. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Moisture = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Fertility = 50;
	/** The grade this crop is heading for: 0 Plain, 1 Fine, 2 Superb. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Grade = 0;
	/** Whole share of growth done, 0 to 100 in steps of 5. */
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") uint8 Growth = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bTilled = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bWeeds = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bPest = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bJobDue = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bJobDone = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bCompanion = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bSprinkled = false;
	UPROPERTY(BlueprintReadOnly, Category = "Pest|Farm") bool bGiant = false;

	bool operator==(const FPestPlotView& O) const
	{
		return Crop == O.Crop && Stage == O.Stage && Moisture == O.Moisture && Fertility == O.Fertility && Grade == O.Grade
			&& Growth == O.Growth && bTilled == O.bTilled && bWeeds == O.bWeeds && bPest == O.bPest && bJobDue == O.bJobDue
			&& bJobDone == O.bJobDone && bCompanion == O.bCompanion && bSprinkled == O.bSprinkled && bGiant == O.bGiant;
	}
};

/** One plot in the save game. Without this, crops were lost on every trip to the arena. */
USTRUCT(BlueprintType)
struct FPestPlotSave
{
	GENERATED_BODY()

	UPROPERTY(SaveGame) FName PlotId;
	UPROPERTY(SaveGame) FName Crop;
	UPROPERTY(SaveGame) FName LastFamily;
	UPROPERTY(SaveGame) int32 Stage = 0;
	UPROPERTY(SaveGame) int32 Picked = 0;
	UPROPERTY(SaveGame) float Progress = 0.f;
	UPROPERTY(SaveGame) float Moisture = 0.f;
	UPROPERTY(SaveGame) float Fertility = 50.f;
	UPROPERTY(SaveGame) float Grown = 0.f;
	UPROPERTY(SaveGame) float Moist = 0.f;
	UPROPERTY(SaveGame) float Clean = 0.f;
	UPROPERTY(SaveGame) float RipeFor = 0.f;
	UPROPERTY(SaveGame) float WeedClock = 0.f;
	UPROPERTY(SaveGame) float SoilScore = 0.5f;
	UPROPERTY(SaveGame) bool bTilled = false;
	UPROPERTY(SaveGame) bool bWeeds = false;
	UPROPERTY(SaveGame) bool bPest = false;
	UPROPERTY(SaveGame) bool bJobDone = false;
	UPROPERTY(SaveGame) bool bCompanion = false;
	UPROPERTY(SaveGame) bool bRepeat = false;
	UPROPERTY(SaveGame) bool bRegrowing = false;
	UPROPERTY(SaveGame) bool bGiant = false;
};

/** One mill, press or compost bin in the save game. */
USTRUCT(BlueprintType)
struct FPestMachineSave
{
	GENERATED_BODY()

	UPROPERTY(SaveGame) FName MachineId;
	UPROPERTY(SaveGame) int32 Loaded = 0;
	UPROPERTY(SaveGame) int32 Ready = 0;
	UPROPERTY(SaveGame) int32 LoadedGrade = 2;
	UPROPERTY(SaveGame) int32 ReadyGrade = 2;
};

/** One animal pen in the save game. */
USTRUCT(BlueprintType)
struct FPestPenSave
{
	GENERATED_BODY()

	UPROPERTY(SaveGame) FName PenId;
	UPROPERTY(SaveGame) float Happy = 60.f;
	UPROPERTY(SaveGame) float Progress = 0.f;
	UPROPERTY(SaveGame) float HappyTime = 0.f;
	UPROPERTY(SaveGame) float Time = 0.f;
	UPROPERTY(SaveGame) float PetWait = 0.f;
	UPROPERTY(SaveGame) int32 Ready = 0;
	UPROPERTY(SaveGame) int32 ReadyGrade = 2;
};

/** The whole farm in the save game: one variable to add to SG_PestPesto. */
USTRUCT(BlueprintType)
struct FPestFarmSave
{
	GENERATED_BODY()

	UPROPERTY(SaveGame) TArray<FPestPlotSave> Plots;
	UPROPERTY(SaveGame) TArray<FPestMachineSave> Machines;
	UPROPERTY(SaveGame) TArray<FPestPenSave> Pens;
};
