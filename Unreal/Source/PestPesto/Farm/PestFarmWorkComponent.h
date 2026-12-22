// The farming hands of a player: hold the use key and sweep along a row.
// Make a Blueprint child (BPC_FarmWork), connect the inventory events there, and add it to BP_Farmer.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Farm/PestFarmTypes.h"
#include "PestFarmWorkComponent.generated.h"

class UPestPlotComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FPestFarmWorkChanged, EPestFarmAction, Action, FName, WorkAnimation);

UCLASS(Blueprintable, ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestFarmWorkComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestFarmWorkComponent();

	static const FName CompostItem, GreensItem;
	/** The crop a seed item grows into, or None. */
	static FName CropOfSeed(const UObject* World, FName Item);

	/** Owning client: use key pressed or released. While it is held, the player keeps working on whatever they look at. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") void StartWork();
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") void StopWork();

	/** Everyone: the player started another action, or stopped (None). Play WorkAnimation and show the tool. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Farm") FPestFarmWorkChanged OnWorkChanged;

	UFUNCTION(BlueprintPure, Category = "Pest|Farm") int32 GetWater() const { return Water; }
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") int32 GetCanSize() const;
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") bool IsWorking() const { return Action != EPestFarmAction::None; }
	/** The plot under the crosshair, for the prompt and the highlight. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") UPestPlotComponent* FindPlot() const;

	/** Connect these four to the inventory in the Blueprint child. */
	UFUNCTION(BlueprintImplementableEvent, BlueprintPure, Category = "Pest|Farm") FName GetHeldItem() const;
	UFUNCTION(BlueprintImplementableEvent, Category = "Pest|Farm") bool ConsumeHeldItem();
	/** 0 Plain, 1 Fine, 2 Superb. */
	UFUNCTION(BlueprintImplementableEvent, BlueprintPure, Category = "Pest|Farm") int32 GetHeldGrade() const;
	UFUNCTION(BlueprintImplementableEvent, Category = "Pest|Farm") void GiveItem(FName Item, int32 Count, int32 Grade);

	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION(Server, Reliable) void ServerSetHeld(bool bHeld);
	UFUNCTION() void OnRep_Action();

	AActor* FindTarget() const;
	void BeginAction();
	void FinishAction();
	void SetAction(EPestFarmAction New, FName Animation);
	float Duration(EPestFarmAction For) const;
	int32 ExtraPlots(EPestFarmAction For) const;

	UPROPERTY(Replicated) int32 Water = 8;
	UPROPERTY(ReplicatedUsing = OnRep_Action) EPestFarmAction Action = EPestFarmAction::None;
	UPROPERTY(ReplicatedUsing = OnRep_Action) FName WorkAnimation;

	// Server only.
	bool bWorkHeld = false;
	float TimeLeft = 0.f;
	TWeakObjectPtr<AActor> Target;
};
