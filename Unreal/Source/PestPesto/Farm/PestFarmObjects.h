// The things that stand around the fields. farm_setup.py places them.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PestFarmObjects.generated.h"

class UBoxComponent;
class UPestFarmMachineComponent;
class UPestSprinklerComponent;
class UPestWaterSourceComponent;
class UStaticMeshComponent;

/** A model with a box around it that catches the player's look. The box also works alone, over a building's own door or chute. */
UCLASS(Abstract)
class PESTPESTO_API APestFarmObject : public AActor
{
	GENERATED_BODY()

public:
	APestFarmObject();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UBoxComponent> Area;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UStaticMeshComponent> Model;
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
