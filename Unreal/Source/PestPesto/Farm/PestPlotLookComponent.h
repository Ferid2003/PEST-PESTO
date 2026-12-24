// Shows a plot: soil, plant, weeds, pests and the tomato stake. Put it on BP_FarmPlot next to PestPlotComponent.
// It listens to that component's View, so it looks the same on every machine.
#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Farm/PestFarmTypes.h"
#include "PestPlotLookComponent.generated.h"

class UStaticMesh;
class UStaticMeshComponent;

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestPlotLookComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	UPestPlotLookComponent();

	/** Plants by crop and stage: Tomato_1 to Tomato_4. farm_setup.py fills these in. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TMap<FName, TObjectPtr<UStaticMesh>> Plants;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UStaticMesh> Untilled;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UStaticMesh> Tilled;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TArray<TObjectPtr<UStaticMesh>> Weeds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UStaticMesh> Pests;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TObjectPtr<UStaticMesh> Stake;
	/** Height of the soil surface, where the plant stands. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") float SoilHeight = 10.f;
	/** Turns every plant its own way. Off for vines, which follow their wire. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") bool bTurned = true;

	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick) override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION() void Show(const FPestPlotView& View, const FPestPlotView& Previous);
	UStaticMeshComponent* NewPart(float Height);
	static void SetPart(UStaticMeshComponent* Part, UStaticMesh* Mesh);

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Soil;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Plant;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Weed;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pest;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> StakePart;

	bool bTree = false;
	float Shown = 1.f;       // the plant's size now
	float Size = 1.f;        // where the plant's size is heading
	float Pop = 1.f;         // 0 to 1 through the little jump when a plant changes
	uint32 Seed = 0;         // small differences between plots, the same on every machine
};
