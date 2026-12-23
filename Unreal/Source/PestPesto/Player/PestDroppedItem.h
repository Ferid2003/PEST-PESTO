// A stack lying on the ground. Any player who walks over it picks it up.
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "PestDroppedItem.generated.h"

class USphereComponent;
class UStaticMesh;
class UStaticMeshComponent;

UCLASS()
class PESTPESTO_API APestDroppedItem : public AActor
{
	GENERATED_BODY()

public:
	APestDroppedItem();

	/** Server: drops a stack in front of a player. */
	static APestDroppedItem* Drop(AActor& From, int32 Item, int32 Count, int32 Grade, UStaticMesh* Mesh);

	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UFUNCTION() void OnTouched(UPrimitiveComponent* Mine, AActor* Other, UPrimitiveComponent* Theirs, int32 Body, bool bSweep, const FHitResult& Hit);
	UFUNCTION() void OnRep_Mesh();
	void TryGive(AActor* Player);

	UPROPERTY(VisibleAnywhere, Category = "Pest") TObjectPtr<USphereComponent> Touch;
	UPROPERTY(VisibleAnywhere, Category = "Pest") TObjectPtr<UStaticMeshComponent> Visual;
	UPROPERTY(ReplicatedUsing = OnRep_Mesh) TObjectPtr<UStaticMesh> Mesh;
	UPROPERTY(Replicated) int32 Item = -1;
	int32 Count = 0;
	int32 Grade = 0;
	/** Nobody can take it for a moment, so it doesn't jump straight back into a full backpack. */
	float Wait = 1.f;
	float Retry = 0.f;
};
