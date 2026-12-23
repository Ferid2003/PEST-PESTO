#include "Farm/PestFarmObjects.h"

#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Farm/PestFarmMachineComponent.h"
#include "Farm/PestSprinklerComponent.h"
#include "Farm/PestWaterSourceComponent.h"

APestFarmObject::APestFarmObject()
{
	bReplicates = true;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	SetRootComponent(Area);
	Area->SetBoxExtent(FVector(40.f));
	Area->SetCollisionProfileName(TEXT("Custom"));
	Area->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Area->SetCollisionResponseToAllChannels(ECR_Ignore);
	Area->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	Model->SetupAttachment(Area);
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
