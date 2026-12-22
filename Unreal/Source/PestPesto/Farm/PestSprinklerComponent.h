// Keeps every plot in reach moist, for good. Put it on the sprinkler actor.
#pragma once

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"
#include "Components/ActorComponent.h"
#include "PestSprinklerComponent.generated.h"

class UPestPlotComponent;

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestSprinklerComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Centimetres. 650 covers one 12-plot parcel from its headland. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") float Radius = 650.f;
	/** Server: read the reach again, after placing it or buying a range upgrade. Also runs by itself every few seconds. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Farm") void UpdateReach();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	TArray<TWeakObjectPtr<UPestPlotComponent>> Covered;
	FTimerHandle Timer;
};
