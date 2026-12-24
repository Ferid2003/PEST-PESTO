// A player's backpack, hotbar, consumable quick slots and mouse cursor.
// BPC_Inventory is a child of this class. Function, pin and variable names match the old Blueprint, so its callers keep working.
// Items are numbers (the index in DA_GameData.Items). Other systems can use item names instead: see FindItem.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Player/InventoryRules.h"
#include "PestInventoryComponent.generated.h"

class UPestPlayerBodyComponent;
class UStaticMesh;
class UTexture2D;
struct FPestBag;
struct FPestBagStack;
struct FPestEffectAction;

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FPestInventoryChanged);

UCLASS(Blueprintable, ClassGroup = "Pest", meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestInventoryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestInventoryComponent();

	static UPestInventoryComponent* Of(const AActor* Player);

	/** ClickSlot and SlotMatchesTab take QuickBase + n for consumable slot n. */
	static constexpr int32 QuickBase = 1000;

	/** Owning client and server: something in the slots changed. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Inventory") FPestInventoryChanged OnChanged;

	// ---- the slots. Empty = item -1 and count 0. Only the owner receives them.
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") TArray<int32> SlotItem;
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") TArray<int32> SlotCount;
	/** 0 Plain, 1 Fine, 2 Superb. */
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") TArray<int32> SlotGrade;
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") TArray<int32> QuickItem;
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") TArray<int32> QuickCount;
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") int32 CursorItem = -1;
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") int32 CursorCount = 0;
	UPROPERTY(ReplicatedUsing = OnRep_Slots, BlueprintReadWrite, Category = "Pest|Inventory") int32 CursorGrade = 0;

	/** Backpack size with the hotbar. Upgrades (Player.CarrySlots) raise it. */
	UPROPERTY(Replicated, BlueprintReadWrite, Category = "Pest|Inventory") int32 NumSlots = 36;
	UPROPERTY(BlueprintReadWrite, EditDefaultsOnly, Category = "Pest|Inventory") int32 HotbarSize = 9;
	UPROPERTY(BlueprintReadWrite, EditDefaultsOnly, Category = "Pest|Inventory") int32 MaxStack = 64;
	UPROPERTY(BlueprintReadWrite, Category = "Pest|Inventory") int32 ActiveTab = 0;
	/** The hotbar slot in hand. Setting it on the owning client also tells the server. */
	UPROPERTY(BlueprintReadWrite, BlueprintSetter = SelectSlot, Category = "Pest|Inventory") int32 SelectedSlot = 0;

	// ---- the item list, read from DA_GameData
	UPROPERTY(BlueprintReadOnly, Transient, Category = "Pest|Inventory") TArray<FString> ItemNames;
	UPROPERTY(BlueprintReadOnly, Transient, Category = "Pest|Inventory") TArray<TObjectPtr<UTexture2D>> ItemIcons;
	UPROPERTY(BlueprintReadOnly, Transient, Category = "Pest|Inventory") TArray<FName> ItemCats;
	UPROPERTY(BlueprintReadOnly, Transient, Category = "Pest|Inventory") TArray<int32> ItemMax;

	// ---- the old Blueprint functions
	/** Server. Consumables go to the quick slots first. Leftover is what didn't fit. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void AddItem(int32 Item, int32 Count, int32& Leftover, int32 Grade = 0);
	/** The hotbar item in hand, or -1. Always -1 while carrying plates or a crate. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void GetSelectedItem(int32& Item, int32& Grade);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void ConsumeSelected();
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void ConsumeSlot(int32 Slot);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void ClickSlot(int32 Slot);
	/** Puts what the cursor holds back. Drops it if the backpack is full. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void ReturnCursor();
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void CycleSelected(int32 Dir);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void IsSeed(int32 Item, bool& Seed);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void CountOf(int32 Item, int32& Count);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void RemoveItem(int32 Item, int32 Count, int32& Removed);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void RemoveAllOf(int32 Item, int32& Count);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void HasIngredients(UPARAM(ref) TArray<int32>& Ings, bool& Ok);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void RemoveIngredients(UPARAM(ref) TArray<int32>& Ings);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void StackOf(int32 Item, int32& Max);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void CategoryOf(int32 Item, FName& Cat);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void TabName(int32 Tab, FName& Cat);
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void SlotMatchesTab(int32 Slot, bool& Match);
	/** Reads the item list again. Runs by itself in BeginPlay. */
	UFUNCTION(BlueprintCallable, Category = "Pest|Inventory") void InitFromData();

	// ---- by name, for the C++ systems
	/** Names are the asset name without DA_Item_<Kind>_, such as Tomato, Egg or EspressoShot. Seeds are TomatoSeed. -1 when unknown. */
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") int32 FindItem(FName Name) const;
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") FName NameOf(int32 Item) const;
	/** Server. Returns what didn't fit. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Inventory") int32 GiveByName(FName Name, int32 Count = 1, int32 Grade = 0);
	/** Server. Takes the lowest grade first and returns how many were taken. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Inventory") int32 TakeByName(FName Name, int32 Count = 1);
	/** Server. Takes one of the item in hand. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Inventory") bool ConsumeHeld();
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") FName HeldName() const;
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") int32 HeldGrade() const;
	/** Server. Puts a stack on the ground in front of the player, for anyone to pick up. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Inventory") void DropStack(int32 Item, int32 Count, int32 Grade = 0);

	UFUNCTION(BlueprintSetter) void SelectSlot(int32 Slot);
	/** The item in this player's hand as everyone sees it, or -1. */
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") int32 GetShownItem() const { return ShownItem; }
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") UStaticMesh* MeshOf(int32 Item) const;

	// ---- consumables
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") int32 GetNumQuickSlots() const;
	UFUNCTION(BlueprintPure, Category = "Pest|Inventory") bool IsConsumable(int32 Item) const;
	/** Server. Takes one from a quick slot if it still holds this item. */
	bool ConsumeQuick(int32 Slot, int32 Item);
	/** Drink, Eat, Throw, Place or Ring, and how long it takes. */
	void UseInfo(int32 Item, FName& Style, float& Seconds) const;
	/** The name UPestEffects::UseConsumable knows this item by. */
	FName EffectOf(int32 Item) const;

	/** Owning client: a slot was clicked in the backpack. A right click takes half, or puts down one. */
	void RequestClick(int32 Slot, bool bPart = false);
	/** Owning client: drops the stack on the cursor, or else one of the item in hand. */
	void RequestDrop();
	/** Owning client: the backpack closed, so the cursor puts its stack back. */
	void RequestReturnCursor();
	const TArray<FName>& GetTabs() const { return Tabs; }
	/** Server: call when something else changes what is in hand, such as picking up a crate. */
	void Refresh();

	// ---- the bag belongs to a player, not to this pawn: see PestBagSave.h
	/** Server: a bag from a save made before bags had names. Only used when this player has no bag of their own yet. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Inventory")
	void OfferOldBag(const TArray<int32>& Items, const TArray<int32>& Counts, const TArray<int32>& Grades, const TArray<int32>& QuickItems, const TArray<int32>& QuickCounts);
	const FString& GetBagKey() const { return BagKey; }
	/** Server: hands a copy to the bag save. */
	void StoreBag();
	/** Server: stores it for the last time, because the player goes on somewhere else. */
	void LetGoOfBag();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION(Server, Reliable) void ServerSelectSlot(int32 Slot);
	UFUNCTION(Server, Reliable) void ServerClick(int32 Slot, bool bPart);
	UFUNCTION(Server, Reliable) void ServerDrop();
	UFUNCTION(Server, Reliable) void ServerReturnCursor();
	UFUNCTION() void OnRep_Slots();
	UFUNCTION(Client, Reliable) void ClientWhoAreYou();
	UFUNCTION(Server, Reliable) void ServerIAm(const FString& Id);

	bool HasAuthority() const;
	void DoClick(int32 Slot, bool bPart);
	void Fit();
	void RefreshSize();
	int32 WantedSlots() const;
	void ClaimBag();
	void Unpack(const FPestBag& Bag);
	FPestBagStack Named(int32 Item, int32 Count, int32 Grade) const;
	void Changed();
	void OnEffectAction(const FPestEffectAction& Action);
	int32 HeldItem() const;
	int32 MaxOf(int32 Item) const;
	PestInventory::FStacks Load() const;
	void Store(const PestInventory::FStacks& Stacks);
	PestInventory::FStacks LoadQuick() const;
	void StoreQuick(const PestInventory::FStacks& Stacks);

	struct FItemInfo
	{
		FName Asset, Name, Effect, UseStyle;
		float UseSeconds = 0.f;
	};
	TArray<FItemInfo> Info;
	TArray<FName> Tabs;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMesh>> ItemMeshes;
	UPROPERTY(Replicated) int32 ShownItem = -1;
	int32 BaseSlots = 36;
	FTimerHandle SizeTimer, ClaimTimer;
	/** Server: whose bag this is. Empty until the player is known. */
	FString BagKey, ToldId;
	TSharedPtr<FPestBag> OldBag;
	bool bBagFound = false;
	int32 ClaimTries = 0, AskIn = 0;
	FDelegateHandle ActionHandle;
};
