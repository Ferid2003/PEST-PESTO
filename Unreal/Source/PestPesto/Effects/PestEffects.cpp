#include "Effects/PestEffects.h"

#include "Effects/PestEffectsState.h"

float UPestEffects::StatMult(const UObject* World, FName Stat, const AActor* Player)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	return Fx ? Fx->Read(Stat, Player, true) : 1.f;
}

float UPestEffects::StatAdd(const UObject* World, FName Stat, const AActor* Player)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	return Fx ? Fx->Read(Stat, Player, false) : 0.f;
}

bool UPestEffects::HasFlag(const UObject* World, FName Flag, const AActor* Player)
{
	return StatAdd(World, Flag, Player) > 0.f;
}

void UPestEffects::Notify(const UObject* World, FName Event, AActor* Player, FVector Location, AActor* Subject, FName Kind)
{
	if (UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World)) Fx->Notify(Event, Player, Location, Subject, Kind);
}

void UPestEffects::NotifyHighFive(AActor* PlayerA, AActor* PlayerB)
{
	static const FName HighFive(TEXT("Player.HighFive"));
	if (!PlayerA || !PlayerB) return;
	if (!HasFlag(PlayerA, HighFive, PlayerA)) Swap(PlayerA, PlayerB);
	Notify(PlayerA, TEXT("Player.HighFived"), PlayerA, PlayerA->GetActorLocation(), PlayerB);
}

bool UPestEffects::UseConsumable(const UObject* World, FName ItemId, AActor* Player, FVector Location, AActor* Target)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	return Fx && Fx->UseConsumable(ItemId, Player, Location, Target);
}

TArray<FPestActiveEffect> UPestEffects::GetActiveEffects(const UObject* World, const AActor* Player)
{
	TArray<FPestActiveEffect> Out;
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	if (!Fx || !Fx->IsReady()) return Out;
	const auto Append = [&Out, Fx](const PestFx::Owner& Who, bool bTeam)
	{
		for (const PestFx::Active& A : Who.Actives)
		{
			FPestActiveEffect E;
			E.Id = FName(UTF8_TO_TCHAR(A.Id.c_str()));
			E.Stacks = A.Stacks;
			E.bTeam = bTeam;
			E.SecondsLeft = A.Ends < 0 ? -1.f : static_cast<float>(FMath::Max(0.0, A.Ends - Fx->Now()));
			const auto C = Fx->Catalog().Consumables.find(A.Id);
			const auto S = Fx->Catalog().Statuses.find(A.Id);
			if (A.bConsumable && C != Fx->Catalog().Consumables.end())
			{
				E.Name = FText::FromString(UTF8_TO_TCHAR(C->second.Name.c_str()));
				E.Rarity = FName(UTF8_TO_TCHAR(C->second.Rarity.c_str()));
			}
			else if (!A.bConsumable && S != Fx->Catalog().Statuses.end()) E.Name = FText::FromString(UTF8_TO_TCHAR(S->second.Name.c_str()));
			else continue;
			Out.Add(E);
		}
	};
	Append(Fx->GetTeam()->Core, true);
	if (const APestEffectsOwner* Who = Fx->FindPlayer(Player)) Append(Who->Core, false);
	return Out;
}

int32 UPestEffects::GetCoins(const UObject* World)
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	return Fx ? Fx->GetCoins() : 0;
}

void UPestEffects::AddCoins(const UObject* World, int32 Amount)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	if (Fx && Amount > 0) Fx->AddCoins(Amount);
}

bool UPestEffects::SpendCoins(const UObject* World, int32 Amount)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	if (!Fx || !Fx->IsServer() || Amount < 0 || Fx->GetCoins() < Amount) return false;
	Fx->AddCoins(-Amount);
	return true;
}

int32 UPestEffects::GetReputation(const UObject* World)
{
	const UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	return Fx && Fx->IsReady() ? Fx->GetTeam()->Core.Reputation : 0;
}

void UPestEffects::AddReputation(const UObject* World, int32 Amount)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	if (!Fx || !Fx->IsReady() || !Fx->IsServer()) return;
	int& Reputation = Fx->GetTeam()->Core.Reputation;
	Reputation = FMath::Max(0, Reputation + Amount);
	Fx->Rules().UpdateAreas(Fx->GetTeam()->Core);
	Fx->Changed(*Fx->GetTeam());
}

void UPestEffects::AddTips(const UObject* World, AActor* Player, int32 Amount)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	APestEffectsOwner* Who = Fx && Fx->IsServer() ? Fx->FindPlayer(Player) : nullptr;
	if (!Who || Amount <= 0) return;
	Who->Core.Tips += Amount;
	Fx->Changed(*Who);
}

void UPestEffects::AddEssence(const UObject* World, AActor* Player, int32 Amount)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	APestEffectsOwner* Who = Fx && Fx->IsServer() ? Fx->FindPlayer(Player) : nullptr;
	if (!Who || Amount <= 0) return;
	Who->Core.Essence += Amount;
	Fx->Changed(*Who);
}

void UPestEffects::SetLastOrders(const UObject* World, bool bOn)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	if (Fx && Fx->IsReady() && Fx->IsServer()) Fx->GetTeam()->bLastOrders = bOn;
}

FPestEffectActionEvent* UPestEffects::OnAction(const UObject* World)
{
	UPestEffectsSubsystem* Fx = UPestEffectsSubsystem::Get(World);
	return Fx ? &Fx->OnAction : nullptr;
}
