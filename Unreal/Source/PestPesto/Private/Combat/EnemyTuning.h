// Reads Content/Data/Combat/enemies.json into the squad brain's tables.
#pragma once

#include "Combat/TacticsBrain.h"
#include "CoreMinimal.h"

/** Loads once per run. Values missing from the file keep the defaults in TacticsBrain.cpp. */
void PestLoadEnemyTuning(pest::Tuning& Tuning);

/** Shots in one spit and minions in one summon, from the same file. */
struct FPestEnemyExtras
{
	int32 TyrantShots = 3;
	float TyrantSpread = 7.f;
	int32 SummonCount = 3;
	float CorpseSeconds = 4.f;
};
const FPestEnemyExtras& PestEnemyExtras();
