// The farming hands of a player: hold the use key and sweep along a row.
// Add it to BP_Farmer, next to the inventory and the player body, and fill in Tools.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Farm/PestFarmTypes.h"
#include "PestFarmWorkComponent.generated.h"

class UPestPlotComponent;
class UStaticMesh;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FPestFarmWorkChanged, EPestFarmAction, Action, FName, WorkAnimation);

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestFarmWorkComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestFarmWorkComponent();

	static const FName CompostItem;
	static const FName GreensItem;
	/** The crop a seed item grows into, or None. */
	static FName CropOfSeed(const UObject* World, FName Item);

	/** Owning client: use key pressed or released. While it is held, the player keeps working on whatever they look at. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") void StartWork();
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") void StopWork();

	/** Everyone: the player started another action, or stopped (None). The body and the tool are already handled. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Farm") FPestFarmWorkChanged OnWorkChanged;

	UFUNCTION(BlueprintPure, Category = "Pest|Farm") int32 GetWater() const { return Water; }
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") int32 GetCanSize() const;
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") bool IsWorking() const { return Action != EPestFarmAction::None; }
	/** True when the player looks at something this component handles, so BP_Farmer calls StartWork instead of Interact. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") bool IsLookingAtFarm() const;
	/** The prompt for what the player looks at, or empty. Works on the owning client. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") FText GetPrompt() const;
	/** The plot under the crosshair, for the prompt and the highlight. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") UPestPlotComponent* FindPlot() const;

	/** The tool shown for each work animation: Hoe, Water, Scythe, Weed (hand fork), Tend (snips), Spread (compost sack), Shovel. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Farm") TMap<FName, TObjectPtr<UStaticMesh>> Tools;

	// The player's backpack.
	FName GetHeldItem() const;
	int32 GetHeldGrade() const;
	bool ConsumeHeldItem();
	/** Server: one watering out of the can. */
	bool UseWater();
	/** What doesn't fit lands on the ground. */
	void GiveItem(FName Item, int32 Count, int32 Grade);

	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION(Server, Reliable) void ServerSetHeld(bool bHeld);
	UFUNCTION() void OnRep_Action();

	AActor* FindTarget(FVector* Spot = nullptr) const;
	void BeginAction();
	void FinishAction();
	void ShowWork();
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
	/** Where the player pointed. A pen is large, so its middle can be out of reach. */
	FVector WorkSpot = FVector::ZeroVector;
};
