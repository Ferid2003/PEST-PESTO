// A place in the restaurant that means something: a station, a table, the pass, the menu board, the way in.
// It draws nothing itself. The room's own meshes stay where they are and a spot goes over them.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PestSpot.generated.h"

class UArrowComponent;
class UBoxComponent;

/** The first nine are the cooking stations, in the order of pr::StationKind. */
UENUM(BlueprintType)
enum class EPestSpot : uint8
{
	Board, Mortar, Bench, Dairy, Stove, Oven, Plating, Bar, Sink,
	Table, Pass, MenuBoard, Pantry, Sign,
	/** Places run from the lane to just inside the door. Guests walk them in order. */
	Entrance,
	/** One place per waiting group. */
	Queue
};

UCLASS()
class PESTPESTO_API APestSpot : public AActor
{
	GENERATED_BODY()

public:
	APestSpot();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant") EPestSpot Kind = EPestSpot::Board;

	/** Table 1 is order 0. Stations of one kind are counted the same way. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant") int32 Order = 0;

	/** Pans on a stove, decks in an oven, seats at a table, plates on the pass, points on a path. Relative to this actor.
	 *  A seat is where the guest's feet are when seated, facing +X. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant", meta = (MakeEditWidget)) TArray<FTransform> Places;

	/** Tables only: where each seat's plate stands. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant", meta = (MakeEditWidget)) TArray<FTransform> Plates;

	/** Tables only: the way here from the end of the entrance path. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant", meta = (MakeEditWidget)) TArray<FVector> Route;

	/** Tables only: where a guest stands before sitting down, one per seat. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant", meta = (MakeEditWidget)) TArray<FVector> Approach;

	/** Stations only: how many places work before any upgrade. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant", meta = (ClampMin = 1)) int32 BaseSlots = 1;

	/** Tables only: in use from the first day. The others open with Dining.Tables. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Restaurant") bool bFromStart = true;

	/** What the player has to look at. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Restaurant") TObjectPtr<UBoxComponent> Area;

	/** Number among the spots of its group, which is the station, table or path number in the rules. Set when the game starts. */
	int32 Index = -1;

	bool IsStation() const { return Kind <= EPestSpot::Sink; }

	/** World place, or the actor itself when there are fewer places. */
	FTransform PlaceAt(int32 Place) const;
	FTransform PlateAt(int32 Seat) const;
	FVector ApproachAt(int32 Seat) const;

	/** Distance along the ray to the area, or below 0 when it misses. */
	float Hit(const FVector& From, const FVector& Direction, float Reach) const;
	/** The place closest to the ray. */
	int32 NearestPlace(const FVector& From, const FVector& Direction) const;
	/** From a point to the closest side of the area. */
	float DistanceTo(const FVector& Point) const;

	/** All spots of this level, grouped by kind and sorted, the same on every machine. Fills in Index. */
	static TMap<EPestSpot, TArray<APestSpot*>> Collect(const UWorld* World);
};
