#include "Farm/PestPlotComponent.h"

#include "Effects/PestEffects.h"
#include "Farm/PestFarmSubsystem.h"
#include "Farm/PestFarmWorkComponent.h"
#include "GameFramework/Actor.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"

#define LOCTEXT_NAMESPACE "PestFarm"

static float PestFarmRoll() { return FMath::FRand(); }
static constexpr float PestCompanionReach = 155.f;      // the neighbours on the 1.5 m grid of FarmValley and in a 1 m raised bed

UPestPlotComponent::UPestPlotComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UPestPlotComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UPestPlotComponent, View);
	DOREPLIFETIME(UPestPlotComponent, bUnlocked);
}

void UPestPlotComponent::BeginPlay()
{
	Super::BeginPlay();
	if (FieldId.IsNone() && GetOwner()->Tags.Num() > 0) FieldId = GetOwner()->Tags[0];
	if (GetOwner()->HasAuthority())
	{
		if (!FixedTree.IsNone())
		{
			SetCrop(FixedTree);
			if (Rules()) FarmRules::PlaceTree(State);
		}
		Refresh();
	}
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->AddPlot(this);      // may load a stored state over this
}

void UPestPlotComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->RemovePlot(this);
	Super::EndPlay(Reason);
}

void UPestPlotComponent::SetCrop(FName Name)
{
	Crop = NAME_None;
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	const FPestCrop* Row = Farm ? Farm->FindCrop(Name) : nullptr;
	if (Row)
	{
		Crop = Name;
		CropRules = Row->ToRules();
	}
	else if (!Name.IsNone()) UE_LOG(LogPest, Warning, TEXT("Farm: unknown crop %s"), *Name.ToString());
}

FarmRules::FMods UPestPlotComponent::ReadMods(const UObject* World, const AActor* Player)
{
	FarmRules::FMods M;
	const UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(World);
	M.Growth = UPestEffects::StatMult(World, "Farm.GrowthSpeed", Player) * (Farm ? Farm->GrowthBonus : 1.f);
	M.WaterUse = UPestEffects::StatMult(World, "Farm.WaterUse", Player);
	M.WeedChance = UPestEffects::StatMult(World, "Farm.WeedChance", Player);
	M.PestChance = UPestEffects::StatMult(World, "Farm.PestChance", Player);
	M.WitherTime = UPestEffects::StatMult(World, "Farm.WitherTime", Player);
	M.PeakTime = UPestEffects::StatMult(World, "Farm.PeakTime", Player);
	M.QualityAdd = UPestEffects::StatAdd(World, "Farm.QualityAdd", Player);
	M.ExtraPickings = FMath::RoundToInt(UPestEffects::StatAdd(World, "Farm.Pickings", Player));
	M.GiantChance = UPestEffects::HasFlag(World, "Farm.GiantPlot", Player) ? 0.03f : 0.f;
	return M;
}

void UPestPlotComponent::ServerTick(const FarmRules::FMods& Mods, int32 Seconds)
{
	FarmRules::FMods Here = Mods;
	Here.Growth *= FieldGrowth;
	for (int32 i = 0; i < Seconds; ++i) FarmRules::Tick(State, Rules(), 1.f, Here, PestFarmRoll);
	Refresh(Mods);
}

void UPestPlotComponent::Refresh(const FarmRules::FMods& Mods)
{
	auto Step5 = [](float V) { return uint8(FMath::Clamp(FMath::RoundToInt(V / 5.f) * 5, 0, 100)); };
	const FarmRules::FCrop* C = Rules();
	FPestPlotView New;
	New.Crop = Crop;
	New.Stage = uint8(State.Stage);
	New.Moisture = Step5(State.Moisture);
	New.Fertility = Step5(State.Fertility);
	New.bTilled = State.bTilled;
	New.bWeeds = State.bWeeds;
	New.bPest = State.bPest;
	New.bJobDone = State.bJobDone;
	New.bCompanion = State.bCompanion;
	New.bSprinkled = State.bSprinkled;
	New.bGiant = State.bGiant;
	if (C)
	{
		New.bJobDue = FarmRules::IsJobDue(State, *C);
		New.Grade = uint8(FarmRules::Grade(State, *C, Mods));
		New.Growth = State.Stage >= FarmRules::Ripe ? 100
			: Step5(100.f * (State.bRegrowing ? State.Progress : (State.Stage - 1 + State.Progress) / 3.f));
	}
	if (New == View) return;
	const FPestPlotView Old = View;
	View = New;
	GetOwner()->FlushNetDormancy();
	OnChanged.Broadcast(View, Old);
}

void UPestPlotComponent::OnRep_View(const FPestPlotView& Previous) { OnChanged.Broadcast(View, Previous); }

EPestFarmAction UPestPlotComponent::GetAction(const UPestFarmWorkComponent* Worker) const
{
	if (!Worker || !IsOpen()) return EPestFarmAction::None;
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	if (!Farm) return EPestFarmAction::None;

	// The View carries all the rule needs, so server and clients always agree on the prompt.
	FarmRules::FPlot P;
	P.Stage = View.Stage; P.bTilled = View.bTilled; P.bWeeds = View.bWeeds; P.bPest = View.bPest;
	P.bJobDone = View.bJobDone; P.Moisture = View.Moisture; P.Fertility = View.Fertility;
	const FPestCrop* Row = Farm->FindCrop(View.Crop);
	const FarmRules::FCrop C = Row ? Row->ToRules() : FarmRules::FCrop();
	const FName Held = Worker->GetHeldItem();
	return static_cast<EPestFarmAction>(FarmRules::NextAction(P, Row ? &C : nullptr,
		!UPestFarmWorkComponent::CropOfSeed(this, Held).IsNone(), Held == UPestFarmWorkComponent::CompostItem, Worker->GetWater() > 0));
}

FText UPestPlotComponent::GetPrompt(const UPestFarmWorkComponent* Worker) const
{
	if (!Worker || !IsOpen()) return FText::GetEmpty();
	const FText Name = FText::FromString(FName::NameToDisplayString(View.Crop.ToString(), false));
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	const FPestCrop* Row = Farm ? Farm->FindCrop(View.Crop) : nullptr;
	switch (GetAction(Worker))
	{
	case EPestFarmAction::Harvest:
		if (View.Stage == FarmRules::Withered) return LOCTEXT("Clear", "Clear the withered plant");
		if (Row && Row->Harvest == "Dig") return FText::Format(LOCTEXT("Dig", "Dig up {0}"), Name);
		return FText::Format(View.bGiant ? LOCTEXT("HarvestGiant", "Harvest the giant {0}!") : LOCTEXT("Harvest", "Harvest {0}"), Name);
	case EPestFarmAction::Pest: return LOCTEXT("Pest", "Pick off the pests");
	case EPestFarmAction::Weed: return LOCTEXT("Weed", "Pull the weeds");
	case EPestFarmAction::Compost: return LOCTEXT("Compost", "Spread compost");
	case EPestFarmAction::Till: return LOCTEXT("Till", "Till the soil");
	case EPestFarmAction::Plant:
		return FText::Format(LOCTEXT("Plant", "Plant {0}"), FText::FromString(FName::NameToDisplayString(
			UPestFarmWorkComponent::CropOfSeed(this, Worker->GetHeldItem()).ToString(), false)));
	case EPestFarmAction::Water: return FText::Format(LOCTEXT("Water", "Water {0}"), Name);
	case EPestFarmAction::Job:
	{
		const FName Job = Row ? Row->Job : NAME_None;
		if (Job == "Tie") return FText::Format(LOCTEXT("Tie", "Tie {0} to its stake"), Name);
		if (Job == "Thin") return LOCTEXT("Thin", "Thin the seedlings");
		if (Job == "Check") return LOCTEXT("Check", "Check under the leaves");
		if (Job == "Mound") return LOCTEXT("Mound", "Mound soil around the stem");
		return Row && Row->bTree ? FText::Format(LOCTEXT("Prune", "Prune the {0} back"), Name) : LOCTEXT("Pinch", "Pinch off the extra buds");
	}
	default: break;
	}
	if (View.Stage == FarmRules::Empty) return LOCTEXT("NeedSeed", "Ready to plant. Hold a seed.");
	if (Row && Row->bWild) return FText::Format(LOCTEXT("Wild", "{0} grows here. Come back later."), Name);
	if (View.Moisture < FarmRules::MoistMin) return LOCTEXT("NeedWater", "Thirsty. Fill your watering can.");
	return FText::Format(LOCTEXT("Growing", "{0}, {1}% grown"), Name, FText::AsNumber(View.Growth));
}

bool UPestPlotComponent::FindCompanion(const FPestCrop& Row)
{
	bool bFound = false;
	for (UPestPlotComponent* Other : UPestFarmSubsystem::Get(this)->PlotsNear(GetLocation(), PestCompanionReach))
		if (Other != this && !Other->Crop.IsNone() && Row.Companions.Contains(Other->Crop))
		{
			bFound = Other->State.bCompanion = true;
			Other->Refresh();
		}
	return bFound;
}

bool UPestPlotComponent::Perform(EPestFarmAction Action, UPestFarmWorkComponent* Worker)
{
	if (Action == EPestFarmAction::None || GetAction(Worker) != Action) return false;
	AActor* Player = Worker->GetOwner();
	const FarmRules::FCrop* C = Rules();
	FName Event, Kind = Crop;
	bool bDone = false;
	switch (Action)
	{
	case EPestFarmAction::Harvest: HarvestFor(Player, true); return true;
	case EPestFarmAction::Pest: bDone = State.bPest; State.bPest = false; Event = "Farm.PestRemoved"; break;
	case EPestFarmAction::Weed:
		bDone = State.bWeeds; State.bWeeds = false; Event = "Farm.Weeded";
		if (bDone) Worker->GiveItem(UPestFarmWorkComponent::GreensItem, 1, 0);
		break;
	case EPestFarmAction::Job: bDone = C && FarmRules::DoJob(State, *C); Event = "Farm.JobDone"; break;
	case EPestFarmAction::Compost:
		bDone = Worker->ConsumeHeldItem() && FarmRules::Compost(State, UPestEffects::StatMult(this, "Farm.CompostPower", Player));
		Event = "Farm.Composted"; break;
	case EPestFarmAction::Till: bDone = FarmRules::Till(State); Event = "Farm.Tilled"; break;
	case EPestFarmAction::Water: bDone = FarmRules::Water(State); Event = "Farm.Watered"; break;
	case EPestFarmAction::Plant:
	{
		const FName Name = UPestFarmWorkComponent::CropOfSeed(this, Worker->GetHeldItem());
		const FPestCrop* Row = UPestFarmSubsystem::Get(this)->FindCrop(Name);
		if (!Row || Row->bTree || !Worker->ConsumeHeldItem()) return false;
		SetCrop(Name);
		bDone = FarmRules::Plant(State, Row->Family == LastFamily, FindCompanion(*Row));
		Event = "Farm.Planted"; Kind = Name; break;
	}
	default: break;
	}
	if (!bDone) return false;
	Refresh();
	UPestEffects::Notify(this, Event, Player, GetLocation(), GetOwner(), Kind);
	return true;
}

void UPestPlotComponent::HarvestFor(AActor* Player, bool bNotify)
{
	const FarmRules::FCrop* C = Rules();
	UPestFarmWorkComponent* Worker = Player ? Player->FindComponentByClass<UPestFarmWorkComponent>() : nullptr;
	if (!C || !Worker) return;        // the harvest needs a bag to go into
	const FName Name = Crop;
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this);
	const FPestCrop Row = *Farm->FindCrop(Name);
	const bool bTree = C->bTree;
	const FarmRules::FHarvest H = FarmRules::Harvest(State, *C, ReadMods(this, Player));
	if (!H.bDone) return;
	if (H.bPlantGone)
	{
		LastFamily = Row.Family;
		SetCrop(NAME_None);
		Worker->GiveItem(UPestFarmWorkComponent::GreensItem, H.bWithered ? 3 : 1, 0);
	}
	if (!H.bWithered)
	{
		int32 Count = H.Count + FMath::RoundToInt(UPestEffects::StatAdd(this, "Farm.YieldAdd", Player));
		// A part of a piece is a chance of a whole one, so 10% more also helps on a harvest of three.
		Count = FMath::Max(1, FMath::FloorToInt(Count * Farm->YieldBonus * UPestEffects::StatMult(this, "Farm.YieldMult", Player) + FMath::FRand()));
		if (FMath::FRand() < UPestEffects::StatAdd(this, "Farm.BonusCropChance", Player) + Farm->ExtraCropChance) ++Count;
		Farm->OnHarvested.Broadcast(Player, Name, Count);
		Worker->GiveItem(Name, Count, H.Grade);
	}
	if (!bTree && H.bPlantGone)       // always enough to plant again, so nobody runs out of seed
	{
		// SeedReturn is a chance, such as 0.3. Above 1 the whole part is certain.
		const int32 Seeds = 1 + (FMath::FRand() < 0.5f) + FMath::FloorToInt(UPestEffects::StatAdd(this, "Farm.SeedReturn", Player) + FMath::FRand());
		Worker->GiveItem(FName(Name.ToString() + TEXT("Seed")), Seeds, 0);
	}
	Refresh();
	if (!bNotify || H.bWithered) return;
	UPestEffects::Notify(this, "Farm.Harvested", Player, GetLocation(), GetOwner(), Name);
	if (H.Grade == FarmRules::Superb) UPestEffects::Notify(this, "Farm.SuperbHarvest", Player, GetLocation(), GetOwner(), Name);
}

void UPestPlotComponent::Water()
{
	FarmRules::Water(State);
	Refresh();
}

void UPestPlotComponent::Boost(float Share)
{
	const FarmRules::FCrop* C = Rules();
	if (!C) return;
	const FarmRules::FMods Mods = ReadMods(this, nullptr);
	FarmRules::Boost(State, *C, Share, Mods, PestFarmRoll);
	Refresh(Mods);
}

void UPestPlotComponent::SetSprinkled(bool bOn)
{
	if (State.bSprinkled == bOn) return;
	State.bSprinkled = bOn;
	Refresh();
}

FPestPlotSave UPestPlotComponent::Save() const
{
	FPestPlotSave S;
	S.PlotId = GetPlotId(); S.Crop = Crop; S.LastFamily = LastFamily;
	S.Stage = State.Stage; S.Picked = State.Picked; S.Progress = State.Progress;
	S.Moisture = State.Moisture; S.Fertility = State.Fertility;
	S.Grown = State.Grown; S.Moist = State.Moist; S.Clean = State.Clean;
	S.RipeFor = State.RipeFor; S.WeedClock = State.WeedClock; S.SoilScore = State.SoilScore;
	S.bTilled = State.bTilled; S.bWeeds = State.bWeeds; S.bPest = State.bPest; S.bJobDone = State.bJobDone;
	S.bCompanion = State.bCompanion; S.bRepeat = State.bRepeat; S.bRegrowing = State.bRegrowing; S.bGiant = State.bGiant;
	return S;
}

void UPestPlotComponent::Load(const FPestPlotSave& S, float SecondsAway)
{
	if (!FixedTree.IsNone() && S.Crop != FixedTree) return;      // this spot became a tree after the save was made
	SetCrop(S.Crop);
	if (S.Stage != FarmRules::Empty && !Rules())      // the crop was removed from the game: keep the soil, drop the plant
	{
		FarmRules::Clear(State);
		State.Fertility = S.Fertility;
		Refresh();
		return;
	}
	LastFamily = S.LastFamily;
	State.Stage = S.Stage; State.Picked = S.Picked; State.Progress = S.Progress;
	State.Moisture = S.Moisture; State.Fertility = S.Fertility;
	State.Grown = S.Grown; State.Moist = S.Moist; State.Clean = S.Clean;
	State.RipeFor = S.RipeFor; State.WeedClock = S.WeedClock; State.SoilScore = S.SoilScore;
	State.bTilled = S.bTilled; State.bWeeds = S.bWeeds; State.bPest = S.bPest; State.bJobDone = S.bJobDone;
	State.bCompanion = S.bCompanion; State.bRepeat = S.bRepeat; State.bRegrowing = S.bRegrowing; State.bGiant = S.bGiant;
	const FarmRules::FMods Mods = ReadMods(this, nullptr);
	FarmRules::Away(State, Rules(), FMath::Clamp(SecondsAway, 0.f, 7200.f), Mods, PestFarmRoll);
	Refresh(Mods);
}

#undef LOCTEXT_NAMESPACE
