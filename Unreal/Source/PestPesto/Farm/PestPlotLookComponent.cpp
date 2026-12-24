#include "Farm/PestPlotLookComponent.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Farm/PestPlotComponent.h"
#include "GameFramework/Actor.h"

static constexpr float PestPopSeconds = 0.35f;

UPestPlotLookComponent::UPestPlotLookComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;      // only while a plant pops or grows into its new size
}

void UPestPlotLookComponent::BeginPlay()
{
	Super::BeginPlay();
	Soil = NewPart(0.f);
	Plant = NewPart(SoilHeight);
	Weed = NewPart(SoilHeight);
	Pest = NewPart(SoilHeight);
	StakePart = NewPart(SoilHeight);
	// Every plant and weed is turned its own way, the same way on every machine.
	Seed = GetTypeHash(GetOwner()->GetActorLocation().ToCompactString());
	if (bTurned) Plant->SetRelativeRotation(FRotator(0.f, float(Seed % 360), 0.f));
	Weed->SetRelativeRotation(FRotator(0.f, float(Seed / 7 % 360), 0.f));
	if (UPestPlotComponent* Plot = GetOwner()->FindComponentByClass<UPestPlotComponent>())
	{
		bTree = !Plot->FixedTree.IsNone();      // trees stand in the grass
		Plot->OnChanged.AddDynamic(this, &UPestPlotLookComponent::Show);
		Show(Plot->GetView(), Plot->GetView());
	}
}

UStaticMeshComponent* UPestPlotLookComponent::NewPart(float Height)
{
	UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(GetOwner());
	Part->SetupAttachment(this);
	Part->SetRelativeLocation(FVector(0.f, 0.f, Height));
	Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);       // the plot's own box catches the player's look
	Part->RegisterComponent();
	return Part;
}

void UPestPlotLookComponent::SetPart(UStaticMeshComponent* Part, UStaticMesh* Mesh)
{
	if (Part->GetStaticMesh() == Mesh) return;
	Part->EmptyOverrideMaterials();        // tinted copies belong to the mesh before
	Part->SetStaticMesh(Mesh);
}

void UPestPlotLookComponent::Show(const FPestPlotView& View, const FPestPlotView& Previous)
{
	SetPart(Soil, bTree ? nullptr : View.bTilled || View.Stage > FarmRules::Empty ? Tilled.Get() : Untilled.Get());
	Soil->SetScalarParameterValueOnMaterials("Wetness", View.Moisture / 100.f);
	Soil->SetScalarParameterValueOnMaterials("Richness", View.Fertility / 100.f);

	UStaticMesh* Mesh = nullptr;
	if (View.Stage > FarmRules::Empty)
	{
		const int32 Stage = FMath::Min<int32>(View.Stage, FarmRules::Ripe);
		const TObjectPtr<UStaticMesh>* Found = Plants.Find(FName(FString::Printf(TEXT("%s_%d"), *View.Crop.ToString(), Stage)));
		Mesh = Found ? Found->Get() : nullptr;
	}
	const bool bNewMesh = Plant->GetStaticMesh() != Mesh;
	SetPart(Plant, Mesh);
	if (View.Stage == FarmRules::Withered) Plant->SetScalarParameterValueOnMaterials("Wither", 1.f);

	// Between two stages the plant keeps swelling a little, so a field never looks frozen.
	const float InStage = FMath::Clamp(View.Growth / 100.f * 3.f - (View.Stage - 1), 0.f, 1.f);
	Size = View.bGiant ? 1.8f : View.Stage >= FarmRules::Ripe ? 1.f : FMath::Lerp(0.88f, 1.f, InStage);
	if (bNewMesh && Mesh) Pop = 0.f;
	if (bNewMesh) Shown = Size;
	SetComponentTickEnabled(true);

	SetPart(Weed, View.bWeeds && Weeds.Num() > 0 ? Weeds[Seed % Weeds.Num()].Get() : nullptr);
	SetPart(Pest, View.bPest ? Pests.Get() : nullptr);
	SetPart(StakePart, View.Crop == "Tomato" && View.Stage >= 3 ? Stake.Get() : nullptr);
}

void UPestPlotLookComponent::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt, Type, Tick);
	Pop = FMath::Min(1.f, Pop + Dt / PestPopSeconds);
	Shown = FMath::FInterpTo(Shown, Size, Dt, 6.f);
	const float Bounce = Pop < 1.f ? 1.f + 0.18f * FMath::Sin(Pop * PI) : 1.f;
	const bool bDone = Pop >= 1.f && FMath::IsNearlyEqual(Shown, Size, 0.002f);
	if (bDone) Shown = Size;
	Plant->SetRelativeScale3D(FVector(Shown * Bounce));
	if (bDone) SetComponentTickEnabled(false);
}
