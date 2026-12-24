#include "Restaurant/PestSpot.h"

#include "Components/BoxComponent.h"
#include "EngineUtils.h"

APestSpot::APestSpot()
{
	PrimaryActorTick.bCanEverTick = false;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	RootComponent = Area;
	Area->InitBoxExtent(FVector(60.f, 40.f, 60.f));
	Area->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Area->SetCanEverAffectNavigation(false);
	Area->SetMobility(EComponentMobility::Static);
#if WITH_EDITORONLY_DATA
	// The rules need every spot, however far away the players are.
	bIsSpatiallyLoaded = false;
#endif
}

FTransform APestSpot::PlaceAt(int32 Place) const
{
	return Places.IsValidIndex(Place) ? Places[Place] * GetActorTransform() : GetActorTransform();
}

FTransform APestSpot::PlateAt(int32 Seat) const
{
	if (Plates.IsValidIndex(Seat)) { return Plates[Seat] * GetActorTransform(); }
	// A forearm in front of the guest, at table height.
	FTransform Place = PlaceAt(Seat);
	Place.AddToTranslation(Place.GetRotation().GetForwardVector() * 45.f + FVector(0.f, 0.f, 76.f));
	return Place;
}

FVector APestSpot::ApproachAt(int32 Seat) const
{
	if (Approach.IsValidIndex(Seat)) { return GetActorTransform().TransformPosition(Approach[Seat]); }
	const FTransform Place = PlaceAt(Seat);
	return Place.GetLocation() - Place.GetRotation().GetForwardVector() * 60.f;
}

float APestSpot::Hit(const FVector& From, const FVector& Direction, float Reach) const
{
	const FTransform& Box = Area->GetComponentTransform();
	const FVector Extent = Area->GetUnscaledBoxExtent();
	// Scale is left to the transform, so the ray's length in box space still measures centimetres along the ray.
	const FVector Start = Box.InverseTransformPosition(From);
	const FVector Way = Box.InverseTransformVector(Direction * Reach);
	double Enter = 0.0, Leave = 1.0;
	for (int32 Axis = 0; Axis < 3; ++Axis)
	{
		if (FMath::Abs(Way[Axis]) < UE_DOUBLE_SMALL_NUMBER)
		{
			if (FMath::Abs(Start[Axis]) > Extent[Axis]) { return -1.f; }
			continue;
		}
		double Near = (-Extent[Axis] - Start[Axis]) / Way[Axis];
		double Far = (Extent[Axis] - Start[Axis]) / Way[Axis];
		if (Near > Far) { Swap(Near, Far); }
		Enter = FMath::Max(Enter, Near);
		Leave = FMath::Min(Leave, Far);
		if (Enter > Leave) { return -1.f; }
	}
	return static_cast<float>(Enter) * Reach;
}

int32 APestSpot::NearestPlace(const FVector& From, const FVector& Direction) const
{
	int32 Best = 0;
	double BestAway = TNumericLimits<double>::Max();
	for (int32 Place = 0; Place < Places.Num(); ++Place)
	{
		const double Away = FMath::PointDistToLine(PlaceAt(Place).GetLocation(), Direction, From);
		if (Away < BestAway) { BestAway = Away; Best = Place; }
	}
	return Best;
}

float APestSpot::DistanceTo(const FVector& Point) const
{
	const FTransform& Box = Area->GetComponentTransform();
	const FVector Extent = Area->GetUnscaledBoxExtent();
	const FVector Local = Box.InverseTransformPosition(Point);
	const FVector Inside(FMath::Clamp(Local.X, -Extent.X, Extent.X), FMath::Clamp(Local.Y, -Extent.Y, Extent.Y), FMath::Clamp(Local.Z, -Extent.Z, Extent.Z));
	return static_cast<float>(FVector::Dist(Box.TransformPosition(Inside), Point));
}

TMap<EPestSpotKind, TArray<APestSpot*>> APestSpot::Collect(const UWorld* World)
{
	TMap<EPestSpotKind, TArray<APestSpot*>> Out;
	for (TActorIterator<APestSpot> It(World); It; ++It) { Out.FindOrAdd(It->Kind).Add(*It); }
	for (TPair<EPestSpotKind, TArray<APestSpot*>>& Group : Out)
	{
		// Order first. The name settles a tie the same way everywhere, because placed actors share their names.
		Group.Value.Sort([](const APestSpot& A, const APestSpot& B) { return A.Order != B.Order ? A.Order < B.Order : A.GetName() < B.GetName(); });
	}
	int32 Station = 0;
	for (uint8 Kind = 0; Kind <= static_cast<uint8>(EPestSpotKind::Queue); ++Kind)
	{
		TArray<APestSpot*>* Group = Out.Find(static_cast<EPestSpotKind>(Kind));
		if (!Group) { continue; }
		int32 Number = 0;
		for (APestSpot* Spot : *Group) { Spot->Index = Spot->IsStation() ? Station++ : Number++; }
	}
	return Out;
}
