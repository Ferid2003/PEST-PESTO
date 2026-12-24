#include "Farm/PestFarmSubsystem.h"

#include "Effects/PestEffects.h"
#include "Engine/World.h"
#include "Farm/PestAnimalPenComponent.h"
#include "Farm/PestFarmMachineComponent.h"
#include "Farm/PestPlotComponent.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PestPesto.h"
#include "TimerManager.h"

static TAutoConsoleVariable<float> CVarPestFarmSpeed(TEXT("Pest.FarmSpeed"), 1.f,
	TEXT("Runs crops faster for testing. 20 ripens a tomato in 12 seconds."), ECVF_Cheat);

UPestFarmSubsystem* UPestFarmSubsystem::Get(const UObject* World)
{
	const UWorld* W = World ? World->GetWorld() : nullptr;
	return W ? W->GetSubsystem<UPestFarmSubsystem>() : nullptr;
}

void UPestFarmSubsystem::OnWorldBeginPlay(UWorld& World)
{
	Super::OnWorldBeginPlay(World);
	if (World.GetNetMode() == NM_Client) return;
	World.GetTimerManager().SetTimer(Timer, this, &UPestFarmSubsystem::TickPlots, 1.f, true);
	if (FPestEffectActionEvent* Event = UPestEffects::OnAction(&World))
		ActionHandle = Event->AddUObject(this, &UPestFarmSubsystem::DoAction);
}

void UPestFarmSubsystem::Deinitialize()
{
	if (ActionHandle.IsValid())
		if (FPestEffectActionEvent* Event = UPestEffects::OnAction(GetWorld())) Event->Remove(ActionHandle);
	Super::Deinitialize();
}

template <typename TData>
static bool PestReadFarmData(const TCHAR* File, TData& Data)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / File;
	FString Text;
	if (FFileHelper::LoadFileToString(Text, *Path) && FJsonObjectConverter::JsonObjectStringToUStruct(Text, &Data)) return true;
	UE_LOG(LogPest, Error, TEXT("Farm: cannot read %s"), *Path);
	return false;
}

void UPestFarmSubsystem::LoadData()
{
	FPestFarmData Fields;
	if (PestReadFarmData(TEXT("farm_crops.json"), Fields)) CropList = Fields.Crops;
	for (const FPestCrop& Crop : CropList) Crops.Add(Crop.Name, Crop);
	FPestAnimalData Barn;
	if (PestReadFarmData(TEXT("farm_animals.json"), Barn))
		for (const FPestAnimal& Animal : Barn.Animals) Animals.Add(Animal.Name, Animal);
}

const TArray<FPestCrop>& UPestFarmSubsystem::GetCrops()
{
	if (Crops.IsEmpty()) LoadData();
	return CropList;
}

const FPestAnimal* UPestFarmSubsystem::FindAnimal(FName Name)
{
	if (Crops.IsEmpty()) LoadData();
	return Name.IsNone() ? nullptr : Animals.Find(Name);
}

const FPestCrop* UPestFarmSubsystem::FindCrop(FName Name)
{
	if (Crops.IsEmpty()) LoadData();       // plots can ask before OnWorldBeginPlay
	return Name.IsNone() ? nullptr : Crops.Find(Name);
}

bool UPestFarmSubsystem::GetCrop(FName Name, FPestCrop& Crop)
{
	const FPestCrop* Found = FindCrop(Name);
	if (Found) Crop = *Found;
	return Found != nullptr;
}

TArray<UPestPlotComponent*> UPestFarmSubsystem::PlotsNear(const FVector& Location, float Radius) const
{
	TArray<UPestPlotComponent*> Found;
	for (UPestPlotComponent* Plot : Plots)
		if (Plot && Plot->IsOpen() && FVector::DistSquared2D(Plot->GetLocation(), Location) <= FMath::Square(Radius)) Found.Add(Plot);
	Found.Sort([&Location](const UPestPlotComponent& A, const UPestPlotComponent& B)
		{ return FVector::DistSquared2D(A.GetLocation(), Location) < FVector::DistSquared2D(B.GetLocation(), Location); });
	return Found;
}

void UPestFarmSubsystem::TickPlots()
{
	// Upgrade values are the same for the whole team, so read them once a second instead of once per plot.
	const FarmRules::FMods Mods = UPestPlotComponent::ReadMods(this, nullptr);
	const int32 Steps = FMath::Clamp(FMath::RoundToInt(CVarPestFarmSpeed.GetValueOnGameThread()), 1, 200);
	for (UPestPlotComponent* Plot : Plots)
		if (Plot && Plot->IsOpen()) Plot->ServerTick(Mods, Steps);
	for (UPestAnimalPenComponent* Pen : Pens)
		if (Pen && !Pen->GetOwner()->IsHidden()) Pen->ServerTick(Steps);
}

double UPestFarmSubsystem::Now() const { return GetWorld()->GetTimeSeconds(); }

FPestFarmSave UPestFarmSubsystem::SaveFarm() const
{
	FPestFarmSave Out;
	for (const UPestPlotComponent* Plot : Plots)
		if (Plot) Out.Plots.Add(Plot->Save());
	for (const UPestFarmMachineComponent* Machine : Machines)
		if (Machine) Out.Machines.Add(Machine->Save());
	for (const UPestAnimalPenComponent* Pen : Pens)
		if (Pen) Out.Pens.Add(Pen->Save());
	for (const TPair<FName, TPair<FPestPlotSave, double>>& Stored : StoredPlots) Out.Plots.Add(Stored.Value.Key);
	for (const TPair<FName, FPestMachineSave>& Stored : StoredMachines) Out.Machines.Add(Stored.Value);
	for (const TPair<FName, TPair<FPestPenSave, double>>& Stored : StoredPens) Out.Pens.Add(Stored.Value.Key);
	return Out;
}

void UPestFarmSubsystem::LoadFarm(const FPestFarmSave& Saved, float SecondsAway)
{
	StoredPlots.Reset();
	StoredMachines.Reset();
	StoredPens.Reset();
	for (const FPestPlotSave& S : Saved.Plots) StoredPlots.Add(S.PlotId, TPair<FPestPlotSave, double>(S, Now() - SecondsAway));
	for (const FPestMachineSave& S : Saved.Machines) StoredMachines.Add(S.MachineId, S);
	for (const FPestPenSave& S : Saved.Pens) StoredPens.Add(S.PenId, TPair<FPestPenSave, double>(S, Now() - SecondsAway));
	for (UPestPlotComponent* Plot : Plots)
		if (Plot) Restore(Plot);
	for (UPestFarmMachineComponent* Machine : Machines)
		if (Machine) Restore(Machine);
	for (UPestAnimalPenComponent* Pen : Pens)
		if (Pen) Restore(Pen);
}

void UPestFarmSubsystem::Restore(UPestPlotComponent* Plot)
{
	TPair<FPestPlotSave, double> Stored;
	if (StoredPlots.RemoveAndCopyValue(Plot->GetPlotId(), Stored)) Plot->Load(Stored.Key, float(Now() - Stored.Value));
}

void UPestFarmSubsystem::Restore(UPestFarmMachineComponent* Machine)
{
	FPestMachineSave Stored;
	if (StoredMachines.RemoveAndCopyValue(Machine->GetOwner()->GetFName(), Stored)) Machine->Load(Stored);
}

void UPestFarmSubsystem::Restore(UPestAnimalPenComponent* Pen)
{
	TPair<FPestPenSave, double> Stored;
	if (StoredPens.RemoveAndCopyValue(Pen->GetOwner()->GetFName(), Stored)) Pen->Load(Stored.Key, float(Now() - Stored.Value));
}

// Adding and removing also happens while the valley streams its cells in and out, so what leaves is kept here.
void UPestFarmSubsystem::AddPlot(UPestPlotComponent* Plot)
{
	Plots.AddUnique(Plot);
	if (Plot->GetOwner()->HasAuthority()) Restore(Plot);
}

void UPestFarmSubsystem::RemovePlot(UPestPlotComponent* Plot)
{
	Plots.Remove(Plot);
	if (Plot->GetOwner()->HasAuthority()) StoredPlots.Add(Plot->GetPlotId(), TPair<FPestPlotSave, double>(Plot->Save(), Now()));
}

void UPestFarmSubsystem::AddMachine(UPestFarmMachineComponent* Machine)
{
	Machines.AddUnique(Machine);
	if (Machine->GetOwner()->HasAuthority()) Restore(Machine);
}

void UPestFarmSubsystem::RemoveMachine(UPestFarmMachineComponent* Machine)
{
	Machines.Remove(Machine);
	if (Machine->GetOwner()->HasAuthority()) StoredMachines.Add(Machine->GetOwner()->GetFName(), Machine->Save());
}

void UPestFarmSubsystem::AddPen(UPestAnimalPenComponent* Pen)
{
	Pens.AddUnique(Pen);
	if (Pen->GetOwner()->HasAuthority()) Restore(Pen);
}

void UPestFarmSubsystem::RemovePen(UPestAnimalPenComponent* Pen)
{
	Pens.Remove(Pen);
	if (Pen->GetOwner()->HasAuthority()) StoredPens.Add(Pen->GetOwner()->GetFName(), TPair<FPestPenSave, double>(Pen->Save(), Now()));
}

// These are effects of upgrades, so nothing here calls Notify: that could set off more upgrades without end.
void UPestFarmSubsystem::DoAction(const FPestEffectAction& Action)
{
	static const FName GrowPlots("GrowPlots"), GrowField("GrowField"), GrowAll("GrowAll"), HarvestPlots("HarvestPlots"), WaterAll("WaterAll");

	TArray<UPestPlotComponent*> Targets;
	if (Action.Action == GrowPlots || Action.Action == HarvestPlots)
	{
		if (Action.Radius > 0.f) Targets = PlotsNear(Action.Location, Action.Radius);
		else if (Action.Subject)
			if (UPestPlotComponent* Plot = Action.Subject->FindComponentByClass<UPestPlotComponent>()) Targets.Add(Plot);
	}
	else if (Action.Action == GrowAll || Action.Action == WaterAll || Action.Action == GrowField)
	{
		TArray<FName> Fields;
		for (UPestPlotComponent* Plot : Plots)
			if (Plot && Plot->IsOpen()) { Targets.Add(Plot); if (Plot->FixedTree.IsNone()) Fields.AddUnique(Plot->FieldId); }      // trees and forage are no field
		if (Action.Action == GrowField && Fields.Num() > 0)
		{
			const FName Field = Fields[FMath::RandHelper(Fields.Num())];
			Targets.RemoveAll([Field](const UPestPlotComponent* Plot) { return Plot->FieldId != Field; });
		}
	}
	else return;

	for (UPestPlotComponent* Plot : Targets)
	{
		if (Action.Action == WaterAll) Plot->Water();
		else if (Action.Action == HarvestPlots) Plot->HarvestFor(Action.Player, false);
		else Plot->Boost(Action.Percent);
	}
}
