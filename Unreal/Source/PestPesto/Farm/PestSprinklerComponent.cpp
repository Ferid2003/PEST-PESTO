#include "Farm/PestSprinklerComponent.h"

#include "Effects/PestEffects.h"
#include "Engine/World.h"
#include "Farm/PestFarmSubsystem.h"
#include "Farm/PestPlotComponent.h"
#include "GameFramework/Actor.h"
#include "TimerManager.h"

void UPestSprinklerComponent::BeginPlay()
{
	Super::BeginPlay();
	if (GetOwner()->HasAuthority())
		GetWorld()->GetTimerManager().SetTimer(Timer, this, &UPestSprinklerComponent::UpdateReach, 5.f, true, 0.5f);
}

void UPestSprinklerComponent::UpdateReach()
{
	const UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	if (!Farm) return;
	for (UPestPlotComponent* Plot : Farm->PlotsNear(GetOwner()->GetActorLocation(), Radius * UPestEffects::StatMult(this, "Farm.SprinklerRange")))
	{
		Plot->SetSprinkled(true);
		Covered.AddUnique(Plot);
	}
}

void UPestSprinklerComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	for (const TWeakObjectPtr<UPestPlotComponent>& Plot : Covered)      // another sprinkler in reach turns it back on within seconds
		if (Plot.IsValid() && Plot->HasBegunPlay()) Plot->SetSprinkled(false);
	Super::EndPlay(Reason);
}
