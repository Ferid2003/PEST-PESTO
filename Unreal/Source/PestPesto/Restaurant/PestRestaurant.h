// The restaurant in the level. One actor per map.
// Server: runs the rules (pr::Sim), sends guests on their way, pays the bank, tells the upgrades and drives the day clock.
// Everyone: receives what they may see (pr::View) and puts plates, pans and crumbs in the room.
#pragma once

#include "CoreMinimal.h"
#include "Engine/NetSerialization.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SaveGame.h"
#include "Restaurant/PestSpot.h"
#include "Restaurant/PrChef.h"
#include "Restaurant/PrView.h"
#include "PestRestaurant.generated.h"

class APawn;
class APestGuest;
class APlayerController;
class APlayerState;
class UMaterialInterface;
class UPestPlayerBodyComponent;
class UPestPlayerLook;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;
struct FPestEffectAction;

/** One packed part of the view. Sent whole, and only when it changed. */
USTRUCT()
struct FPestBytes
{
	GENERATED_BODY()

	TArray<uint8> Data;

	bool NetSerialize(FArchive& Ar, UPackageMap* Map, bool& bOutSuccess);
	bool operator==(const FPestBytes& Other) const { return Data == Other.Data; }
};

template<>
struct TStructOpsTypeTraits<FPestBytes> : public TStructOpsTypeTraitsBase2<FPestBytes>
{
	enum { WithNetSerializer = true, WithIdenticalViaEquality = true };
};

UCLASS()
class UPestRestaurantSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY() FString Rules;
	/** The last morning the rest of the game was told about. */
	UPROPERTY() int32 DayStarted = 0;
	UPROPERTY() bool bNight = false;
};

UCLASS()
class PESTPESTO_API APestRestaurant : public AActor
{
	GENERATED_BODY()

public:
	APestRestaurant();
	virtual ~APestRestaurant() override;

	/** The restaurant of this world, or null. */
	static APestRestaurant* Get(const UObject* World);

	/** Server: puts farm products in the pantry. False when the restaurant doesn't know the item. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Restaurant", meta = (WorldContext = "World", DefaultToSelf = "World"))
	static bool Deposit(const UObject* World, FName ItemId, int32 Grade = 0, int32 Count = 1);
	/** Ends the evening without the night fight, for the whole team. For the sign, and for beds later. False when it isn't evening. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Restaurant")
	bool RestUntilMorning();

	UFUNCTION(BlueprintPure, Category = "Pest|Restaurant") bool IsOpen() const { return View.bOpen; }

	// ---- content
	/** Guests look like one of these. */
	UPROPERTY(EditAnywhere, Category = "Restaurant") TArray<TObjectPtr<UPestPlayerLook>> GuestLooks;
	/** Models by dish, drink or step id, or by a general name: Plate, Bowl, PastaBowl, Board, SidePlate, Glass, TallGlass, Cup, WineGlass,
	 *  Pot, Pan, Tray, DirtyPlate, Spill. Dishes with their own model in the data file don't need an entry. */
	UPROPERTY(EditAnywhere, Category = "Restaurant") TMap<FName, TObjectPtr<UStaticMesh>> Models;
	/** What a cook holds: Tool_Chop, Tool_Stir, Tool_Flip, Tool_Mop, Tool_Write in Models. How each one sits in the hand. */
	UPROPERTY(EditAnywhere, Category = "Restaurant") TMap<FName, FTransform> ToolGrips;
	/** Sounds by event, such as Dining.Paid or Restaurant.PanReady. */
	UPROPERTY(EditAnywhere, Category = "Restaurant") TMap<FName, TObjectPtr<USoundBase>> Sounds;
	/** Shown on a burning pan. */
	UPROPERTY(EditAnywhere, Category = "Restaurant") TSubclassOf<AActor> FireClass;
	UPROPERTY(EditAnywhere, Category = "Restaurant") TObjectPtr<UMaterialInterface> GoldenOverlay;
	/** Keep the pantry, the menu and the regulars between sessions. */
	UPROPERTY(EditAnywhere, Category = "Restaurant") bool bSaves = true;

	// ---- for the player components and the screen
	bool IsReady() const { return bLoaded; }
	const pr::Data& Defs() const { return Data; }
	const pr::View& Seen() const { return View; }
	const pr::Host& GetHost() const { return *Bridge; }
	/** The number the rules know this player by, or -1. */
	int32 NumberOf(const APlayerState* Player) const;
	APawn* PawnOf(int32 Player) const;
	const TArray<APestSpot*>& SpotsOf(EPestSpotKind Kind) const;
	/** The spot of a station number in the rules. */
	APestSpot* StationSpot(int32 Station) const;
	APestSpot* TableSpot(int32 Table) const;
	const TArray<APestSpot*>& AllSpots() const { return Every; }
	/** The seated or first guest of a group. */
	APestGuest* GuestOf(int32 Party) const;
	/** From a point to the closest spot. */
	float DistanceTo(const FVector& Point) const;

	/** Server: one command from a player. Why is what to tell them when it didn't work. */
	bool Do(APlayerController* Player, const pr::Command& Command, FString& Why);

	virtual void Tick(float Seconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Test helpers behind the console commands. */
	void StockUp(int32 Count);
	void OpenNow();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	/** Answers the rules' questions about upgrades and collects what happened. */
	class FBridge : public pr::Host
	{
	public:
		explicit FBridge(APestRestaurant& InOwner) : Owner(InOwner) {}
		virtual float Mult(const char* Stat, int Player) const override;
		virtual float Add(const char* Stat, int Player) const override;
		virtual bool Flag(const char* Id, int Player) const override;
		virtual int Reputation() const override;
		virtual void OnEvent(const pr::GameEvent& Event) override { Events.push_back(Event); }

		APestRestaurant& Owner;
		std::vector<pr::GameEvent> Events;
	};

	/** The people of one group, and what they were last told to do. */
	struct FGroup
	{
		TArray<TWeakObjectPtr<APestGuest>> People;
		pr::PartyState State = pr::PartyState::Arriving;
		int32 QueuePlace = 0, Table = -1;
	};

	struct FProp { UStaticMesh* Mesh; FTransform At; };

	UFUNCTION() void OnRep_Kitchen();
	UFUNCTION() void OnRep_Stock();
	UFUNCTION() void OnRep_Dining();
	UFUNCTION() void OnRep_Day();
	void Receive(pr::Section Part, const FPestBytes& Bytes);
	UFUNCTION(NetMulticast, Unreliable) void MulticastSound(FName Event, FVector_NetQuantize Location);

	bool LoadData();
	void StartRules();
	void Publish(float Seconds);
	void UpdateCrew();
	void UpdateTables();
	/** Can run at any time. bNight: the team leaves for the arena, so the next morning follows. */
	void Save(bool bNight = false);
	void Load();

	// Day clock
	AActor* FindSky();
	void DriveDay();
	/** Tells the farm and the upgrades about a new day, once per day, also when the map was reloaded in between. */
	void StartDay(int32 Day);

	// Guests
	void MoveGuests(float Seconds);
	void SpawnGroup(const pr::Party& Who);
	void Arrange(const pr::Party& Who, FGroup& Group);
	/** The entrance path, and how far along it the queue place is. */
	TArray<FVector> EntrancePath() const;
	int32 QueueStop(const TArray<FVector>& Path, int32 Place) const;

	// Events
	void FlushEvents();
	void Handle(const pr::GameEvent& Event);
	void OnEffectAction(const FPestEffectAction& Action);
	void UpdateHelper();
	void GiveSnack(APawn* Cook, FName Item, int32 Count);
	TArray<int32> TablesNear(const FVector& Location, float Radius) const;
	bool CanReach(const APawn* Pawn, int32 Number, const pr::Command& Command) const;
	int32 DepositFrom(APawn* Pawn, FString& Why);
	void ShowCarry();

	// Room
	UStaticMesh* ModelOf(int32 Item) const;
	UStaticMesh* ModelNamed(FName Name) const;
	void DressRoom();
	void ShowTools();
	void PutProps(const TMap<uint32, FProp>& Wanted);

	UPROPERTY(ReplicatedUsing = OnRep_Kitchen) FPestBytes KitchenBytes;
	UPROPERTY(ReplicatedUsing = OnRep_Stock) FPestBytes StockBytes;
	UPROPERTY(ReplicatedUsing = OnRep_Dining) FPestBytes DiningBytes;
	UPROPERTY(ReplicatedUsing = OnRep_Day) FPestBytes DayBytes;
	/** Index = the player's number in the rules. Null = left. */
	UPROPERTY(Replicated) TArray<TObjectPtr<APlayerState>> Crew;

	UPROPERTY(Transient) TMap<int32, TObjectPtr<UStaticMesh>> ItemModels;
	UPROPERTY(Transient) TMap<uint32, TObjectPtr<UStaticMeshComponent>> Props;
	UPROPERTY(Transient) TMap<uint32, TObjectPtr<AActor>> Fires;

	pr::Data Data;
	pr::View View;
	TUniquePtr<FBridge> Bridge;
	TUniquePtr<pr::Sim> Sim;
	bool bLoaded = false;
	/** The tool each body holds on this machine. */
	TMap<TWeakObjectPtr<UPestPlayerBodyComponent>, FName> Tools;

	TMap<EPestSpotKind, TArray<APestSpot*>> Spots;
	TArray<APestSpot*> Every, Stations;

	// Server
	TMap<int32, FGroup> Groups;
	TSet<int32> Gifts;
	std::vector<std::string> SentQuiet, SentCarry;
	TWeakObjectPtr<AActor> Sky;
	FDelegateHandle ActionHandle;
	float PublishWait = 0.f, SinceFull = 0.f, SlowWait = 0.f, PropWait = 0.f, RestWait = 0.f;
	double ClockSet = -1.0;
	/** Seconds until the next save may be written, and whether something changed since the last one. */
	float SaveWait = 0.f;
	bool bSaveSoon = false;
	int32 DayStarted = 0;
	int32 SkyDay = -1, Reports = 0, BaseTables = 0, EventItem = -1, DayTurn = 0;
	bool bServedToday = false, bLastOrdersTold = false;
};
