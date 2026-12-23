#include "EnemyTuning.h"

#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PestPesto.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static FPestEnemyExtras GPestEnemyExtras;
const FPestEnemyExtras& PestEnemyExtras() { return GPestEnemyExtras; }

namespace PestEnemyTuning
{
	static const TCHAR* Kinds[] = {TEXT("Gnawling"), TEXT("Sporemaw"), TEXT("Husk"), TEXT("BroodTyrant")};
	static const TCHAR* Acts[] = {TEXT("None"), TEXT("Bite"), TEXT("Leap"), TEXT("Spit"), TEXT("Charge"), TEXT("Cleave"), TEXT("Slam"), TEXT("Summon"), TEXT("Traverse"), TEXT("Stagger")};
	static_assert(UE_ARRAY_COUNT(Kinds) == size_t(pest::Kind::Count) && UE_ARRAY_COUNT(Acts) == size_t(pest::Act::Count));

	static void Read(const TSharedPtr<FJsonObject>& From, const TCHAR* Name, double& Out)
	{
		double Value;
		if (From.IsValid() && From->TryGetNumberField(Name, Value)) Out = Value;
	}
	static TSharedPtr<FJsonObject> Child(const TSharedPtr<FJsonObject>& From, const TCHAR* Name)
	{
		const TSharedPtr<FJsonObject>* Out = nullptr;
		return From.IsValid() && From->TryGetObjectField(Name, Out) ? *Out : nullptr;
	}
}

void PestLoadEnemyTuning(pest::Tuning& Tuning)
{
	using namespace PestEnemyTuning;
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data/Combat/enemies.json");
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		UE_LOG(LogPest, Warning, TEXT("Enemy tuning: can't read %s, using the defaults"), *Path);
		return;
	}

	const TSharedPtr<FJsonObject> Squad = Child(Root, TEXT("squad"));
	Read(Squad, TEXT("reaction"), Tuning.reaction);
	Read(Squad, TEXT("leadSkill"), Tuning.leadSkill);
	Read(Squad, TEXT("aimError"), Tuning.aimError);
	Read(Squad, TEXT("meleeAttackers"), Tuning.meleeTokens);
	Read(Squad, TEXT("rangedAttackers"), Tuning.rangedTokens);
	Read(Squad, TEXT("heavyAttackers"), Tuning.heavyTokens);
	Read(Squad, TEXT("attackGap"), Tuning.tokenGap);
	Read(Squad, TEXT("mercyHealth"), Tuning.mercyHealth);
	Read(Squad, TEXT("ambushShare"), Tuning.ambushShare);

	const TSharedPtr<FJsonObject> Extras = Child(Root, TEXT("extras"));
	double Shots = GPestEnemyExtras.TyrantShots, Spread = GPestEnemyExtras.TyrantSpread, Minions = GPestEnemyExtras.SummonCount, Corpse = GPestEnemyExtras.CorpseSeconds;
	Read(Extras, TEXT("tyrantShots"), Shots);
	Read(Extras, TEXT("tyrantSpreadDegrees"), Spread);
	Read(Extras, TEXT("summonCount"), Minions);
	Read(Extras, TEXT("corpseSeconds"), Corpse);
	GPestEnemyExtras = {FMath::Max(1, FMath::RoundToInt32(Shots)), float(Spread), FMath::Max(0, FMath::RoundToInt32(Minions)), float(Corpse)};

	const TSharedPtr<FJsonObject> AllKinds = Child(Root, TEXT("kinds"));
	for (int32 K = 0; K < int32(pest::Kind::Count); ++K)
	{
		const TSharedPtr<FJsonObject> One = Child(AllKinds, Kinds[K]);
		if (!One.IsValid()) continue;
		pest::KindData& Body = pest::editKind(pest::Kind(K));
		Read(One, TEXT("radius"), Body.radius);
		Read(One, TEXT("height"), Body.height);
		Read(One, TEXT("walk"), Body.walk);
		Read(One, TEXT("run"), Body.run);
		Read(One, TEXT("turnRate"), Body.turnRate);
		Read(One, TEXT("maxDrop"), Body.maxDrop);
		Read(One, TEXT("maxClimb"), Body.maxClimb);
		Read(One, TEXT("ringMin"), Body.ringMin);
		Read(One, TEXT("ringMax"), Body.ringMax);
		One->TryGetBoolField(TEXT("dodges"), Body.dodges);
		for (int32 A = 1; A < int32(pest::Act::Count); ++A)
		{
			const TSharedPtr<FJsonObject> Entry = Child(One, Acts[A]);
			if (!Entry.IsValid()) continue;
			pest::ActData& Act = pest::editAct(pest::Kind(K), pest::Act(A));
			Read(Entry, TEXT("windup"), Act.windup);
			Read(Entry, TEXT("active"), Act.active);
			Read(Entry, TEXT("recover"), Act.recover);
			Read(Entry, TEXT("cooldown"), Act.cooldown);
			Read(Entry, TEXT("minRange"), Act.minRange);
			Read(Entry, TEXT("maxRange"), Act.maxRange);
			Read(Entry, TEXT("damage"), Act.damage);
			Read(Entry, TEXT("speed"), Act.speed);
			Read(Entry, TEXT("reach"), Act.reach);
		}
	}
}
