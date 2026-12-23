#include "Swap/PestModelVariants.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"

UPestModelVariants::UPestModelVariants()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

void UPestModelVariants::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UPestModelVariants, Current);
}

void UPestModelVariants::BeginPlay()
{
	Super::BeginPlay();
	if (GetOwner()->HasAuthority() && Current.IsNone() && Variants.Num() > 0 && Variants[0]) Current = Variants[0]->Info.Id;
	Show();
	UPestSwap::Register(this);
}

const UPestModelVariant* UPestModelVariants::Find(FName Id) const
{
	for (const UPestModelVariant* V : Variants) if (V && V->Info.Id == Id) return V;
	return nullptr;
}

TArray<FPestVariant> UPestModelVariants::GetVariants_Implementation() const
{
	TArray<FPestVariant> Out;
	for (const UPestModelVariant* V : Variants) if (V) Out.Add(V->Info);
	return Out;
}

void UPestModelVariants::SetVariant_Implementation(FName Id)
{
	if (!GetOwner()->HasAuthority() || Id == Current || !Find(Id)) return;
	Current = Id;
	GetOwner()->ForceNetUpdate();
	Show();
}

void UPestModelVariants::Show()
{
	const UPestModelVariant* Now = Find(Current);
	if (!Now) return;
	TArray<UStaticMeshComponent*> Models;
	GetOwner()->GetComponents(Models);
	TSet<FName> Names;
	for (const UPestModelVariant* V : Variants) if (V) for (const auto& Part : V->Parts) Names.Add(Part.Key);
	for (const FName Name : Names)
	{
		UStaticMeshComponent* const* Found = Models.FindByPredicate([Name](const UStaticMeshComponent* M) { return M->GetFName() == Name; });
		if (!Found) { UE_LOG(LogPest, Warning, TEXT("%s has no static mesh component %s"), *GetOwner()->GetName(), *Name.ToString()); continue; }
		UStaticMeshComponent* Model = *Found;
		if (!Original.Contains(Name))
		{
			FPestModelPart Made;
			Made.Mesh = Model->GetStaticMesh();
			Made.Materials = Model->OverrideMaterials;
			Original.Add(Name, Made);
		}
		const FPestModelPart& First = Original[Name];
		const FPestModelPart* New = Now->Parts.Find(Name);
		UStaticMesh* Mesh = New && New->Mesh ? New->Mesh.Get() : First.Mesh.Get();
		const TArray<TObjectPtr<UMaterialInterface>>& Materials = New ? New->Materials : First.Materials;
		Model->EmptyOverrideMaterials();      // they belong to the version before
		Model->SetStaticMesh(Mesh);
		for (int32 I = 0; I < Materials.Num(); ++I) if (Materials[I]) Model->SetMaterial(I, Materials[I]);
	}
	OnChanged.Broadcast(Current);
}
