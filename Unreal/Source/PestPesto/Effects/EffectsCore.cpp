#include "Effects/EffectsCore.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <sstream>

namespace PestFx
{
// ------------------------------------------------------------------ JSON
// A small reader for our own generated file. No exceptions, because Unreal builds without them.
struct FxJson
{
	enum Kind { Null, Bool, Num, Text, List, Object } Type = Null;
	double N = 0;
	Str S;
	std::vector<FxJson> Items;
	std::vector<std::pair<Str, FxJson>> Fields;

	const FxJson& operator[](const char* Key) const
	{
		static const FxJson Missing;
		for (const auto& F : Fields)
			if (F.first == Key) return F.second;
		return Missing;
	}
	int Int() const { return static_cast<int>(N); }
	std::vector<double> Numbers(double Default) const
	{
		std::vector<double> Out;
		if (Type == List) for (const FxJson& I : Items) Out.push_back(I.N);
		else Out.push_back(Type == Num ? N : Default);
		return Out;
	}
};

struct FxJsonReader
{
	const char* P;
	const char* End;
	bool bOk = true;

	void Space() { while (P < End && (*P == ' ' || *P == '\n' || *P == '\r' || *P == '\t')) ++P; }
	bool Take(char C) { Space(); if (P < End && *P == C) { ++P; return true; } return false; }

	Str ReadText()
	{
		Str Out;
		if (!Take('"')) { bOk = false; return Out; }
		while (P < End && *P != '"')
		{
			if (*P == '\\' && P + 1 < End)
			{
				++P;
				if (*P == 'n') Out += '\n';
				else if (*P == 't') Out += '\t';
				else if (*P == 'u') { bOk = false; return Out; }   // the generator writes UTF-8, never \u
				else Out += *P;
				++P;
			}
			else Out += *P++;
		}
		if (P < End) ++P; else bOk = false;
		return Out;
	}

	FxJson Read(int Depth = 0)
	{
		FxJson V;
		Space();
		if (P >= End || Depth > 32) { bOk = false; return V; }
		if (*P == '{')
		{
			++P; V.Type = FxJson::Object;
			if (Take('}')) return V;
			do
			{
				Space();
				Str Key = ReadText();
				if (!Take(':')) bOk = false;
				if (!bOk) return V;
				FxJson Child = Read(Depth + 1);
				V.Fields.emplace_back(std::move(Key), std::move(Child));
			} while (bOk && Take(','));
			if (!Take('}')) bOk = false;
		}
		else if (*P == '[')
		{
			++P; V.Type = FxJson::List;
			if (Take(']')) return V;
			do V.Items.push_back(Read(Depth + 1)); while (bOk && Take(','));
			if (!Take(']')) bOk = false;
		}
		else if (*P == '"') { V.Type = FxJson::Text; V.S = ReadText(); }
		else
		{
			const char* Start = P;
			while (P < End && *P != ',' && *P != '}' && *P != ']' && *P != ' ' && *P != '\n' && *P != '\r' && *P != '\t') ++P;
			const Str Word(Start, P);
			if (Word == "true" || Word == "false") { V.Type = FxJson::Bool; V.N = Word == "true" ? 1 : 0; }
			else if (Word != "null")
			{
				char* Stop = nullptr;
				V.Type = FxJson::Num;
				V.N = std::strtod(Word.c_str(), &Stop);
				if (Word.empty() || *Stop) bOk = false;
			}
		}
		return V;
	}
};

static unsigned FxCondition(const Str& Name)
{
	return Name == "OnFarm" ? OnFarm : Name == "InKitchen" ? InKitchen : Name == "NearTeammate" ? NearTeammate : Name == "LastOrders" ? LastOrders : None;
}

static Mod FxMod(const FxJson& J)
{
	Mod M;
	M.Stat = J["stat"].S;
	M.Value = J["value"].Numbers(0);
	M.When = FxCondition(J["when"].S);
	return M;
}

static std::vector<Mod> FxMods(const FxJson& J)
{
	std::vector<Mod> Out;
	for (const FxJson& I : J.Items) Out.push_back(FxMod(I));
	return Out;
}

static std::vector<Trigger> FxTriggers(const FxJson& J)
{
	std::vector<Trigger> Out;
	for (const FxJson& I : J.Items)
	{
		const FxJson& A = I["args"];
		Trigger T;
		T.On = I["on"].S; T.Do = I["do"].S; T.Match = I["match"].S;
		T.Every = I["every"].Numbers(1); T.Chance = I["chance"].Numbers(1); T.Cooldown = I["cooldown"].Numbers(0);
		T.Status = A["status"].S; T.Item = A["item"].S; T.Scope = A["scope"].S;
		T.Percent = A["percent"].Numbers(0); T.Power = A["power"].Numbers(1); T.Radius = A["radius"].Numbers(0);
		T.Count = (A["steps"].Type == FxJson::Num ? A["steps"] : A["count"]).Numbers(1);
		T.Amount = A["amount"].Numbers(0);
		Out.push_back(T);
	}
	return Out;
}

static std::vector<Path> FxPaths(const FxJson& J)
{
	std::vector<Path> Out;
	for (const FxJson& I : J.Items) Out.push_back({I["name"].S, I["desc"].S, FxMods(I["mods"]), FxTriggers(I["triggers"])});
	return Out;
}

bool Catalog::Load(const Str& Json, Str& Error)
{
	*this = Catalog();
	FxJsonReader Reader{Json.data(), Json.data() + Json.size()};
	const FxJson Root = Reader.Read();
	if (!Reader.bOk || Root.Type != FxJson::Object) { Error = "upgrades.json can't be read"; return false; }

	for (const FxJson& J : Root["upgrades"].Items)
	{
		Upgrade U;
		U.Id = J["id"].S; U.Name = J["name"].S; U.Desc = J["text"].S; U.Look = J["look"].S;
		U.Area = J["area"].S; U.Currency = J["currency"].S;
		U.Tier = J["tier"].Int(); U.Levels = J["levels"].Int(); U.Base = J["base"].N; U.Growth = J["growth"].N;
		U.Mods = FxMods(J["mods"]); U.Triggers = FxTriggers(J["triggers"]); U.Paths = FxPaths(J["paths"]);
		U.ComingLater = J["coming_later"].N != 0;
		for (const FxJson& R : J["requires"].Items) U.Requires.push_back(R.S);
		Upgrades.push_back(U);
	}
	for (const auto& F : Root["statuses"].Fields)
	{
		const FxJson& J = F.second;
		Status S;
		S.Id = F.first; S.Name = J["name"].S; S.Scope = J["scope"].S; S.Until = J["until"].S;
		S.Seconds = J["secs"].N; S.Stacks = J["stacks"].Int(); S.Mods = FxMods(J["mods"]);
		Statuses[S.Id] = S;
	}
	for (const FxJson& J : Root["consumables"].Items)
	{
		Consumable C;
		C.Id = J["id"].S; C.Name = J["name"].S; C.Desc = J["desc"].S; C.Rarity = J["rarity"].S; C.Scope = J["scope"].S;
		C.UseStyle = J["use_style"].S; C.UseSeconds = J["use_seconds"].N; C.Source = J["source"].S; C.Then = J["then"].S;
		C.bDay = J["lasts"].S == "day"; C.Seconds = J["lasts"].N; C.bMeal = J["meal"].N > 0; C.Cost = J["cost"].Int();
		C.Mods = FxMods(J["mods"]); C.Actions = FxTriggers(J["actions"]);
		Consumables[C.Id] = C;
	}
	for (const auto& F : Root["jobs"].Fields)
	{
		Job B;
		B.Id = F.first; B.Passive = FxMod(F.second["passive"]);
		for (const auto& X : F.second["xp"].Fields) B.Xp[X.first] = X.second.N;
		for (const auto& L : F.second["perks"].Fields) B.Perks[std::atoi(L.first.c_str())] = FxPaths(L.second);
		Jobs.push_back(B);
	}
	for (const auto& F : Root["area_levels"].Fields)
		for (const FxJson& J : F.second.Items)
		{
			PestFx::AreaLevel L;
			if (J.Items.size() != 3) { Error = "bad area level in " + F.first; return false; }
			L.Name = J.Items[0].S; L.Gift = J.Items[2].S;
			L.bHasMod = J.Items[1].Type == FxJson::Object;
			if (L.bHasMod) L.Bonus = FxMod(J.Items[1]);
			Areas[F.first].push_back(L);
		}
	for (const auto& F : Root["task_tips"].Fields)
		if (F.second.Items.size() == 2) TaskTips[F.first] = {F.second.Items[0].Int(), F.second.Items[1].Int()};
	const auto TierOf = [this](const Str& Rarity)
	{
		size_t I = 0;
		while (I < DropTiers.size() && DropTiers[I].Rarity != Rarity) ++I;
		return I;
	};
	for (const auto& F : Root["drop_tiers"].Fields)
	{
		if (F.second.Items.size() != 2) { Error = "bad drop tier " + F.first; return false; }
		DropTier T;
		T.Rarity = F.first; T.Weight = F.second.Items[0].N; T.Essence = F.second.Items[1].Int();
		for (const auto& C : Consumables) if (C.second.Source == "Drop" && C.second.Rarity == T.Rarity) T.Items.push_back(C.first);
		DropTiers.push_back(T);
	}
	LuckyFrom = TierOf(Root["drop_lucky_from"].S);
	CommonFloor = Root["drop_common_floor"].N;
	for (const auto& F : Root["drop_rolls"].Fields)
	{
		const size_t Lowest = F.second.Items.size() == 2 ? TierOf(F.second.Items[1].S) : DropTiers.size();
		if (Lowest >= DropTiers.size()) { Error = "bad drop roll " + F.first; return false; }
		DropRolls[F.first] = {F.second.Items[0].S, Lowest};
	}
	for (const FxJson& J : Root["goals"].Items)
	{
		Goal G;
		G.Id = J["id"].S; G.Name = J["name"].S; G.On = J["on"].S; G.Item = J["item"].S;
		for (const FxJson& S : J["steps"].Items) G.Steps.push_back(S.Int());
		if (G.Steps.empty() || G.Steps.back() < 1) { Error = "bad goal " + G.Id; return false; }
		Goals.push_back(G);
	}
	for (const FxJson& J : Root["uncapped"].Items) Uncapped.insert(J.S);
	for (const auto& F : Root["stats"].Fields) Names.insert(F.first);
	for (const FxJson& J : Root["events"].Items) Names.insert(J.S);
	for (const Upgrade& U : Upgrades)
	{
		Names.insert(U.Id);
		for (const Trigger& T : U.Triggers) if (!T.Match.empty()) Names.insert(T.Match);
	}
	for (const auto& C : Consumables) Names.insert(C.first);
	for (const Job& J : Jobs) Names.insert(J.Id);
	ReputationGates = Root["reputation_gates"].Numbers(0);
	JobXp = Root["job_xp"].Numbers(0);
	ConsumableCap = Root["consumable_cap"].N;
	UpgradeFloor = Root["upgrade_floor"].N;
	UpgradesPerLevel = Root["upgrades_per_level"].Int();
	if (Upgrades.empty() || Consumables.empty() || Jobs.empty()) { Error = "upgrades.json has no upgrades, consumables or jobs"; return false; }
	return true;
}

const Upgrade* Catalog::Find(const Str& Id) const
{
	for (const Upgrade& U : Upgrades) if (U.Id == Id) return &U;
	return nullptr;
}

const Job* Catalog::FindJob(const Str& Id) const
{
	for (const Job& J : Jobs) if (J.Id == Id) return &J;
	return nullptr;
}

// ------------------------------------------------------------------ values
static double FxAt(const std::vector<double>& V, int Level)
{
	if (V.empty()) return 0;
	return V[static_cast<size_t>(std::min<int>(std::max(Level, 1), static_cast<int>(V.size())) - 1)];
}

double Mod::At(int Level) const { return Value.size() > 1 ? FxAt(Value, Level) : (Value.empty() ? 0 : Value[0] * Level); }
bool Upgrade::SameEachLevel() const
{
	if (Mods.empty() || !Triggers.empty()) return false;
	for (const Mod& M : Mods) if (M.Value.size() > 1) return false;
	return true;
}

int Upgrade::Price(int NextLevel) const { return static_cast<int>(std::lround(Base * std::pow(Growth, NextLevel - 1))); }
int Owner::Level(const Str& Id) const { const auto It = Levels.find(Id); return It == Levels.end() ? 0 : It->second; }

static int FxChoice(const Owner& Who, const Str& Key, size_t Options)
{
	const auto It = Who.Choices.find(Key);
	return It != Who.Choices.end() && It->second >= 0 && It->second < static_cast<int>(Options) ? It->second : -1;
}

static Str FxPerkKey(const Str& JobId, int AtLevel) { return JobId + ":" + std::to_string(AtLevel); }

void Rules::EachMod(const Owner& Who, bool bTeam, const ModFn& Fn) const
{
	for (const auto& L : Who.Levels)
	{
		const Upgrade* U = Data.Find(L.first);
		if (!U || L.second < 1) continue;
		for (const Mod& M : U->Mods) Fn(M, L.second, 1);
		const int Picked = L.second >= U->Levels ? FxChoice(Who, U->Id, U->Paths.size()) : -1;
		if (Picked >= 0) for (const Mod& M : U->Paths[Picked].Mods) Fn(M, 1, 1);
	}
	for (const Active& A : Who.Actives)
	{
		const auto It = A.bConsumable ? Data.Statuses.end() : Data.Statuses.find(A.Id);
		if (It != Data.Statuses.end()) for (const Mod& M : It->second.Mods) Fn(M, 1, A.Stacks * A.Power);
	}
	if (bTeam)
	{
		for (const auto& Area : Data.Areas)
			for (int I = 0; I < AreaLevel(Area.first, Who) && I < static_cast<int>(Area.second.size()); ++I)
				if (Area.second[I].bHasMod) Fn(Area.second[I].Bonus, 1, 1);
		return;
	}
	for (const Job& J : Data.Jobs)
	{
		const int Level = JobLevel(J.Id, Who);
		if (Level > 1) Fn(J.Passive, Level - 1, 1);
		for (const auto& P : J.Perks)
		{
			const int Picked = Level >= P.first ? FxChoice(Who, FxPerkKey(J.Id, P.first), P.second.size()) : -1;
			if (Picked >= 0) for (const Mod& M : P.second[Picked].Mods) Fn(M, 1, 1);
		}
	}
}

double Rules::Total(const Str& Stat, const Owner& Team, const Owner* Player, unsigned Conditions) const
{
	double Sum = 0;
	const ModFn Fn = [&](const Mod& M, int Level, double Scale)
	{
		if (M.Stat == Stat && (M.When & ~Conditions) == 0) Sum += M.At(Level) * Scale;
	};
	EachMod(Team, true, Fn);
	if (Player) EachMod(*Player, false, Fn);
	return Sum;
}

static void FxEachConsumable(const Catalog& Data, const Owner& Who, const Str& Stat, unsigned Conditions, const std::function<void(double)>& Fn)
{
	for (const Active& A : Who.Actives)
	{
		const auto It = A.bConsumable ? Data.Consumables.find(A.Id) : Data.Consumables.end();
		if (It == Data.Consumables.end()) continue;
		for (const Mod& M : It->second.Mods)
			if (M.Stat == Stat && (M.When & ~Conditions) == 0) Fn(M.At(1));
	}
}

double Rules::Mult(const Str& Stat, const Owner& Team, const Owner* Player, unsigned Conditions) const
{
	// Upgrades add up, so they don't explode. Each consumable is its own factor, capped together.
	const double Base = std::max(Data.UpgradeFloor, 1 + Total(Stat, Team, Player, Conditions));
	double Boost = 1;
	const auto Fn = [&Boost](double V) { Boost *= std::max(0.0, 1 + V); };
	FxEachConsumable(Data, Team, Stat, Conditions, Fn);
	if (Player) FxEachConsumable(Data, *Player, Stat, Conditions, Fn);
	if (!Data.Uncapped.count(Stat)) Boost = std::min(Boost, Data.ConsumableCap);
	return Base * Boost;
}

double Rules::Add(const Str& Stat, const Owner& Team, const Owner* Player, unsigned Conditions) const
{
	double Sum = Total(Stat, Team, Player, Conditions);
	const auto Fn = [&Sum](double V) { Sum += V; };
	FxEachConsumable(Data, Team, Stat, Conditions, Fn);
	if (Player) FxEachConsumable(Data, *Player, Stat, Conditions, Fn);
	return Sum;
}

// ------------------------------------------------------------------ events
void Rules::EachTrigger(const Owner& Who, const TriggerFn& Fn) const
{
	const auto All = [&Fn](const std::vector<Trigger>& List, int Level, const Str& Key)
	{
		for (size_t I = 0; I < List.size(); ++I) Fn(List[I], Level, Key + "#" + std::to_string(I));
	};
	for (const auto& L : Who.Levels)
	{
		const Upgrade* U = Data.Find(L.first);
		if (!U || L.second < 1) continue;
		All(U->Triggers, L.second, U->Id);
		const int Picked = L.second >= U->Levels ? FxChoice(Who, U->Id, U->Paths.size()) : -1;
		if (Picked >= 0) All(U->Paths[Picked].Triggers, 1, U->Id + "/" + std::to_string(Picked));
	}
	for (const Job& J : Data.Jobs)
		for (const auto& P : J.Perks)
		{
			const Str Key = FxPerkKey(J.Id, P.first);
			const int Picked = JobLevel(J.Id, Who) >= P.first ? FxChoice(Who, Key, P.second.size()) : -1;
			if (Picked >= 0) All(P.second[Picked].Triggers, 1, Key + "/" + std::to_string(Picked));
		}
}

void Rules::Grant(Owner& Who, const Active& New, int MaxStacks) const
{
	for (Active& A : Who.Actives)
		if (A.Id == New.Id && A.bConsumable == New.bConsumable)
		{
			A.Stacks = std::min(A.Stacks + 1, std::max(MaxStacks, 1));
			A.Ends = New.Ends;
			A.Power = std::max(A.Power, New.Power);
			return;
		}
	Who.Actives.push_back(New);
}

void Rules::GrantStatus(const Str& Id, double Power, Owner& Team, Owner* Player, Owner* Other, double Now) const
{
	const auto It = Data.Statuses.find(Id);
	if (It == Data.Statuses.end()) return;
	const Status& S = It->second;
	Active A;
	A.Id = Id;
	A.Power = Power;
	A.Ends = S.Seconds > 0 ? Now + S.Seconds : -1;
	if (S.Scope == "team") { Grant(Team, A, S.Stacks); return; }
	if (Player) Grant(*Player, A, S.Stacks);
	if (Other) Grant(*Other, A, S.Stacks);
}

static Action FxAction(const Trigger& T, int Level)
{
	Action A;
	A.Do = T.Do; A.Item = T.Item; A.Scope = T.Scope;
	A.Percent = FxAt(T.Percent, Level); A.Radius = FxAt(T.Radius, Level); A.Count = static_cast<int>(FxAt(T.Count, Level));
	return A;
}

std::vector<Action> Rules::Notify(const Event& What, Owner& Team) const
{
	std::vector<Action> Out;
	Owner* const Who = What.Player;
	// A new day is announced once for the team and once for each player, so days don't count double.
	Owner* const Shared = Who && What.Name == "Day.Started" ? nullptr : &Team;

	// Effects that this event ends, before new ones start.
	for (Owner* O : {Shared, Who})
	{
		if (!O) continue;
		O->Actives.erase(std::remove_if(O->Actives.begin(), O->Actives.end(), [&](const Active& A)
		{
			const auto It = A.bConsumable ? Data.Statuses.end() : Data.Statuses.find(A.Id);
			return It != Data.Statuses.end() && !It->second.Until.empty() && It->second.Until == What.Name;
		}), O->Actives.end());
	}
	if (What.Name == "Day.Started")
	{
		if (Shared) ++Team.Day;
		const int Passed = Who ? std::max(1, Team.Day - Who->Day) : 1;
		if (Who) Who->Day = Team.Day;
		for (Owner* O : {Shared, Who})
		{
			if (!O) continue;
			O->TipsToday.clear();
			O->ChangedToday.clear();
			O->Actives.erase(std::remove_if(O->Actives.begin(), O->Actives.end(),
				[Passed](Active& A) { return A.Days > 0 && (A.Days -= Passed) <= 0; }), O->Actives.end());
		}
	}

	if (Who)
	{
		const auto Pay = Data.TaskTips.find(What.Name);
		if (Pay != Data.TaskTips.end())
		{
			int Amount = static_cast<int>(std::lround(Pay->second.first * Mult("Player.TipsEarned", Team, Who, None)));
			int& Today = Who->TipsToday[What.Name];
			if (Pay->second.second > 0) Amount = std::min(Amount, std::max(0, Pay->second.second - Today));
			Today += Amount;
			Who->Tips += Amount;
		}
		for (const Job& J : Data.Jobs)
		{
			const auto Gain = J.Xp.find(What.Name);
			if (Gain != J.Xp.end()) Who->Xp[J.Id] += Gain->second * Mult("Player.XPEarned", Team, Who, None);
		}
	}

	// Collect first: triggers change the owners they are read from.
	struct Fired { Trigger T; int Level; };
	std::vector<Fired> Ready;
	for (Owner* O : {Shared, Who})
	{
		if (!O) continue;
		EachTrigger(*O, [&](const Trigger& T, int Level, const Str& Key)
		{
			if (T.On != What.Name || (!T.Match.empty() && T.Match != What.Kind)) return;
			const double Wait = FxAt(T.Cooldown, Level);
			const auto Last = O->LastFired.find(Key);
			if (Wait > 0 && Last != O->LastFired.end() && What.Now < Last->second + Wait) return;
			const int Every = static_cast<int>(FxAt(T.Every, Level));
			if (Every > 1)
			{
				// "Every 5 dishes you cook" counts per cook, also when the team owns the upgrade.
				const auto S = Data.Statuses.find(T.Status);
				const bool bPersonal = Who && T.Do == "GrantStatus" && S != Data.Statuses.end() && S->second.Scope == "player";
				int& Count = (bPersonal ? Who : O)->Counters[Key];
				if (++Count < Every) return;
				Count = 0;
			}
			const double Chance = FxAt(T.Chance, Level);
			if (Chance < 1 && (!What.Random || What.Random() >= Chance)) return;
			if (Wait > 0) O->LastFired[Key] = What.Now;
			Ready.push_back({T, Level});
		});
	}
	for (const Fired& F : Ready)
	{
		if (F.T.Do == "GrantStatus") GrantStatus(F.T.Status, FxAt(F.T.Power, F.Level), Team, Who, F.T.Scope == "both" ? What.Other : nullptr, What.Now);
		else if (F.T.Do == "PayTips") { if (Who) Who->Tips += static_cast<int>(FxAt(F.T.Amount, F.Level)); }
		else Out.push_back(FxAction(F.T, F.Level));
	}
	return Out;
}

// ------------------------------------------------------------------ drops and goals
Gift Rules::Roll(const Str& EventName, const Owner& Team, const Owner* Player, const std::function<double()>& Random) const
{
	const auto It = Data.DropRolls.find(EventName);
	if (It == Data.DropRolls.end()) return {};
	const std::vector<DropTier>& Tiers = Data.DropTiers;
	const size_t Lowest = It->second.Lowest;
	const double Luck = 1 + std::max(0.0, Add("Drops.Luck", Team, Player, None));

	std::vector<double> Weights;
	double Others = 0;
	for (size_t I = 0; I < Tiers.size(); ++I)
	{
		Weights.push_back(I < Lowest ? 0 : Tiers[I].Weight * (I >= Data.LuckyFrom ? Luck : 1));
		if (I > 0) Others += Weights[I];
	}
	if (Lowest == 0) Weights[0] = std::max(Weights[0], Others * Data.CommonFloor / (1 - Data.CommonFloor));

	double Left = Random() * (Weights[0] + Others);
	size_t Tier = Lowest;
	while (Tier + 1 < Tiers.size() && Left >= Weights[Tier]) Left -= Weights[Tier++];
	// A rarity with nothing in it yet gives the best thing below it.
	while (Tier > Lowest && Tiers[Tier].Items.empty() && Tiers[Tier].Essence == 0) --Tier;

	const DropTier& Won = Tiers[Tier];
	if (Won.Items.empty()) return {"", Won.Rarity, Won.Essence};
	const size_t Pick = std::min(static_cast<size_t>(Random() * static_cast<double>(Won.Items.size())), Won.Items.size() - 1);
	return {Won.Items[Pick], Won.Rarity, 0};
}

void Rules::CountGoals(const Str& EventName, Owner& Team) const
{
	for (const Goal& G : Data.Goals) if (G.On == EventName) ++Team.Counters["Goal." + G.Id];
}

std::vector<const Goal*> Rules::CollectGoals(const Owner& Team, Owner& Player) const
{
	std::vector<const Goal*> Out;
	for (const Goal& G : Data.Goals)
	{
		const auto It = Team.Counters.find("Goal." + G.Id);
		if (It == Team.Counters.end()) continue;
		// Every listed step, and after the last one again each time that number is added.
		int Reached = std::max(0, It->second / G.Steps.back() - 1);
		for (int Step : G.Steps) Reached += It->second >= Step;
		for (int& Paid = Player.Counters["Paid." + G.Id]; Paid < Reached; ++Paid) Out.push_back(&G);
	}
	return Out;
}

bool Rules::Use(const Str& Id, Owner& Team, Owner& Player, double Now, std::vector<Action>& Out) const
{
	const auto It = Data.Consumables.find(Id);
	if (It == Data.Consumables.end()) return false;
	const Consumable& C = It->second;
	Owner& Who = C.Scope == "team" ? Team : Player;

	if (C.bDay || C.Seconds > 0)
	{
		const double Length = C.Seconds * (C.Scope == "team" ? 1 : Mult("Player.EffectDuration", Team, &Player, None));
		bool bRunning = false;
		for (Active& A : Who.Actives)
			if (A.bConsumable && A.Id == Id)
			{
				// The same one again lasts longer, up to three helpings. It never gets stronger.
				if (C.bDay) { if (A.Days >= 3) return false; ++A.Days; }
				else { if (A.Ends - Now > Length * 2) return false; A.Ends += Length; }
				bRunning = true;
			}
		if (!bRunning)
		{
			if (C.bMeal)
			{
				// Too many meals: the oldest one makes room.
				const int Room = 1 + static_cast<int>(Add("Player.MealSlots", Team, &Player, None));
				const auto IsMeal = [this](const Active& A)
				{
					const auto M = A.bConsumable ? Data.Consumables.find(A.Id) : Data.Consumables.end();
					return M != Data.Consumables.end() && M->second.bMeal;
				};
				while (std::count_if(Who.Actives.begin(), Who.Actives.end(), IsMeal) >= Room)
					Who.Actives.erase(std::find_if(Who.Actives.begin(), Who.Actives.end(), IsMeal));
			}
			Active A;
			A.Id = Id;
			A.bConsumable = true;
			A.Days = C.bDay ? 1 : 0;
			A.Ends = C.bDay ? -1 : Now + Length;
			Who.Actives.push_back(A);
		}
	}
	for (const Trigger& T : C.Actions) Out.push_back(FxAction(T, 1));
	return true;
}

bool Rules::Tick(Owner& Who, double Now) const
{
	std::vector<Active> Ended;
	for (size_t I = 0; I < Who.Actives.size();)
	{
		if (Who.Actives[I].Ends >= 0 && Now >= Who.Actives[I].Ends)
		{
			Ended.push_back(Who.Actives[I]);
			Who.Actives.erase(Who.Actives.begin() + static_cast<std::ptrdiff_t>(I));
		}
		else ++I;
	}
	for (const Active& A : Ended)
	{
		const auto It = A.bConsumable ? Data.Consumables.find(A.Id) : Data.Consumables.end();
		if (It != Data.Consumables.end() && !It->second.Then.empty()) GrantStatus(It->second.Then, 1, Who, &Who, nullptr, Now);
	}
	return !Ended.empty();
}

// ------------------------------------------------------------------ buying and levels
int Rules::AreaLevel(const Str& Area, const Owner& Team) const
{
	const auto It = Team.AreaLevels.find(Area);
	return It == Team.AreaLevels.end() ? 1 : std::max(1, It->second);
}

Buy Rules::CanBuy(const Str& Id, const Owner& Team, const Owner* Player, int Coins) const
{
	const Upgrade* U = Data.Find(Id);
	if (!U || (U->Personal() && !Player)) return Buy::Unknown;
	const Owner& Who = U->Personal() ? *Player : Team;
	const int Next = Who.Level(Id) + 1;
	if (Next > U->Levels) return Buy::MaxLevel;
	if (U->ComingLater) return Buy::ComingLater;
	if (!U->Personal() && AreaLevel(U->Area, Team) < U->Tier) return Buy::AreaLocked;
	for (const Str& Need : U->Requires) if (Who.Level(Need) < 1) return Buy::NeedsOther;
	const int Have = U->Currency == "Coins" ? Coins : !Player ? 0 : U->Currency == "Tips" ? Player->Tips : Player->Essence;
	return Have < U->Price(Next) ? Buy::TooExpensive : Buy::Ok;
}

Buy Rules::BuyLevel(const Str& Id, Owner& Team, Owner* Player, int Coins, int& OutCoins) const
{
	OutCoins = 0;
	const Buy Result = CanBuy(Id, Team, Player, Coins);
	if (Result != Buy::Ok) return Result;
	const Upgrade* U = Data.Find(Id);
	int& Level = (U->Personal() ? *Player : Team).Levels[Id];
	const int Price = U->Price(Level + 1);
	if (U->Currency == "Coins") OutCoins = Price;
	else (U->Currency == "Tips" ? Player->Tips : Player->Essence) -= Price;
	++Level;
	return Buy::Ok;
}

bool Rules::ChoosePath(const Str& UpgradeId, int Index, Owner& Team, Owner* Player) const
{
	const Upgrade* U = Data.Find(UpgradeId);
	if (!U || (U->Personal() && !Player)) return false;
	Owner& Who = U->Personal() ? *Player : Team;
	if (Who.Level(UpgradeId) < U->Levels || Index < 0 || Index >= static_cast<int>(U->Paths.size())) return false;
	const int Now = FxChoice(Who, UpgradeId, U->Paths.size());
	if (Now == Index) return true;
	if (Now >= 0 && !Who.ChangedToday.insert(UpgradeId).second) return false;
	Who.Choices[UpgradeId] = Index;
	return true;
}

bool Rules::ChoosePerk(const Str& JobId, int AtLevel, int Index, Owner& Player) const
{
	const Job* J = Data.FindJob(JobId);
	if (!J || JobLevel(JobId, Player) < AtLevel) return false;
	const auto It = J->Perks.find(AtLevel);
	if (It == J->Perks.end() || Index < 0 || Index >= static_cast<int>(It->second.size())) return false;
	Player.Choices[FxPerkKey(JobId, AtLevel)] = Index;
	return true;
}

std::vector<Str> Rules::UpdateAreas(Owner& Team) const
{
	std::vector<Str> Up;
	for (const auto& Area : Data.Areas)
	{
		int Owned = 0;
		for (const Upgrade& U : Data.Upgrades) if (U.Area == Area.first && Team.Level(U.Id) > 0) ++Owned;
		int Level = AreaLevel(Area.first, Team);
		const int Before = Level;
		while (Level < static_cast<int>(Area.second.size()) && Level < static_cast<int>(Data.ReputationGates.size())
			&& Team.Reputation >= Data.ReputationGates[Level] && Owned >= Data.UpgradesPerLevel * Level) ++Level;
		if (Level > Before) { Team.AreaLevels[Area.first] = Level; Up.push_back(Area.first); }
	}
	return Up;
}

int Rules::JobLevel(const Str& JobId, const Owner& Player) const
{
	const auto It = Player.Xp.find(JobId);
	double Left = It == Player.Xp.end() ? 0 : It->second;
	int Level = 1;
	for (double Step : Data.JobXp) { if (Left < Step) break; Left -= Step; ++Level; }
	return Level;
}

// ------------------------------------------------------------------ versions of swappable things
Str Lower(Str In)
{
	for (char& C : In) if (C >= 'A' && C <= 'Z') C = static_cast<char>(C - 'A' + 'a');
	return In;
}

bool IsUnlocked(const Variant& What, const Owner& Team, const Owner* Player)
{
	if (What.Needs.empty()) return true;
	for (const Owner* O : {&Team, Player})
		if (O && (O->Level(What.Needs) >= std::max(1, What.Level) || O->Unlocks.count(Lower(What.Needs)))) return true;
	return false;
}

int PickVariant(const std::vector<Variant>& All, const Str& Chosen, const Str& Now, const Owner& Team, const Owner* Player)
{
	int Best = All.empty() ? -1 : 0;
	bool bEarned = false;
	for (int I = 0; I < static_cast<int>(All.size()); ++I)
	{
		if (!IsUnlocked(All[I], Team, Player)) continue;
		if (!Chosen.empty() && Lower(All[I].Id) == Lower(Chosen)) return I;
		// Free versions are a matter of taste, so none of them is better than the one it has.
		if (!All[I].Needs.empty()) { Best = I; bEarned = true; }
		else if (!bEarned && Lower(All[I].Id) == Lower(Now)) Best = I;
	}
	return Best;
}

// ------------------------------------------------------------------ saving and replication
Str Owner::Write(bool bServer, double Now) const
{
	std::ostringstream O;
	O << "W " << Reputation << ' ' << Tips << ' ' << Essence << ' ' << Day << '\n';
	for (const auto& V : Levels) O << "L " << V.first << ' ' << V.second << '\n';
	for (const auto& V : Choices) O << "P " << V.first << ' ' << V.second << '\n';
	for (const Str& V : ChangedToday) O << "D " << V << '\n';
	for (const auto& V : AreaLevels) O << "R " << V.first << ' ' << V.second << '\n';
	for (const auto& V : Xp) O << "X " << V.first << ' ' << V.second << '\n';
	for (const auto& V : Variants) O << "V " << V.first << ' ' << V.second << '\n';
	for (const Str& V : Unlocks) O << "U " << V << '\n';
	for (const Active& A : Actives)
		O << "A " << A.Id << ' ' << A.bConsumable << ' ' << (A.Ends < 0 ? -1.0 : std::max(0.0, A.Ends - Now)) << ' ' << A.Days << ' ' << A.Stacks << ' ' << A.Power << '\n';
	if (bServer)
	{
		for (const auto& V : Counters) O << "C " << V.first << ' ' << V.second << '\n';
		for (const auto& V : TipsToday) O << "T " << V.first << ' ' << V.second << '\n';
	}
	return O.str();
}

void Owner::Read(const Str& Text, double Now)
{
	*this = Owner();
	std::istringstream In(Text);
	Str Line;
	while (std::getline(In, Line))
	{
		std::istringstream L(Line);
		Str Tag, Id;
		L >> Tag;
		if (Tag == "W") { L >> Reputation >> Tips >> Essence >> Day; continue; }
		if (!(L >> Id)) continue;
		if (Tag == "L") L >> Levels[Id];
		else if (Tag == "P") L >> Choices[Id];
		else if (Tag == "D") ChangedToday.insert(Id);
		else if (Tag == "R") L >> AreaLevels[Id];
		else if (Tag == "X") L >> Xp[Id];
		else if (Tag == "V") { Str Chosen; if (L >> Chosen) Variants[Id] = Chosen; }
		else if (Tag == "U") Unlocks.insert(Id);
		else if (Tag == "C") L >> Counters[Id];
		else if (Tag == "T") L >> TipsToday[Id];
		else if (Tag == "A")
		{
			Active A;
			A.Id = Id;
			double Left = -1;
			if (L >> A.bConsumable >> Left >> A.Days >> A.Stacks >> A.Power)
			{
				A.Ends = Left < 0 ? -1 : Now + Left;
				Actives.push_back(A);
			}
		}
	}
}
}
