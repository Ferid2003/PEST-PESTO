#include "Player/PestInventoryComponent.h"

#include "Effects/PestEffects.h"
#include "Effects/PestEffectsState.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"
#include "Player/PestBagSave.h"
#include "Player/PestDroppedItem.h"
#include "Player/PestPlayerBodyComponent.h"
#include "Player/PestPlayerTuning.h"
#include "TimerManager.h"
#include "UObject/UnrealType.h"

using namespace PestInventory;

namespace PestItemData
{
	// PDA_Item and PDA_GameData are Blueprint classes, so their fields are read by name.
	template <typename PropertyType>
	const PropertyType* Field(const UObject* Object, const TCHAR* Name)
	{
		return Object ? FindFProperty<PropertyType>(Object->GetClass(), Name) : nullptr;
	}

	UObject* Object(const UObject* From, const TCHAR* Name)
	{
		const FObjectPropertyBase* P = Field<FObjectPropertyBase>(From, Name);
		return P ? P->GetObjectPropertyValue_InContainer(From) : nullptr;
	}

	FName NameValue(const UObject* From, const TCHAR* Name)
	{
		const FNameProperty* P = Field<FNameProperty>(From, Name);
		return P ? P->GetPropertyValue_InContainer(From) : NAME_None;
	}

	int32 IntValue(const UObject* From, const TCHAR* Name)
	{
		const FIntProperty* P = Field<FIntProperty>(From, Name);
		return P ? P->GetPropertyValue_InContainer(From) : 0;
	}

	double Number(const UObject* From, const TCHAR* Name)
	{
		const FNumericProperty* P = Field<FNumericProperty>(From, Name);
		return P && P->IsFloatingPoint() ? P->GetFloatingPointPropertyValue(P->ContainerPtrToValuePtr<void>(From)) : 0.0;
	}

	/** DA_Item_Crop_Tomato is Tomato, DA_Item_Seed_Tomato is TomatoSeed. DA_Item_Animal_Milk is the sheep's: the kitchen tells it from CowMilk. */
	FName ShortName(const UObject* Item)
	{
		FString Name = Item->GetName();
		Name.RemoveFromStart(TEXT("DA_Item_"));
		FString Kind, Rest;
		if (!Name.Split(TEXT("_"), &Kind, &Rest)) return FName(Name);
		if (Rest == TEXT("Milk")) return FName("SheepMilk");
		return FName(Kind == TEXT("Seed") ? Rest + TEXT("Seed") : Rest);
	}
}

UPestInventoryComponent::UPestInventoryComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(true);
}

UPestInventoryComponent* UPestInventoryComponent::Of(const AActor* Player)
{
	return Player ? Player->FindComponentByClass<UPestInventoryComponent>() : nullptr;
}

bool UPestInventoryComponent::HasAuthority() const
{
	return GetOwner() && GetOwner()->HasAuthority();
}

void UPestInventoryComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, SlotItem, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, SlotCount, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, SlotGrade, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, QuickItem, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, QuickCount, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, CursorItem, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, CursorCount, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, CursorGrade, COND_OwnerOnly);
	DOREPLIFETIME_CONDITION(UPestInventoryComponent, NumSlots, COND_OwnerOnly);
	DOREPLIFETIME(UPestInventoryComponent, ShownItem);
}

void UPestInventoryComponent::BeginPlay()
{
	InitFromData();
	if (HasAuthority())
	{
		BaseSlots = NumSlots;
		Fit();
		if (FPestEffectActionEvent* Event = UPestEffects::OnAction(this)) ActionHandle = Event->AddUObject(this, &UPestInventoryComponent::OnEffectAction);
		GetWorld()->GetTimerManager().SetTimer(SizeTimer, this, &UPestInventoryComponent::RefreshSize, 1.f, true, 0.2f);
		GetWorld()->GetTimerManager().SetTimer(ClaimTimer, this, &UPestInventoryComponent::ClaimBag, 0.1f, true, 0.01f);
	}
	Super::BeginPlay();      // the Blueprint child's BeginPlay runs in here and may already add items
	if (HasAuthority()) Changed();
}

void UPestInventoryComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (!BagKey.IsEmpty())
	{
		LetGoOfBag();
		if (UPestBagSubsystem* Bags = UPestBagSubsystem::Get(this)) Bags->Write();
	}
	if (ActionHandle.IsValid())
	{
		if (FPestEffectActionEvent* Event = UPestEffects::OnAction(this)) Event->Remove(ActionHandle);
	}
	if (UWorld* World = GetWorld()) World->GetTimerManager().ClearAllTimersForObject(this);
	Super::EndPlay(Reason);
}

void UPestInventoryComponent::InitFromData()
{
	using namespace PestItemData;
	const UObject* Data = Object(this, TEXT("GameData"));      // a variable of the Blueprint child
	if (!Data)
	{
		UE_LOG(LogPest, Warning, TEXT("%s has no GameData, so it knows no items."), *GetPathName());
		return;
	}
	ItemNames.Reset(); ItemIcons.Reset(); ItemCats.Reset(); ItemMax.Reset(); ItemMeshes.Reset(); Info.Reset(); Tabs.Reset();

	const FArrayProperty* List = Field<FArrayProperty>(Data, TEXT("Items"));
	const FObjectPropertyBase* Entry = List ? CastField<FObjectPropertyBase>(List->Inner) : nullptr;
	if (Entry)
	{
		FScriptArrayHelper Items(List, List->ContainerPtrToValuePtr<void>(Data));
		for (int32 I = 0; I < Items.Num(); ++I)
		{
			const UObject* Item = Entry->GetObjectPropertyValue(Items.GetRawPtr(I));
			const FStrProperty* Title = Field<FStrProperty>(Item, TEXT("DisplayName"));
			ItemNames.Add(Title ? Title->GetPropertyValue_InContainer(Item) : FString());
			ItemIcons.Add(Cast<UTexture2D>(Object(Item, TEXT("Icon"))));
			ItemMeshes.Add(Cast<UStaticMesh>(Object(Item, TEXT("Mesh"))));
			ItemCats.Add(NameValue(Item, TEXT("Category")));
			ItemMax.Add(IntValue(Item, TEXT("MaxStack")));
			FItemInfo& New = Info.AddDefaulted_GetRef();
			if (!Item) continue;
			New.Asset = Item->GetFName();
			New.Name = ShortName(Item);
			New.Effect = NameValue(Item, TEXT("EffectName"));
			New.UseStyle = NameValue(Item, TEXT("UseStyle"));
			New.UseSeconds = static_cast<float>(Number(Item, TEXT("UseSeconds")));
		}
	}
	const FArrayProperty* TabList = Field<FArrayProperty>(Data, TEXT("Categories"));
	const FNameProperty* TabEntry = TabList ? CastField<FNameProperty>(TabList->Inner) : nullptr;
	if (TabEntry)
	{
		FScriptArrayHelper Names(TabList, TabList->ContainerPtrToValuePtr<void>(Data));
		for (int32 I = 0; I < Names.Num(); ++I) Tabs.Add(TabEntry->GetPropertyValue(Names.GetRawPtr(I)));
	}
}

// ---------------------------------------------------------------- storage

FStacks UPestInventoryComponent::Load() const
{
	FStacks Out(FMath::Max(SlotItem.Num(), 0));
	for (int32 I = 0; I < SlotItem.Num(); ++I)
	{
		FStack& S = Out[I];
		S.Item = SlotItem[I];
		S.Count = SlotCount.IsValidIndex(I) ? SlotCount[I] : 0;
		S.Grade = SlotGrade.IsValidIndex(I) ? FMath::Clamp(SlotGrade[I], 0, 2) : 0;
		if (S.Empty()) S.Clear();
	}
	return Out;
}

void UPestInventoryComponent::Store(const FStacks& Stacks)
{
	const int32 Num = static_cast<int32>(Stacks.size());
	SlotItem.SetNum(Num); SlotCount.SetNum(Num); SlotGrade.SetNum(Num);
	for (int32 I = 0; I < Num; ++I)
	{
		SlotItem[I] = Stacks[I].Item;
		SlotCount[I] = Stacks[I].Count;
		SlotGrade[I] = Stacks[I].Grade;
	}
}

FStacks UPestInventoryComponent::LoadQuick() const
{
	FStacks Out(QuickItem.Num());
	for (int32 I = 0; I < QuickItem.Num(); ++I)
	{
		Out[I].Item = QuickItem[I];
		Out[I].Count = QuickCount.IsValidIndex(I) ? QuickCount[I] : 0;
		if (Out[I].Empty()) Out[I].Clear();
	}
	return Out;
}

void UPestInventoryComponent::StoreQuick(const FStacks& Stacks)
{
	const int32 Num = static_cast<int32>(Stacks.size());
	QuickItem.SetNum(Num); QuickCount.SetNum(Num);
	for (int32 I = 0; I < Num; ++I)
	{
		QuickItem[I] = Stacks[I].Item;
		QuickCount[I] = Stacks[I].Count;
	}
}

/** Server: brings the arrays to the right size. A save game or an expired upgrade can leave them longer or shorter. */
void UPestInventoryComponent::Fit()
{
	const auto Max = [this](int Item) { return MaxOf(Item); };
	FStacks Over;
	if (SlotItem.Num() != NumSlots || SlotCount.Num() != NumSlots || SlotGrade.Num() != NumSlots)
	{
		FStacks Slots = Load();
		Over = Resize(Slots, NumSlots, Max);
		Store(Slots);
	}
	if (QuickItem.Num() != GetNumQuickSlots() || QuickCount.Num() != QuickItem.Num())
	{
		FStacks Quick = LoadQuick();
		FStacks QuickOver = Resize(Quick, GetNumQuickSlots(), Max);
		StoreQuick(Quick);
		FStacks Slots = Load();
		for (FStack S : QuickOver)
		{
			S.Count = Add(Slots, S.Item, S.Count, S.Grade, MaxOf(S.Item));
			if (S.Count > 0) Over.push_back(S);
		}
		Store(Slots);
	}
	for (const FStack& S : Over) DropStack(S.Item, S.Count, S.Grade);
}

int32 UPestInventoryComponent::WantedSlots() const
{
	return FMath::Max(HotbarSize, BaseSlots + FMath::RoundToInt(UPestEffects::StatAdd(this, "Player.CarrySlots", GetOwner())));
}

void UPestInventoryComponent::RefreshSize()
{
	const int32 Wanted = WantedSlots();
	const bool bResize = Wanted != NumSlots || QuickItem.Num() != GetNumQuickSlots();
	NumSlots = Wanted;
	if (!bResize) return;
	Fit();
	Changed();
}

void UPestInventoryComponent::Changed()
{
	Refresh();
	OnChanged.Broadcast();
}

/** Server: what the others see in this player's hand. */
void UPestInventoryComponent::Refresh()
{
	if (HasAuthority()) ShownItem = HeldItem();
}

void UPestInventoryComponent::OnRep_Slots()
{
	OnChanged.Broadcast();
}

// ---------------------------------------------------------------- whose bag this is

/** Server, until it works: finds out who plays this pawn and fills the slots with their bag. A new player keeps the start items. */
void UPestInventoryComponent::ClaimBag()
{
	UPestBagSubsystem* Bags = UPestBagSubsystem::Get(this);
	const APawn* Pawn = Cast<APawn>(GetOwner());
	const APlayerController* Player = Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
	if (!Bags || !Player || !Player->Player) return;
	// without the upgrades the bag looks too small, and what doesn't fit would fall on the ground
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	++ClaimTries;
	if (Fx && !Fx->FindPlayer(Pawn) && ClaimTries < 50) return;
	const FString Key = Bags->KeyFor(*Player, ToldId);
	if (Key.IsEmpty())
	{
		if (--AskIn > 0) return;
		AskIn = 10;
		ClientWhoAreYou();
		return;
	}
	GetWorld()->GetTimerManager().ClearTimer(ClaimTimer);
	const FPestBag* Mine = Bags->Claim(Key, *this);
	BagKey = Key;
	bBagFound = Mine != nullptr;
	if (Mine) Unpack(FPestBag(*Mine));
	else if (OldBag) { bBagFound = true; Unpack(*OldBag); }
	OldBag.Reset();
}

void UPestInventoryComponent::ClientWhoAreYou_Implementation()
{
	if (const UPestBagSubsystem* Bags = UPestBagSubsystem::Get(this)) ServerIAm(Bags->MyId());
}

void UPestInventoryComponent::ServerIAm_Implementation(const FString& Id)
{
	// it comes from another machine: our ids are 32 letters and digits, with a number behind them for test players
	if (Id.Len() < 32 || Id.Len() > 48) return;
	for (const TCHAR C : Id) if (!FChar::IsAlnum(C) && C != TEXT('-')) return;
	ToldId = Id;
}

FPestBagStack UPestInventoryComponent::Named(int32 Item, int32 Count, int32 Grade) const
{
	FPestBagStack Out;
	if (Count <= 0 || !Info.IsValidIndex(Item)) return Out;
	Out.Item = Info[Item].Asset;
	Out.Count = Count;
	Out.Grade = Grade;
	return Out;
}

void UPestInventoryComponent::StoreBag()
{
	UPestBagSubsystem* Bags = UPestBagSubsystem::Get(this);
	if (!Bags || BagKey.IsEmpty() || Info.IsEmpty()) return;
	FPestBag Bag;
	for (const FStack& S : Load()) Bag.Slots.Add(Named(S.Item, S.Count, S.Grade));
	for (const FStack& S : LoadQuick()) Bag.Quick.Add(Named(S.Item, S.Count, 0));
	Bag.Cursor = Named(CursorItem, CursorCount, CursorGrade);
	Bags->Put(BagKey, MoveTemp(Bag));
}

void UPestInventoryComponent::LetGoOfBag()
{
	StoreBag();
	BagKey.Reset();
}

void UPestInventoryComponent::Unpack(const FPestBag& Bag)
{
	const auto Read = [this](const FPestBagStack& From)
	{
		FStack S;
		if (From.Count <= 0 || From.Item.IsNone()) return S;
		S.Item = Info.IndexOfByPredicate([&From](const FItemInfo& I) { return I.Asset == From.Item; });
		if (S.Item < 0) UE_LOG(LogPest, Warning, TEXT("A bag holds %d %s, which the game no longer has."), From.Count, *From.Item.ToString());
		S.Count = From.Count;
		S.Grade = From.Grade;
		if (S.Empty()) S.Clear();
		return S;
	};
	FStacks Slots, Quick;
	for (const FPestBagStack& S : Bag.Slots) Slots.push_back(Read(S));
	for (const FPestBagStack& S : Bag.Quick) Quick.push_back(Read(S));
	Store(Slots);
	StoreQuick(Quick);
	CursorItem = -1;
	CursorCount = CursorGrade = 0;
	NumSlots = WantedSlots();
	Fit();
	const FStack Loose = Read(Bag.Cursor);
	int32 Left = 0;
	if (!Loose.Empty()) AddItem(Loose.Item, Loose.Count, Left, Loose.Grade);
	if (Left > 0) DropStack(Loose.Item, Left, Loose.Grade);
	Changed();
}

void UPestInventoryComponent::OfferOldBag(const TArray<int32>& Items, const TArray<int32>& Counts, const TArray<int32>& Grades, const TArray<int32>& QuickItems, const TArray<int32>& QuickCounts)
{
	if (!HasAuthority() || Items.IsEmpty() || bBagFound) return;
	const auto At = [](const TArray<int32>& From, int32 I) { return From.IsValidIndex(I) ? From[I] : 0; };
	FPestBag Bag;
	for (int32 I = 0; I < Items.Num(); ++I) Bag.Slots.Add(Named(Items[I], At(Counts, I), At(Grades, I)));
	for (int32 I = 0; I < QuickItems.Num(); ++I) Bag.Quick.Add(Named(QuickItems[I], At(QuickCounts, I), 0));
	if (BagKey.IsEmpty()) { OldBag = MakeShared<FPestBag>(MoveTemp(Bag)); return; }      // the player isn't known yet
	bBagFound = true;
	Unpack(Bag);
}

// ---------------------------------------------------------------- the old Blueprint functions

int32 UPestInventoryComponent::MaxOf(int32 Item) const
{
	return ItemMax.IsValidIndex(Item) && ItemMax[Item] > 0 ? ItemMax[Item] : FMath::Max(MaxStack, 1);
}

void UPestInventoryComponent::AddItem(int32 Item, int32 Count, int32& Leftover, int32 Grade)
{
	Leftover = FMath::Max(Count, 0);
	if (!HasAuthority() || Item < 0 || Count <= 0) return;
	Fit();
	Grade = FMath::Clamp(Grade, 0, 2);
	if (IsConsumable(Item))
	{
		FStacks Quick = LoadQuick();
		Leftover = Add(Quick, Item, Leftover, 0, MaxOf(Item));
		StoreQuick(Quick);
	}
	FStacks Slots = Load();
	Leftover = Add(Slots, Item, Leftover, Grade, MaxOf(Item));
	Store(Slots);
	Changed();
}

int32 UPestInventoryComponent::HeldItem() const
{
	const UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(GetOwner());
	if (Body && Body->IsCarrying()) return -1;
	return SlotItem.IsValidIndex(SelectedSlot) && SlotCount.IsValidIndex(SelectedSlot) && SlotCount[SelectedSlot] > 0 ? SlotItem[SelectedSlot] : -1;
}

int32 UPestInventoryComponent::HeldGrade() const
{
	return HeldItem() >= 0 && SlotGrade.IsValidIndex(SelectedSlot) ? SlotGrade[SelectedSlot] : 0;
}

FName UPestInventoryComponent::HeldName() const
{
	return NameOf(HeldItem());
}

void UPestInventoryComponent::GetSelectedItem(int32& Item, int32& Grade)
{
	Item = HeldItem();
	Grade = HeldGrade();
}

void UPestInventoryComponent::ConsumeSelected()
{
	ConsumeHeld();
}

bool UPestInventoryComponent::ConsumeHeld()
{
	if (HeldItem() < 0) return false;
	ConsumeSlot(SelectedSlot);
	return true;
}

void UPestInventoryComponent::ConsumeSlot(int32 Slot)
{
	if (!HasAuthority() || !SlotItem.IsValidIndex(Slot) || !SlotCount.IsValidIndex(Slot) || SlotCount[Slot] <= 0) return;
	if (--SlotCount[Slot] == 0)
	{
		SlotItem[Slot] = -1;
		if (SlotGrade.IsValidIndex(Slot)) SlotGrade[Slot] = 0;
	}
	Changed();
}

void UPestInventoryComponent::ClickSlot(int32 Slot) { DoClick(Slot, false); }

void UPestInventoryComponent::DoClick(int32 Slot, bool bPart)
{
	if (!HasAuthority()) return;
	Fit();
	const auto Press = bPart ? &ClickPart : &Click;
	FStack Cursor{CursorItem, CursorCount, CursorGrade};
	if (Slot >= QuickBase)
	{
		FStacks Quick = LoadQuick();
		const int32 I = Slot - QuickBase;
		if (!QuickItem.IsValidIndex(I) || (!Cursor.Empty() && !IsConsumable(Cursor.Item))) return;
		Cursor.Grade = 0;
		Press(Quick[I], Cursor, MaxOf(Quick[I].Empty() ? Cursor.Item : Quick[I].Item));
		StoreQuick(Quick);
	}
	else
	{
		FStacks Slots = Load();
		if (!SlotItem.IsValidIndex(Slot)) return;
		Press(Slots[Slot], Cursor, MaxOf(Slots[Slot].Empty() ? Cursor.Item : Slots[Slot].Item));
		Store(Slots);
	}
	CursorItem = Cursor.Item;
	CursorCount = Cursor.Count;
	CursorGrade = Cursor.Grade;
	Changed();
}

void UPestInventoryComponent::ReturnCursor()
{
	if (!HasAuthority() || CursorCount <= 0 || CursorItem < 0) return;
	const int32 Item = CursorItem, Count = CursorCount, Grade = CursorGrade;
	CursorItem = -1;
	CursorCount = CursorGrade = 0;
	int32 Leftover = 0;
	AddItem(Item, Count, Leftover, Grade);
	if (Leftover > 0) DropStack(Item, Leftover, Grade);
}

void UPestInventoryComponent::CycleSelected(int32 Dir)
{
	const int32 Size = FMath::Max(HotbarSize, 1);
	SelectSlot(((SelectedSlot + Dir) % Size + Size) % Size);
}

void UPestInventoryComponent::SelectSlot(int32 Slot)
{
	Slot = FMath::Clamp(Slot, 0, FMath::Max(HotbarSize, 1) - 1);
	if (Slot == SelectedSlot) return;
	SelectedSlot = Slot;
	if (UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(GetOwner())) Body->CancelUse();
	if (HasAuthority()) Refresh();
	else ServerSelectSlot(Slot);
	OnChanged.Broadcast();
}

void UPestInventoryComponent::ServerSelectSlot_Implementation(int32 Slot)
{
	SelectSlot(Slot);
}

void UPestInventoryComponent::RequestClick(int32 Slot, bool bPart) { ServerClick(Slot, bPart); }
void UPestInventoryComponent::RequestDrop() { ServerDrop(); }
void UPestInventoryComponent::RequestReturnCursor() { ServerReturnCursor(); }
void UPestInventoryComponent::ServerClick_Implementation(int32 Slot, bool bPart) { DoClick(Slot, bPart); }
void UPestInventoryComponent::ServerReturnCursor_Implementation() { ReturnCursor(); }

void UPestInventoryComponent::ServerDrop_Implementation()
{
	if (CursorCount > 0 && CursorItem >= 0)
	{
		DropStack(CursorItem, CursorCount, CursorGrade);
		CursorItem = -1;
		CursorCount = CursorGrade = 0;
		Changed();
		return;
	}
	const int32 Item = HeldItem(), Grade = HeldGrade();
	if (Item >= 0 && ConsumeHeld()) DropStack(Item, 1, Grade);
}

void UPestInventoryComponent::IsSeed(int32 Item, bool& Seed)
{
	Seed = ItemCats.IsValidIndex(Item) && ItemCats[Item] == FName("Seeds");
}

void UPestInventoryComponent::CountOf(int32 Item, int32& Count)
{
	Count = PestInventory::CountOf(Load(), Item) + PestInventory::CountOf(LoadQuick(), Item);
}

void UPestInventoryComponent::RemoveItem(int32 Item, int32 Count, int32& Removed)
{
	Removed = 0;
	if (!HasAuthority() || Item < 0 || Count <= 0) return;
	FStacks Slots = Load();
	Removed = Remove(Slots, Item, Count);
	Store(Slots);
	if (Removed < Count)
	{
		FStacks Quick = LoadQuick();
		Removed += Remove(Quick, Item, Count - Removed);
		StoreQuick(Quick);
	}
	if (Removed > 0) Changed();
}

void UPestInventoryComponent::RemoveAllOf(int32 Item, int32& Count)
{
	RemoveItem(Item, MAX_int32, Count);
}

void UPestInventoryComponent::HasIngredients(TArray<int32>& Ings, bool& Ok)
{
	Ok = true;
	TMap<int32, int32> Need;
	for (const int32 Item : Ings) ++Need.FindOrAdd(Item);
	for (const TPair<int32, int32>& One : Need)
	{
		int32 Have = 0;
		CountOf(One.Key, Have);
		if (Have < One.Value) { Ok = false; return; }
	}
}

void UPestInventoryComponent::RemoveIngredients(TArray<int32>& Ings)
{
	int32 Removed = 0;
	for (const int32 Item : Ings) RemoveItem(Item, 1, Removed);
}

void UPestInventoryComponent::StackOf(int32 Item, int32& Max)
{
	Max = MaxOf(Item);
}

void UPestInventoryComponent::CategoryOf(int32 Item, FName& Cat)
{
	Cat = ItemCats.IsValidIndex(Item) ? ItemCats[Item] : NAME_None;
}

void UPestInventoryComponent::TabName(int32 Tab, FName& Cat)
{
	Cat = Tabs.IsValidIndex(Tab) ? Tabs[Tab] : NAME_None;
}

void UPestInventoryComponent::SlotMatchesTab(int32 Slot, bool& Match)
{
	FName Tab, Cat;
	TabName(ActiveTab, Tab);
	const TArray<int32>& Items = Slot >= QuickBase ? QuickItem : SlotItem;
	const int32 I = Slot >= QuickBase ? Slot - QuickBase : Slot;
	CategoryOf(Items.IsValidIndex(I) ? Items[I] : -1, Cat);
	Match = Tab.IsNone() || Tab == FName("All") || Tab == Cat;
}

// ---------------------------------------------------------------- by name

FName UPestInventoryComponent::NameOf(int32 Item) const
{
	return Info.IsValidIndex(Item) ? Info[Item].Name : NAME_None;
}

int32 UPestInventoryComponent::FindItem(FName Name) const
{
	if (Name.IsNone()) return INDEX_NONE;
	// An old power-up can share its name with the consumable that replaces it, such as LuckyHarvest. The one with an effect wins.
	const int32 WithEffect = Info.IndexOfByPredicate([Name](const FItemInfo& I) { return I.Effect == Name; });
	return WithEffect >= 0 ? WithEffect : Info.IndexOfByPredicate([Name](const FItemInfo& I) { return I.Name == Name; });
}

int32 UPestInventoryComponent::GiveByName(FName Name, int32 Count, int32 Grade)
{
	const int32 Item = FindItem(Name);
	if (Item < 0) UE_LOG(LogPest, Warning, TEXT("No item is called %s in DA_GameData."), *Name.ToString());
	int32 Leftover = Count;
	AddItem(Item, Count, Leftover, Grade);
	return Leftover;
}

int32 UPestInventoryComponent::TakeByName(FName Name, int32 Count)
{
	int32 Removed = 0;
	RemoveItem(FindItem(Name), Count, Removed);
	return Removed;
}

UStaticMesh* UPestInventoryComponent::MeshOf(int32 Item) const
{
	return ItemMeshes.IsValidIndex(Item) ? ItemMeshes[Item].Get() : nullptr;
}

void UPestInventoryComponent::DropStack(int32 Item, int32 Count, int32 Grade)
{
	if (!HasAuthority() || Item < 0 || Count <= 0) return;
	APestDroppedItem::Drop(*GetOwner(), Item, Count, Grade, MeshOf(Item));
}

/** Server: an upgrade or consumable hands this player an item. */
void UPestInventoryComponent::OnEffectAction(const FPestEffectAction& Action)
{
	if (Action.Action != FName("GiveItem") || !Action.Player || Action.Player != GetOwner()) return;
	const int32 Count = FMath::Max(Action.Count, 1);
	const int32 Left = GiveByName(Action.Item, Count);
	if (Left > 0) DropStack(FindItem(Action.Item), Left);
}

// ---------------------------------------------------------------- consumables

int32 UPestInventoryComponent::GetNumQuickSlots() const
{
	const FPestPlayerTuning& T = FPestPlayerTuning::Get();
	return FMath::Clamp(T.QuickSlots + FMath::RoundToInt(UPestEffects::StatAdd(this, "Player.ConsumableSlots", GetOwner())), 1, T.QuickSlotsMax);
}

bool UPestInventoryComponent::IsConsumable(int32 Item) const
{
	if (!ItemCats.IsValidIndex(Item)) return false;
	// the old power-ups have no EffectName and keep working from the hotbar with F
	return ItemCats[Item] == FName("Consumables") || (ItemCats[Item] == FName("PowerUps") && !Info[Item].Effect.IsNone());
}

bool UPestInventoryComponent::ConsumeQuick(int32 Slot, int32 Item)
{
	if (!HasAuthority() || !QuickItem.IsValidIndex(Slot) || QuickItem[Slot] != Item || QuickCount[Slot] <= 0) return false;
	if (--QuickCount[Slot] == 0) QuickItem[Slot] = -1;
	Changed();
	return true;
}

FName UPestInventoryComponent::EffectOf(int32 Item) const
{
	if (!Info.IsValidIndex(Item)) return NAME_None;
	return Info[Item].Effect.IsNone() ? Info[Item].Name : Info[Item].Effect;
}

void UPestInventoryComponent::UseInfo(int32 Item, FName& Style, float& Seconds) const
{
	Style = Info.IsValidIndex(Item) && !Info[Item].UseStyle.IsNone() ? Info[Item].UseStyle : FName("Eat");
	Seconds = Info.IsValidIndex(Item) && Info[Item].UseSeconds > 0.f ? Info[Item].UseSeconds : FPestPlayerTuning::Get().UseSeconds;
}
