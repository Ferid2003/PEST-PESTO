#include "Combat/PestTacticsSubsystem.h"

#include "Combat/PestEnemyBody.h"
#include "Components/CapsuleComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnemyTuning.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "PestPesto.h"
#include "PestReflect.h"
#include "Stats/Stats.h"

static constexpr float PestThinkStep = 1.f / 15.f;

static TAutoConsoleVariable<int32> CVarPestShowTactics(TEXT("Pest.ShowTactics"), 0,
	TEXT("Host only. 1: log every attack, and every 5 s what the squad is doing. 2: also draw each enemy's job, action and target."), ECVF_Cheat);

// --- The level -----------------------------------------------------------------------------------

void FPestLevelProbe::IgnoreMovers()
{
	Params = FCollisionQueryParams(SCENE_QUERY_STAT(PestTactics), false);
	for (TActorIterator<APawn> It(Level); It; ++It) Params.AddIgnoredActor(*It);
}

bool FPestLevelProbe::floorAt(const pest::Vec& P, double Up, double Down, pest::Vec& Out) const
{
	FHitResult Hit;
	if (!Level->LineTraceSingleByChannel(Hit, FVector(P.x, P.y, P.z + Up), FVector(P.x, P.y, P.z - Down), ECC_Pawn, Params)) return false;
	if (Hit.bStartPenetrating || Hit.ImpactNormal.Z < 0.7) return false;      // inside a wall, or too steep to stand on
	Out = ToPest(Hit.ImpactPoint);
	return true;
}

bool FPestLevelProbe::fits(const pest::Vec& Floor, double Radius, double Height) const
{
	// Starts one kerb above the floor, so steps and slopes under the body don't count as walls.
	const double Low = pest::Map::StepUp, Half = FMath::Max(Radius, (Height - Low) / 2);
	return !Level->OverlapBlockingTestByChannel(FVector(Floor.x, Floor.y, Floor.z + Low + Half), FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half), Params);
}

bool FPestLevelProbe::clear(const pest::Vec& A, const pest::Vec& B) const
{
	return !Level->LineTraceTestByChannel(ToUE(A), ToUE(B), ECC_Visibility, Params);
}

bool FPestLevelProbe::passable(const pest::Vec& A, const pest::Vec& B) const
{
	return clear(A, B) && !Level->LineTraceTestByChannel(ToUE(A), ToUE(B), ECC_Pawn, Params);
}

// --- The squad -----------------------------------------------------------------------------------

void UPestTacticsSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	PestLoadEnemyTuning(Brain.tuning);
	Probe.Level = GetWorld();
}

bool UPestTacticsSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UPestTacticsSubsystem::GetStatId() const { RETURN_QUICK_DECLARE_CYCLE_STAT(UPestTacticsSubsystem, STATGROUP_Tickables); }

void UPestTacticsSubsystem::PrepareArena()
{
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client) return;
	std::vector<pest::Vec> Seeds;
	for (TActorIterator<AActor> It(World); It; ++It)
		if (It->ActorHasTag(TEXT("PlayerSpawn")) || It->ActorHasTag(TEXT("EnemySpawn")) || It->ActorHasTag(TEXT("BossSpawn"))) Seeds.push_back(ToPest(It->GetActorLocation()));
	// An arena without markers still works: flood from whoever is standing in it.
	for (const FPestPrey& P : Prey) Seeds.push_back(P.In.pos);
	for (const TWeakObjectPtr<UPestEnemyBody>& B : Bodies) if (B.IsValid()) Seeds.push_back(ToPest(B->GetFeet()));
	if (Seeds.empty()) { bAsked = true; return; }
	bAsked = false;
	bStarted = true;
	Probe.IgnoreMovers();
	Brain.mapLevel(Probe, Seeds);
	for (const TWeakObjectPtr<UPestEnemyBody>& B : Bodies) if (B.IsValid()) B->Halt();
}

void UPestTacticsSubsystem::Register(UPestEnemyBody* Body)
{
	Bodies.AddUnique(Body);
	if (!bStarted) bAsked = true;
}

void UPestTacticsSubsystem::Unregister(UPestEnemyBody* Body) { Bodies.Remove(Body); }

void UPestTacticsSubsystem::FindPrey()
{
	Prey.Reset();
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ACharacter* Pawn = It->IsValid() ? Cast<ACharacter>((*It)->GetPawn()) : nullptr;
		if (!Pawn || PestReflect::Bool(Pawn, TEXT("bDead"))) continue;
		const double Most = PestReflect::Number(Pawn, TEXT("MaxHealth"), 100);
		FPestPrey P;
		P.Pawn = Pawn;
		P.In.id = int(Pawn->GetUniqueID());
		P.In.pos = ToPest(Pawn->GetActorLocation() - FVector(0, 0, Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
		P.In.vel = ToPest(Pawn->GetVelocity());
		P.In.aim = ToPest(Pawn->GetBaseAimRotation().Vector());
		P.In.health = Most > 0 ? FMath::Clamp(PestReflect::Number(Pawn, TEXT("Health"), Most) / Most, 0.0, 1.0) : 1.0;
		P.In.downed = PestReflect::Bool(Pawn, TEXT("bDowned"));
		P.In.grounded = Pawn->GetCharacterMovement()->IsMovingOnGround();
		Prey.Add(P);
	}
}

void UPestTacticsSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_Client || !World->HasBegunPlay()) return;
	Bodies.RemoveAll([](const TWeakObjectPtr<UPestEnemyBody>& B) { return !B.IsValid(); });

	const double Now = World->GetTimeSeconds();
	if (!bStarted)
	{
		// Levels with enemy spawn markers are mapped during the countdown. The day world has none and stays idle.
		if (!bAsked && Now > 1 && Now - LookedForArena > 5)
		{
			LookedForArena = Now;
			for (TActorIterator<AActor> It(World); It && !bAsked; ++It) bAsked = It->ActorHasTag(TEXT("EnemySpawn"));
		}
		if (bAsked) { FindPrey(); PrepareArena(); }
		if (!bStarted) return;
	}

	if (!Brain.map.ready())
	{
		Probe.IgnoreMovers();
		const double Budget = Bodies.IsEmpty() ? 0.0015 : 0.004, From = FPlatformTime::Seconds();
		while (!Brain.map.build(4) && FPlatformTime::Seconds() - From < Budget) {}
		if (Brain.map.ready()) UE_LOG(LogPest, Log, TEXT("Enemy tactics: mapped %d points of the arena"), int32(Brain.map.nodes.size()));
		return;
	}
	if (Bodies.IsEmpty()) return;

	FindPrey();
	if (Brain.map.nodes.size() < 10 && Now - LookedForArena > 2)
	{
		// The markers stood on nothing, so try again from where everyone is now.
		LookedForArena = Now;
		PrepareArena();
		return;
	}
	SinceThink += DeltaTime;
	if (SinceThink >= PestThinkStep)
	{
		Probe.IgnoreMovers();
		Think(SinceThink);
		SinceThink = 0.f;
	}
}

void UPestTacticsSubsystem::Think(float DeltaTime)
{
	PlayersIn.clear();
	for (const FPestPrey& P : Prey) PlayersIn.push_back(P.In);
	AgentsIn.clear();
	TArray<UPestEnemyBody*, TInlineAllocator<32>> Living;
	for (const TWeakObjectPtr<UPestEnemyBody>& B : Bodies)
		if (B->IsFighting()) { Living.Add(B.Get()); AgentsIn.push_back(B->Report()); }
	Brain.update(FMath::Min(DeltaTime, 0.2f), PlayersIn, AgentsIn, Orders);
	for (int32 i = 0; i < Living.Num(); ++i)
	{
		ACharacter* Target = nullptr;
		for (const FPestPrey& P : Prey) if (P.In.id == Orders[i].target) Target = P.Pawn.Get();
		Living[i]->Obey(Orders[i], Target);
	}
	if (IsWatched()) Watch();
}

bool UPestTacticsSubsystem::IsWatched() { return CVarPestShowTactics.GetValueOnGameThread() > 0; }

const TCHAR* UPestTacticsSubsystem::ActName(pest::Act Act)
{
	static const TCHAR* const Names[] = {TEXT("None"), TEXT("Bite"), TEXT("Leap"), TEXT("Spit"), TEXT("Charge"), TEXT("Cleave"), TEXT("Slam"), TEXT("Summon"), TEXT("Traverse"), TEXT("Stagger")};
	static_assert(UE_ARRAY_COUNT(Names) == int32(pest::Act::Count));
	return Names[int32(Act)];
}

void UPestTacticsSubsystem::Watch()
{
#if !UE_BUILD_SHIPPING
	static const TCHAR* const RoleNames[] = {TEXT("Press"), TEXT("Flank"), TEXT("CutOff"), TEXT("Ambush"), TEXT("Shoot"), TEXT("Escort"), TEXT("FallBack")};
	static_assert(UE_ARRAY_COUNT(RoleNames) == int32(pest::Role::Count));

	UWorld* World = GetWorld();
	const bool bDraw = CVarPestShowTactics.GetValueOnGameThread() > 1;
	int32 Roles[int32(pest::Role::Count)] = {}, Attackers = 0;
	for (size_t i = 0; i < Orders.size(); ++i)
	{
		const pest::AgentOut& Order = Orders[i];
		++Roles[int32(Order.role)];
		const bool bAttacking = Order.act != pest::Act::None && Order.act != pest::Act::Traverse && Order.act != pest::Act::Stagger;
		if (bAttacking) ++Attackers;
		uint32& Seen = SeenActs.FindOrAdd(Order.id);
		if (Order.act != pest::Act::None && Order.actSerial != Seen) { Seen = Order.actSerial; ++Started[int32(Order.act)]; }
		if (!bDraw) continue;
		const FVector Top = ToUE(AgentsIn[i].pos) + FVector(0, 0, pest::kindData(AgentsIn[i].kind).height + 30);
		const FColor Color = bAttacking ? FColor::Red : Order.token ? FColor::Orange : FColor::White;
		DrawDebugString(World, Top, FString::Printf(TEXT("%s %s"), RoleNames[int32(Order.role)], Order.act == pest::Act::None ? TEXT("") : ActName(Order.act)), nullptr, Color, PestThinkStep * 1.5f, true);
		for (const FPestPrey& P : Prey)
			if (P.In.id == Order.target) DrawDebugLine(World, Top, ToUE(Brain.predict(P.In.id, 0.5)) + FVector(0, 0, 60), Color, false, PestThinkStep * 1.5f);
	}
	MostAttackers = FMath::Max(MostAttackers, Attackers);

	if (World->GetTimeSeconds() < NextReport) return;
	NextReport = World->GetTimeSeconds() + 5;
	FString Line;
	for (int32 i = 0; i < int32(pest::Role::Count); ++i) if (Roles[i]) Line += FString::Printf(TEXT("%s %d, "), RoleNames[i], Roles[i]);
	Line += FString::Printf(TEXT("most attacking at once %d. Since the start:"), MostAttackers);
	for (int32 i = 1; i < int32(pest::Act::Count); ++i) if (Started[i]) Line += FString::Printf(TEXT(" %s %d (%d hit)"), ActName(pest::Act(i)), Started[i], Landed[i]);
	UE_LOG(LogPest, Log, TEXT("Enemy tactics: %d alive, %s"), int32(Orders.size()), *Line);
	MostAttackers = 0;
#endif
}
