#include "Farm/PestAnimalPenComponent.h"

#include "Components/StaticMeshComponent.h"
#include "Effects/PestEffects.h"
#include "Engine/StaticMesh.h"
#include "Farm/PestFarmSubsystem.h"
#include "Farm/PestFarmWorkComponent.h"
#include "GameFramework/Actor.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"

#define LOCTEXT_NAMESPACE "PestFarm"

static FText PestPretty(FName Name) { return FText::FromString(FName::NameToDisplayString(Name.ToString(), false)); }

UPestAnimalPenComponent::UPestAnimalPenComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UPestAnimalPenComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UPestAnimalPenComponent, View);
}

void UPestAnimalPenComponent::BeginPlay()
{
	Super::BeginPlay();
	if (!Row()) UE_LOG(LogPest, Warning, TEXT("Farm: no animal %s in farm_animals.json"), *Animal.ToString());
	if (GetOwner()->HasAuthority()) Refresh();
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->AddPen(this);      // may load a stored state over this
}

void UPestAnimalPenComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->RemovePen(this);
	Super::EndPlay(Reason);
}

const FPestAnimal* UPestAnimalPenComponent::Row() const
{
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	return Farm ? Farm->FindAnimal(Animal) : nullptr;
}

AnimalRules::FMods UPestAnimalPenComponent::ReadMods() const
{
	const UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	AnimalRules::FMods M;
	M.Speed = UPestEffects::StatMult(this, "Animal.Speed") * PenSpeed * (Farm ? Farm->AnimalSpeedBonus : 1.f);
	M.Loss = UPestEffects::StatMult(this, "Animal.HappinessDecay");
	return M;
}

void UPestAnimalPenComponent::ServerTick(int32 Seconds)
{
	const FPestAnimal* Kind = Row();
	if (!Kind) return;
	const AnimalRules::FMods Mods = ReadMods();
	for (int32 i = 0; i < Seconds; ++i) AnimalRules::Tick(State, Kind->Seconds, 1.f, Mods);
	Refresh();
}

void UPestAnimalPenComponent::Refresh()
{
	const FPestAnimal* Kind = Row();
	if (!Kind) return;
	auto Step5 = [](float V) { return uint8(FMath::Clamp(FMath::RoundToInt(V / 5.f) * 5, 0, 100)); };
	FPestPenView New;
	New.Happy = Step5(State.Happy);
	New.Growth = Step5(State.Progress * 100.f);
	New.Ready = uint8(State.Ready);
	New.bCanPet = State.PetWait <= 0.f && State.Happy < AnimalRules::PetBelow;
	New.bHungry = State.Happy < AnimalRules::FeedBelow;
	New.Animals = uint8(FMath::Clamp(Kind->Animals + FMath::RoundToInt(UPestEffects::StatAdd(this, "Animal.PenSlots")), 1, 40));
	if (New == View) return;
	View = New;
	GetOwner()->FlushNetDormancy();
	Changed();
}

// Every machine. Puts the animals that upgrades added into the pen, at the same spots for everyone.
void UPestAnimalPenComponent::Changed()
{
	const FPestAnimal* Kind = Row();
	const int32 Wanted = Kind && ExtraModel ? FMath::Max(0, int32(View.Animals) - Kind->Animals) : 0;
	while (Extras.Num() < Wanted)
	{
		const int32 I = Extras.Num();
		const float Angle = 2.4f * I + 0.7f;      // the golden angle: never on top of each other
		const float Away = Kind->Space * FMath::Sqrt((I + 1.f) / (I + 2.f));
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(GetOwner());
		Part->SetupAttachment(GetOwner()->GetRootComponent());
		Part->SetRelativeLocation(FVector(FMath::Cos(Angle) * Away, FMath::Sin(Angle) * Away, 0.f));
		Part->SetRelativeRotation(FRotator(0.f, float(I * 137 % 360), 0.f));
		Part->SetStaticMesh(ExtraModel);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->RegisterComponent();
		Extras.Add(Part);
	}
	for (int32 I = 0; I < Extras.Num(); ++I) if (Extras[I]) Extras[I]->SetVisibility(I < Wanted);
	OnChanged.Broadcast();
}

bool UPestAnimalPenComponent::IsFood(const FPestAnimal& Kind, FName Item) const
{
	if (Kind.bDrinks || Item.IsNone()) return false;
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	return Item == UPestFarmWorkComponent::GreensItem || (Farm && Farm->FindCrop(Item));
}

EPestFarmAction UPestAnimalPenComponent::GetAction(const UPestFarmWorkComponent* Worker) const
{
	const FPestAnimal* Kind = Row();
	if (!Worker || !Kind || GetOwner()->IsHidden()) return EPestFarmAction::None;
	// The View carries all the rule needs, so server and clients agree on the prompt.
	AnimalRules::FPen P;
	P.Ready = View.Ready;
	P.Happy = View.bHungry ? 0.f : View.bCanPet ? AnimalRules::FeedBelow : 100.f;
	P.PetWait = View.bCanPet ? 0.f : 1.f;
	switch (AnimalRules::NextAction(P, Kind->bDrinks ? Worker->GetWater() > 0 : IsFood(*Kind, Worker->GetHeldItem()), !Kind->bDrinks))
	{
	case AnimalRules::EAction::Collect: return EPestFarmAction::Collect;
	case AnimalRules::EAction::Feed: return EPestFarmAction::Feed;
	case AnimalRules::EAction::Pet: return EPestFarmAction::Pet;
	default: return EPestFarmAction::None;
	}
}

FText UPestAnimalPenComponent::GetPrompt(const UPestFarmWorkComponent* Worker) const
{
	const FPestAnimal* Kind = Row();
	if (!Worker || !Kind) return FText::GetEmpty();
	const FText Who = FText::FromString(Kind->Plural);
	switch (GetAction(Worker))
	{
	case EPestFarmAction::Collect: return FText::Format(LOCTEXT("CollectAnimal", "Collect {0}"), Kind->Products.Num() > 0 ? PestPretty(Kind->Products[0].Item) : Who);
	case EPestFarmAction::Feed:
		if (Kind->bDrinks) return FText::Format(LOCTEXT("Drink", "Fill the water dish of the {0}"), Who);
		return Worker->GetHeldItem() == Kind->Favourite ? FText::Format(LOCTEXT("FeedBest", "Feed the {0} their favourite: {1}"), Who, PestPretty(Kind->Favourite))
			: FText::Format(LOCTEXT("Feed", "Feed the {0} {1}"), Who, PestPretty(Worker->GetHeldItem()));
	case EPestFarmAction::Pet: return FText::Format(LOCTEXT("Pet", "Pet the {0}"), Who);
	default: break;
	}
	if (View.bHungry)
		return Kind->bDrinks ? FText::Format(LOCTEXT("Thirsty", "The {0} are thirsty. Fill your watering can."), Who)
			: FText::Format(LOCTEXT("Hungry", "The {0} are hungry. Hold any crop, they love {1}."), Who, PestPretty(Kind->Favourite));
	return FText::Format(LOCTEXT("HappyPen", "The {0} are {1}% happy"), Who, FText::AsNumber(View.Happy));
}

FText UPestAnimalPenComponent::GetSign() const
{
	const FPestAnimal* Kind = Row();
	if (!Kind) return FText::GetEmpty();
	const FText Mood = FText::Format(LOCTEXT("Mood", "{0}, {1}% happy"), FText::FromString(Kind->Plural), FText::AsNumber(View.Happy));
	return View.Ready > 0 ? FText::Format(LOCTEXT("SignReady", "{0}\nReady!"), Mood)
		: FText::Format(LOCTEXT("SignWait", "{0}\n{1}%"), Mood, FText::AsNumber(View.Growth));
}

bool UPestAnimalPenComponent::Perform(EPestFarmAction Action, UPestFarmWorkComponent* Worker)
{
	const FPestAnimal* Kind = Row();
	if (!Kind || Action == EPestFarmAction::None || GetAction(Worker) != Action) return false;
	FName Event;
	switch (Action)
	{
	case EPestFarmAction::Collect: Collect(*Kind, Worker); Event = "Animal.Collected"; break;
	case EPestFarmAction::Feed:
	{
		if (State.Happy >= AnimalRules::FeedBelow) return false;
		const bool bFavourite = Kind->bDrinks || Worker->GetHeldItem() == Kind->Favourite;
		if (!(Kind->bDrinks ? Worker->UseWater() : Worker->ConsumeHeldItem())) return false;
		AnimalRules::Feed(State, bFavourite);
		Event = "Animal.Fed";
		break;
	}
	case EPestFarmAction::Pet:
		if (!AnimalRules::Pet(State)) return false;
		Event = "Animal.Petted";
		break;
	default: return false;
	}
	Refresh();
	UPestEffects::Notify(this, Event, Worker->GetOwner(), GetOwner()->GetActorLocation(), GetOwner(), Animal);
	return true;
}

void UPestAnimalPenComponent::Collect(const FPestAnimal& Kind, UPestFarmWorkComponent* Worker)
{
	const UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	const AActor* Player = Worker->GetOwner();       // the team's upgrades, and this player's own job perks
	const int32 More = FMath::RoundToInt(UPestEffects::StatAdd(this, "Animal.Yield", Player));
	const int32 Times = FMath::FRand() < UPestEffects::StatAdd(this, "Animal.DoubleChance", Player) ? 2 : 1;
	for (int32 I = 0; I < Kind.Products.Num(); ++I)
	{
		int32 Count = AnimalRules::Amount(Kind.Products[I].Count, State.Ready, View.Animals, Kind.Animals, FMath::FRand());
		if (I == 0) Count += More;
		Count = FMath::Max(1, FMath::FloorToInt(Count * Times * (Farm ? Farm->AnimalYieldBonus : 1.f) + FMath::FRand()));
		Worker->GiveItem(Kind.Products[I].Item, Count, State.ReadyGrade);
	}
	State.Ready = 0;
	State.ReadyGrade = AnimalRules::Superb;
}

FPestPenSave UPestAnimalPenComponent::Save() const
{
	FPestPenSave S;
	S.PenId = GetOwner()->GetFName();
	S.Happy = State.Happy; S.Progress = State.Progress; S.HappyTime = State.HappyTime; S.Time = State.Time;
	S.PetWait = State.PetWait; S.Ready = State.Ready; S.ReadyGrade = State.ReadyGrade;
	return S;
}

void UPestAnimalPenComponent::Load(const FPestPenSave& S, float SecondsAway)
{
	State.Happy = S.Happy; State.Progress = S.Progress; State.HappyTime = S.HappyTime; State.Time = S.Time;
	State.PetWait = S.PetWait; State.Ready = S.Ready; State.ReadyGrade = S.ReadyGrade;
	if (const FPestAnimal* Kind = Row()) AnimalRules::Away(State, Kind->Seconds, FMath::Clamp(SecondsAway, 0.f, 7200.f), ReadMods());
	Refresh();
}

#undef LOCTEXT_NAMESPACE
