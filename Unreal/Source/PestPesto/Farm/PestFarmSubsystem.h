// Knows every plot in the level: ticks them once a second, saves them, and carries out what upgrades ask for.
#pragma once

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"
#include "Farm/PestFarmTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "PestFarmSubsystem.generated.h"

class UPestPlotComponent;
class UPestFarmWorkComponent;
class UPestFarmMachineComponent;
class UPestAnimalPenComponent;
struct FPestEffectAction;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_ThreeParams(FPestFarmHarvested, AActor*, Player, FName, Crop, int32, Count);

UCLASS()
class PESTPESTO_API UPestFarmSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& World) override;
	virtual void Deinitialize() override;
	virtual bool DoesSupportWorldType(const EWorldType::Type Type) const override { return Type == EWorldType::Game || Type == EWorldType::PIE; }

	static UPestFarmSubsystem* Get(const UObject* World);

	const FPestCrop* FindCrop(FName Name);
	/** Crop row for menus and tooltips. False when the name is unknown. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") bool GetCrop(FName Name, FPestCrop& Crop);

	const TArray<FPestCrop>& GetCrops();
	const FPestAnimal* FindAnimal(FName Name);

	void AddPlot(UPestPlotComponent* Plot);
	void RemovePlot(UPestPlotComponent* Plot);
	/** The unlocked plots around a place, nearest first. */
	TArray<UPestPlotComponent*> PlotsNear(const FVector& Location, float Radius) const;

	TArray<TWeakObjectPtr<UPestFarmWorkComponent>> Workers;

	/** Server: a player picked a ripe crop. BP_FarmGameState counts it for the journal and the achievements. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Farm") FPestFarmHarvested OnHarvested;
	/** Server: what the collected rewards and the older shop power-ups add. BP_FarmGameState keeps these up to date.
	 *  They multiply with the upgrades of UPestEffects. */
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Farm") float GrowthBonus = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Farm") float YieldBonus = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Farm") float ExtraCropChance = 0.f;

	/** The same for the animal pens: the older AnimalSpeed and AnimalYield boosts. */
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Farm") float AnimalSpeedBonus = 1.f;
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Farm") float AnimalYieldBonus = 1.f;

	void AddMachine(UPestFarmMachineComponent* Machine);
	void RemoveMachine(UPestFarmMachineComponent* Machine);
	void AddPen(UPestAnimalPenComponent* Pen);
	void RemovePen(UPestAnimalPenComponent* Pen);

	/** Server: the whole farm, also the parts that are not streamed in right now. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Farm") FPestFarmSave SaveFarm() const;
	/** Server: call after loading. SecondsAway lets crops grow for the time spent in the arena; nothing withers meanwhile. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Farm") void LoadFarm(const FPestFarmSave& Saved, float SecondsAway);

private:
	void LoadData();
	void TickPlots();
	void DoAction(const FPestEffectAction& Action);

	double Now() const;
	void Restore(UPestPlotComponent* Plot);
	void Restore(UPestFarmMachineComponent* Machine);
	void Restore(UPestAnimalPenComponent* Pen);

	UPROPERTY() TArray<TObjectPtr<UPestPlotComponent>> Plots;
	UPROPERTY() TArray<TObjectPtr<UPestFarmMachineComponent>> Machines;
	UPROPERTY() TArray<TObjectPtr<UPestAnimalPenComponent>> Pens;
	/** Parts of the farm that are not streamed in, with the world time they were last seen. */
	TMap<FName, TPair<FPestPlotSave, double>> StoredPlots;
	TMap<FName, FPestMachineSave> StoredMachines;
	TMap<FName, TPair<FPestPenSave, double>> StoredPens;
	TMap<FName, FPestCrop> Crops;
	TArray<FPestCrop> CropList;
	TMap<FName, FPestAnimal> Animals;
	FTimerHandle Timer;
	FDelegateHandle ActionHandle;
};
