// The seed drawers by the field: hands a player a few seeds of every crop they have run out of, so nobody is ever stuck.
#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "PestSeedBoxComponent.generated.h"

class UPestFarmWorkComponent;

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestSeedBoxComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Seeds of one crop at a time. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") int32 Seeds = 4;

	bool CanUse(const UPestFarmWorkComponent* Worker) const { return Missing(Worker).Num() > 0; }
	UFUNCTION(BlueprintCallable, Category = "Pest|Farm") FText GetPrompt(const UPestFarmWorkComponent* Worker) const;
	/** Server. */
	void Use(UPestFarmWorkComponent* Worker);

private:
	/** Seed items the player has none of, for the crops the team's Reputation has opened. */
	TArray<FName> Missing(const UPestFarmWorkComponent* Worker) const;
};
