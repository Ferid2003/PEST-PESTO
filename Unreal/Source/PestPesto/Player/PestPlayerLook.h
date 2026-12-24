// One playable character: its meshes and animations. import_player.py makes one asset per character.
#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "PestPlayerLook.generated.h"

class UAnimSequence;
class USkeletalMesh;

UCLASS(BlueprintType)
class PESTPESTO_API UPestPlayerLook : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") FText DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<USkeletalMesh> Body;
	/** Head, hair and hat on the same skeleton, so that the owner's own camera can leave them out. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<USkeletalMesh> Head;
	/** Idle, Walk_F, Chop and so on. Clip names are the ones in Art/Blender/Characters/Player/Source/clips.py. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TMap<FName, TObjectPtr<UAnimSequence>> Clips;
	/** cm per second at which the feet of the walking clips don't slide. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TMap<FName, float> ClipSpeed;
	/** Scales the body to the height the game needs. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") float Scale = 1.f;

	UAnimSequence* Clip(FName Name) const
	{
		const TObjectPtr<UAnimSequence>* Found = Clips.Find(Name);
		return Found ? Found->Get() : nullptr;
	}
};
