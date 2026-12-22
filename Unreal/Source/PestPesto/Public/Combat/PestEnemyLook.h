// What one kind of enemy looks like: skeletal mesh, clips and the facts about its skeleton.
// One data asset per kind, filled by Content/Python/import_enemy_rigs.py.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "PestEnemyLook.generated.h"

class UAnimSequence;
class USkeletalMesh;

/** A spot that takes extra damage. It follows its bone. */
USTRUCT(BlueprintType)
struct FPestWeakSpot
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") FName Bone;
	/** Centimetres from the feet in the bind pose: X forward, Y right, Z up. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") FVector Centre = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") float Radius = 15.f;
};

/** Three bones that keep one foot on the ground. */
USTRUCT(BlueprintType)
struct FPestLeg
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") FName Upper;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") FName Lower;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") FName Foot;
};

UCLASS(BlueprintType)
class PESTPESTO_API UPestEnemyLook : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") TObjectPtr<USkeletalMesh> Mesh;
	/** Clip name without prefix, such as Walk, Bite or Death. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	/** Ground speed in cm/s at which each looping clip was made, so no foot slides. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") TMap<FName, float> ClipSpeeds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") TArray<FPestLeg> Legs;
	/** Bones that turn towards the player, from the chest to the head. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") TArray<FName> LookBones;
	/** Body bone every leg hangs from. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") FName Pelvis = TEXT("pelvis");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") TArray<FPestWeakSpot> WeakSpots;
	/** Where spit leaves the body. Same space as the weak spots. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") FPestWeakSpot Muzzle;
	/** Four-legged bodies tilt with the slope. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest") bool bTilts = true;

	UAnimSequence* Clip(FName Name) const;
	float ClipSpeed(FName Name) const;
};
