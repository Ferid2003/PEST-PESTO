#include "Effects/PestEffectsState.h"

#include "Effects/PestUpgradeBoard.h"
#include "PestPesto.h"
#include "Engine/Engine.h"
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

static const TCHAR* const PestEffectsSlot = TEXT("PestPestoEffects");
// Actors with these tags mark an area by their bounds. Any actor works, such as a trigger box.
static const FName PestFarmZone(TEXT("PestFarmZone"));
static const FName PestKitchenZone(TEXT("PestKitchenZone"));
// Growth earned in the arena waits here until the farm is loaded again. In thousandths.
static const char* const PestPendingGrowth = "Pending.GrowAll";

static PestFx::Str PestToStd(const FString& In) { return PestFx::Str(TCHAR_TO_UTF8(*In)); }
static PestFx::Str PestToStd(FName In) { return PestToStd(In.ToString()); }

// ------------------------------------------------------------------ owner
APestEffectsOwner::APestEffectsOwner()
{
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(10.f);
}

void APestEffectsOwner::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutProps) const
{
	Super::GetLifetimeReplicatedProps(OutProps);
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
	if (Fx->Rules().ChoosePath(PestToStd(Upgrade), Index, Fx->GetTeam()->Core, &Core))
	{
		Fx->Changed(*Fx->GetTeam());
		Fx->Changed(*this);
	}
}

void APestEffectsOwner::ServerChoosePerk_Implementation(FName Job, uint8 AtLevel, uint8 Index)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (Fx && Fx->IsReady() && !bTeam && Fx->Rules().ChoosePerk(PestToStd(Job), AtLevel, Index, Core)) Fx->Changed(*this);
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
		if (!P) Players.RemoveAt(I);
		else if (!IsValid(P->GetOwner())) P->Destroy();   // left the game; EndPlay saves and unregisters
	}
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* PC = It->Get();
		if (!PC || !PC->PlayerState || FindPlayer(PC)) continue;
		int32 Slot = 0;
		while (Players.ContainsByPredicate([Slot](const TObjectPtr<APestEffectsOwner>& P) { return P && P->Slot == Slot; })) ++Slot;

		APestEffectsOwner* New = GetWorld()->SpawnActorDeferred<APestEffectsOwner>(APestEffectsOwner::StaticClass(), FTransform::Identity, PC);
		if (!New) continue;
		New->PlayerState = PC->PlayerState;
		New->Slot = Slot;
		if (SaveGame->Players.IsValidIndex(Slot)) New->Core.Read(PestToStd(SaveGame->Players[Slot]), Now());
		New->FinishSpawning(FTransform::Identity);
		New->Publish();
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
	if (Rules().Tick(Team->Core, Now())) Changed(*Team);
	for (const TObjectPtr<APestEffectsOwner>& P : Players) if (P && Rules().Tick(P->Core, Now())) Changed(*P);

	int& Pending = Team->Core.Counters[PestPendingGrowth];
	if (Pending > 0 && OnAction.IsBound() && CoinsProperty())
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
		if (!P || P->Slot < 0) continue;
		if (SaveGame->Players.Num() <= P->Slot) SaveGame->Players.SetNum(P->Slot + 1);
		SaveGame->Players[P->Slot] = UTF8_TO_TCHAR(P->Core.Write(true, Now()).c_str());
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
	const PestFx::Str Name = PestToStd(Stat);
	const PestFx::Owner* Core = Who ? &Who->Core : nullptr;
	const double Value = bMult ? Rules().Mult(Name, Team->Core, Core, Conditions) : Rules().Add(Name, Team->Core, Core, Conditions);
	return Cache.Add(Key, static_cast<float>(Value));
}

void UPestEffectsSubsystem::Notify(FName Event, AActor* Player, const FVector& Location, AActor* Subject, FName Kind)
{
	if (!IsReady() || !IsServer()) return;
	APestEffectsOwner* Who = FindPlayer(Player);
	APestEffectsOwner* Other = FindPlayer(Subject);
	PestFx::Event What;
	What.Name = PestToStd(Event);
	What.Kind = Kind.IsNone() ? PestFx::Str() : PestToStd(Kind);
	What.Player = Who ? &Who->Core : nullptr;
	What.Other = Other && Other != Who ? &Other->Core : nullptr;
	What.Now = Now();
	What.Random = [] { return static_cast<double>(FMath::FRand()); };
	Run(Rules().Notify(What, Team->Core), Player, Location, Subject);
	if (What.Name == "Day.Started" && !Who)
		for (const TObjectPtr<APestEffectsOwner>& P : Players)
		{
			if (!P) continue;
			What.Player = &P->Core;
			Run(Rules().Notify(What, Team->Core), P->PlayerState ? P->PlayerState->GetPawn() : nullptr, Location, nullptr);
			Changed(*P);
		}
	Changed(*Team);
	if (Who) Changed(*Who);
	if (Other) Changed(*Other);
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
	}
}

bool UPestEffectsSubsystem::UseConsumable(FName Id, AActor* Player, const FVector& Location, AActor* Target)
{
	APestEffectsOwner* Who = FindPlayer(Player);
	if (!IsReady() || !IsServer() || !Who) return false;
	std::vector<PestFx::Action> Actions;
	if (!Rules().Use(PestToStd(Id), Team->Core, Who->Core, Now(), Actions)) return false;
	Run(Actions, Player, Location, Target);
	Changed(*Team);
	Changed(*Who);
	return true;
}

void UPestEffectsSubsystem::Buy(FName Upgrade, APestEffectsOwner& Player)
{
	if (!IsReady() || !IsServer()) return;
	int Coins = 0;
	if (Rules().BuyLevel(PestToStd(Upgrade), Team->Core, &Player.Core, GetCoins(), Coins) != PestFx::Buy::Ok) return;
	AddCoins(-Coins);
	Rules().UpdateAreas(Team->Core);
	Changed(*Team);
	Changed(Player);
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
