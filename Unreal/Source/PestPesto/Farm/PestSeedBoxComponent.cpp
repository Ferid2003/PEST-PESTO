#include "Farm/PestSeedBoxComponent.h"

#include "Effects/PestEffects.h"
#include "Farm/PestFarmSubsystem.h"
#include "Farm/PestFarmWorkComponent.h"
#include "GameFramework/Actor.h"
#include "Player/PestInventoryComponent.h"

#define LOCTEXT_NAMESPACE "PestFarm"

TArray<FName> UPestSeedBoxComponent::Missing(const UPestFarmWorkComponent* Worker) const
{
	TArray<FName> Out;
	UPestInventoryComponent* Bag = Worker ? UPestInventoryComponent::Of(Worker->GetOwner()) : nullptr;
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	if (!Bag || !Farm) return Out;
	const int32 Reputation = UPestEffects::GetReputation(this);
	for (const FPestCrop& Crop : Farm->GetCrops())
	{
		if (Crop.bTree || Crop.Reputation > Reputation) continue;
		const FName Seed(Crop.Name.ToString() + TEXT("Seed"));
		const int32 Id = Bag->FindItem(Seed);
		int32 Have = 0;
		if (Id >= 0) Bag->CountOf(Id, Have);
		if (Id >= 0 && Have == 0) Out.Add(Seed);
	}
	return Out;
}

FText UPestSeedBoxComponent::GetPrompt(const UPestFarmWorkComponent* Worker) const
{
	const int32 Kinds = Missing(Worker).Num();
	return Kinds > 0 ? FText::Format(LOCTEXT("TakeSeeds", "Take seeds you have run out of ({0} kinds)"), FText::AsNumber(Kinds))
		: LOCTEXT("SeedsFine", "Seed drawers. You still have some of every seed.");
}

void UPestSeedBoxComponent::Use(UPestFarmWorkComponent* Worker)
{
	for (const FName& Seed : Missing(Worker)) Worker->GiveItem(Seed, Seeds, 0);
}

#undef LOCTEXT_NAMESPACE
