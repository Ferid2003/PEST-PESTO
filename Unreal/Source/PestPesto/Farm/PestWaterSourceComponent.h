// Put this on the well, the tank and every standpipe tap: holding the use key there fills the watering can.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PestWaterSourceComponent.generated.h"

UCLASS(ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestWaterSourceComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	/** The hand pump is the slow one; a tap fills faster. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Farm") float FillSeconds = 2.f;
};
