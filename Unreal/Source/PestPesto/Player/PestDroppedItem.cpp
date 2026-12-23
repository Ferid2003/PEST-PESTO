#include "Player/PestDroppedItem.h"

#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "Player/PestInventoryComponent.h"

static constexpr float PestDropSize = 32.f;      // the longest side of a dropped item, cm

APestDroppedItem::APestDroppedItem()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetNetUpdateFrequency(4.f);
	Touch = CreateDefaultSubobject<USphereComponent>(TEXT("Touch"));
	Touch->SetSphereRadius(70.f);
	Touch->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Touch->SetCollisionResponseToAllChannels(ECR_Ignore);
	Touch->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	SetRootComponent(Touch);
	Visual = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Visual"));
	Visual->SetupAttachment(Touch);
	Visual->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void APestDroppedItem::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APestDroppedItem, Mesh);
	DOREPLIFETIME(APestDroppedItem, Item);
}

APestDroppedItem* APestDroppedItem::Drop(AActor& From, int32 InItem, int32 InCount, int32 InGrade, UStaticMesh* InMesh)
{
	UWorld* World = From.GetWorld();
	if (!World) return nullptr;
	const FVector Ahead = From.GetActorForwardVector().GetSafeNormal2D().RotateAngleAxis(FMath::FRandRange(-45.f, 45.f), FVector::UpVector);
	FCollisionQueryParams Skip(SCENE_QUERY_STAT(PestDrop), false, &From);
	const FVector Start = From.GetActorLocation();
	FVector Spot = Start + Ahead * 110.f;
	FHitResult Hit;
	if (World->LineTraceSingleByChannel(Hit, Start, Spot, ECC_Visibility, Skip)) Spot = Hit.ImpactPoint - Ahead * 20.f;
	if (World->LineTraceSingleByChannel(Hit, Spot, Spot - FVector(0, 0, 600), ECC_Visibility, Skip)) Spot = Hit.ImpactPoint;

	// the same thing dropped again joins the pile
	for (TActorIterator<APestDroppedItem> It(World); It; ++It)
	{
		if (It->Item != InItem || It->Grade != InGrade || It->Count <= 0 || FVector::DistSquared(It->GetActorLocation(), Spot) > FMath::Square(100.0)) continue;
		It->Count += InCount;
		It->Wait = 1.f;
		return *It;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	APestDroppedItem* Drop = World->SpawnActor<APestDroppedItem>(Spot + FVector(0, 0, 12), FRotator(0, FMath::FRandRange(0.f, 360.f), 0), Params);
	if (!Drop) return nullptr;
	Drop->Item = InItem;
	Drop->Count = InCount;
	Drop->Grade = InGrade;
	Drop->Mesh = InMesh;
	Drop->OnRep_Mesh();
	Drop->Touch->OnComponentBeginOverlap.AddDynamic(Drop, &APestDroppedItem::OnTouched);
	return Drop;
}

void APestDroppedItem::OnRep_Mesh()
{
	Visual->SetStaticMesh(Mesh);
	if (!Mesh) return;
	const FBoxSphereBounds Bounds = Mesh->GetBounds();
	const double Scale = FMath::Min(1.0, PestDropSize / FMath::Max(Bounds.BoxExtent.GetMax() * 2.0, 1.0));
	Visual->SetRelativeScale3D(FVector(Scale));
	Visual->SetRelativeLocation(FVector(0, 0, (Bounds.BoxExtent.Z - Bounds.Origin.Z) * Scale));
}

void APestDroppedItem::Tick(float Dt)
{
	Super::Tick(Dt);
	Visual->AddLocalRotation(FRotator(0, 40.f * Dt, 0));
	if (!HasAuthority()) return;
	Wait -= Dt;
	Retry -= Dt;
	if (Wait > 0.f || Retry > 0.f) return;
	Retry = 0.5f;      // for a player who stands here and makes room
	TArray<AActor*> Near;
	Touch->GetOverlappingActors(Near);
	for (AActor* Player : Near)
	{
		TryGive(Player);
		if (Count <= 0) return;
	}
}

void APestDroppedItem::OnTouched(UPrimitiveComponent*, AActor* Other, UPrimitiveComponent*, int32, bool, const FHitResult&)
{
	if (Wait <= 0.f) TryGive(Other);
}

void APestDroppedItem::TryGive(AActor* Player)
{
	UPestInventoryComponent* Bag = UPestInventoryComponent::Of(Player);
	if (!Bag || Count <= 0) return;
	int32 Left = Count;
	Bag->AddItem(Item, Count, Left, Grade);
	Count = Left;
	if (Count <= 0) Destroy();
}
