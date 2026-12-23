// The life of one soil plot. Add it to BP_FarmPlot; the Blueprint only shows the View.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Farm/PestFarmTypes.h"
#include "GameFramework/Actor.h"
#include "PestPlotComponent.generated.h"

class UPestFarmWorkComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FPestPlotChanged, const FPestPlotView&, View, const FPestPlotView&, Previous);

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestPlotComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestPlotComponent();

	/** Plots of the same field share this. Left empty, it is the actor's first tag. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") FName FieldId;
	/** Orchard spots: the tree that always stands here, such as Lemon. Empty for normal plots. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") FName FixedTree;
	/** Off while the field hasn't been bought. BP_FieldSection sets it on the server. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Replicated, Category = "Pest|Farm") bool bUnlocked = true;

	/** Server: growth speed from this field's own upgrade. BP_FieldSection keeps it up to date. */
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Farm") float FieldGrowth = 1.f;

	/** Server and clients: something visible changed. Swap meshes, drive the soil material, play effects here. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Farm") FPestPlotChanged OnChanged;

	UFUNCTION(BlueprintPure, Category = "Pest|Farm") const FPestPlotView& GetView() const { return View; }
	/** Bought, and not hidden under the weeds of a field that is still for sale. */
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") bool IsOpen() const { return bUnlocked && !GetOwner()->IsHidden(); }
	/** What this player would do here now. Works on clients, for the prompt. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") EPestFarmAction GetAction(const UPestFarmWorkComponent* Worker) const;
	/** "Harvest Tomato", "Water", and what is going on when there is nothing to do. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") FText GetPrompt(const UPestFarmWorkComponent* Worker) const;
	/** Server: a sprinkler reaches this plot. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Farm") void SetSprinkled(bool bOn);

	/** Server: carries out a finished action. False when it no longer applies, for example because a partner was quicker. */
	bool Perform(EPestFarmAction Action, UPestFarmWorkComponent* Worker);
	void HarvestFor(AActor* Player, bool bNotify);
	void Water();
	void Boost(float Share);

	void ServerTick(const FarmRules::FMods& Mods, int32 Seconds);
	FPestPlotSave Save() const;
	void Load(const FPestPlotSave& S, float SecondsAway);

	FName GetPlotId() const { return GetOwner()->GetFName(); }
	FVector GetLocation() const { return GetOwner()->GetActorLocation(); }
	static FarmRules::FMods ReadMods(const UObject* World, const AActor* Player);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UPROPERTY(ReplicatedUsing = OnRep_View) FPestPlotView View;
	UFUNCTION() void OnRep_View(const FPestPlotView& Previous);

	void SetCrop(FName Name);
	void Refresh(const FarmRules::FMods& Mods);
	void Refresh() { Refresh(ReadMods(this, nullptr)); }
	bool FindCompanion(const FPestCrop& Row);
	const FarmRules::FCrop* Rules() const { return Crop.IsNone() ? nullptr : &CropRules; }

	// Server only. Clients see the View.
	FarmRules::FPlot State;
	FarmRules::FCrop CropRules;
	FName Crop, LastFamily;
};
