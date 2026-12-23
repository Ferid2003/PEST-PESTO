#include "Farm/PestFarmObjects.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Farm/PestFarmMachineComponent.h"
#include "Farm/PestPlotComponent.h"
#include "Farm/PestPlotLookComponent.h"
#include "Farm/PestSprinklerComponent.h"
#include "Farm/PestWaterSourceComponent.h"

APestFarmObject::APestFarmObject()
{
	bReplicates = true;
	Base = CreateDefaultSubobject<USceneComponent>(TEXT("Base"));
	SetRootComponent(Base);
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	Area->SetupAttachment(Base);
	Area->SetCollisionProfileName(TEXT("Custom"));
	Area->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Area->SetCollisionResponseToAllChannels(ECR_Ignore);
	Area->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	Model->SetupAttachment(Base);
}

void APestFarmObject::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Area->SetBoxExtent(HalfSize);
	Area->SetRelativeLocation(FVector(0.f, 0.f, HalfSize.Z));
}

APestFarmPlot::APestFarmPlot()
{
	HalfSize = FVector(50.f, 50.f, 20.f);
	Plot = CreateDefaultSubobject<UPestPlotComponent>(TEXT("Plot"));
	Look = CreateDefaultSubobject<UPestPlotLookComponent>(TEXT("Look"));
	Look->SetupAttachment(Base);
}

APestWaterSource::APestWaterSource() { Source = CreateDefaultSubobject<UPestWaterSourceComponent>(TEXT("Source")); }

APestSprinkler::APestSprinkler() { Sprinkler = CreateDefaultSubobject<UPestSprinklerComponent>(TEXT("Sprinkler")); }

APestFarmMachine::APestFarmMachine() { Machine = CreateDefaultSubobject<UPestFarmMachineComponent>(TEXT("Machine")); }

void APestFarmMachine::BeginPlay()
{
	EmptyModel = Model->GetStaticMesh();
	Machine->OnChanged.AddDynamic(this, &APestFarmMachine::ShowContents);
	Super::BeginPlay();       // this may load a saved state, which calls ShowContents
	ShowContents();
}

void APestFarmMachine::ShowContents()
{
	if (FullModel) Model->SetStaticMesh(Machine->GetLoaded() + Machine->GetReady() > 0 ? FullModel : EmptyModel);
}
