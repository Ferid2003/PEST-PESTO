// The things that stand around the fields. farm_setup.py places them.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Swap/PestSwappable.h"
#include "PestFarmObjects.generated.h"

class UBoxComponent;
class UPestFarmMachineComponent;
class UPestPlotComponent;
class UPestPlotLookComponent;
class UPestSeedBoxComponent;
class UPestSprinklerComponent;
class UPestWaterSourceComponent;
class UStaticMeshComponent;

/** A model with a box around it that catches the player's look. The box also works alone, over a building's own door or chute. */
UCLASS(Abstract)
class PESTPESTO_API APestFarmObject : public AActor, public IPestSwappable
{
	GENERATED_BODY()

public:
	APestFarmObject();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<USceneComponent> Base;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UBoxComponent> Area;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UStaticMeshComponent> Model;
	/** Half the size of the box that catches the look, in cm. The box stands on the actor's origin. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") FVector HalfSize = FVector(40.f);

	/** Name in the save, such as Farm.Mill. Empty: this one never changes its version. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Swap") FName SwapName;
	/** From the first to the best. There is one for now, the model as placed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Swap") TArray<FPestVariant> Versions;

	virtual FName GetSwapName_Implementation() const override { return SwapName; }
	virtual TArray<FPestVariant> GetVariants_Implementation() const override { return Versions; }
	virtual FName GetVariant_Implementation() const override { return Version; }
	virtual void SetVariant_Implementation(FName Id) override;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

private:
	UPROPERTY(Replicated) FName Version;
};

/** One plot in a raised bed, or a fruit tree when Plot's FixedTree is set. Fields in FarmValley use BP_FarmPlot, with the same two components. */
UCLASS()
class PESTPESTO_API APestFarmPlot : public APestFarmObject
{
	GENERATED_BODY()

public:
	APestFarmPlot();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UPestPlotComponent> Plot;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UPestPlotLookComponent> Look;
};

/** Well, tank or tap. */
UCLASS()
class PESTPESTO_API APestWaterSource : public APestFarmObject
{
	GENERATED_BODY()

public:
	APestWaterSource();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UPestWaterSourceComponent> Source;
};

UCLASS()
class PESTPESTO_API APestSprinkler : public APestFarmObject
{
	GENERATED_BODY()

public:
	APestSprinkler();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UPestSprinklerComponent> Sprinkler;
};

UCLASS()
class PESTPESTO_API APestSeedBox : public APestFarmObject
{
	GENERATED_BODY()

public:
	APestSeedBox();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UPestSeedBoxComponent> Box;
};

/** Mill, olive press or compost bin, by the recipe on Machine. */
UCLASS()
class PESTPESTO_API APestFarmMachine : public APestFarmObject
{
	GENERATED_BODY()

public:
	APestFarmMachine();
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UPestFarmMachineComponent> Machine;
	/** Shown instead of the normal model while something is inside. Optional. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UStaticMesh> FullModel;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION() void ShowContents();
	UPROPERTY(Transient) TObjectPtr<UStaticMesh> EmptyModel;
};
