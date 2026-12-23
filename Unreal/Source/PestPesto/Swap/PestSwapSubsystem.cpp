#include "Swap/PestSwapSubsystem.h"

#include "Components/ActorComponent.h"
#include "Effects/PestEffectsState.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Controller.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "PestPesto.h"
#include "Swap/PestSwappable.h"

static bool PestIsSwappable(const UObject* Thing) { return IsValid(Thing) && Thing->Implements<UPestSwappable>(); }

static PestFx::Str PestSwapKey(FName In) { return PestFx::Lower(PestFx::Str(TCHAR_TO_UTF8(*In.ToString()))); }

/** The save is split at spaces, so names must not have any. */
static bool PestFitsSave(FName In)
{
	const FString Text = In.ToString();
	return !In.IsNone() && !Text.Contains(TEXT(" ")) && !Text.Contains(TEXT("\t")) && !Text.Contains(TEXT("\n"));
}

static PestFx::Variant PestRulesOf(const FPestVariant& V, const UPestEffectsSubsystem& Fx)
{
	PestFx::Variant Out;
	Out.Id = PestSwapKey(V.Id);
	if (!V.Needs.IsNone()) Out.Needs = Fx.Spell(V.Needs);
	Out.Level = V.NeedsLevel;
	return Out;
}

UPestSwapSubsystem* UPestSwapSubsystem::Get(const UObject* World)
{
	const UWorld* W = GEngine ? GEngine->GetWorldFromContextObject(World, EGetWorldErrorMode::ReturnNull) : nullptr;
	return W ? W->GetSubsystem<UPestSwapSubsystem>() : nullptr;
}

bool UPestSwapSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UPestSwapSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UPestSwapSubsystem, STATGROUP_Tickables);
}

void UPestSwapSubsystem::Add(UObject* Thing)
{
	if (!PestIsSwappable(Thing) || GetWorld()->GetNetMode() == NM_Client) return;
	const TArray<FPestVariant> All = IPestSwappable::Execute_GetVariants(Thing);
	bool bGood = PestFitsSave(IPestSwappable::Execute_GetSwapName(Thing)) && All.Num() > 0 && All[0].Needs.IsNone();
	for (const FPestVariant& V : All) bGood = bGood && PestFitsSave(V.Id) && (V.Needs.IsNone() || PestFitsSave(V.Needs));
	if (!bGood)
	{
		UE_LOG(LogPest, Error, TEXT("%s can't be swapped: it needs a name, a first version that needs nothing, and names without spaces"), *Thing->GetPathName());
		return;
	}
	Things.AddUnique(Thing);
	bRetry = true;
}

APestEffectsOwner* UPestSwapSubsystem::HolderOf(const UObject* Thing) const
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (!Fx || !Fx->IsReady() || !Thing) return nullptr;
	const UActorComponent* Part = Cast<UActorComponent>(Thing);
	for (const AActor* A = Part ? Part->GetOwner() : Cast<AActor>(Thing); A; A = A->GetOwner())
	{
		if (const APawn* Pawn = Cast<APawn>(A))
		{
			// Guests and animals can carry things of the team.
			const AController* Brain = Pawn->GetController();
			if (Brain && !Brain->IsA<APlayerController>()) break;
			return Fx->FindPlayer(Pawn);
		}
		if (A->IsA<APlayerController>() || A->IsA<APlayerState>()) return Fx->FindPlayer(A);
	}
	return Fx->GetTeam();
}

bool UPestSwapSubsystem::IsUnlocked(const UObject* Thing, FName Variant) const
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	const APestEffectsOwner* Holder = PestIsSwappable(Thing) ? HolderOf(Thing) : nullptr;
	if (!Holder) return false;
	for (const FPestVariant& V : IPestSwappable::Execute_GetVariants(Thing))
		if (V.Id == Variant) return PestFx::IsUnlocked(PestRulesOf(V, *Fx), Fx->GetTeam()->Core, &Holder->Core);
	return false;
}

void UPestSwapSubsystem::Choose(UObject* Thing, FName Variant, APestEffectsOwner& By)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	APestEffectsOwner* Holder = Things.Contains(Thing) ? HolderOf(Thing) : nullptr;
	// Nobody changes what another player carries.
	if (!Fx || !Holder || (Holder != &By && !Holder->bTeam) || !IsUnlocked(Thing, Variant)) return;
	Holder->Core.Variants[PestSwapKey(IPestSwappable::Execute_GetSwapName(Thing))] = PestSwapKey(Variant);
	Fx->Changed(*Holder);
	Apply();
}

void UPestSwapSubsystem::Unlock(FName Key, AActor* Player)
{
	if (GetWorld()->GetNetMode() == NM_Client) return;
	if (!PestFitsSave(Key)) { UE_LOG(LogPest, Error, TEXT("Can't unlock '%s': the name is empty or has spaces"), *Key.ToString()); return; }
	Rewards.Add({Key, Player, Player == nullptr});
	GiveRewards();
}

void UPestSwapSubsystem::GiveRewards()
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (!Fx || !Fx->IsReady() || Rewards.IsEmpty()) return;
	TArray<FReward> Later;
	const TArray<FReward> Now = MoveTemp(Rewards);
	Rewards.Reset();
	for (const FReward& R : Now)
	{
		if (!R.bTeam && !R.Player.IsValid()) continue;       // left the game
		APestEffectsOwner* Holder = R.bTeam ? Fx->GetTeam() : Fx->FindPlayer(R.Player.Get());
		if (!Holder) { Later.Add(R); continue; }
		if (!Holder->Core.Unlocks.insert(PestSwapKey(R.Key)).second) continue;      // had it already, so keep what is worn
		Fx->Changed(*Holder);
		UseNew(R.Key);
	}
	Rewards.Append(Later);
}

void UPestSwapSubsystem::UseNew(FName Key)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (!Fx || !Fx->IsReady() || !Fx->IsServer()) return;
	const PestFx::Str Needs = Fx->Spell(Key);
	for (const TWeakObjectPtr<UObject>& Weak : Things)
	{
		UObject* Thing = Weak.Get();
		APestEffectsOwner* Holder = PestIsSwappable(Thing) ? HolderOf(Thing) : nullptr;
		if (!Holder) continue;
		const int32 Level = FMath::Max(Fx->GetTeam()->Core.Level(Needs), Holder->Core.Level(Needs));
		for (const FPestVariant& V : IPestSwappable::Execute_GetVariants(Thing))
		{
			// Level 0: earned as a reward. Otherwise only the version of the level just bought.
			if (V.Needs != Key || (Level > 0 && V.NeedsLevel != Level) || !IsUnlocked(Thing, V.Id)) continue;
			Holder->Core.Variants[PestSwapKey(IPestSwappable::Execute_GetSwapName(Thing))] = PestSwapKey(V.Id);
			Fx->Changed(*Holder);
		}
	}
	Apply();
}

void UPestSwapSubsystem::Apply()
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (!Fx || !Fx->IsReady() || !Fx->IsServer()) return;
	SeenVersion = Fx->GetVersion();
	bRetry = false;
	Things.RemoveAll([](const TWeakObjectPtr<UObject>& T) { return !T.IsValid(); });
	const TArray<TWeakObjectPtr<UObject>> Now = Things;      // SetVariant may register new things
	for (const TWeakObjectPtr<UObject>& Weak : Now)
	{
		UObject* Thing = Weak.Get();
		if (!PestIsSwappable(Thing)) continue;
		const APestEffectsOwner* Holder = HolderOf(Thing);
		if (!Holder) { bRetry = true; continue; }
		const TArray<FPestVariant> All = IPestSwappable::Execute_GetVariants(Thing);
		std::vector<PestFx::Variant> Rules;
		for (const FPestVariant& V : All) Rules.push_back(PestRulesOf(V, *Fx));
		const auto Chosen = Holder->Core.Variants.find(PestSwapKey(IPestSwappable::Execute_GetSwapName(Thing)));
		const FName Has = IPestSwappable::Execute_GetVariant(Thing);
		const int32 Pick = PestFx::PickVariant(Rules, Chosen == Holder->Core.Variants.end() ? PestFx::Str() : Chosen->second, PestSwapKey(Has), Fx->GetTeam()->Core, &Holder->Core);
		if (All.IsValidIndex(Pick) && Has != All[Pick].Id) IPestSwappable::Execute_SetVariant(Thing, All[Pick].Id);
	}
}

void UPestSwapSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Wait -= DeltaTime;
	if (Wait > 0.f) return;
	Wait = 0.25f;
	GiveRewards();
	if (Things.IsEmpty()) return;
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(this);
	if (Fx && (bRetry || Fx->GetVersion() != SeenVersion)) Apply();
}

// ------------------------------------------------------------------ what other code calls
void UPestSwap::Register(UObject* Thing)
{
	if (UPestSwapSubsystem* Swap = UPestSwapSubsystem::Get(Thing)) Swap->Add(Thing);
}

void UPestSwap::Choose(UObject* Thing, FName Variant, AActor* Player)
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(Player);
	if (APestEffectsOwner* By = Fx ? Fx->FindPlayer(Player) : nullptr) By->ServerChooseVariant(Thing, Variant);
}

void UPestSwap::Unlock(const UObject* World, FName Key, AActor* Player)
{
	if (UPestSwapSubsystem* Swap = UPestSwapSubsystem::Get(World)) Swap->Unlock(Key, Player);
}

bool UPestSwap::IsUnlocked(const UObject* Thing, FName Variant)
{
	const UPestSwapSubsystem* Swap = UPestSwapSubsystem::Get(Thing);
	return Swap && Swap->IsUnlocked(Thing, Variant);
}

float UPestSwap::GetStat(const UObject* Thing, FName Stat)
{
	if (!PestIsSwappable(Thing)) return 1.f;
	const FName Id = IPestSwappable::Execute_GetVariant(Thing);
	for (const FPestVariant& V : IPestSwappable::Execute_GetVariants(Thing))
		if (V.Id == Id) { const float* Found = V.Stats.Find(Stat); return Found ? *Found : 1.f; }
	return 1.f;
}

TArray<UObject*> UPestSwap::Find(AActor* Actor)
{
	TArray<UObject*> Out;
	if (!IsValid(Actor)) return Out;
	if (PestIsSwappable(Actor)) Out.Add(Actor);
	for (UActorComponent* Part : Actor->GetComponents()) if (PestIsSwappable(Part)) Out.Add(Part);
	return Out;
}

// ------------------------------------------------------------------ trying it out before there is a menu
#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorldAndArgs PestSwapCommand(TEXT("Pest.Swap"),
	TEXT("Lists what you carry and look at. Pest.Swap Gun.Maw Basilisk picks a version. Works on clients too."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->GetPawn()) return;
		TArray<UObject*> Things = UPestSwap::Find(PC->GetPawn());
		FVector Eye;
		FRotator View;
		PC->GetPlayerViewPoint(Eye, View);
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(PestSwap), false, PC->GetPawn());
		if (World->LineTraceSingleByChannel(Hit, Eye, Eye + View.Vector() * 500.0, ECC_Visibility, Params)) Things.Append(UPestSwap::Find(Hit.GetActor()));
		for (UObject* Thing : Things)
		{
			const FName Name = IPestSwappable::Execute_GetSwapName(Thing);
			if (Args.Num() >= 2) { if (Name == FName(*Args[0])) UPestSwap::Choose(Thing, FName(*Args[1]), PC); continue; }
			for (const FPestVariant& V : IPestSwappable::Execute_GetVariants(Thing))
				UE_LOG(LogPest, Display, TEXT("%s %s%s%s"), *Name.ToString(), *V.Id.ToString(),
					V.Id == IPestSwappable::Execute_GetVariant(Thing) ? TEXT(" (in use)") : TEXT(""), UPestSwap::IsUnlocked(Thing, V.Id) ? TEXT("") : TEXT(" (locked)"));
		}
	}));

static FAutoConsoleCommandWithWorldAndArgs PestUnlockCommand(TEXT("Pest.Unlock"), TEXT("Host only: Pest.Unlock MawBasilisk opens it for you."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		if (World && Args.Num() > 0 && World->GetNetMode() != NM_Client) UPestSwap::Unlock(World, FName(*Args[0]), World->GetFirstPlayerController());
	}));
#endif
