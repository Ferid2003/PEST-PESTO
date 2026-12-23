// A ready-made IPestSwappable for anything built from static meshes: guns, stoves, signs, furniture.
// Add it to the Blueprint and list one data asset per version. Make a child class when a version should also behave differently.
#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Swap/PestSwappable.h"
#include "PestModelVariants.generated.h"

class UMaterialInterface;
class UStaticMesh;

USTRUCT(BlueprintType)
struct FPestModelPart
{
	GENERATED_BODY()

	/** Empty: the mesh from the Blueprint stays. Use the same pivot and size, so animations and collision still fit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") TObjectPtr<UStaticMesh> Mesh;
	/** By slot. Empty: the materials of the mesh. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Pest|Swap") TArray<TObjectPtr<UMaterialInterface>> Materials;
};

/** One version of one model. */
UCLASS(BlueprintType)
class PESTPESTO_API UPestModelVariant : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Swap") FPestVariant Info;
	/** Component name to what it shows. Parts that aren't listed look as the Blueprint made them. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Swap") TMap<FName, FPestModelPart> Parts;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FPestVariantChanged, FName, Variant);

UCLASS(Blueprintable, ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestModelVariants : public UActorComponent, public IPestSwappable
{
	GENERATED_BODY()

public:
	UPestModelVariants();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Swap") FName SwapName;
	/** From the first to the best. The first is the model as the Blueprint made it, so it usually has no parts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Swap") TArray<TObjectPtr<UPestModelVariant>> Variants;

	/** Every machine, after the new look is on. Change behaviour here. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Swap") FPestVariantChanged OnChanged;

	virtual FName GetSwapName_Implementation() const override { return SwapName; }
	virtual TArray<FPestVariant> GetVariants_Implementation() const override;
	virtual FName GetVariant_Implementation() const override { return Current; }
	virtual void SetVariant_Implementation(FName Id) override;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	/** Every machine: puts the current version on. A child class can add to it. */
	virtual void Show();
	const UPestModelVariant* Find(FName Id) const;

private:
	UFUNCTION() void OnRep_Current() { Show(); }

	UPROPERTY(ReplicatedUsing = OnRep_Current) FName Current;
	/** What the Blueprint gave the parts, from before the first swap. */
	UPROPERTY(Transient) TMap<FName, FPestModelPart> Original;
};
