// The body other players see: who you are, what you carry, what your hands do. The server decides, everyone animates.
// Add it to BP_Farmer. It uses the character's own Mesh, so walking and turning follow the network movement.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Swap/PestSwappable.h"
#include "PestPlayerBodyComponent.generated.h"

class ACharacter;
class APlayerController;
class SPestPlayerHud;
class UInputComponent;
class UPestInventoryComponent;
class UPestPlayerLook;
class UPestPlayerMoveComponent;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

UENUM(BlueprintType)
enum class EPestCarryStyle : uint8 { None, Plates, Tray, Crate, Tub };

/** Something held in both hands, apart from the backpack. */
USTRUCT(BlueprintType)
struct FPestCarry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite, Category = "Pest|Body") FName ItemId;
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Body") TObjectPtr<UStaticMesh> Mesh = nullptr;
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Body") int32 Count = 0;
	/** 0 Plain, 1 Fine, 2 Superb. */
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Body") int32 Grade = 0;
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Body") EPestCarryStyle Style = EPestCarryStyle::None;
};

/** A gesture that plays once. Serial changes each time, so the same gesture can play twice in a row. */
USTRUCT()
struct FPestGesture
{
	GENERATED_BODY()

	UPROPERTY() FName Name;
	/** How long it should take. 0 = as long as the clip. */
	UPROPERTY() float Seconds = 0.f;
	/** The consumable in the hand, or -1. */
	UPROPERTY() int32 Item = -1;
	UPROPERTY() uint8 Serial = 0;
	/** The owner started it and already sees it. */
	UPROPERTY() bool bFromOwner = false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FPestCarryChanged, const FPestCarry&, Carry);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FPestWorkChanged, FName, Work);

UCLASS(Blueprintable, ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestPlayerBodyComponent : public UActorComponent, public IPestSwappable
{
	GENERATED_BODY()

public:
	UPestPlayerBodyComponent();

	static UPestPlayerBodyComponent* Of(const AActor* Player);

	/** The playable characters. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Body") TArray<TObjectPtr<UPestPlayerLook>> Looks;
	/** Components of the old draft body to hide. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Body") TArray<FName> OldBody;
	/** Which way "up" is on the hand and carry bones. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Pest|Body") FVector PropUp = FVector(0, -1, 0);

	// ---- work
	/** Server: the loop the hands play: Chop, Grind, Knead, Stir, Flip, Pour, Plate, Wash, Mop, Write, Hoe, Water, Plant, Harvest,
	 *  Pet, Scythe, Shovel, Weed, Tend, Pump, Spread. None stops. An unknown name plays Stir. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Body") void SetWorkAction(FName Work);
	UFUNCTION(BlueprintPure, Category = "Pest|Body") FName GetWorkAction() const { return WorkAction; }
	UPROPERTY(BlueprintAssignable, Category = "Pest|Body") FPestWorkChanged OnWorkChanged;

	/** Every machine: shows a tool in a hand. Call it from OnWorkChanged or an OnRep. Null puts it away. The mesh's origin is the grip, the working end points to -Z and the face (blade edge, spout) to +X; the clips turn the hand bone to match. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Body", meta = (AutoCreateRefTerm = "Offset")) void SetHandProp(UStaticMesh* Mesh, bool bLeft, const FTransform& Offset);
	void SetHandProp(UStaticMesh* Mesh, bool bLeft = false) { SetHandProp(Mesh, bLeft, FTransform::Identity); }

	// ---- carrying
	/** Server: puts something in both hands. Hotbar, tools and consumables are off until ClearCarry. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Body") void SetCarry(const FPestCarry& NewCarry);
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Body") void ClearCarry();
	UFUNCTION(BlueprintPure, Category = "Pest|Body") const FPestCarry& GetCarry() const { return Carry; }
	UFUNCTION(BlueprintPure, Category = "Pest|Body") bool IsCarrying() const { return Carry.Style != EPestCarryStyle::None && Carry.Count > 0; }
	/** How many plates fit in these hands: 2, more with upgrades. */
	UFUNCTION(BlueprintPure, Category = "Pest|Body") int32 GetPlateLimit() const;
	UPROPERTY(BlueprintAssignable, Category = "Pest|Body") FPestCarryChanged OnCarryChanged;

	// ---- gestures
	/** Owning client or server: Wave, Cheer, Interact. Everyone sees it. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Body") void PlayGesture(FName Name);
	/** The other player this one could high-five right now, or null. */
	UFUNCTION(BlueprintPure, Category = "Pest|Body") AActor* FindHighFive() const;
	UFUNCTION(BlueprintCallable, Category = "Pest|Body") void HighFive();

	// ---- consumables
	/** Owning client: uses a quick slot. The item is spent when the animation ends. Sprinting, jumping or switching slots cancels it. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Body") void UseQuickSlot(int32 Slot);
	UFUNCTION(BlueprintCallable, Category = "Pest|Body") void CancelUse();
	UFUNCTION(BlueprintPure, Category = "Pest|Body") bool IsUsing() const { return UseSlot >= 0; }
	int32 GetUseSlot() const { return UseSlot; }
	/** 0 to 1, for the ring around the slot. */
	float GetUseProgress() const { return IsUsing() && UseTotal > 0.f ? FMath::Clamp(1.f - UseLeft / UseTotal, 0.f, 1.f) : 0.f; }

	// ---- look
	/** Owning client or server: picks a character and a colour, and saves the choice. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Body") void SetLook(int32 NewCharacter, int32 Colour);
	UFUNCTION(BlueprintPure, Category = "Pest|Body") int32 GetCharacterIndex() const { return LookCharacter; }
	UFUNCTION(BlueprintPure, Category = "Pest|Body") int32 GetColourIndex() const { return LookColour; }

	// ---- IPestSwappable: one version per character and colour, such as Marco_Basil
	virtual FName GetSwapName_Implementation() const override { return FName("Player.Outfit"); }
	virtual TArray<FPestVariant> GetVariants_Implementation() const override;
	virtual FName GetVariant_Implementation() const override { return OutfitId(LookCharacter, LookColour); }
	virtual void SetVariant_Implementation(FName Id) override;

	// ---- read by the animation
	UPestPlayerLook* GetLook() const;
	const FPestGesture& GetGesture() const { return Playing; }
	bool HasHandProp() const;
	/** The owner looks out of this body's eyes. */
	bool IsFirstPerson() const { return bFirstPerson; }

	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Tick) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION(Server, Reliable) void ServerGesture(FName Name);
	UFUNCTION(Server, Reliable) void ServerUse(int32 Slot);
	UFUNCTION(Server, Reliable) void ServerCancelUse();
	UFUNCTION(Server, Reliable) void ServerHighFive(AActor* Partner);
	UFUNCTION(Client, Reliable) void ClientUseEnded();
	UFUNCTION() void OnRep_Look();
	UFUNCTION() void OnRep_Carry();
	UFUNCTION() void OnRep_Work();
	UFUNCTION() void OnRep_Gesture();

	bool IsServer() const;
	bool IsLocal() const;
	void Share(FName Name, float Seconds, bool bFromOwner, int32 Item = -1);
	void StartGesture(FName Name, float Seconds, int32 Item = -1);
	bool CanUse(int32 Slot, int32& Item) const;
	void BeginUse(int32 Slot, int32 Item);
	void FinishUse();
	void EndUse();
	bool CanClapWith(const AActor* Other) const;
	void Clap(TWeakObjectPtr<AActor> Partner);
	void PickLook();
	FName OutfitId(int32 InCharacter, int32 InColour) const;
	void ShowHeld();
	void ShowProp(UStaticMeshComponent* Prop, UStaticMesh* Mesh, float MaxSize, const FTransform& Offset = FTransform()) const;
	UStaticMeshComponent* NewProp(FName Bone);
	void BindKeys(APlayerController* PC);
	void UpdateView(const APlayerController* PC);
	void UpdateFace(float Dt);
	void PressUse(int32 Slot);
	void PressHighFive();
	void PressWave();
	void PressDrop();

	UPROPERTY(ReplicatedUsing = OnRep_Look) uint8 LookCharacter = 0;
	UPROPERTY(ReplicatedUsing = OnRep_Look) uint8 LookColour = 0;
	UPROPERTY(ReplicatedUsing = OnRep_Carry) FPestCarry Carry;
	UPROPERTY(ReplicatedUsing = OnRep_Work) FName WorkAction;
	UPROPERTY(ReplicatedUsing = OnRep_Gesture) FPestGesture Gesture;

	UPROPERTY(Transient) TObjectPtr<ACharacter> Character;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> HeadMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Held;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ToolR;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> ToolL;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> CarryProps;
	TWeakObjectPtr<UInputComponent> BoundTo;
	TSharedPtr<SPestPlayerHud> Hud;

	FPestGesture Playing;           // what this machine shows
	int32 UseSlot = -1, UseItem = -1, ShownItem = -2;
	float UseLeft = 0.f, UseTotal = 0.f;
	float ItemLeft = 0.f;           // how long the consumable stays in the hand
	float ClapWait = 0.f, Blink = 2.f, StatTimer = 0.f;
	bool bFirstPerson = false;
	FTimerHandle ClapTimer;
};
