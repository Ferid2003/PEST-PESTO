#include "Farm/PestFarmWorkComponent.h"

#include "CollisionQueryParams.h"
#include "Effects/PestEffects.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "Farm/PestAnimalPenComponent.h"
#include "Farm/PestFarmMachineComponent.h"
#include "Farm/PestFarmSubsystem.h"
#include "Farm/PestPlotComponent.h"
#include "Farm/PestSeedBoxComponent.h"
#include "Farm/PestWaterSourceComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Pawn.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"
#include "Player/PestInventoryComponent.h"
#include "Player/PestPlayerBodyComponent.h"

#define LOCTEXT_NAMESPACE "PestFarm"

const FName UPestFarmWorkComponent::CompostItem("Compost");
const FName UPestFarmWorkComponent::GreensItem("Greens");

static constexpr float PestWorkReach = 350.f;          // the same reach as BP_Farmer's interaction trace
static constexpr float PestWorkLeash = 450.f;          // walking further than this drops the action
static constexpr float PestPartnerReach = 400.f, PestPartnerSpeed = 1.15f;

static float PestReachMult(const UPestFarmWorkComponent* Worker) { return UPestEffects::StatMult(Worker, "Player.Reach", Worker->GetOwner()); }

UPestFarmWorkComponent::UPestFarmWorkComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;      // only ticks on the server while the key is held
	SetIsReplicatedByDefault(true);
}

void UPestFarmWorkComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UPestFarmWorkComponent, Water);
	DOREPLIFETIME(UPestFarmWorkComponent, WorkAnimation);
	DOREPLIFETIME(UPestFarmWorkComponent, Action);
}

void UPestFarmWorkComponent::BeginPlay()
{
	Super::BeginPlay();
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->Workers.Add(this);
	if (GetOwner()->HasAuthority()) Water = GetCanSize();
}

void UPestFarmWorkComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->Workers.Remove(this);
	Super::EndPlay(Reason);
}

FName UPestFarmWorkComponent::CropOfSeed(const UObject* World, FName Item)
{
	FString Name = Item.ToString();
	UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(World);
	if (!Farm || !Name.RemoveFromEnd(TEXT("Seed"))) return NAME_None;
	const FPestCrop* Crop = Farm->FindCrop(FName(Name));
	return Crop && !Crop->bTree ? Crop->Name : NAME_None;
}

FName UPestFarmWorkComponent::GetHeldItem() const
{
	const UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	return Bag ? Bag->HeldName() : NAME_None;
}

int32 UPestFarmWorkComponent::GetHeldGrade() const
{
	const UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	return Bag ? Bag->HeldGrade() : 0;
}

bool UPestFarmWorkComponent::ConsumeHeldItem()
{
	UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	return Bag && Bag->ConsumeHeld();
}

bool UPestFarmWorkComponent::UseWater()
{
	if (Water <= 0) return false;
	--Water;
	return true;
}

void UPestFarmWorkComponent::GiveItem(FName Item, int32 Count, int32 Grade)
{
	UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	if (!Bag || Count <= 0) return;
	const int32 Id = Bag->FindItem(Item);
	if (Id < 0)
	{
		UE_LOG(LogPest, Warning, TEXT("Farm: DA_GameData has no item %s"), *Item.ToString());
		return;
	}
	const int32 Left = Bag->GiveByName(Item, Count, Grade);
	if (Left > 0) Bag->DropStack(Id, Left, Grade);
}

int32 UPestFarmWorkComponent::GetCanSize() const
{
	return 8 + FMath::RoundToInt(UPestEffects::StatAdd(this, "Farm.CanSize", GetOwner()));
}

void UPestFarmWorkComponent::StartWork() { ServerSetHeld(true); }
void UPestFarmWorkComponent::StopWork() { ServerSetHeld(false); }

void UPestFarmWorkComponent::ServerSetHeld_Implementation(bool bHeld)
{
	bWorkHeld = bHeld;
	if (bHeld)
	{
		SetComponentTickEnabled(true);
		if (!IsWorking()) BeginAction();
	}
	// On release the action in hand still finishes, so a quick tap always does one thing.
}

void UPestFarmWorkComponent::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt, Type, Tick);
	if (!GetOwner()->HasAuthority()) return;
	if (IsWorking())
	{
		const AActor* T = Target.Get();
		if (!T || FVector::DistSquared(WorkSpot, GetOwner()->GetActorLocation()) > FMath::Square(PestWorkLeash * PestReachMult(this)))
			SetAction(EPestFarmAction::None, NAME_None);
		else if ((TimeLeft -= Dt) <= 0.f) FinishAction();
		else return;
	}
	if (bWorkHeld) BeginAction();
	else
	{
		SetAction(EPestFarmAction::None, NAME_None);
		SetComponentTickEnabled(false);
	}
}

AActor* UPestFarmWorkComponent::FindTarget(FVector* Spot) const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	if (!Pawn) return nullptr;
	const FVector From = Pawn->GetPawnViewLocation();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(PestFarmWork), false, Pawn);
	FHitResult Hit;
	if (!GetWorld()->LineTraceSingleByChannel(Hit, From, From + Pawn->GetBaseAimRotation().Vector() * PestWorkReach * PestReachMult(this), ECC_Visibility, Params))
		return nullptr;
	if (Spot) *Spot = Hit.ImpactPoint;
	return Hit.GetActor();
}

UPestPlotComponent* UPestFarmWorkComponent::FindPlot() const
{
	const AActor* T = FindTarget();
	return T ? T->FindComponentByClass<UPestPlotComponent>() : nullptr;
}

bool UPestFarmWorkComponent::IsLookingAtFarm() const
{
	const AActor* T = FindTarget();
	if (!T) return false;
	if (const UPestPlotComponent* Plot = T->FindComponentByClass<UPestPlotComponent>()) return Plot->IsOpen();
	if (T->FindComponentByClass<UPestAnimalPenComponent>()) return !T->IsHidden();
	return T->FindComponentByClass<UPestWaterSourceComponent>() || T->FindComponentByClass<UPestFarmMachineComponent>()
		|| T->FindComponentByClass<UPestSeedBoxComponent>();
}

FText UPestFarmWorkComponent::GetPrompt() const
{
	const AActor* T = FindTarget();
	if (!T) return FText::GetEmpty();
	if (const UPestPlotComponent* Plot = T->FindComponentByClass<UPestPlotComponent>()) return Plot->GetPrompt(this);
	if (const UPestFarmMachineComponent* Machine = T->FindComponentByClass<UPestFarmMachineComponent>()) return Machine->GetPrompt(this);
	if (const UPestAnimalPenComponent* Pen = T->FindComponentByClass<UPestAnimalPenComponent>()) return Pen->GetPrompt(this);
	if (const UPestSeedBoxComponent* Box = T->FindComponentByClass<UPestSeedBoxComponent>()) return Box->GetPrompt(this);
	if (!T->FindComponentByClass<UPestWaterSourceComponent>()) return FText::GetEmpty();
	return FText::Format(Water < GetCanSize() ? LOCTEXT("Fill", "Fill the watering can ({0}/{1})") : LOCTEXT("CanFull", "Watering can is full ({0}/{1})"),
		FText::AsNumber(Water), FText::AsNumber(GetCanSize()));
}

float UPestFarmWorkComponent::Duration(EPestFarmAction For) const
{
	float Seconds = 0.6f;
	switch (For)
	{
	case EPestFarmAction::Till: Seconds = 1.f; break;
	case EPestFarmAction::Plant: Seconds = 0.4f; break;
	case EPestFarmAction::Pest: Seconds = 0.9f; break;
	case EPestFarmAction::Job: Seconds = 1.2f; break;
	case EPestFarmAction::Pet: Seconds = 1.2f; break;
	case EPestFarmAction::Weed: case EPestFarmAction::Harvest: Seconds = 0.7f; break;
	default: break;
	}
	float Speed = UPestEffects::StatMult(this, "Player.InteractSpeed", GetOwner());
	if (const UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this))
		for (const TWeakObjectPtr<UPestFarmWorkComponent>& Other : Farm->Workers)      // working side by side is quicker
			if (Other.IsValid() && Other.Get() != this && Other->IsWorking()
				&& FVector::DistSquared(Other->GetOwner()->GetActorLocation(), GetOwner()->GetActorLocation()) < FMath::Square(PestPartnerReach))
			{
				Speed *= PestPartnerSpeed;
				break;
			}
	return Seconds / FMath::Max(0.1f, Speed);
}

void UPestFarmWorkComponent::BeginAction()
{
	const UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(GetOwner());
	AActor* T = Body && Body->IsCarrying() ? nullptr : FindTarget(&WorkSpot);      // no farming with a crate in both hands
	EPestFarmAction New = EPestFarmAction::None;
	FName Animation;
	if (const UPestPlotComponent* Plot = T ? T->FindComponentByClass<UPestPlotComponent>() : nullptr)
	{
		New = Plot->GetAction(this);
		TimeLeft = Duration(New);
		switch (New)
		{
		case EPestFarmAction::Harvest:
		{
			FPestCrop Crop;
			UPestFarmSubsystem::Get(this)->GetCrop(Plot->GetView().Crop, Crop);
			Animation = Plot->GetView().Stage == FarmRules::Withered ? FName("Shovel") : Crop.Harvest == "Dig" ? FName("Shovel")
				: Crop.Family == "Grain" && Crop.Harvest == "Cut" ? FName("Scythe") : FName("Harvest");
			break;
		}
		case EPestFarmAction::Pest: case EPestFarmAction::Job: Animation = "Tend"; break;
		case EPestFarmAction::Weed: Animation = "Weed"; break;
		case EPestFarmAction::Compost: Animation = "Spread"; break;
		case EPestFarmAction::Till: Animation = "Hoe"; break;
		case EPestFarmAction::Plant: Animation = "Plant"; break;
		case EPestFarmAction::Water: Animation = "Water"; break;
		default: break;
		}
	}
	else if (const UPestWaterSourceComponent* Source = T ? T->FindComponentByClass<UPestWaterSourceComponent>() : nullptr)
	{
		if (Water < GetCanSize())
		{
			New = EPestFarmAction::Refill;
			Animation = "Pump";
			TimeLeft = Source->FillSeconds / FMath::Max(0.1f, UPestEffects::StatMult(this, "Farm.RefillSpeed", GetOwner()));
		}
	}
	else if (const UPestFarmMachineComponent* Machine = T ? T->FindComponentByClass<UPestFarmMachineComponent>() : nullptr)
	{
		if (Machine->CanUse(this))
		{
			New = EPestFarmAction::Machine;
			Animation = "Pour";
			TimeLeft = Duration(New);
		}
	}
	else if (const UPestAnimalPenComponent* Pen = T ? T->FindComponentByClass<UPestAnimalPenComponent>() : nullptr)
	{
		New = Pen->GetAction(this);
		TimeLeft = Duration(New);
		if (New != EPestFarmAction::None) Animation = New == EPestFarmAction::Feed ? FName("Pour") : FName("Harvest");
	}
	else if (const UPestSeedBoxComponent* Box = T ? T->FindComponentByClass<UPestSeedBoxComponent>() : nullptr)
	{
		if (Box->CanUse(this))
		{
			New = EPestFarmAction::Machine;
			Animation = "Harvest";
			TimeLeft = Duration(New);
		}
	}
	Target = T;
	SetAction(New, Animation);
}

int32 UPestFarmWorkComponent::ExtraPlots(EPestFarmAction For) const
{
	FName Stat;
	switch (For)
	{
	case EPestFarmAction::Till: Stat = "Farm.TillWidth"; break;
	case EPestFarmAction::Plant: Stat = "Farm.PlantWidth"; break;
	case EPestFarmAction::Water: Stat = "Farm.WaterRadius"; break;
	case EPestFarmAction::Harvest: Stat = "Farm.HarvestWidth"; break;
	default: return 0;
	}
	return FMath::RoundToInt(UPestEffects::StatAdd(this, Stat, GetOwner()));
}

void UPestFarmWorkComponent::FinishAction()
{
	const EPestFarmAction Done = Action;
	AActor* T = Target.Get();
	if (Done == EPestFarmAction::Refill)
	{
		Water = GetCanSize();
		return;
	}
	if (Done == EPestFarmAction::Machine)
	{
		if (UPestFarmMachineComponent* Machine = T ? T->FindComponentByClass<UPestFarmMachineComponent>() : nullptr) Machine->Use(this);
		else if (UPestSeedBoxComponent* Box = T ? T->FindComponentByClass<UPestSeedBoxComponent>() : nullptr) Box->Use(this);
		return;
	}
	if (UPestAnimalPenComponent* Pen = T ? T->FindComponentByClass<UPestAnimalPenComponent>() : nullptr)
	{
		Pen->Perform(Done, this);
		return;
	}
	UPestPlotComponent* Plot = T ? T->FindComponentByClass<UPestPlotComponent>() : nullptr;
	if (!Plot || !Plot->Perform(Done, this)) return;
	int32 Extra = ExtraPlots(Done);
	if (Extra > 0)
		for (UPestPlotComponent* Near : UPestFarmSubsystem::Get(this)->PlotsNear(Plot->GetLocation(), 220.f))
		{
			if (Near != Plot && Near->Perform(Done, this) && --Extra <= 0) break;
		}
	if (Done == EPestFarmAction::Water) --Water;        // last, so the final splash still reaches the extra plots
}

void UPestFarmWorkComponent::SetAction(EPestFarmAction New, FName Animation)
{
	if (New == Action && Animation == WorkAnimation) return;
	Action = New;
	WorkAnimation = Animation;
	if (UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(GetOwner())) Body->SetWorkAction(WorkAnimation);
	ShowWork();
}

void UPestFarmWorkComponent::OnRep_Action() { ShowWork(); }

// Every machine.
void UPestFarmWorkComponent::ShowWork()
{
	const TObjectPtr<UStaticMesh>* Tool = Tools.Find(WorkAnimation);
	if (UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(GetOwner())) Body->SetHandProp(Tool ? Tool->Get() : nullptr);
	OnWorkChanged.Broadcast(Action, WorkAnimation);
}

#undef LOCTEXT_NAMESPACE
