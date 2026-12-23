#include "Farm/PestFarmMachineComponent.h"

#include "Effects/PestEffects.h"
#include "Engine/World.h"
#include "Farm/PestFarmSubsystem.h"
#include "Farm/PestFarmWorkComponent.h"
#include "GameFramework/Actor.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "PestFarm"

UPestFarmMachineComponent::UPestFarmMachineComponent()
{
	SetIsReplicatedByDefault(true);
}

void UPestFarmMachineComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UPestFarmMachineComponent, Loaded);
	DOREPLIFETIME(UPestFarmMachineComponent, Ready);
	DOREPLIFETIME(UPestFarmMachineComponent, bRunning);
}

void UPestFarmMachineComponent::BeginPlay()
{
	Super::BeginPlay();
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->AddMachine(this);
}

void UPestFarmMachineComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UPestFarmSubsystem* Farm = UPestFarmSubsystem::Get(this)) Farm->RemoveMachine(this);
	Super::EndPlay(Reason);
}

FPestMachineSave UPestFarmMachineComponent::Save() const
{
	FPestMachineSave S;
	S.MachineId = GetOwner()->GetFName();
	S.Loaded = Loaded; S.Ready = Ready; S.LoadedGrade = LoadedGrade; S.ReadyGrade = ReadyGrade;
	return S;
}

void UPestFarmMachineComponent::Load(const FPestMachineSave& S)
{
	Loaded = S.Loaded; Ready = S.Ready; LoadedGrade = S.LoadedGrade; ReadyGrade = S.ReadyGrade;
	StartBatch();
	Changed();
}

int32 UPestFarmMachineComponent::ValueOf(FName Item) const
{
	if (Item.IsNone()) return 0;
	if (const int32* Value = Inputs.Find(Item)) return *Value;
	UPestFarmSubsystem* Farm = AnyCropValue > 0 ? UPestFarmSubsystem::Get(this) : nullptr;
	return Farm && Farm->FindCrop(Item) ? AnyCropValue : 0;
}

bool UPestFarmMachineComponent::CanUse(const UPestFarmWorkComponent* Worker) const
{
	const int32 Value = Worker ? ValueOf(Worker->GetHeldItem()) : 0;
	return Ready > 0 || (Value > 0 && Loaded + Value <= Capacity);
}

FText UPestFarmMachineComponent::GetPrompt(const UPestFarmWorkComponent* Worker) const
{
	auto Pretty = [](FName Item) { return FText::FromString(FName::NameToDisplayString(Item.ToString(), false)); };
	if (!Worker) return FText::GetEmpty();
	if (Ready > 0) return FText::Format(LOCTEXT("Collect", "Take {0} {1}"), FText::AsNumber(Ready), Pretty(Output));
	if (CanUse(Worker)) return FText::Format(LOCTEXT("Load", "Put {0} in the {1}"), Pretty(Worker->GetHeldItem()), Name);
	if (ValueOf(Worker->GetHeldItem()) > 0) return FText::Format(LOCTEXT("Full", "The {0} is full"), Name);
	if (bRunning) return FText::Format(LOCTEXT("Busy", "The {0} is working"), Name);
	TArray<FText> Wanted;
	for (const TPair<FName, int32>& Input : Inputs) Wanted.Add(Pretty(Input.Key));
	if (AnyCropValue > 0) Wanted.Add(LOCTEXT("AnyCrop", "any crop"));
	return FText::Format(LOCTEXT("Needs", "The {0} takes: {1}"), Name, FText::Join(FText::FromString(TEXT(", ")), Wanted));
}

bool UPestFarmMachineComponent::Use(UPestFarmWorkComponent* Worker, int32 MaxItems)
{
	if (!Worker) return false;
	LastUser = Worker->GetOwner();
	if (Ready > 0)
	{
		Worker->GiveItem(Output, Ready, bKeepsGrade ? ReadyGrade : 0);
		Ready = 0;
		ReadyGrade = 2;
		Changed();
		return true;
	}
	const FName Item = Worker->GetHeldItem();
	const int32 Value = ValueOf(Item);
	if (Value <= 0) return false;
	int32 Taken = 0;
	while (Taken < MaxItems && Loaded + Value <= Capacity && Worker->GetHeldItem() == Item)
	{
		const int32 Grade = Worker->GetHeldGrade();
		if (!Worker->ConsumeHeldItem()) break;
		Loaded += Value;
		LoadedGrade = FMath::Min(LoadedGrade, Grade);
		++Taken;
	}
	if (Taken == 0) return false;
	StartBatch();
	Changed();
	return true;
}

void UPestFarmMachineComponent::StartBatch()
{
	if (bRunning || Loaded < BatchCost) return;
	bRunning = true;
	const float Speed = SpeedStat.IsNone() ? 1.f : UPestEffects::StatMult(this, SpeedStat);
	GetWorld()->GetTimerManager().SetTimer(Timer, this, &UPestFarmMachineComponent::FinishBatch, FMath::Max(0.1f, BatchSeconds / FMath::Max(0.1f, Speed)), false);
}

void UPestFarmMachineComponent::FinishBatch()
{
	bRunning = false;
	Loaded -= BatchCost;
	++Ready;
	ReadyGrade = FMath::Min(ReadyGrade, LoadedGrade);
	if (Loaded == 0) LoadedGrade = 2;
	if (!DoneEvent.IsNone())
		UPestEffects::Notify(this, DoneEvent, LastUser.Get(), GetOwner()->GetActorLocation(), GetOwner(), Output);
	StartBatch();
	Changed();
}

void UPestFarmMachineComponent::Changed()
{
	GetOwner()->FlushNetDormancy();
	OnChanged.Broadcast();
}

void UPestFarmMachineComponent::OnRep_State() { OnChanged.Broadcast(); }

#undef LOCTEXT_NAMESPACE
