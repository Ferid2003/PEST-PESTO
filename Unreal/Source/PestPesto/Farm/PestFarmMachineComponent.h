// A building that turns farm goods into something else: mill, olive press, compost bin.
// Set the recipe on the Blueprint, and call Use from its Interact.
#pragma once

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"
#include "Components/ActorComponent.h"
#include "PestFarmMachineComponent.generated.h"

class UPestFarmWorkComponent;
struct FPestMachineSave;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FPestFarmMachineChanged);

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestFarmMachineComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestFarmMachineComponent();

	/** Shown in the prompt, such as "olive press". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") FText Name;
	/** Item id to the value it adds: mill Wheat 1, press Olive 1, compost bin Greens 1. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") TMap<FName, int32> Inputs;
	/** Above 0: any crop is also welcome, with this value. For the compost bin, so surplus is never wasted. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") int32 AnyCropValue = 0;
	/** Input value used by one batch. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm", meta = (ClampMin = 1)) int32 BatchCost = 2;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") FName Output;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") float BatchSeconds = 20.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") int32 Capacity = 40;
	/** Off for the compost bin: compost has no grade. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") bool bKeepsGrade = true;
	/** Such as Farm.MillSpeed and Farm.Milled. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") FName SpeedStat;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") FName DoneEvent;

	/** Everyone: contents changed or a batch finished. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Farm") FPestFarmMachineChanged OnChanged;

	/** Server: collects what is ready, otherwise loads up to MaxItems of the held item. False when neither applies. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Farm") bool Use(UPestFarmWorkComponent* Worker, int32 MaxItems = 10);
	/** What Use would do for this player, for the prompt. Empty when there is nothing to do and nothing to say. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") FText GetPrompt(const UPestFarmWorkComponent* Worker) const;
	bool CanUse(const UPestFarmWorkComponent* Worker) const;
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") int32 ValueOf(FName Item) const;
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") int32 GetLoaded() const { return Loaded; }
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") int32 GetReady() const { return Ready; }
	UFUNCTION(BlueprintPure, Category = "Pest|Farm") bool IsRunning() const { return bRunning; }

	FPestMachineSave Save() const;
	void Load(const FPestMachineSave& S);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	void StartBatch();
	void FinishBatch();
	void Changed();
	UFUNCTION() void OnRep_State();

	UPROPERTY(ReplicatedUsing = OnRep_State) int32 Loaded = 0;
	UPROPERTY(ReplicatedUsing = OnRep_State) int32 Ready = 0;
	UPROPERTY(ReplicatedUsing = OnRep_State) bool bRunning = false;

	/** Lowest grade loaded, and lowest grade waiting to be collected. */
	int32 LoadedGrade = 2, ReadyGrade = 2;
	TWeakObjectPtr<AActor> LastUser;
	FTimerHandle Timer;
};
