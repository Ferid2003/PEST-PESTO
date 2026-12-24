#include "Restaurant/PestRestaurant.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Effects/PestEffects.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Net/Core/PushModel/PushModel.h"
#include "Net/UnrealNetwork.h"
#include "PestPesto.h"
#include "Player/PestInventoryComponent.h"
#include "Player/PestPlayerBodyComponent.h"
#include "Restaurant/PestChefComponent.h"
#include "Restaurant/PestGuest.h"
#include "Sound/SoundBase.h"
#include "UObject/StructOnScope.h"

namespace PestRoom
{
	static const TCHAR* const SaveSlot = TEXT("PestPesto_Restaurant");
	/** The morning stops here until someone turns the sign. */
	static constexpr double PrepHour = 9.0;
	/** Night falls at 21. It waits while guests are still inside. */
	static constexpr double LatestHour = 20.9;
	/** The restaurant is done for today from here on. */
	static constexpr double EveningHour = 20.0;
	static constexpr float Reach = 600.f;

	static FString ToText(const std::string& In) { return UTF8_TO_TCHAR(In.c_str()); }
	static FName ToName(const std::string& In) { return FName(UTF8_TO_TCHAR(In.c_str())); }
	static std::string ToPlain(const FString& In) { return std::string(TCHAR_TO_UTF8(*In)); }

	// The day clock is a Blueprint, so its variables are read by name.
	static double Read(const UObject* From, FName Variable, double Otherwise)
	{
		const FNumericProperty* Property = FindFProperty<FNumericProperty>(From->GetClass(), Variable);
		if (!Property) { return Otherwise; }
		const void* Value = Property->ContainerPtrToValuePtr<void>(From);
		return Property->IsFloatingPoint() ? Property->GetFloatingPointPropertyValue(Value) : static_cast<double>(Property->GetSignedIntPropertyValue(Value));
	}
	static void Write(UObject* To, FName Variable, double Number)
	{
		const FNumericProperty* Property = FindFProperty<FNumericProperty>(To->GetClass(), Variable);
		if (!Property) { return; }
		void* Value = Property->ContainerPtrToValuePtr<void>(To);
		if (Property->IsFloatingPoint()) { Property->SetFloatingPointPropertyValue(Value, Number); }
		else { Property->SetIntPropertyValue(Value, static_cast<int64>(Number)); }
		MARK_PROPERTY_DIRTY(To, Property);
	}
}

using namespace PestRoom;

bool FPestBytes::NetSerialize(FArchive& Ar, UPackageMap* Map, bool& bOutSuccess)
{
	uint32 Size = static_cast<uint32>(Data.Num());
	Ar.SerializeIntPacked(Size);
	if (Ar.IsLoading())
	{
		if (Ar.IsError() || Size > 32768) { Ar.SetError(); bOutSuccess = false; return true; }
		Data.SetNumUninitialized(static_cast<int32>(Size));
	}
	Ar.Serialize(Data.GetData(), Size);
	bOutSuccess = !Ar.IsError();
	return true;
}

// ---------------------------------------------------------------- upgrades

float APestRestaurant::FBridge::Mult(const char* Stat, int Player) const { return UPestEffects::StatMult(&Owner, FName(Stat), Owner.PawnOf(Player)); }
float APestRestaurant::FBridge::Add(const char* Stat, int Player) const { return UPestEffects::StatAdd(&Owner, FName(Stat), Owner.PawnOf(Player)); }
bool APestRestaurant::FBridge::Flag(const char* Id, int Player) const { return UPestEffects::HasFlag(&Owner, FName(Id), Owner.PawnOf(Player)); }
int APestRestaurant::FBridge::Reputation() const { return UPestEffects::GetReputation(&Owner); }

// ---------------------------------------------------------------- start and end

APestRestaurant::APestRestaurant()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(10.f);
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Bridge = MakeUnique<FBridge>(*this);
#if WITH_EDITORONLY_DATA
	bIsSpatiallyLoaded = false;
#endif
}

APestRestaurant::~APestRestaurant() = default;

void APestRestaurant::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(APestRestaurant, KitchenBytes);
	DOREPLIFETIME(APestRestaurant, StockBytes);
	DOREPLIFETIME(APestRestaurant, DiningBytes);
	DOREPLIFETIME(APestRestaurant, DayBytes);
	DOREPLIFETIME(APestRestaurant, Crew);
}

APestRestaurant* APestRestaurant::Get(const UObject* World)
{
	const UWorld* Level = World ? World->GetWorld() : nullptr;
	if (!Level) { return nullptr; }
	const TActorIterator<APestRestaurant> It(Level);
	return It ? *It : nullptr;
}

bool APestRestaurant::LoadData()
{
	FString Json;
	const FString File = FPaths::ProjectContentDir() / TEXT("Data/restaurant_data.json");
	if (!FFileHelper::LoadFileToString(Json, *File)) { UE_LOG(LogPest, Error, TEXT("Restaurant: %s is missing."), *File); return false; }
	std::string Error;
	if (!Data.Load(ToPlain(Json), Error)) { UE_LOG(LogPest, Error, TEXT("Restaurant: %s"), *ToText(Error)); return false; }

	for (int32 Item = 0; Item < static_cast<int32>(Data.items.size()); ++Item)
	{
		const pr::ItemDef& Def = Data.items[Item];
		std::string Path, Vessel;
		if (Def.kind == pr::ItemKind::Dish) { Path = Data.dishes[Def.def].mesh; Vessel = Data.dishes[Def.def].vessel; }
		else if (Def.kind == pr::ItemKind::Drink) { Vessel = Data.drinks[Def.def].vessel; }
		else { continue; }
		UStaticMesh* Mesh = ModelNamed(ToName(Def.id));
		if (!Mesh && !Path.empty()) { Mesh = LoadObject<UStaticMesh>(nullptr, *ToText(Path)); }
		if (!Mesh) { Mesh = ModelNamed(ToName(Vessel)); }
		if (Mesh) { ItemModels.Add(Item, Mesh); }
	}
	return true;
}

void APestRestaurant::BeginPlay()
{
	Super::BeginPlay();
	Spots = APestSpot::Collect(GetWorld());
	for (uint8 Kind = 0; Kind <= static_cast<uint8>(EPestSpotKind::Queue); ++Kind)
	{
		const TArray<APestSpot*>& Group = SpotsOf(static_cast<EPestSpotKind>(Kind));
		Every.Append(Group);
		if (Kind <= static_cast<uint8>(EPestSpotKind::Sink)) { Stations.Append(Group); }
	}
	bLoaded = LoadData();
	if (!bLoaded) { return; }
	if (HasAuthority()) { StartRules(); }
	else
	{
		// Bytes that arrived before the content was loaded.
		OnRep_Kitchen();
		OnRep_Stock();
		OnRep_Dining();
		OnRep_Day();
	}
}

void APestRestaurant::StartRules()
{
	Sim = MakeUnique<pr::Sim>(Data, *Bridge, static_cast<uint32_t>(FMath::Rand32()));
	for (const APestSpot* Spot : Stations) { Sim->AddStation(static_cast<pr::StationKind>(Spot->Kind)); }
	for (const APestSpot* Spot : SpotsOf(EPestSpotKind::Table))
	{
		Sim->AddTable(FMath::Max(1, Spot->Places.Num()), Spot->bFromStart);
		if (Spot->bFromStart) { ++BaseTables; }
	}
	SentQuiet.resize(static_cast<size_t>(pr::Section::Count));
	Load();
	if (FPestEffectActionEvent* Actions = UPestEffects::OnAction(this)) { ActionHandle = Actions->AddUObject(this, &APestRestaurant::OnEffectAction); }
	if (Stations.IsEmpty() || BaseTables == 0) { UE_LOG(LogPest, Warning, TEXT("Restaurant: the level has %d stations and %d tables. Run setup_restaurant.py."), Stations.Num(), BaseTables); }
}

void APestRestaurant::EndPlay(const EEndPlayReason::Type Reason)
{
	if (FPestEffectActionEvent* Actions = HasAuthority() ? UPestEffects::OnAction(this) : nullptr) { Actions->Remove(ActionHandle); }
	if (HasAuthority() && Sim)
	{
		// The way to the arena leads through the night. Quitting doesn't: that evening goes on next time.
		const AActor* Heaven = Reason == EEndPlayReason::LevelTransition ? Sky.Get() : nullptr;
		Save(Heaven && (bServedToday || Read(Heaven, TEXT("Clock"), PrepHour) >= EveningHour));
	}
	Super::EndPlay(Reason);
}

void APestRestaurant::Save(bool bNight)
{
	bSaveSoon = false;
	SaveWait = 5.f;
	if (!bSaves || !Sim) { return; }
	UPestRestaurantSave* File = Cast<UPestRestaurantSave>(UGameplayStatics::CreateSaveGameObject(UPestRestaurantSave::StaticClass()));
	if (!File) { return; }
	File->Rules = ToText(Sim->Save());
	File->DayStarted = DayStarted;
	File->bNight = bNight;
	if (!UGameplayStatics::SaveGameToSlot(File, SaveSlot, 0)) { UE_LOG(LogPest, Warning, TEXT("Restaurant: could not save.")); }
}

void APestRestaurant::Load()
{
	if (!bSaves || !UGameplayStatics::DoesSaveGameExist(SaveSlot, 0)) { Sim->Welcome(); return; }
	const UPestRestaurantSave* File = Cast<UPestRestaurantSave>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0));
	std::string Error;
	if (!File || !Sim->Load(ToPlain(File->Rules), Error))
	{
		UE_LOG(LogPest, Warning, TEXT("Restaurant: the save was not used. %s"), *ToText(Error));
		return;
	}
	DayStarted = File->DayStarted;
	if (File->bNight)
	{
		// Service already turned the page. Without it the night still passed.
		if (!Sim->bServed) { Sim->SkipDay(); }
		Sim->bServed = false;
	}
	bServedToday = Sim->bServed;
}

// ---------------------------------------------------------------- finding things

int32 APestRestaurant::NumberOf(const APlayerState* Player) const
{
	return Player ? Crew.IndexOfByPredicate([Player](const TObjectPtr<APlayerState>& Entry) { return Entry.Get() == Player; }) : -1;
}

APawn* APestRestaurant::PawnOf(int32 Player) const
{
	return Crew.IsValidIndex(Player) && Crew[Player] ? Crew[Player]->GetPawn() : nullptr;
}

const TArray<APestSpot*>& APestRestaurant::SpotsOf(EPestSpotKind Kind) const
{
	static const TArray<APestSpot*> None;
	const TArray<APestSpot*>* Found = Spots.Find(Kind);
	return Found ? *Found : None;
}

APestSpot* APestRestaurant::StationSpot(int32 Station) const { return Stations.IsValidIndex(Station) ? Stations[Station] : nullptr; }

APestSpot* APestRestaurant::TableSpot(int32 Table) const
{
	const TArray<APestSpot*>& All = SpotsOf(EPestSpotKind::Table);
	return All.IsValidIndex(Table) ? All[Table] : nullptr;
}

APestGuest* APestRestaurant::GuestOf(int32 Party) const
{
	APestGuest* First = nullptr;
	for (TActorIterator<APestGuest> It(GetWorld()); It; ++It)
	{
		if (It->Party == Party && (!First || It->Seat < First->Seat)) { First = *It; }
	}
	return First;
}

float APestRestaurant::DistanceTo(const FVector& Point) const
{
	float Best = TNumericLimits<float>::Max();
	for (const APestSpot* Spot : Every)
	{
		if (Spot->Kind != EPestSpotKind::Entrance && Spot->Kind != EPestSpotKind::Queue) { Best = FMath::Min(Best, Spot->DistanceTo(Point)); }
	}
	return Best;
}

UStaticMesh* APestRestaurant::ModelNamed(FName Name) const
{
	const TObjectPtr<UStaticMesh>* Found = Models.Find(Name);
	return Found ? Found->Get() : nullptr;
}

UStaticMesh* APestRestaurant::ModelOf(int32 Item) const
{
	const TObjectPtr<UStaticMesh>* Found = ItemModels.Find(Item);
	return Found ? Found->Get() : nullptr;
}

// ---------------------------------------------------------------- every frame

void APestRestaurant::Tick(float Seconds)
{
	Super::Tick(Seconds);
	if (!bLoaded) { return; }
	View.Tick(Data, Seconds);
	if (Sim)
	{
		RestWait -= Seconds;
		SlowWait -= Seconds;
		if (SlowWait <= 0.f) { SlowWait = .5f; UpdateCrew(); UpdateTables(); UpdateHelper(); }
		Sim->Tick(Seconds);
		DriveDay();
		MoveGuests(Seconds);
		FlushEvents();
		ShowCarry();
		Publish(Seconds);
		SaveWait -= Seconds;
		if (bSaveSoon && SaveWait <= 0.f) { Save(); }
	}
	PropWait -= Seconds;
	if (PropWait <= 0.f && GetNetMode() != NM_DedicatedServer) { PropWait = .1f; DressRoom(); ShowTools(); }
}

void APestRestaurant::UpdateCrew()
{
	const AGameStateBase* State = GetWorld()->GetGameState();
	if (!State) { return; }
	for (int32 Player = 0; Player < Crew.Num(); ++Player)
	{
		if (Crew[Player] && State->PlayerArray.Contains(Crew[Player])) { continue; }
		if (Crew[Player] || !Sim->HandsOf(Player).empty()) { Sim->DropPlayer(Player); }
		Crew[Player] = nullptr;
	}
	int32 Here = 0;
	for (const TObjectPtr<APlayerState>& Player : State->PlayerArray)
	{
		if (!Player || Player->IsOnlyASpectator() || Player->IsInactive()) { continue; }
		++Here;
		if (NumberOf(Player) >= 0) { continue; }
		const int32 Free = Crew.IndexOfByPredicate([](const TObjectPtr<APlayerState>& Entry) { return !Entry; });
		if (Free == INDEX_NONE) { Crew.Add(Player); }
		else { Crew[Free] = Player; }
	}
	Sim->SetPlayers(Here);

	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* Player = It->Get();
		if (!Player || Player->FindComponentByClass<UPestChefComponent>()) { continue; }
		UPestChefComponent* Chef = NewObject<UPestChefComponent>(Player, TEXT("PestChef"));
		Chef->RegisterComponent();
	}
}

void APestRestaurant::UpdateTables()
{
	Sim->SetTables(FMath::Min(SpotsOf(EPestSpotKind::Table).Num(), BaseTables + FMath::RoundToInt(UPestEffects::StatAdd(this, TEXT("Dining.Tables")))));
}

// ---------------------------------------------------------------- sending the view

void APestRestaurant::Publish(float Seconds)
{
	SinceFull += Seconds;
	PublishWait -= Seconds;
	if (PublishWait > 0.f) { return; }
	PublishWait = .2f;
	// Clocks run on by themselves on every machine. This corrects them.
	const bool bRefresh = SinceFull >= 2.f;
	if (bRefresh) { SinceFull = 0.f; }
	// Counting what the kitchen could still cook is the slow part, and nobody reads it five times a second.
	const bool bDay = DayTurn-- <= 0;
	if (bDay) { DayTurn = 4; }

	FPestBytes* const Bytes[] = { &KitchenBytes, &StockBytes, &DiningBytes, &DayBytes };
	for (int32 Index = 0; Index < static_cast<int32>(pr::Section::Count); ++Index)
	{
		const pr::Section Part = static_cast<pr::Section>(Index);
		if (Part == pr::Section::Day && !bDay) { continue; }
		std::string Quiet = pr::Pack(*Sim, Part, Crew.Num(), Reports, false);
		if (Quiet == SentQuiet[Index] && !bRefresh) { continue; }
		SentQuiet[Index] = MoveTemp(Quiet);
		const std::string Full = pr::Pack(*Sim, Part, Crew.Num(), Reports, true);
		FPestBytes New;
		New.Data.Append(reinterpret_cast<const uint8*>(Full.data()), static_cast<int32>(Full.size()));
		if (New == *Bytes[Index]) { continue; }
		*Bytes[Index] = MoveTemp(New);
		Receive(Part, *Bytes[Index]);
	}
}

void APestRestaurant::Receive(pr::Section Part, const FPestBytes& Bytes)
{
	if (!bLoaded || Bytes.Data.IsEmpty()) { return; }
	if (!pr::Unpack(View, Data, Part, Bytes.Data.GetData(), static_cast<size_t>(Bytes.Data.Num())))
	{
		UE_LOG(LogPest, Warning, TEXT("Restaurant: could not read update %d. Do all players have the same game version?"), static_cast<int32>(Part));
	}
}

void APestRestaurant::OnRep_Kitchen() { Receive(pr::Section::Kitchen, KitchenBytes); }
void APestRestaurant::OnRep_Stock() { Receive(pr::Section::Stock, StockBytes); }
void APestRestaurant::OnRep_Dining() { Receive(pr::Section::Dining, DiningBytes); }
void APestRestaurant::OnRep_Day() { Receive(pr::Section::Day, DayBytes); }

// ---------------------------------------------------------------- the day clock

AActor* APestRestaurant::FindSky()
{
	if (Sky.IsValid()) { return Sky.Get(); }
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->GetClass()->GetFName() == TEXT("BP_DayNight_C")) { Sky = *It; return *It; }
	}
	return nullptr;
}

void APestRestaurant::StartDay(int32 Day)
{
	if (Day <= DayStarted) { return; }
	DayStarted = Day;
	Save();
	UPestEffects::Notify(this, TEXT("Day.Started"), nullptr, GetActorLocation());
}

/** The sky follows the restaurant while it is open, waits during prep, and runs free in the evening and at night. */
void APestRestaurant::DriveDay()
{
	static const FName ClockName(TEXT("Clock")), DayName(TEXT("Day"));
	if (Sim->IsLastOrders() != bLastOrdersTold)
	{
		bLastOrdersTold = Sim->IsLastOrders();
		UPestEffects::SetLastOrders(this, bLastOrdersTold);
	}
	if (!Sky.IsValid() && SlowWait < .5f) { return; }
	AActor* Heaven = FindSky();
	if (!Heaven)
	{
		// A map without a sky has no night: the next morning follows straight away.
		if (!Sim->IsOpen()) { Sim->bServed = bServedToday = false; StartDay(Sim->day); }
		return;
	}

	const int32 Day = static_cast<int32>(Read(Heaven, DayName, 1.0));
	if (SkyDay < 0)
	{
		// A loaded game goes on where the restaurant stopped. After service that is the evening of the day before the one on the calendar.
		const int32 Known = bServedToday ? Sim->day - 1 : Sim->day;
		SkyDay = FMath::Max(Day, Known);
		if (Day < Known) { Write(Heaven, DayName, Known); }
		if (Day > Known) { Sim->bServed = bServedToday = false; Sim->day = Day; }
		if (bServedToday) { Write(Heaven, ClockName, FMath::Max(EveningHour, Read(Heaven, ClockName, EveningHour))); }
		else { StartDay(SkyDay); }
	}
	else if (Day < SkyDay)
	{
		// Something loaded an older day after us.
		Write(Heaven, DayName, SkyDay);
	}
	else if (Day > SkyDay)
	{
		SkyDay = Day;
		if (!Sim->IsOpen() && !bServedToday) { Sim->SkipDay(); }
		if (!Sim->IsOpen()) { Sim->day = Day; }
		Sim->bServed = bServedToday = false;
		StartDay(Day);
		// A new day starts in the morning, however it came.
		if (Read(Heaven, ClockName, PrepHour) >= EveningHour) { Write(Heaven, ClockName, PrepHour); }
	}

	const double Clock = Read(Heaven, ClockName, PrepHour);
	if (Sim->IsOpen())
	{
		// Someone used the skip to closing time.
		if (ClockSet >= 0.0 && Clock > ClockSet + .4) { Sim->LastCall(); }
		ClockSet = FMath::Min(static_cast<double>(Sim->Clock()), LatestHour);
		Write(Heaven, ClockName, ClockSet);
	}
	else
	{
		ClockSet = -1.0;
		if (!bServedToday && Clock > PrepHour && Clock < 12.0) { Write(Heaven, ClockName, PrepHour); }
	}
	Sim->bEvening = !Sim->IsOpen() && (bServedToday || Clock >= EveningHour);
}

/** The night fight is optional: this ends the day without it, for the whole team. */
bool APestRestaurant::RestUntilMorning()
{
	AActor* Heaven = FindSky();
	// Two players can ask at the same moment. Only the first one turns the page.
	if (!Heaven || SkyDay < 0 || RestWait > 0.f) { return false; }
	RestWait = 5.f;
	Save();
	if (UFunction* Begin = Heaven->FindFunction(TEXT("StartNewDay")))
	{
		FStructOnScope Room(Begin);
		Heaven->ProcessEvent(Begin, Room.GetStructMemory());
	}
	else
	{
		Write(Heaven, TEXT("Day"), SkyDay + 1);
		Write(Heaven, TEXT("Clock"), PrepHour);
	}
	if (static_cast<int32>(Read(Heaven, TEXT("Day"), SkyDay)) <= SkyDay) { UE_LOG(LogPest, Warning, TEXT("Restaurant: BP_DayNight did not start a new day right away.")); }
	DriveDay();
	return true;
}

// ---------------------------------------------------------------- guests

TArray<FVector> APestRestaurant::EntrancePath() const
{
	TArray<FVector> Path;
	for (const APestSpot* Spot : SpotsOf(EPestSpotKind::Entrance))
	{
		for (int32 Point = 0; Point < Spot->Places.Num(); ++Point) { Path.Add(Spot->PlaceAt(Point).GetLocation()); }
	}
	if (Path.IsEmpty()) { Path.Add(GetActorLocation()); }
	return Path;
}

int32 APestRestaurant::QueueStop(const TArray<FVector>& Path, int32 Place) const
{
	const TArray<APestSpot*>& Queue = SpotsOf(EPestSpotKind::Queue);
	if (Queue.IsEmpty()) { return FMath::Max(0, Path.Num() - 2); }
	const FVector Goal = Queue[0]->PlaceAt(Place).GetLocation();
	int32 Best = 0;
	for (int32 Point = 1; Point < Path.Num(); ++Point) { if (FVector::DistSquared(Path[Point], Goal) < FVector::DistSquared(Path[Best], Goal)) { Best = Point; } }
	return Best;
}

void APestRestaurant::SpawnGroup(const pr::Party& Who)
{
	FGroup& Group = Groups.Add(Who.id);
	// The first place in the queue that nobody stands on.
	TSet<int32> Taken;
	for (const TPair<int32, FGroup>& Other : Groups) { if (Other.Key != Who.id && Other.Value.Table < 0) { Taken.Add(Other.Value.QueuePlace); } }
	while (Taken.Contains(Group.QueuePlace)) { ++Group.QueuePlace; }

	TArray<TObjectPtr<UPestPlayerLook>> Looks = GuestLooks;
	if (Looks.IsEmpty())
	{
		// Better a guest who looks like a player than none.
		for (int32 Player = 0; Player < Crew.Num() && Looks.IsEmpty(); ++Player)
		{
			if (const UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(PawnOf(Player))) { Looks = Body->Looks; }
		}
	}

	const TArray<FVector> Path = EntrancePath();
	const FVector Along = Path.Num() > 1 ? (Path[1] - Path[0]).GetSafeNormal2D() : FVector::ForwardVector;
	for (int32 Person = 0; Person < static_cast<int32>(Who.guests.size()); ++Person)
	{
		FActorSpawnParameters How;
		How.Owner = this;
		How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		const FVector At = Path[0] - Along * 80.f * Person + FVector(0.f, 0.f, 90.f);
		APestGuest* Guest = GetWorld()->SpawnActor<APestGuest>(APestGuest::StaticClass(), At, Along.Rotation(), How);
		if (!Guest) { continue; }
		// A regular looks the same on every visit.
		const uint32 Face = Who.regular >= 0 ? HashCombineFast(77u, static_cast<uint32>(Who.regular * 8 + Person)) : FMath::Rand32();
		Guest->Setup(Who.id, Person, Looks.IsEmpty() ? nullptr : Looks[(Face >> 8) % static_cast<uint32>(Looks.Num())].Get(), static_cast<uint8>(Face), Who.bGolden);
		Group.People.Add(Guest);
	}
	Arrange(Who, Group);
}

/** Tells the people of a group what to do in their new state. */
void APestRestaurant::Arrange(const pr::Party& Who, FGroup& Group)
{
	Group.State = Who.state;
	const TArray<FVector> Path = EntrancePath();
	const int32 Stop = QueueStop(Path, Group.QueuePlace);
	const int32 OldTable = Group.Table;
	if (Who.table >= 0) { Group.Table = Who.table; }
	const APestSpot* Table = TableSpot(Group.Table);

	for (int32 Person = 0; Person < Group.People.Num(); ++Person)
	{
		APestGuest* Guest = Group.People[Person].Get();
		if (!Guest) { continue; }
		// One behind the other, so they don't squeeze through the door together.
		const float Wait = .75f * Person;
		TArray<FVector> Way;
		switch (Who.state)
		{
		case pr::PartyState::Arriving:
		{
			for (int32 Point = 0; Point <= Stop; ++Point) { Way.Add(Path[Point]); }
			const TArray<APestSpot*>& Queue = SpotsOf(EPestSpotKind::Queue);
			if (!Queue.IsEmpty())
			{
				const FTransform Place = Queue[0]->PlaceAt(Group.QueuePlace);
				Way.Add(Place.TransformPosition(FVector(-80.f * (Person / 2), 75.f * (Person % 2), 0.f)));
				Guest->Walk(MoveTemp(Way), Wait);
				Guest->FaceWhenThere(Place.Rotator());
			}
			else { Guest->Walk(MoveTemp(Way), Wait); }
			break;
		}
		case pr::PartyState::ToTable:
			for (int32 Point = Stop; Point < Path.Num(); ++Point) { Way.Add(Path[Point]); }
			if (Table)
			{
				for (const FVector& Point : Table->Route) { Way.Add(Table->GetActorTransform().TransformPosition(Point)); }
				Way.Add(Table->ApproachAt(Person));
			}
			Guest->Walk(MoveTemp(Way), Wait);
			if (Table) { Guest->SitWhenThere(Table->PlaceAt(Person)); }
			break;
		case pr::PartyState::Leaving:
		case pr::PartyState::StormedOut:
			if (OldTable >= 0 && Table)
			{
				Way.Add(Table->ApproachAt(Person));
				for (int32 Point = Table->Route.Num() - 1; Point >= 0; --Point) { Way.Add(Table->GetActorTransform().TransformPosition(Table->Route[Point])); }
				for (int32 Point = Path.Num() - 1; Point >= 0; --Point) { Way.Add(Path[Point]); }
			}
			else { for (int32 Point = Stop; Point >= 0; --Point) { Way.Add(Path[Point]); } }
			Guest->Walk(MoveTemp(Way), Wait);
			break;
		default: break;
		}

		EPestGuestMood Mood = EPestGuestMood::Calm;
		if (Who.state == pr::PartyState::Eating) { Mood = EPestGuestMood::Eating; }
		else if (Who.state == pr::PartyState::StormedOut) { Mood = EPestGuestMood::Angry; }
		else if (Who.state == pr::PartyState::Leaving && OldTable >= 0) { Mood = EPestGuestMood::Happy; }
		else if (Person == 0 && (Who.state == pr::PartyState::ReadyToOrder || Who.state == pr::PartyState::WantsBill)) { Mood = EPestGuestMood::Asking; }
		Guest->SetMood(Mood);
	}
}

void APestRestaurant::MoveGuests(float Seconds)
{
	std::vector<int> Arrived, Gone;
	TSet<int32> Known;
	for (const pr::Party& Who : Sim->parties)
	{
		Known.Add(Who.id);
		FGroup* Group = Groups.Find(Who.id);
		if (!Group) { SpawnGroup(Who); continue; }
		if (Group->State != Who.state) { Arrange(Who, *Group); continue; }
		const bool bThere = !Group->People.ContainsByPredicate([](const TWeakObjectPtr<APestGuest>& Entry) { return Entry.IsValid() && !Entry->IsThere(); });
		if (!bThere) { continue; }
		if (Who.state == pr::PartyState::Arriving || Who.state == pr::PartyState::ToTable) { Arrived.push_back(Who.id); }
		if (Who.state == pr::PartyState::Leaving || Who.state == pr::PartyState::StormedOut) { Gone.push_back(Who.id); }
	}
	for (const int Party : Arrived) { Sim->NotifyArrived(Party); }
	for (const int Party : Gone) { Sim->NotifyGone(Party); Known.Remove(Party); }
	for (auto It = Groups.CreateIterator(); It; ++It)
	{
		if (Known.Contains(It->Key)) { continue; }
		for (const TWeakObjectPtr<APestGuest>& Guest : It->Value.People) { if (Guest.IsValid()) { Guest->Destroy(); } }
		Gifts.Remove(It->Key);
		It.RemoveCurrent();
	}
}

// ---------------------------------------------------------------- what happened

void APestRestaurant::FlushEvents()
{
	// Upgrades can answer an event with something that raises the next one.
	for (int32 Round = 0; Round < 8 && !Bridge->Events.empty(); ++Round)
	{
		const std::vector<pr::GameEvent> Now = MoveTemp(Bridge->Events);
		Bridge->Events.clear();
		for (const pr::GameEvent& Event : Now) { Handle(Event); }
	}
}

void APestRestaurant::Handle(const pr::GameEvent& Event)
{
	const FName Id = ToName(Event.id);
	APawn* const Pawn = PawnOf(Event.player);
	const bool bDining = Event.id.compare(0, 7, "Dining.") == 0;
	AActor* Subject = nullptr;
	if (Event.party >= 0) { Subject = GuestOf(Event.party); }
	else if (Event.station >= 0) { Subject = bDining ? TableSpot(Event.station) : StationSpot(Event.station); }
	const FVector At = Subject ? Subject->GetActorLocation() : Pawn ? Pawn->GetActorLocation() : GetActorLocation();

	if (Event.id == "Dining.Paid") { UPestEffects::AddCoins(this, FMath::RoundToInt(Event.value)); }
	else if (Event.id == "Restaurant.Tip" && Pawn) { UPestEffects::AddTips(this, Pawn, FMath::RoundToInt(Event.value)); }
	else if (Event.id == "Restaurant.Reputation") { UPestEffects::AddReputation(this, FMath::RoundToInt(Event.value)); }
	else if (Event.id == "Restaurant.Opened") { bServedToday = true; }
	else if (Event.id == "Restaurant.Snack") { GiveSnack(Pawn, ToName(Data.items[Event.item].id), FMath::RoundToInt(Event.value)); }
	// Paid coins stay in the bank, so the food they paid for must stay gone.
	if (Event.id == "Dining.Paid" || Event.id == "Restaurant.Opened") { bSaveSoon = true; }

	const bool bLocalOnly = Event.id.compare(0, 11, "Restaurant.") == 0;
	// A golden guest who came because of a review must not bring in the next one.
	const bool bFromGift = Event.id == "Dining.CriticReview" && Gifts.Contains(Event.party);
	if (!bLocalOnly && !bFromGift)
	{
		EventItem = Event.item;
		const FName Kind = Event.item >= 0 ? ToName(Data.items[Event.item].id) : Event.id == "Dining.Paid" ? ToName(Event.text) : NAME_None;
		UPestEffects::Notify(this, Id, Pawn, At, Subject, Kind);
		EventItem = -1;
	}
	if (Sounds.Contains(Id)) { MulticastSound(Id, At); }
}

void APestRestaurant::MulticastSound_Implementation(FName Event, FVector_NetQuantize Location)
{
	const TObjectPtr<USoundBase>* Sound = Sounds.Find(Event);
	if (Sound && *Sound) { UGameplayStatics::PlaySoundAtLocation(this, *Sound, Location); }
}

/** Postcard to Nonna: while it lasts, she cooks the open orders. */
void APestRestaurant::UpdateHelper()
{
	Sim->bHelper = UPestEffects::GetActiveEffects(this, nullptr).ContainsByPredicate([](const FPestActiveEffect& Effect) { return Effect.Id == TEXT("PostcardNonna"); });
}

/** Into the bag of the cook. What doesn't fit lands at their feet. */
void APestRestaurant::GiveSnack(APawn* Cook, FName Item, int32 Count)
{
	UPestInventoryComponent* Bag = Cook ? UPestInventoryComponent::Of(Cook) : nullptr;
	if (!Bag) { UE_LOG(LogPest, Warning, TEXT("Restaurant: nobody could take the %s."), *Item.ToString()); return; }
	const int32 Left = Bag->GiveByName(Item, Count);
	const int32 Number = Bag->FindItem(Item);
	if (Left > 0 && Number >= 0) { Bag->DropStack(Number, Left); }
}

/** The tables near a place, nearest first. Consumables hit the furniture, which knows nothing about the rules. */
TArray<int32> APestRestaurant::TablesNear(const FVector& Location, float Radius) const
{
	const TArray<APestSpot*>& Tables = SpotsOf(EPestSpotKind::Table);
	TArray<int32> Near;
	for (int32 Table = 0; Table < Tables.Num() && Table < static_cast<int32>(Sim->tables.size()); ++Table)
	{
		if (Tables[Table]->DistanceTo(Location) <= Radius) { Near.Add(Table); }
	}
	Near.Sort([&Tables, &Location](int32 A, int32 B) { return Tables[A]->DistanceTo(Location) < Tables[B]->DistanceTo(Location); });
	return Near;
}

/** Something an upgrade asked for. */
void APestRestaurant::OnEffectAction(const FPestEffectAction& Action)
{
	if (!Sim) { return; }
	const APestGuest* Guest = Cast<APestGuest>(Action.Subject);
	if (Action.Action == TEXT("AddPatience"))
	{
		if (Action.Scope == TEXT("room")) { Sim->AddPatience(-1, Action.Percent); }
		else if (Guest) { Sim->AddPatience(Guest->Party, Action.Percent); }
		else if (const APestSpot* Spot = Cast<APestSpot>(Action.Subject))
		{
			if (Spot->Kind == EPestSpotKind::Table && Spot->Index < static_cast<int32>(Sim->tables.size()) && Sim->tables[Spot->Index].party >= 0) { Sim->AddPatience(Sim->tables[Spot->Index].party, Action.Percent); }
		}
		else if (Action.Scope == TEXT("table"))
		{
			for (const int32 Table : TablesNear(Action.Location, 150.f))
			{
				if (Sim->tables[Table].party >= 0) { Sim->AddPatience(Sim->tables[Table].party, Action.Percent); break; }
			}
		}
	}
	else if (Action.Action == TEXT("RaiseGrade"))
	{
		if (EventItem >= 0) { Sim->RaiseGrade(EventItem, FMath::Max(1, Action.Count)); }
	}
	else if (Action.Action == TEXT("SpawnGoldenGuest"))
	{
		for (int32 Number = 0; Number < FMath::Clamp(Action.Count, 1, 3); ++Number)
		{
			std::vector<int> Types;
			for (int32 Type = 0; Type < static_cast<int32>(Data.guests.size()); ++Type)
			{
				if (Data.guests[Type].weight > 0 && Data.guests[Type].minTier <= Sim->Tier()) { Types.push_back(Type); }
			}
			if (Types.empty()) { return; }
			const int32 Type = Types[static_cast<size_t>(FMath::RandHelper(static_cast<int32>(Types.size())))];
			const int32 Party = Sim->SpawnParty(Type, Data.guests[Type].partyMin, true);
			if (Party >= 0) { Gifts.Add(Party); }
		}
	}
	else if (Action.Action == TEXT("CleanTables"))
	{
		// A number means the nearest dirty ones, wherever they stand in the room.
		int32 Left = Action.Count > 0 ? Action.Count : MAX_int32;
		for (const int32 Table : TablesNear(Action.Location, Action.Radius > 0.f ? Action.Radius : 2000.f))
		{
			const bool bAimed = Action.Radius > 0.f || Action.Count > 0 || TableSpot(Table) == Action.Subject;
			if (!bAimed || Left <= 0 || (Sim->tables[Table].dirty <= 0 && !Sim->tables[Table].bSpill)) { continue; }
			Sim->CleanTable(Table);
			--Left;
		}
	}
}

// ---------------------------------------------------------------- commands

bool APestRestaurant::CanReach(const APawn* Pawn, int32 Number, const pr::Command& Command) const
{
	const FVector From = Pawn->GetActorLocation();
	const auto Close = [&From](const APestSpot* Spot) { return Spot && Spot->DistanceTo(From) <= Reach; };
	const auto CloseToAny = [&](EPestSpotKind Kind) { return SpotsOf(Kind).ContainsByPredicate(Close); };
	switch (Command.act)
	{
	case pr::Act::Open:
	case pr::Act::LastCall:
	case pr::Act::EndDay:
	case pr::Act::Rest: return CloseToAny(EPestSpotKind::Sign);
	case pr::Act::ToggleMenu:
	case pr::Act::SetSpecial: return CloseToAny(EPestSpotKind::MenuBoard);
	case pr::Act::DiscardTub:
	case pr::Act::DiscardShelf:
	case pr::Act::Deposit: return CloseToAny(EPestSpotKind::Pantry);
	case pr::Act::PickUp:
	case pr::Act::DiscardPlate:
	case pr::Act::PutBack: return CloseToAny(EPestSpotKind::Pass);
	case pr::Act::Clear:
	case pr::Act::Mop:
	case pr::Act::GoodTable: return Close(TableSpot(Command.a));
	case pr::Act::HandOver:
	{
		const APawn* Mate = Command.a != Number ? PawnOf(Command.a) : nullptr;
		const float Far = (UPestEffects::HasFlag(this, TEXT("Dining.PlateThrow"), Pawn) ? 1350.f : 450.f) * UPestEffects::StatMult(this, TEXT("Player.Reach"), Pawn);
		return Mate && FVector::Dist(From, Mate->GetActorLocation()) <= Far;
	}
	case pr::Act::Seat:
	case pr::Act::TakeOrder:
	case pr::Act::Suggest:
	case pr::Act::Serve:
	case pr::Act::Bread:
	case pr::Act::OfferElse:
	case pr::Act::Treat:
	case pr::Act::Pay:
	{
		const APestGuest* Guest = GuestOf(Command.a);
		const pr::Party* Who = Sim->FindParty(Command.a);
		return (Guest && FVector::Dist(From, Guest->GetActorLocation()) <= Reach) || (Who && Who->table >= 0 && Close(TableSpot(Who->table)));
	}
	// Letting go must always work, also from across the room.
	case pr::Act::CancelSkill: return true;
	default: return Close(StationSpot(Command.a));
	}
}

bool APestRestaurant::Do(APlayerController* Player, const pr::Command& Command, FString& Why)
{
	APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	const int32 Number = Player ? NumberOf(Player->PlayerState) : -1;
	if (!Sim || !Pawn || Number < 0) { return false; }
	if (!CanReach(Pawn, Number, Command)) { return false; }
	PublishWait = 0.f;
	DayTurn = 0;

	if (Command.act == pr::Act::Deposit) { return DepositFrom(Pawn, Why) > 0; }
	if (Command.act == pr::Act::Open && bServedToday && FindSky())
	{
		Why = TEXT("You served today. The trattoria opens again tomorrow.");
		return false;
	}

	std::string Reason;
	const bool bDone = pr::Perform(*Sim, Number, Command, Reason);
	Why = ToText(Reason);
	if (bDone && Command.act == pr::Act::EndDay) { ++Reports; Save(); }
	if (bDone && Command.act == pr::Act::Rest) { return RestUntilMorning(); }
	return bDone;
}

/** Everything the kitchen can use, except what a farm machine wants too: that has to be in the hand. */
int32 APestRestaurant::DepositFrom(APawn* Pawn, FString& Why)
{
	UPestInventoryComponent* Bag = UPestInventoryComponent::Of(Pawn);
	if (!Bag) { return 0; }
	int32 Stored = 0;
	FString Kept;
	for (int32 Slot = 0; Slot < Bag->SlotItem.Num(); ++Slot)
	{
		if (Bag->SlotItem[Slot] < 0 || !Bag->SlotCount.IsValidIndex(Slot) || Bag->SlotCount[Slot] <= 0) { continue; }
		const int32 Item = Data.Item(ToPlain(Bag->NameOf(Bag->SlotItem[Slot]).ToString()));
		if (Item < 0) { continue; }
		const pr::ItemDef& Def = Data.items[Item];
		if (Def.kind != pr::ItemKind::Ingredient && Def.kind != pr::ItemKind::Component) { continue; }
		if (Def.bFromHand && Slot != Bag->SelectedSlot) { Kept = ToText(Def.name); continue; }
		Sim->Deposit(Item, Bag->SlotGrade.IsValidIndex(Slot) ? Bag->SlotGrade[Slot] : 0, Bag->SlotCount[Slot]);
		Stored += Bag->SlotCount[Slot];
		Bag->SlotItem[Slot] = -1;
		Bag->SlotCount[Slot] = 0;
		if (Bag->SlotGrade.IsValidIndex(Slot)) { Bag->SlotGrade[Slot] = 0; }
	}
	if (Stored > 0)
	{
		bSaveSoon = true;
		Bag->Refresh();
		Bag->OnChanged.Broadcast();
		Why = FString::Printf(TEXT("Stored %d %s."), Stored, Stored == 1 ? TEXT("thing") : TEXT("things"));
	}
	else { Why = Kept.IsEmpty() ? FString(TEXT("Your bag holds nothing the kitchen can use.")) : FString::Printf(TEXT("The mill needs %s too. Hold it in your hand to store it here."), *Kept.ToLower()); }
	return Stored;
}

bool APestRestaurant::Deposit(const UObject* World, FName ItemId, int32 Grade, int32 Count)
{
	APestRestaurant* Room = Get(World);
	if (!Room || !Room->Sim || Count <= 0) { return false; }
	const int32 Item = Room->Data.Item(ToPlain(ItemId.ToString()));
	if (Item < 0) { return false; }
	Room->Sim->Deposit(Item, Grade, Count);
	Room->bSaveSoon = true;
	return true;
}

/** Plates in the hands of a player show on their body. */
void APestRestaurant::ShowCarry()
{
	SentCarry.resize(static_cast<size_t>(Crew.Num()));
	for (int32 Player = 0; Player < Crew.Num(); ++Player)
	{
		UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(PawnOf(Player));
		if (!Body) { SentCarry[Player].clear(); continue; }
		const std::vector<pr::Plate>& Hands = Sim->HandsOf(Player);
		std::string Now;
		for (const pr::Plate& Plate : Hands) { Now += Data.items[Plate.item].id + ";"; }
		if (Now == SentCarry[Player]) { continue; }
		SentCarry[Player] = Now;
		if (Hands.empty()) { Body->ClearCarry(); continue; }
		FPestCarry Carry;
		Carry.ItemId = ToName(Data.items[Hands.front().item].id);
		Carry.Mesh = ModelOf(Hands.front().item);
		Carry.Count = static_cast<int32>(Hands.size());
		Carry.Style = EPestCarryStyle::Plates;
		Body->SetCarry(Carry);
	}
}

// ---------------------------------------------------------------- the room

void APestRestaurant::DressRoom()
{
	TMap<uint32, FProp> Wanted;
	const auto Put = [&Wanted](uint32 Group, int32 Index, int32 Part, UStaticMesh* Mesh, const FTransform& At)
	{
		if (Mesh) { Wanted.Add((Group << 24) | (static_cast<uint32>(Index) << 8) | static_cast<uint32>(Part), FProp{ Mesh, At }); }
	};

	const TArray<APestSpot*>& Passes = SpotsOf(EPestSpotKind::Pass);
	for (int32 Index = 0; Index < static_cast<int32>(View.pass.size()) && !Passes.IsEmpty(); ++Index) { Put(1, 0, Index, ModelOf(View.pass[Index].item), Passes[0]->PlaceAt(Index)); }

	UStaticMesh* const Crumbs = ModelNamed(TEXT("DirtyPlate"));
	for (int32 Table = 0; Table < static_cast<int32>(View.tables.size()); ++Table)
	{
		const APestSpot* Spot = TableSpot(Table);
		if (!Spot) { continue; }
		const pr::TableView& Now = View.tables[Table];
		for (AActor* Piece : Spot->Furniture)
		{
			if (!Piece || Piece->IsHidden() != Now.bUnlocked) { continue; }
			Piece->SetActorHiddenInGame(!Now.bUnlocked);
			Piece->SetActorEnableCollision(Now.bUnlocked);
		}
		if (Now.party < 0) { for (int32 Plate = 0; Plate < Now.dirty; ++Plate) { Put(4, Table, Plate, Crumbs, Spot->PlateAt(Plate)); } }
		if (Now.bSpill) { Put(5, Table, 0, ModelNamed(TEXT("Spill")), FTransform(Spot->ApproachAt(0) + FVector(0.f, 0.f, 1.f))); }
		const pr::PartyView* Who = View.FindParty(Now.party);
		if (!Who) { continue; }
		for (const pr::Line& Line : Who->lines)
		{
			if (!Line.bServed) { continue; }
			const FTransform Place = Spot->PlateAt(Line.guest);
			// A later course takes the place of the one before.
			if (Line.bDrink) { Put(3, Table, Line.guest, ModelOf(Line.item), FTransform(FVector(10.f, 17.f, 0.f)) * Place); }
			else { Put(2, Table, Line.guest, Who->state == pr::PartyState::WantsBill ? Crumbs : ModelOf(Line.item), Place); }
		}
	}

	TSet<uint32> Burning;
	for (int32 Station = 0; Station < static_cast<int32>(View.stations.size()); ++Station)
	{
		const APestSpot* Spot = StationSpot(Station);
		const pr::StationView& Now = View.stations[Station];
		if (!Spot || (Now.kind != pr::StationKind::Stove && Now.kind != pr::StationKind::Oven)) { continue; }
		for (int32 Slot = 0; Slot < static_cast<int32>(Now.slots.size()); ++Slot)
		{
			const pr::SlotView& Work = Now.slots[Slot];
			if (Work.state == pr::SlotState::Empty) { continue; }
			UStaticMesh* Mesh = Work.op >= 0 ? ModelNamed(ToName(Data.ops[Work.op].id)) : nullptr;
			if (!Mesh) { Mesh = ModelNamed(Now.kind == pr::StationKind::Oven ? TEXT("Tray") : Work.op >= 0 && Data.ops[Work.op].name.find("oil") != std::string::npos ? TEXT("Pot") : TEXT("Pan")); }
			Put(6, Station, Slot, Mesh, Spot->PlaceAt(Slot));
			if (Work.state != pr::SlotState::Fire || !FireClass) { continue; }
			const uint32 Key = (static_cast<uint32>(Station) << 8) | static_cast<uint32>(Slot);
			Burning.Add(Key);
			if (Fires.Contains(Key)) { continue; }
			// Each machine shows its own fire.
			AActor* Fire = GetWorld()->SpawnActorDeferred<AActor>(FireClass, Spot->PlaceAt(Slot), this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			if (!Fire) { continue; }
			Fire->SetReplicates(false);
			Fire->FinishSpawning(Spot->PlaceAt(Slot));
			Fires.Add(Key, Fire);
		}
	}
	for (auto It = Fires.CreateIterator(); It; ++It)
	{
		if (Burning.Contains(It->Key)) { continue; }
		if (It->Value) { It->Value->Destroy(); }
		It.RemoveCurrent();
	}
	PutProps(Wanted);
}

/** Knife, spoon and mop. Every machine puts them in the hands it sees. */
void APestRestaurant::ShowTools()
{
	for (int32 Player = 0; Player < Crew.Num(); ++Player)
	{
		UPestPlayerBodyComponent* Body = UPestPlayerBodyComponent::Of(PawnOf(Player));
		if (!Body) { continue; }
		const FName Work = Body->GetWorkAction();
		const FName Tool = Work.IsNone() ? NAME_None : FName(*(FString(TEXT("Tool_")) + Work.ToString()));
		UStaticMesh* Mesh = Tool.IsNone() ? nullptr : ModelNamed(Tool);
		FName& Held = Tools.FindOrAdd(Body);
		// Tools of the farm belong to the farm: only touch the hand to show or put away a kitchen tool.
		if (Mesh && Held != Tool)
		{
			Held = Tool;
			const FTransform* Grip = ToolGrips.Find(Tool);
			Body->SetHandProp(Mesh, false, Grip ? *Grip : FTransform());
		}
		else if (!Mesh && !Held.IsNone())
		{
			Held = NAME_None;
			Body->SetHandProp(nullptr);
		}
	}
}

void APestRestaurant::PutProps(const TMap<uint32, FProp>& Wanted)
{
	for (const TPair<uint32, FProp>& Entry : Wanted)
	{
		TObjectPtr<UStaticMeshComponent>& Prop = Props.FindOrAdd(Entry.Key);
		if (!Prop)
		{
			Prop = NewObject<UStaticMeshComponent>(this);
			Prop->SetMobility(EComponentMobility::Movable);
			Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Prop->SetCanEverAffectNavigation(false);
			Prop->SetupAttachment(RootComponent);
			Prop->RegisterComponent();
		}
		if (Prop->GetStaticMesh() != Entry.Value.Mesh) { Prop->SetStaticMesh(Entry.Value.Mesh); }
		if (!Prop->GetComponentTransform().Equals(Entry.Value.At, .01)) { Prop->SetWorldTransform(Entry.Value.At); }
		if (!Prop->IsVisible()) { Prop->SetVisibility(true); }
	}
	for (const TPair<uint32, TObjectPtr<UStaticMeshComponent>>& Entry : Props)
	{
		if (Entry.Value && Entry.Value->IsVisible() && !Wanted.Contains(Entry.Key)) { Entry.Value->SetVisibility(false); }
	}
}

// ---------------------------------------------------------------- console commands for testing

void APestRestaurant::StockUp(int32 Count)
{
	if (!Sim) { return; }
	for (int32 Item = 0; Item < static_cast<int32>(Data.items.size()); ++Item) { if (Data.items[Item].kind == pr::ItemKind::Ingredient) { Sim->Deposit(Item, 1, Count); } }
}

void APestRestaurant::OpenNow()
{
	if (!Sim || Sim->IsOpen()) { return; }
	std::string Why;
	for (const pr::DishDef& Dish : Data.dishes) { if (static_cast<int32>(Sim->menu.size()) < Sim->DishLimit()) { Sim->SetOnMenu(Dish.item, true, Why); } }
	for (const pr::DrinkDef& Drink : Data.drinks) { if (static_cast<int32>(Sim->drinkMenu.size()) < Sim->DrinkLimit()) { Sim->SetOnMenu(Drink.item, true, Why); } }
	if (!Sim->Open(Why)) { UE_LOG(LogPest, Warning, TEXT("Restaurant: %s"), *ToText(Why)); }
}

static FAutoConsoleCommandWithWorldAndArgs PestStockCommand(TEXT("pest.Restaurant.Stock"), TEXT("Server: put N of every ingredient in the pantry."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (APestRestaurant* Room = APestRestaurant::Get(World)) { Room->StockUp(Args.IsEmpty() ? 20 : FCString::Atoi(*Args[0])); }
	}), ECVF_Cheat);

static FAutoConsoleCommandWithWorldAndArgs PestOpenCommand(TEXT("pest.Restaurant.Open"), TEXT("Server: fill the menu and open."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (APestRestaurant* Room = APestRestaurant::Get(World)) { Room->OpenNow(); }
	}), ECVF_Cheat);
