#include "Effects/PestEffectsState.h"

#include "Effects/PestGiftNote.h"
#include "Effects/PestUpgradeBoard.h"
#include "PestPesto.h"
#include "Components/ActorComponent.h"
#include "Engine/Engine.h"
#include "Engine/Player.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Controller.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "Swap/PestSwapSubsystem.h"

static const TCHAR* const PestEffectsSlot = TEXT("PestPestoEffects");
// Actors with these tags mark an area by their bounds. Any actor works, such as a trigger box.
static const FName PestFarmZone(TEXT("PestFarmZone"));
static const FName PestKitchenZone(TEXT("PestKitchenZone"));
// Growth earned in the arena waits here until the farm is loaded again. In thousandths.
static const char* const PestPendingGrowth = "Pending.GrowAll";
// Items for a player without a backpack wait in that player's counters under this name plus the item.
static const PestFx::Str PestPendingItem = "Pending.Item.";
// The farm save fills the backpack just after a player arrives, so a gift handed over earlier would be overwritten.
static constexpr float PestHandOverDelay = 5.f;

// Which offline slot each player has. The local player and the connections live on through seamless travel; the order of the controllers doesn't.
static TMap<TWeakObjectPtr<const UPlayer>, FString> PestSlots;

static PestFx::Str PestToStd(const FString& In) { return PestFx::Str(TCHAR_TO_UTF8(*In)); }

// ------------------------------------------------------------------ owner
APestEffectsOwner::APestEffectsOwner()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(10.f);
}

void APestEffectsOwner::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APestEffectsOwner, PlayerState);
	DOREPLIFETIME(APestEffectsOwner, bTeam);
	DOREPLIFETIME(APestEffectsOwner, bLastOrders);
	DOREPLIFETIME(APestEffectsOwner, State);
}

void APestEffectsOwner::BeginPlay()
{
	Super::BeginPlay();
	if (UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this)) Fx->Register(this, true);
}

void APestEffectsOwner::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this)) Fx->Register(this, false);
	Super::EndPlay(Reason);
}

void APestEffectsOwner::Publish()
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	State.Time = Fx ? Fx->Now() : 0;
	State.Text = UTF8_TO_TCHAR(Core.Write(false, State.Time).c_str());
}

void APestEffectsOwner::OnRep_State()
{
	Core.Read(PestToStd(State.Text), State.Time);
	if (UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this)) Fx->ClearCache();
}

void APestEffectsOwner::ServerBuy_Implementation(FName Upgrade)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (Fx && !bTeam) Fx->Buy(Upgrade, *this);
}

void APestEffectsOwner::ServerChoosePath_Implementation(FName Upgrade, uint8 Index)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (!Fx || !Fx->IsReady() || bTeam) return;
	if (Fx->Rules().ChoosePath(Fx->Spell(Upgrade), Index, Fx->GetTeam()->Core, &Core))
	{
		Fx->Changed(*Fx->GetTeam());
		Fx->Changed(*this);
	}
}

void APestEffectsOwner::ServerChoosePerk_Implementation(FName Job, uint8 AtLevel, uint8 Index)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (Fx && Fx->IsReady() && !bTeam && Fx->Rules().ChoosePerk(Fx->Spell(Job), AtLevel, Index, Core)) Fx->Changed(*this);
}

void APestEffectsOwner::ClientGift_Implementation(const FString& From, FName Item, int32 Essence, bool bWaits)
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (Fx) SPestGiftNote::Show(Cast<APlayerController>(GetOwner()), Fx->Catalog(), From, Fx->Spell(Item), Essence, bWaits);
}

void APestEffectsOwner::ServerChooseVariant_Implementation(UObject* Thing, FName Variant)
{
	UPestSwapSubsystem* Swap = UPestSwapSubsystem::Get(this);
	if (Swap && !bTeam) Swap->Choose(Thing, Variant, *this);
}

// ------------------------------------------------------------------ subsystem
UPestEffectsSubsystem* UPestEffectsSubsystem::Get(const UObject* World)
{
	const UWorld* W = GEngine ? GEngine->GetWorldFromContextObject(World, EGetWorldErrorMode::ReturnNull) : nullptr;
	return W ? W->GetSubsystem<UPestEffectsSubsystem>() : nullptr;
}

bool UPestEffectsSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UPestEffectsSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UPestEffectsSubsystem, STATGROUP_Tickables);
}

bool UPestEffectsSubsystem::IsServer() const { return GetWorld() && GetWorld()->GetNetMode() != NM_Client; }

double UPestEffectsSubsystem::Now() const
{
	const UWorld* W = GetWorld();
	const AGameStateBase* State = W ? W->GetGameState() : nullptr;
	return State ? State->GetServerWorldTimeSeconds() : (W ? W->GetTimeSeconds() : 0.0);
}

PestFx::Str UPestEffectsSubsystem::Spell(FName In) const
{
	const PestFx::Str* Known = Spelling.Find(In);
	return Known ? *Known : PestToStd(In.ToString());
}

void UPestEffectsSubsystem::Deinitialize()
{
	SPestUpgradeBoard::CloseAny();
	SPestGiftNote::CloseAll();
	Super::Deinitialize();
}

void UPestEffectsSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	const FString File = FPaths::ProjectContentDir() / TEXT("Data/upgrades.json");
	FString Text;
	PestFx::Str Error = "file not found";
	bLoaded = FFileHelper::LoadFileToString(Text, *File) && Data.Load(PestToStd(Text), Error);
	ClearCache();
	if (!bLoaded)
	{
		UE_LOG(LogPest, Error, TEXT("Upgrades are off: %s: %s"), *File, UTF8_TO_TCHAR(Error.c_str()));
		return;
	}
	for (const PestFx::Str& Name : Data.Names) Spelling.Add(FName(UTF8_TO_TCHAR(Name.c_str())), Name);
	if (!IsServer()) return;

	SaveGame = Cast<UPestEffectsSave>(UGameplayStatics::LoadGameFromSlot(PestEffectsSlot, 0));
	if (!SaveGame) SaveGame = Cast<UPestEffectsSave>(UGameplayStatics::CreateSaveGameObject(UPestEffectsSave::StaticClass()));

	APestEffectsOwner* New = InWorld.SpawnActorDeferred<APestEffectsOwner>(APestEffectsOwner::StaticClass(), FTransform::Identity);
	if (!New) return;
	New->bTeam = true;
	New->Core.Read(PestToStd(SaveGame->Team), Now());
	New->FinishSpawning(FTransform::Identity);
	New->Publish();
}

void UPestEffectsSubsystem::Register(APestEffectsOwner* Owner, bool bAdd)
{
	if (bAdd)
	{
		if (Owner->bTeam) Team = Owner; else Players.AddUnique(Owner);
	}
	else
	{
		if (IsServer() && bLoaded) { bDirty = true; Save(); }
		if (Team == Owner) Team = nullptr;
		Players.Remove(Owner);
	}
	ClearCache();
}

APestEffectsOwner* UPestEffectsSubsystem::FindPlayer(const AActor* Player) const
{
	const APlayerState* PS = Cast<APlayerState>(Player);
	if (const APawn* Pawn = Cast<APawn>(Player)) PS = Pawn->GetPlayerState();
	else if (const AController* Controller = Cast<AController>(Player)) PS = Controller->PlayerState;
	if (!PS) return nullptr;
	for (const TObjectPtr<APestEffectsOwner>& P : Players) if (P && P->PlayerState == PS) return P;
	return nullptr;
}

void UPestEffectsSubsystem::SpawnMissingPlayers()
{
	for (int32 I = Players.Num() - 1; I >= 0; --I)
	{
		APestEffectsOwner* P = Players[I];
		if (!P) { Players.RemoveAt(I); continue; }
		// Left the game, or got a new player state in seamless travel. EndPlay saves and frees the slot, which is read again below.
		const APlayerController* PC = Cast<APlayerController>(P->GetOwner());
		if (!IsValid(PC) || PC->PlayerState != P->PlayerState) P->Destroy();
	}
	for (auto It = PestSlots.CreateIterator(); It; ++It)
		if (!It->Key.IsValid() || !IsValid(It->Key->PlayerController)) It.RemoveCurrent();
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* PC = It->Get();
		if (!PC || !PC->Player || !PC->PlayerState || FindPlayer(PC)) continue;
		// Signed-in players keep their progress in any join order. Offline ones are told apart by order only.
		const FUniqueNetIdRepl& Account = PC->PlayerState->GetUniqueId();
		const bool bSignedIn = Account.IsValid() && Account.GetType() != FName(TEXT("NULL"));
		FString Key = bSignedIn ? Account.ToString() : PestSlots.FindRef(PC->Player.Get());
		const auto Taken = [](const FString& In) { for (const auto& S : PestSlots) if (S.Value == In) return true; return false; };
		for (int32 Slot = 0; Key.IsEmpty(); ++Slot)
		{
			const FString Free = FString::Printf(TEXT("Slot%d"), Slot);
			if (!Taken(Free)) Key = PestSlots.Add(PC->Player.Get(), Free);
		}

		APestEffectsOwner* New = GetWorld()->SpawnActorDeferred<APestEffectsOwner>(APestEffectsOwner::StaticClass(), FTransform::Identity, PC);
		if (!New) continue;
		New->PlayerState = PC->PlayerState;
		New->SaveKey = Key;
		if (const FString* Saved = SaveGame->Players.Find(Key)) New->Core.Read(PestToStd(*Saved), Now());
		else
		{
			New->Core.Day = Team->Core.Day;
			Rules().CollectGoals(Team->Core, New->Core);   // a new player isn't paid for what the team did before
		}
		New->FinishSpawning(FTransform::Identity);
		if (New->Core.Day < Team->Core.Day) StartDay(*New);   // mornings missed while away
		else New->Publish();
	}
}

static bool PestInZone(const TArray<AActor*>& Zones, const FVector& Where)
{
	for (const AActor* Zone : Zones) if (Zone->GetComponentsBoundingBox(true).IsInsideOrOn(Where)) return true;
	return false;
}

void UPestEffectsSubsystem::UpdateConditions()
{
	TArray<AActor*> Farm, Kitchen;
	UGameplayStatics::GetAllActorsWithTag(this, PestFarmZone, Farm);
	UGameplayStatics::GetAllActorsWithTag(this, PestKitchenZone, Kitchen);
	for (const TObjectPtr<APestEffectsOwner>& P : Players)
	{
		if (!P) continue;
		P->Conditions = Team && Team->bLastOrders ? PestFx::LastOrders : 0u;
		const APawn* Pawn = P->PlayerState ? P->PlayerState->GetPawn() : nullptr;
		if (!Pawn) continue;
		const FVector Where = Pawn->GetActorLocation();
		if (PestInZone(Farm, Where)) P->Conditions |= PestFx::OnFarm;
		if (PestInZone(Kitchen, Where)) P->Conditions |= PestFx::InKitchen;
		for (const TObjectPtr<APestEffectsOwner>& Other : Players)
		{
			const APawn* Mate = Other && Other != P && Other->PlayerState ? Other->PlayerState->GetPawn() : nullptr;
			if (Mate && FVector::DistSquared(Mate->GetActorLocation(), Where) < FMath::Square(400.0)) P->Conditions |= PestFx::NearTeammate;
		}
	}
}

void UPestEffectsSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bLoaded) return;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
		if (It->IsValid() && (*It)->IsLocalController() && (*It)->WasInputKeyJustPressed(EKeys::K)) SPestUpgradeBoard::Open(It->Get());
	SinceUpdate += DeltaTime;
	SinceSave += DeltaTime;
	if (SinceUpdate < 0.25f) return;
	SinceUpdate = 0.f;
	UpdateConditions();
	if (!IsServer() || !Team) return;

	SpawnMissingPlayers();
	if (Waiting.Num() > 0)
	{
		const TArray<FWaiting> Late = MoveTemp(Waiting);
		Waiting.Reset();
		for (const FWaiting& W : Late) Notify(W.Event, W.Player.Get(), W.Location, W.Subject.Get(), W.Kind);
	}
	if (Rules().Tick(Team->Core, Now())) Changed(*Team);
	for (const TObjectPtr<APestEffectsOwner>& P : Players) if (P && Rules().Tick(P->Core, Now())) Changed(*P);

	for (const TObjectPtr<APestEffectsOwner>& P : Players)
	{
		if (!P) continue;
		for (const PestFx::Goal* G : Rules().CollectGoals(Team->Core, P->Core)) Give(*P, G->Name, G->Item, 0);
		HandOver(*P);
	}

	int& Pending = Team->Core.Counters[PestPendingGrowth];
	if (Pending > 0 && (OnAction.IsBound() || OnActionEvent.IsBound()) && CoinsProperty())
	{
		PestFx::Action Grow;
		Grow.Do = "GrowAll";
		Grow.Percent = FMath::Min(1.0, Pending / 1000.0);
		Pending = 0;
		bDirty = true;
		Run({Grow}, nullptr, FVector::ZeroVector, nullptr);
	}
	if (SinceSave > 30.f) Save();
}

void UPestEffectsSubsystem::Save()
{
	SinceSave = 0.f;
	if (!bDirty || !SaveGame) return;
	bDirty = false;
	if (Team) SaveGame->Team = UTF8_TO_TCHAR(Team->Core.Write(true, Now()).c_str());
	for (const TObjectPtr<APestEffectsOwner>& P : Players)
	{
		if (!P || P->SaveKey.IsEmpty()) continue;
		SaveGame->Players.Add(P->SaveKey) = UTF8_TO_TCHAR(P->Core.Write(true, Now()).c_str());
	}
	if (!UGameplayStatics::SaveGameToSlot(SaveGame, PestEffectsSlot, 0)) UE_LOG(LogPest, Warning, TEXT("Upgrades could not be saved"));
}

void UPestEffectsSubsystem::Changed(APestEffectsOwner& Owner)
{
	bDirty = true;
	Owner.Publish();
	ClearCache();
}

float UPestEffectsSubsystem::Read(FName Stat, const AActor* Player, bool bMult)
{
	if (!IsReady()) return bMult ? 1.f : 0.f;
	const APestEffectsOwner* Who = FindPlayer(Player);
	const unsigned Conditions = Who ? Who->Conditions : (Team->bLastOrders ? PestFx::LastOrders : 0u);
	const FStatKey Key{Stat, Who, Conditions, bMult};
	if (const float* Known = Cache.Find(Key)) return *Known;
	const PestFx::Str Name = Spell(Stat);
	const PestFx::Owner* Core = Who ? &Who->Core : nullptr;
	const double Value = bMult ? Rules().Mult(Name, Team->Core, Core, Conditions) : Rules().Add(Name, Team->Core, Core, Conditions);
	return Cache.Add(Key, static_cast<float>(Value));
}

void UPestEffectsSubsystem::Notify(FName Event, AActor* Player, const FVector& Location, AActor* Subject, FName Kind)
{
	if (!IsServer()) return;
	if (!IsReady())
	{
		if (Waiting.Num() < 64) Waiting.Add({Event, Kind, Player, Subject, Location});
		return;
	}
	APestEffectsOwner* Who = FindPlayer(Player);
	APestEffectsOwner* Other = FindPlayer(Subject);
	PestFx::Event What;
	What.Name = Spell(Event);
	What.Kind = Kind.IsNone() ? PestFx::Str() : Spell(Kind);
	What.Player = Who ? &Who->Core : nullptr;
	What.Other = Other && Other != Who ? &Other->Core : nullptr;
	What.Now = Now();
	What.Random = [] { return static_cast<double>(FMath::FRand()); };
	Run(Rules().Notify(What, Team->Core), Player, Location, Subject);
	if (What.Name == "Day.Started" && !Who)
		for (const TObjectPtr<APestEffectsOwner>& P : Players) if (P) StartDay(*P);
	Rules().CountGoals(What.Name, Team->Core);
	const auto Drop = Data.DropRolls.find(What.Name);
	if (Drop != Data.DropRolls.end())
		for (const TObjectPtr<APestEffectsOwner>& P : Players)
		{
			if (!P) continue;
			const PestFx::Gift Won = Rules().Roll(What.Name, Team->Core, &P->Core, What.Random);
			Give(*P, Drop->second.Name, Won.Item, Won.Essence);
		}
	Changed(*Team);
	if (Who) Changed(*Who);
	if (Other) Changed(*Other);
}

void UPestEffectsSubsystem::StartDay(APestEffectsOwner& Player)
{
	PestFx::Event What;
	What.Name = "Day.Started";
	What.Player = &Player.Core;
	What.Now = Now();
	What.Random = [] { return static_cast<double>(FMath::FRand()); };
	Run(Rules().Notify(What, Team->Core), Player.PlayerState ? Player.PlayerState->GetPawn() : nullptr, FVector::ZeroVector, nullptr);
	Changed(Player);
}

void UPestEffectsSubsystem::Give(APestEffectsOwner& Player, const PestFx::Str& From, const PestFx::Str& Item, int32 Essence)
{
	if (!Item.empty()) ++Player.Core.Counters[PestPendingItem + Item];
	Player.Core.Essence += Essence;
	Player.ClientGift(UTF8_TO_TCHAR(From.c_str()), FName(UTF8_TO_TCHAR(Item.c_str())), Essence, Receiver(Player) == nullptr);
	UE_LOG(LogPest, Log, TEXT("%hs: player %d gets %hs, %d Essence"), From.c_str(), Players.IndexOfByKey(&Player), Item.empty() ? "no item" : Item.c_str(), Essence);
	Changed(Player);
}

APawn* UPestEffectsSubsystem::Receiver(const APestEffectsOwner& Player) const
{
	APawn* Pawn = Player.PlayerState ? Player.PlayerState->GetPawn() : nullptr;
	if (!Pawn) return nullptr;
	for (const UActorComponent* Part : Pawn->GetComponents()) if (OnAction.IsBoundToObject(Part)) return Pawn;
	return nullptr;
}

void UPestEffectsSubsystem::HandOver(APestEffectsOwner& Player)
{
	std::map<PestFx::Str, int>& Counters = Player.Core.Counters;
	auto It = Counters.lower_bound(PestPendingItem);
	const auto IsItem = [&Counters](const auto& At) { return At != Counters.end() && At->first.compare(0, PestPendingItem.size(), PestPendingItem) == 0; };
	if (!IsItem(It)) return;
	APawn* Pawn = Receiver(Player);
	if (!Pawn || Pawn->GetGameTimeSinceCreation() < PestHandOverDelay) return;
	std::vector<PestFx::Action> Gifts;
	while (IsItem(It))
	{
		PestFx::Action Gift;
		Gift.Do = "GiveItem";
		Gift.Item = It->first.substr(PestPendingItem.size());
		Gift.Count = It->second;
		if (Gift.Count > 0) Gifts.push_back(Gift);
		It = Counters.erase(It);
	}
	bDirty = true;
	Run(Gifts, Pawn, Pawn->GetActorLocation(), nullptr);
}

void UPestEffectsSubsystem::Run(const std::vector<PestFx::Action>& Actions, AActor* Player, const FVector& Location, AActor* Subject)
{
	for (const PestFx::Action& A : Actions)
	{
		// The farm isn't loaded during the arena, so its growth waits.
		if (A.Do == "GrowAll" && !CoinsProperty())
		{
			Team->Core.Counters[PestPendingGrowth] += FMath::RoundToInt32(A.Percent * 1000);
			continue;
		}
		// Nor is a player's backpack.
		APestEffectsOwner* Who = A.Do == "GiveItem" ? FindPlayer(Player) : nullptr;
		if (Who && !Receiver(*Who))
		{
			Who->Core.Counters[PestPendingItem + A.Item] += FMath::Max(A.Count, 1);
			bDirty = true;
			continue;
		}
		FPestEffectAction Out;
		Out.Action = FName(UTF8_TO_TCHAR(A.Do.c_str()));
		Out.Item = FName(UTF8_TO_TCHAR(A.Item.c_str()));
		Out.Scope = FName(UTF8_TO_TCHAR(A.Scope.c_str()));
		Out.Player = Player;
		Out.Subject = Subject;
		Out.Location = Location;
		Out.Radius = static_cast<float>(A.Radius * 100);
		Out.Percent = static_cast<float>(A.Percent);
		Out.Count = A.Count;
		OnAction.Broadcast(Out);
		OnActionEvent.Broadcast(Out);
	}
}

bool UPestEffectsSubsystem::UseConsumable(FName Id, AActor* Player, const FVector& Location, AActor* Target)
{
	APestEffectsOwner* Who = FindPlayer(Player);
	if (!IsReady() || !IsServer() || !Who) return false;
	// Don't use up an item that can't do anything here: no farm or restaurant in the arena, or no table aimed at.
	const auto Item = Data.Consumables.find(Spell(Id));
	if (Item == Data.Consumables.end()) return false;
	for (const PestFx::Trigger& T : Item->second.Actions)
		if (!CoinsProperty() || !(OnAction.IsBound() || OnActionEvent.IsBound()) || ((T.Scope == "table" || T.Scope == "guest") && !Target)) return false;
	std::vector<PestFx::Action> Actions;
	if (!Rules().Use(Spell(Id), Team->Core, Who->Core, Now(), Actions)) return false;
	Run(Actions, Player, Location, Target);
	Changed(*Team);
	Changed(*Who);
	return true;
}

void UPestEffectsSubsystem::Buy(FName Upgrade, APestEffectsOwner& Player)
{
	if (!IsReady() || !IsServer()) return;
	int Coins = 0;
	if (Rules().BuyLevel(Spell(Upgrade), Team->Core, &Player.Core, GetCoins(), Coins) != PestFx::Buy::Ok) return;
	AddCoins(-Coins);
	Rules().UpdateAreas(Team->Core);
	Changed(*Team);
	Changed(Player);
	if (UPestSwapSubsystem* Swap = UPestSwapSubsystem::Get(this)) Swap->UseNew(Upgrade);
	Save();
}

// The bank is the Coins variable of BP_FarmGameState. The arena has none.
FIntProperty* UPestEffectsSubsystem::CoinsProperty() const
{
	const AGameStateBase* State = GetWorld() ? GetWorld()->GetGameState() : nullptr;
	return State ? FindFProperty<FIntProperty>(State->GetClass(), TEXT("Coins")) : nullptr;
}

int32 UPestEffectsSubsystem::GetCoins() const
{
	const FIntProperty* Coins = CoinsProperty();
	return Coins ? Coins->GetPropertyValue_InContainer(GetWorld()->GetGameState()) : 0;
}

void UPestEffectsSubsystem::AddCoins(int32 Amount)
{
	if (const FIntProperty* Coins = IsServer() ? CoinsProperty() : nullptr)
		Coins->SetPropertyValue_InContainer(GetWorld()->GetGameState(), FMath::Max(0, GetCoins() + Amount));
}
