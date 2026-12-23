// Runs the enemy squad brain for one arena, on the server. It maps the level by itself, watches the
// players and gives every UPestEnemyBody its orders about 15 times a second.
#pragma once

#include "Combat/TacticsBrain.h"
#include "CollisionQueryParams.h"
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "PestTacticsSubsystem.generated.h"

class ACharacter;
class UPestEnemyBody;

/** Answers the brain's questions about the level with collision traces. */
class FPestLevelProbe final : public pest::World
{
public:
	UWorld* Level = nullptr;
	FCollisionQueryParams Params;

	/** Players, enemies and their projectiles are not part of the level. */
	void IgnoreMovers();

	virtual bool floorAt(const pest::Vec& P, double Up, double Down, pest::Vec& Out) const override;
	virtual bool fits(const pest::Vec& Floor, double Radius, double Height) const override;
	virtual bool clear(const pest::Vec& A, const pest::Vec& B) const override;
	virtual bool passable(const pest::Vec& A, const pest::Vec& B) const override;
};

/** A player as the enemies see them. */
struct FPestPrey
{
	TWeakObjectPtr<ACharacter> Pawn;
	pest::PlayerIn In;
};

UCLASS()
class PESTPESTO_API UPestTacticsSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Server: map the arena again, for example after a wall opens. It runs by itself when a fight starts. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Enemies")
	void PrepareArena();

	UFUNCTION(BlueprintPure, Category = "Pest|Enemies")
	bool IsArenaReady() const { return bStarted && Brain.map.ready(); }

	void Register(UPestEnemyBody* Body);
	void Unregister(UPestEnemyBody* Body);
	pest::Brain& GetBrain() { return Brain; }
	const FPestLevelProbe& GetProbe() const { return Probe; }
	/** Standing players, refreshed every frame. */
	const TArray<FPestPrey>& GetPrey() const { return Prey; }
	const TArray<TWeakObjectPtr<UPestEnemyBody>>& GetBodies() const { return Bodies; }
	/** Is Pest.ShowTactics on? */
	static bool IsWatched();
	static const TCHAR* ActName(pest::Act Act);
	/** A blow, leap or charge reached a player. Only counted for Pest.ShowTactics. */
	void NoteHit(pest::Act Act) { ++Landed[int32(Act)]; }

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;

private:
	pest::Brain Brain;
	FPestLevelProbe Probe;
	TArray<TWeakObjectPtr<UPestEnemyBody>> Bodies;
	TArray<FPestPrey> Prey;
	std::vector<pest::PlayerIn> PlayersIn;
	std::vector<pest::AgentIn> AgentsIn;
	std::vector<pest::AgentOut> Orders;
	bool bStarted = false;
	bool bAsked = false;
	float SinceThink = 0.f;
	double LookedForArena = -10;

	// What Pest.ShowTactics reports.
	int32 Started[int32(pest::Act::Count)] = {}, Landed[int32(pest::Act::Count)] = {};
	int32 MostAttackers = 0;
	TMap<int32, uint32> SeenActs;
	double NextReport = 0;

	void FindPrey();
	void Think(float DeltaTime);
	void Watch();
};

inline FVector ToUE(const pest::Vec& V) { return FVector(V.x, V.y, V.z); }
inline pest::Vec ToPest(const FVector& V) { return {V.X, V.Y, V.Z}; }
