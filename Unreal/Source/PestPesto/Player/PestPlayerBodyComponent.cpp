#include "Player/PestPlayerBodyComponent.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/InputComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/PestEffects.h"
#include "Engine/HitResult.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"
#include "Player/PestInventoryComponent.h"
#include "Player/PestPlayerAnimInstance.h"
#include "Player/PestPlayerHud.h"
#include "Player/PestPlayerLook.h"
#include "Player/PestPlayerMoveComponent.h"
#include "Player/PestPlayerTuning.h"
#include "TimerManager.h"

static const FName PestHandR("HandProp_R"), PestHandL("HandProp_L"), PestBothHands("CarryProp");
static constexpr int32 PestPlateBase = 2;            // plates a player holds without upgrades
static constexpr int32 PestMaxCarryProps = 8;
static constexpr float PestHeldSize = 15.f;          // longest side of a hotbar item in the hand, cm
static constexpr float PestCarrySize = 62.f;

UPestPlayerBodyComponent::UPestPlayerBodyComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	SetIsReplicatedByDefault(true);
	OldBody = {FName("Rig"), FName("BodyMesh")};
}

UPestPlayerBodyComponent* UPestPlayerBodyComponent::Of(const AActor* Player)
{
	return Player ? Player->FindComponentByClass<UPestPlayerBodyComponent>() : nullptr;
}

bool UPestPlayerBodyComponent::IsServer() const { return GetOwner() && GetOwner()->HasAuthority(); }
bool UPestPlayerBodyComponent::IsLocal() const { return Character && Character->IsLocallyControlled(); }

void UPestPlayerBodyComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UPestPlayerBodyComponent, LookCharacter);
	DOREPLIFETIME(UPestPlayerBodyComponent, LookColour);
	DOREPLIFETIME(UPestPlayerBodyComponent, Carry);
	DOREPLIFETIME(UPestPlayerBodyComponent, WorkAction);
	DOREPLIFETIME(UPestPlayerBodyComponent, Gesture);
}

void UPestPlayerBodyComponent::BeginPlay()
{
	Super::BeginPlay();
	Character = Cast<ACharacter>(GetOwner());
	if (!Character)
	{
		UE_LOG(LogPest, Error, TEXT("%s only works on a Character."), *GetPathName());
		SetComponentTickEnabled(false);
		return;
	}
	for (UActorComponent* Part : Character->GetComponents())
	{
		USceneComponent* Scene = Cast<USceneComponent>(Part);
		// "hidden in game" survives the old view toggle, which only changes visibility
		if (Scene && Scene != Character->GetMesh() && OldBody.Contains(Scene->GetFName())) Scene->SetHiddenInGame(true, true);
	}

	USkeletalMeshComponent* Body = Character->GetMesh();
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	Body->SetRelativeLocationAndRotation(FVector(0, 0, -Character->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()), FRotator(0, -90, 0));
	Character->CacheInitialMeshOffset(Body->GetRelativeLocation(), Body->GetRelativeRotation());

	HeadMesh = NewObject<USkeletalMeshComponent>(Character, TEXT("PestHead"));
	HeadMesh->SetupAttachment(Body);
	HeadMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HeadMesh->RegisterComponent();
	HeadMesh->SetLeaderPoseComponent(Body);
	Held = NewProp(PestHandR);
	ToolR = NewProp(PestHandR);
	ToolL = NewProp(PestHandL);

	if (IsServer()) PickLook();
	OnRep_Look();
	OnRep_Carry();
	OnRep_Work();
	if (!Looks.IsEmpty()) UPestSwap::Register(this);      // a saved choice replaces what PickLook found
}

void UPestPlayerBodyComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Hud) Hud->Close();
	Hud.Reset();
	if (UWorld* World = GetWorld()) World->GetTimerManager().ClearTimer(ClapTimer);
	Super::EndPlay(Reason);
}

// ---------------------------------------------------------------- look

UPestPlayerLook* UPestPlayerBodyComponent::GetLook() const
{
	return Looks.IsEmpty() ? nullptr : Looks[LookCharacter % Looks.Num()].Get();
}

/** Server, until the player has chosen: the first colour nobody wears, and the character fewer players use. */
void UPestPlayerBodyComponent::PickLook()
{
	TSet<uint8> Worn;
	TArray<int32> Users;
	Users.SetNumZeroed(FMath::Max(Looks.Num(), 1));
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It)
	{
		const UPestPlayerBodyComponent* Other = Of(*It);
		if (!Other || Other == this || !Other->Character) continue;
		Worn.Add(Other->LookColour);
		++Users[Other->LookCharacter % Users.Num()];
	}
	const int32 Colours = FPestPlayerTuning::Get().Colours.Num();
	for (int32 I = 0; I < Colours; ++I) if (!Worn.Contains(static_cast<uint8>(I))) { LookColour = static_cast<uint8>(I); break; }
	for (int32 I = 1; I < Users.Num(); ++I) if (Users[I] < Users[LookCharacter]) LookCharacter = static_cast<uint8>(I);
}

/** Goes into the save, so it uses the names of the asset (DA_Player_Marco) and of the colour in player.json. */
FName UPestPlayerBodyComponent::OutfitId(int32 InCharacter, int32 InColour) const
{
	const TArray<FPestPlayerColour>& Colours = FPestPlayerTuning::Get().Colours;
	if (Looks.IsEmpty() || Colours.IsEmpty()) return NAME_None;
	const UPestPlayerLook* Look = Looks[InCharacter % Looks.Num()];
	if (!Look) return NAME_None;
	FString Who = Look->GetName();
	Who.RemoveFromStart(TEXT("DA_Player_"));
	return FName(Who + TEXT("_") + Colours[InColour % Colours.Num()].Name.ToString());
}

TArray<FPestVariant> UPestPlayerBodyComponent::GetVariants_Implementation() const
{
	TArray<FPestVariant> Out;
	const TArray<FPestPlayerColour>& Colours = FPestPlayerTuning::Get().Colours;
	for (int32 Who = 0; Who < Looks.Num(); ++Who)
		for (int32 Colour = 0; Looks[Who] && Colour < Colours.Num(); ++Colour)
		{
			FPestVariant& V = Out.AddDefaulted_GetRef();
			V.Id = OutfitId(Who, Colour);
			V.Name = FText::Format(NSLOCTEXT("Pest", "Outfit", "{0}, {1}"), Looks[Who]->DisplayName, FText::FromName(Colours[Colour].Name));
		}
	return Out;
}

void UPestPlayerBodyComponent::SetVariant_Implementation(FName Id)
{
	if (!IsServer()) return;
	const int32 Colours = FPestPlayerTuning::Get().Colours.Num();
	for (int32 I = 0; I < Looks.Num() * Colours; ++I)
	{
		if (OutfitId(I / Colours, I % Colours) != Id) continue;
		LookCharacter = static_cast<uint8>(I / Colours);
		LookColour = static_cast<uint8>(I % Colours);
		OnRep_Look();
		return;
	}
}

void UPestPlayerBodyComponent::SetLook(int32 NewCharacter, int32 Colour)
{
	if (NewCharacter >= 0 && Colour >= 0) UPestSwap::Choose(this, OutfitId(NewCharacter, Colour), GetOwner());
}

void UPestPlayerBodyComponent::OnRep_Look()
{
	const UPestPlayerLook* Look = GetLook();
	if (!Character || !HeadMesh || !Look || !Look->Body) return;
	USkeletalMeshComponent* Body = Character->GetMesh();
	if (Body->GetSkeletalMeshAsset() != Look->Body)
	{
		Body->SetSkeletalMeshAsset(Look->Body);
		Body->SetAnimInstanceClass(UPestPlayerAnimInstance::StaticClass());
		Body->SetRelativeScale3D(FVector(Look->Scale));
		HeadMesh->SetSkeletalMeshAsset(Look->Head);
		HeadMesh->SetLeaderPoseComponent(Body, true);
	}
	const TArray<FPestPlayerColour>& Colours = FPestPlayerTuning::Get().Colours;
	const FPestPlayerColour& Colour = Colours[LookColour % Colours.Num()];
	for (USkeletalMeshComponent* Part : {Body, HeadMesh.Get()})
	{
		const TArray<FName> Slots = Part->GetMaterialSlotNames();
		for (int32 I = 0; I < Slots.Num(); ++I)
		{
			const FString Slot = Slots[I].ToString();
			const bool bApron = Slot.Contains(TEXT("Apron"));
			if (!bApron && !Slot.Contains(TEXT("Scarf"))) continue;
			UMaterialInstanceDynamic* Paint = Cast<UMaterialInstanceDynamic>(Part->GetMaterial(I));
			if (!Paint) Paint = Part->CreateDynamicMaterialInstance(I);
			if (Paint) Paint->SetVectorParameterValue(TEXT("Tint"), bApron ? Colour.Apron : Colour.Scarf);
		}
	}
}

// ---------------------------------------------------------------- things in the hands

UStaticMeshComponent* UPestPlayerBodyComponent::NewProp(FName Bone)
{
	UStaticMeshComponent* Prop = NewObject<UStaticMeshComponent>(Character);
	Prop->SetupAttachment(Character->GetMesh(), Bone);
	Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Prop->SetCanEverAffectNavigation(false);
	Prop->RegisterComponent();
	return Prop;
}

/** Shows a mesh upright on its bone. MaxSize shrinks big ones; 0 keeps the size. */
void UPestPlayerBodyComponent::ShowProp(UStaticMeshComponent* Prop, UStaticMesh* Mesh, float MaxSize, const FTransform& Offset) const
{
	if (!Prop) return;
	Prop->SetStaticMesh(Mesh);
	Prop->SetVisibility(Mesh != nullptr);
	if (!Mesh) return;
	const double Longest = Mesh->GetBounds().BoxExtent.GetMax() * 2.0;
	const double Scale = MaxSize > 0.f ? FMath::Min(1.0, MaxSize / FMath::Max(Longest, 1.0)) : 1.0;
	const FTransform Upright(FQuat::FindBetweenNormals(FVector::UpVector, PropUp.GetSafeNormal()), FVector::ZeroVector, FVector(Scale));
	Prop->SetRelativeTransform(Offset * Upright);
}

void UPestPlayerBodyComponent::SetHandProp(UStaticMesh* Mesh, bool bLeft, const FTransform& Offset)
{
	ShowProp(bLeft ? ToolL : ToolR, Mesh, 0.f, Offset);
}

bool UPestPlayerBodyComponent::HasHandProp() const
{
	return (ToolR && ToolR->GetStaticMesh()) || (ToolL && ToolL->GetStaticMesh());
}

/** What the right hand holds: the consumable in use, or else the hotbar item, unless the hands are busy. */
void UPestPlayerBodyComponent::ShowHeld()
{
	const UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	const bool bBusy = IsCarrying() || !WorkAction.IsNone() || HasHandProp();
	const int32 Item = !Bag || bBusy ? -1 : Playing.Item >= 0 && ItemLeft > 0.f ? Playing.Item : Bag->GetShownItem();
	if (Item == ShownItem) return;
	ShownItem = Item;
	ShowProp(Held, Item >= 0 ? Bag->MeshOf(Item) : nullptr, PestHeldSize);
}

int32 UPestPlayerBodyComponent::GetPlateLimit() const
{
	return PestPlateBase + FMath::RoundToInt(UPestEffects::StatAdd(this, "Player.PlateCarry", GetOwner()));
}

void UPestPlayerBodyComponent::SetCarry(const FPestCarry& NewCarry)
{
	if (!IsServer()) return;
	EndUse();
	Carry = NewCarry;
	if (Carry.Style == EPestCarryStyle::None || Carry.Count <= 0) Carry = FPestCarry();
	if (UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner())) Bag->Refresh();
	OnRep_Carry();
}

void UPestPlayerBodyComponent::ClearCarry()
{
	SetCarry(FPestCarry());
}

void UPestPlayerBodyComponent::OnRep_Carry()
{
	if (!Character) return;
	const int32 Num = IsCarrying() && Carry.Mesh ? FMath::Min(Carry.Count, PestMaxCarryProps) : 0;
	while (CarryProps.Num() < Num) CarryProps.Add(NewProp(PestBothHands));
	const FVector Size = Num > 0 ? Carry.Mesh->GetBounds().BoxExtent * 2.0 : FVector::ZeroVector;
	for (int32 I = 0; I < CarryProps.Num(); ++I)
	{
		FTransform At;
		if (Carry.Style == EPestCarryStyle::Plates) At.SetLocation(FVector((I % 2 ? 1 : -1) * (Num > 1 ? 12.0 : 0.0), 0, (I / 2) * (Size.Z + 1.0)));
		else if (Carry.Style == EPestCarryStyle::Tray && Num > 1) At.SetLocation(FVector(11, 0, 0).RotateAngleAxis(360.0 * I / Num, FVector::UpVector));
		else At.SetLocation(FVector(0, 0, I * Size.Z * 0.9));
		ShowProp(CarryProps[I], I < Num ? Carry.Mesh.Get() : nullptr, Carry.Style == EPestCarryStyle::Tray ? 20.f : PestCarrySize, At);
	}
	OnCarryChanged.Broadcast(Carry);
}

void UPestPlayerBodyComponent::SetWorkAction(FName Work)
{
	if (!IsServer() || Work == WorkAction) return;
	if (!Work.IsNone()) EndUse();
	WorkAction = Work;
	OnRep_Work();
}

void UPestPlayerBodyComponent::OnRep_Work()
{
	OnWorkChanged.Broadcast(WorkAction);
}

// ---------------------------------------------------------------- gestures

void UPestPlayerBodyComponent::StartGesture(FName Name, float Seconds, int32 Item)
{
	Playing.Name = Name;
	Playing.Seconds = Seconds;
	Playing.Item = Item;
	ItemLeft = Seconds;
	++Playing.Serial;
}

/** Server: shows a gesture to everyone. None stops the current one. */
void UPestPlayerBodyComponent::Share(FName Name, float Seconds, bool bFromOwner, int32 Item)
{
	Gesture.Name = Name;
	Gesture.Seconds = Seconds;
	Gesture.Item = Item;
	Gesture.bFromOwner = bFromOwner;
	++Gesture.Serial;
	if (!(bFromOwner && IsLocal())) StartGesture(Name, Seconds, Item);
}

void UPestPlayerBodyComponent::OnRep_Gesture()
{
	if (GetOwner()->GetGameTimeSinceCreation() < 1.f) return;      // an old gesture, sent because this player just joined
	if (!(Gesture.bFromOwner && IsLocal())) StartGesture(Gesture.Name, Gesture.Seconds, Gesture.Item);
}

void UPestPlayerBodyComponent::PlayGesture(FName Name)
{
	if (IsLocal()) StartGesture(Name, 0.f);
	if (IsServer()) Share(Name, 0.f, IsLocal());
	else if (IsLocal()) ServerGesture(Name);
}

void UPestPlayerBodyComponent::ServerGesture_Implementation(FName Name)
{
	if (Name == FName("Wave") || Name == FName("Cheer") || Name == FName("Interact")) Share(Name, 0.f, true);
}

bool UPestPlayerBodyComponent::CanClapWith(const AActor* Other) const
{
	const UPestPlayerBodyComponent* Theirs = Of(Other);
	if (!Theirs || Theirs == this || !Character || !Theirs->Character) return false;
	const auto Free = [](const UPestPlayerBodyComponent& B) { return !B.IsCarrying() && !B.IsUsing() && B.WorkAction.IsNone() && B.ClapWait <= 0.f; };
	if (!Free(*this) || !Free(*Theirs)) return false;
	const FVector Way = Other->GetActorLocation() - Character->GetActorLocation();
	if (Way.Size() > FPestPlayerTuning::Get().HighFiveReach) return false;
	const FVector Flat = Way.GetSafeNormal2D();
	if ((Character->GetActorForwardVector() | Flat) < 0.6 || (Other->GetActorForwardVector() | Flat) > -0.5) return false;
	return UPestEffects::HasFlag(this, "Player.HighFive", Character) || UPestEffects::HasFlag(this, "Player.HighFive", Other);
}

AActor* UPestPlayerBodyComponent::FindHighFive() const
{
	if (!Character) return nullptr;
	for (TActorIterator<ACharacter> It(GetWorld()); It; ++It) if (CanClapWith(*It)) return *It;
	return nullptr;
}

void UPestPlayerBodyComponent::HighFive()
{
	if (AActor* Partner = FindHighFive()) ServerHighFive(Partner);
}

void UPestPlayerBodyComponent::ServerHighFive_Implementation(AActor* Partner)
{
	if (!CanClapWith(Partner)) return;
	const FPestPlayerTuning& T = FPestPlayerTuning::Get();
	UPestPlayerBodyComponent* Theirs = Of(Partner);
	ClapWait = Theirs->ClapWait = T.HighFiveCooldown;
	Share("HighFive", 0.f, false);
	Theirs->Share("HighFive", 0.f, false);
	GetWorld()->GetTimerManager().SetTimer(ClapTimer, FTimerDelegate::CreateUObject(this, &UPestPlayerBodyComponent::Clap, TWeakObjectPtr<AActor>(Partner)),
		FMath::Max(T.HighFiveClapAt, 0.01f), false);
}

void UPestPlayerBodyComponent::Clap(TWeakObjectPtr<AActor> Partner)
{
	if (Partner.IsValid() && GetOwner() && Partner->GetDistanceTo(GetOwner()) < FPestPlayerTuning::Get().HighFiveReach * 1.6f)
		UPestEffects::NotifyHighFive(GetOwner(), Partner.Get());
}

// ---------------------------------------------------------------- consumables

bool UPestPlayerBodyComponent::CanUse(int32 Slot, int32& Item) const
{
	const UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	if (!Bag || !Character || IsUsing() || IsCarrying() || !WorkAction.IsNone()) return false;
	if (!Bag->QuickItem.IsValidIndex(Slot) || !Bag->QuickCount.IsValidIndex(Slot) || Bag->QuickCount[Slot] <= 0) return false;
	Item = Bag->QuickItem[Slot];
	return Item >= 0;
}

/** Runs on the owning client for the ring and the animation, and on the server for real. */
void UPestPlayerBodyComponent::BeginUse(int32 Slot, int32 Item)
{
	FName Style;
	float Seconds = 0.f;
	UPestInventoryComponent::Of(GetOwner())->UseInfo(Item, Style, Seconds);
	UseSlot = Slot;
	UseItem = Item;
	UseTotal = UseLeft = Seconds / FMath::Max(UPestEffects::StatMult(this, "Player.InteractSpeed", GetOwner()), 0.1f);
	const FName Clip(TEXT("Use_") + Style.ToString());
	if (IsLocal()) StartGesture(Clip, UseTotal, Item);
	if (IsServer()) Share(Clip, UseTotal, true, Item);
	if (UPestPlayerMoveComponent* Move = UPestPlayerMoveComponent::Of(GetOwner())) Move->SetSprint(false);
}

void UPestPlayerBodyComponent::UseQuickSlot(int32 Slot)
{
	int32 Item = -1;
	if (!IsLocal() || !CanUse(Slot, Item)) return;
	BeginUse(Slot, Item);
	if (!IsServer()) ServerUse(Slot);
}

void UPestPlayerBodyComponent::ServerUse_Implementation(int32 Slot)
{
	int32 Item = -1;
	if (CanUse(Slot, Item)) BeginUse(Slot, Item);
	else ClientUseEnded();
}

void UPestPlayerBodyComponent::CancelUse()
{
	if (!IsUsing()) return;
	if (IsServer()) EndUse();
	else
	{
		UseSlot = -1;
		StartGesture(NAME_None, 0.f);
		ServerCancelUse();
	}
}

void UPestPlayerBodyComponent::ServerCancelUse_Implementation()
{
	EndUse();
}

/** Server: stops without spending the item. */
void UPestPlayerBodyComponent::EndUse()
{
	if (!IsUsing()) return;
	UseSlot = -1;
	Share(NAME_None, 0.f, false);
	if (!IsLocal()) ClientUseEnded();
}

void UPestPlayerBodyComponent::ClientUseEnded_Implementation()
{
	UseSlot = -1;
}

/** Server: the animation is over, so the item takes effect. */
void UPestPlayerBodyComponent::FinishUse()
{
	const int32 Slot = UseSlot, Item = UseItem;
	UseSlot = -1;
	if (!IsLocal()) ClientUseEnded();
	UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	if (!Bag || !Bag->QuickItem.IsValidIndex(Slot) || Bag->QuickItem[Slot] != Item || Bag->QuickCount[Slot] <= 0) return;

	FName Style;
	float Seconds = 0.f;
	Bag->UseInfo(Item, Style, Seconds);
	FVector Where = GetOwner()->GetActorLocation();
	AActor* Target = nullptr;
	if (Style == FName("Throw") || Style == FName("Place"))
	{
		const FPestPlayerTuning& T = FPestPlayerTuning::Get();
		const FVector Eyes = Character->GetPawnViewLocation();
		const FVector End = Eyes + Character->GetBaseAimRotation().Vector() * (Style == FName("Throw") ? T.ThrowReach : T.PlaceReach);
		FCollisionQueryParams Skip(SCENE_QUERY_STAT(PestUse), false, GetOwner());
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, Eyes, End, ECC_Visibility, Skip))
		{
			Hit.ImpactPoint = End;      // over open ground: straight down from there
			GetWorld()->LineTraceSingleByChannel(Hit, End, End - FVector(0, 0, 3000), ECC_Visibility, Skip);
		}
		Where = Hit.bBlockingHit ? FVector(Hit.ImpactPoint) : End;
		Target = Hit.GetActor();
	}
	if (UPestEffects::UseConsumable(this, Bag->EffectOf(Item), GetOwner(), Where, Target)) Bag->ConsumeQuick(Slot, Item);
}

// ---------------------------------------------------------------- every frame

void UPestPlayerBodyComponent::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick)
{
	Super::TickComponent(Dt, Type, Tick);
	if (!Character) return;
	ClapWait = FMath::Max(ClapWait - Dt, 0.f);
	ItemLeft = FMath::Max(ItemLeft - Dt, 0.f);
	ShowHeld();
	UpdateFace(Dt);

	if (IsUsing())
	{
		const UPestPlayerMoveComponent* Move = UPestPlayerMoveComponent::Of(GetOwner());
		if ((IsServer() || IsLocal()) && Move && (Move->IsSprinting() || Move->IsJumping())) CancelUse();
		else
		{
			UseLeft = FMath::Max(UseLeft - Dt, 0.f);
			if (UseLeft <= 0.f && IsServer()) FinishUse();
		}
	}

	// body size from upgrades and consumables; the camera is part of the actor, so it follows
	StatTimer -= Dt;
	if (StatTimer <= 0.f)
	{
		StatTimer = 0.25f;
		const double Size = FMath::Clamp(UPestEffects::StatMult(this, "Player.Scale", GetOwner()), 0.5f, 1.5f);
		if (!FMath::IsNearlyEqual(GetOwner()->GetActorScale3D().Z, Size, 0.001))
		{
			const double Grow = (Size - GetOwner()->GetActorScale3D().Z) * Character->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
			GetOwner()->SetActorScale3D(FVector(Size));
			if (IsServer() || IsLocal()) GetOwner()->AddActorWorldOffset(FVector(0, 0, Grow));      // keep the feet on the ground
		}
	}

	APlayerController* PC = IsLocal() ? Cast<APlayerController>(Character->GetController()) : nullptr;
	UpdateView(PC);
	if (!PC) return;
	BindKeys(PC);
	if (!Hud) Hud = SPestPlayerHud::Open(PC, this);
}

/** First person leaves out the head, but keeps its shadow. */
void UPestPlayerBodyComponent::UpdateView(const APlayerController* PC)
{
	bool bFirst = false;
	if (PC && PC->PlayerCameraManager)
	{
		const FVector Eyes = Character->GetActorLocation() + FVector(0, 0, Character->BaseEyeHeight);
		bFirst = FVector::Dist(PC->PlayerCameraManager->GetCameraLocation(), Eyes) < 70.0;
	}
	if (bFirst == bFirstPerson && HeadMesh->bCastHiddenShadow) return;
	bFirstPerson = bFirst;
	HeadMesh->SetCastHiddenShadow(true);
	HeadMesh->SetOwnerNoSee(bFirst);
}

void UPestPlayerBodyComponent::UpdateFace(float Dt)
{
	if (!HeadMesh || !HeadMesh->GetSkeletalMeshAsset()) return;
	Blink -= Dt;
	if (Blink < -0.16f) Blink = FMath::FRandRange(2.f, 5.5f);
	const auto Ease = [this, Dt](FName Shape, float Goal, float Speed) { HeadMesh->SetMorphTarget(Shape, FMath::FInterpTo(HeadMesh->GetMorphTarget(Shape), Goal, Dt, Speed)); };
	HeadMesh->SetMorphTarget(TEXT("Blink"), Blink < 0.f ? 1.f - FMath::Abs(Blink + 0.08f) / 0.08f : 0.f);
	static const TSet<FName> Heavy{"Hoe", "Shovel", "Scythe", "Pump", "Knead", "Grind"};
	static const TSet<FName> Happy{"HighFive", "Cheer", "Wave"};
	Ease(TEXT("Strain"), Heavy.Contains(WorkAction) ? 0.8f : 0.f, 4.f);
	Ease(TEXT("Smile"), Happy.Contains(Playing.Name) || WorkAction == FName("Pet") ? 1.f : 0.f, 5.f);
}

// ---------------------------------------------------------------- keys

void UPestPlayerBodyComponent::BindKeys(APlayerController* PC)
{
	UInputComponent* Input = Character->InputComponent;
	if (!Input || BoundTo == Input) return;
	BoundTo = Input;
	static const FKey Slots[] = {EKeys::Z, EKeys::X, EKeys::C, EKeys::G, EKeys::T, EKeys::Y};
	for (int32 I = 0; I < UE_ARRAY_COUNT(Slots); ++I)
	{
		FInputKeyBinding Key(FInputChord(Slots[I]), IE_Pressed);
		Key.bConsumeInput = false;
		Key.KeyDelegate.GetDelegateForManualSet().BindUObject(this, &UPestPlayerBodyComponent::PressUse, I);
		Input->KeyBindings.Add(MoveTemp(Key));
	}
	Input->BindKey(EKeys::E, IE_Pressed, this, &UPestPlayerBodyComponent::PressHighFive).bConsumeInput = false;
	Input->BindKey(EKeys::H, IE_Pressed, this, &UPestPlayerBodyComponent::PressWave).bConsumeInput = false;
	Input->BindKey(EKeys::N, IE_Pressed, this, &UPestPlayerBodyComponent::PressDrop).bConsumeInput = false;
	if (UPestPlayerMoveComponent* Move = UPestPlayerMoveComponent::Of(GetOwner())) Move->BindKeys(*Input);
}

static bool PestInMenu(const ACharacter* Character)
{
	const APlayerController* PC = Character ? Cast<APlayerController>(Character->GetController()) : nullptr;
	return !PC || PC->bShowMouseCursor;
}

void UPestPlayerBodyComponent::PressUse(int32 Slot) { if (!PestInMenu(Character)) UseQuickSlot(Slot); }
void UPestPlayerBodyComponent::PressHighFive() { if (!PestInMenu(Character)) HighFive(); }
void UPestPlayerBodyComponent::PressWave() { if (!PestInMenu(Character)) PlayGesture("Wave"); }

void UPestPlayerBodyComponent::PressDrop()
{
	// also with the backpack open, for the stack on the mouse
	UPestInventoryComponent* Bag = UPestInventoryComponent::Of(GetOwner());
	if (Bag && (!PestInMenu(Character) || Bag->CursorCount > 0)) Bag->RequestDrop();
}
