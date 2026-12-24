// The animals of one pen: happiness, products, feeding and petting. Add it to BP_AnimalPen; it replaces the pen's own timer.
#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "Farm/AnimalRules.h"
#include "Farm/PestFarmTypes.h"
#include "PestAnimalPenComponent.generated.h"

class UPestFarmWorkComponent;
class UStaticMesh;
class UStaticMeshComponent;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FPestPenChanged);

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestAnimalPenComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestAnimalPenComponent();

	/** A row of Content/Data/farm_animals.json: Chicken, Cow, Sheep or Bee. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") FName Animal;
	/** Model of the animals that upgrades add. The first ones belong to the Blueprint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") TObjectPtr<UStaticMesh> ExtraModel;
	/** Server: speed from this pen's own older upgrade. BP_AnimalPen keeps it up to date. */
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Farm") float PenSpeed = 1.f;

	/** Everyone: products, happiness or the number of animals changed. Update the sign here. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Farm") FPestPenChanged OnChanged;

	UFUNCTION(BlueprintPure, Category = "Pest|Farm") const FPestPenView& GetView() const { return View; }
	/** Two lines for the pen's sign. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") FText GetSign() const;
	/** What the use key would do for this player, or how the animals are. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") FText GetPrompt(const UPestFarmWorkComponent* Worker) const;
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") EPestFarmAction GetAction(const UPestFarmWorkComponent* Worker) const;

	/** Server: carries out a finished action. False when it no longer applies. */
	bool Perform(EPestFarmAction Action, UPestFarmWorkComponent* Worker);

	void ServerTick(int32 Seconds);
	FPestPenSave Save() const;
	void Load(const FPestPenSave& S, float SecondsAway);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION() void OnRep_View() { Changed(); }
	void Refresh();
	void Changed();
	const FPestAnimal* Row() const;
	bool IsFood(const FPestAnimal& Kind, FName Item) const;
	void Collect(const FPestAnimal& Kind, UPestFarmWorkComponent* Worker);
	AnimalRules::FMods ReadMods() const;

	UPROPERTY(ReplicatedUsing = OnRep_View) FPestPenView View;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Extras;

	/** Server only. Clients see the View. */
	AnimalRules::FPen State;
};
