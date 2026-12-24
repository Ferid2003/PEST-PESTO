// Plays a whole game day after day: real restaurant rules, real upgrade rules and prices, scripted cooks and shoppers.
// Farm work and arena results come in as plain numbers, because a day of each has its own simulator.
// Built and run by run.py, which also passes the targets. Output: one line per day, tab separated.
#include "../restaurant_tests/bots.h"
#include "../../Unreal/Source/PestPesto/Effects/EffectsCore.h"

#include <cmath>
#include <functional>
#include <string_view>

namespace Fx = PestFx;

class Game : public Host
{
public:
	Fx::Rules rules;
	Fx::Owner team;
	std::vector<Fx::Owner> crew;
	int coins = 0;
	double now = 0;
	Sim* sim = nullptr;
	Random dice;
	std::map<std::string, int> seen;
	float guestRate = 1.f;      // tonight's blight, for tomorrow

	Game(const Fx::Catalog& Data, int Size) : rules(Data), crew(static_cast<size_t>(Size)) {}

	const Fx::Owner* Of(int Player) const { return Player >= 0 && Player < static_cast<int>(crew.size()) ? &crew[static_cast<size_t>(Player)] : nullptr; }
	unsigned When() const { return Fx::InKitchen | (crew.size() > 1 ? Fx::NearTeammate : 0u) | (sim && sim->IsLastOrders() ? Fx::LastOrders : 0u); }
	float Mult(const char* Stat, int Player) const override { return Keep(mults, Stat, Player, [&] { return rules.Mult(Stat, team, Of(Player), When()) * (std::string_view(Stat) == "Dining.GuestRate" ? guestRate : 1.f); }); }
	float Add(const char* Stat, int Player) const override { return Keep(adds, Stat, Player, [&] { return rules.Add(Stat, team, Of(Player), When()); }); }
	bool Flag(const char* Id, int Player) const override { return Add(Id, Player) >= 1.f; }
	int Reputation() const override { return team.Reputation; }

	/** The rules ask for the same few stats thousands of times a second. Forget() after anything changes. */
	void Forget() { mults.clear(); adds.clear(); }

	void Send(const std::string& Id, int Player, const std::string& Kind = std::string(), int Item = -1, int PartyId = -1)
	{
		++seen[Id];
		Fx::Event What;
		What.Name = Id;
		What.Kind = Kind;
		What.Player = const_cast<Fx::Owner*>(Of(Player));
		What.Now = now;
		What.Random = [this] { return static_cast<double>(dice.Unit()); };
		for (const Fx::Action& Do : rules.Notify(What, team))
		{
			if (!sim || !sim->IsOpen()) { continue; }
			if (Do.Do == "AddPatience") { sim->AddPatience(Do.Scope == "room" ? -1 : PartyId, static_cast<float>(Do.Percent)); }
			else if (Do.Do == "RaiseGrade" && Item >= 0) { sim->RaiseGrade(Item, std::max(1, Do.Count)); }
			else if (Do.Do == "SpawnGoldenGuest") { ++goldenDue; }
			else if (Do.Do == "CleanTables") { for (size_t T = 0; T < sim->tables.size(); ++T) { if (sim->tables[T].dirty > 0) { sim->CleanTable(static_cast<int>(T)); break; } } }
		}
		if (Id != "Day.Started" || Player < 0) { rules.CountGoals(Id, team); }
	}

	void OnEvent(const GameEvent& Event) override
	{
		if (Event.id == "Dining.Paid") { coins += static_cast<int>(std::lround(Event.value)); }
		else if (Event.id == "Restaurant.Reputation") { team.Reputation = std::max(0, team.Reputation + static_cast<int>(std::lround(Event.value))); }
		else if (Event.id == "Restaurant.Tip" && Of(Event.player)) { crew[static_cast<size_t>(Event.player)].Tips += static_cast<int>(std::lround(Event.value)); }
		if (Event.id.compare(0, 11, "Restaurant.") != 0) { waiting.push_back(Event); }
	}

	/** Upgrades answer after the rules are done with their step, as in the game. */
	void Flush()
	{
		const bool bAny = !waiting.empty();
		for (int Round = 0; Round < 8 && !waiting.empty(); ++Round)
		{
			const std::vector<GameEvent> Now = std::move(waiting);
			waiting.clear();
			for (const GameEvent& Event : Now) { Send(Event.id, Event.player, Event.item >= 0 ? sim->Defs().items[Event.item].id : Event.text, Event.item, Event.party); }
		}
		if (bAny) { Forget(); }
		for (; goldenDue > 0; --goldenDue) { sim->SpawnParty(0, 1, true); }
	}

private:
	using Kept = std::map<std::pair<std::string_view, int>, float>;
	mutable Kept mults, adds;
	template <typename Ask> static float Keep(Kept& In, const char* Stat, int Player, Ask&& Read)
	{
		const auto Key = std::make_pair(std::string_view(Stat), Player);
		const auto It = In.find(Key);
		return It != In.end() ? It->second : In[Key] = static_cast<float>(Read());
	}
	std::vector<GameEvent> waiting;
	int goldenDue = 0;
};

/** The three dearest dishes the team can make and two others that change every day, and three drinks. */
static void WriteMenu(Sim& S, const Data& D, const std::vector<int>& Missing, int Day)
{
	std::string Why;
	for (const std::vector<int>* Board : { &S.menu, &S.drinkMenu }) { while (!Board->empty()) { if (!S.SetOnMenu(Board->front(), false, Why)) { break; } } }
	std::vector<int> Dishes, Drinks;
	const std::function<bool(int)> Possible = [&](int Item)
	{
		if (std::find(Missing.begin(), Missing.end(), Item) != Missing.end()) { return false; }
		const ItemDef& Def = D.items[Item];
		const int Step = D.OpFor(Item);
		if (Step < 0 && Def.kind != ItemKind::Dish && Def.kind != ItemKind::Drink) { return true; }
		for (const Need& Entry : Step >= 0 ? D.ops[Step].inputs : Def.kind == ItemKind::Dish ? D.dishes[Def.def].inputs : D.drinks[Def.def].inputs) { if (!Possible(Entry.item)) { return false; } }
		return true;
	};
	for (const DishDef& Dish : D.dishes) { if (S.IsUnlocked(Dish.item) && Possible(Dish.item)) { Dishes.push_back(Dish.item); } }
	for (const DrinkDef& Drink : D.drinks) { if (S.IsUnlocked(Drink.item) && Possible(Drink.item)) { Drinks.push_back(Drink.item); } }
	const auto Dearest = [&S](int A, int B) { return S.Price(A) != S.Price(B) ? S.Price(A) > S.Price(B) : A < B; };
	std::sort(Dishes.begin(), Dishes.end(), Dearest);
	std::sort(Drinks.begin(), Drinks.end(), Dearest);
	const size_t Most = static_cast<size_t>(std::min(5, S.DishLimit()));      // a longer board only makes the kitchen busier
	if (Dishes.size() > 5) { std::rotate(Dishes.begin() + 3, Dishes.begin() + 3 + Day * 2 % static_cast<int>(Dishes.size() - 3), Dishes.end()); }
	for (size_t I = 0; I < Dishes.size() && S.menu.size() < Most; ++I) { S.SetOnMenu(Dishes[I], true, Why); }
	for (size_t I = 0; I < Drinks.size() && S.drinkMenu.size() < 3; ++I) { S.SetOnMenu(Drinks[I], true, Why); }
	if (!S.menu.empty()) { S.SetSpecial(D.items[S.menu.front()].def); }
}

int main(int Count, char** Args)
{
	if (Count < 13) { std::printf("Use run.py\n"); return 1; }
	const Data D = LoadData(Args[1]);
	Fx::Catalog Catalog;
	std::ifstream File(Args[2]);
	std::stringstream Text;
	Text << File.rdbuf();
	std::string Error;
	if (!Catalog.Load(Text.str(), Error)) { std::printf("%s\n", Error.c_str()); return 1; }
	// The finished game sells the upgrades that are "coming later" too. Argument 17 plays with only what is for sale today.
	if (Count <= 17) { for (Fx::Upgrade& U : Catalog.Upgrades) { U.ComingLater = false; } }
	const int Players = std::atoi(Args[3]), Days = std::atoi(Args[4]), Seed = std::atoi(Args[5]);
	const float Skill = static_cast<float>(std::atof(Args[6])), Pace = static_cast<float>(std::atof(Args[7]));
	const int Harvests = std::atoi(Args[8]), Chores = std::atoi(Args[9]), Collections = std::atoi(Args[10]);
	const int EssenceWon = std::atoi(Args[11]);
	const double Skips = Count > 16 ? std::atof(Args[16]) : 0;      // share of nights without the arena
	// Land and other things sold for coins that are not in the catalogue: "price,price".
	std::vector<int> Land;
	for (std::stringstream List(Args[12]); List.good();) { std::string Part; std::getline(List, Part, ','); if (!Part.empty()) { if (std::atoi(Part.c_str()) > 0) { Land.push_back(std::atoi(Part.c_str())); } } }
	const int StartCoins = Count > 13 ? std::atoi(Args[13]) : 0;
	// Ingredients nothing gives yet. Dishes that need them stay off the board.
	std::vector<int> Missing;
	for (std::stringstream List(Count > 14 ? Args[14] : ""); List.good();) { std::string Id; std::getline(List, Id, ','); if (!Id.empty() && D.Item(Id.c_str()) >= 0) { Missing.push_back(D.Item(Id.c_str())); } }
	// What pens, trees and forage give in a day: "Egg:40,Truffle:6". Everything else is never short.
	std::map<int, int> Stock;
	for (std::stringstream List(Count > 15 ? Args[15] : ""); List.good();) { std::string Part; std::getline(List, Part, ','); const size_t At = Part.find(':'); if (At != std::string::npos) { Stock[D.Item(Part.substr(0, At).c_str())] = std::atoi(Part.c_str() + At + 1); } }

	Game G(Catalog, Players);
	G.coins = StartCoins;
	G.dice = Random(static_cast<uint32_t>(Seed * 131));
	Sim S(D, G, static_cast<uint32_t>(Seed * 7919));
	G.sim = &S;
	Bots Crew(S, Players, Skill, 1, Pace);
	S.SetPlayers(Players);
	for (int T = 0; T < 12; ++T) { S.AddTable(4); }
	S.SetTables(2);
	std::string Why;
	std::printf("day\ttier\trep\tearned\tspent\tbank\tbought\tlevels\tguests\tlost\tstars\ttips\tessence\tpboughtT\tpboughtE\tfarm\tkitchen\tdining\tjob\tused\tland\tleft\tleftT\tleftE\n");
	size_t LandOwned = 0;
	for (int Day = 1; Day <= Days; ++Day)
	{
		G.now += 600;
		G.Send("Day.Started", -1);
		for (int P = 0; P < Players; ++P) { G.Send("Day.Started", P); }
		for (int P = 0; P < Players; ++P)
		{
			for (int N = 0; N < Harvests; ++N) { G.Send("Farm.Harvested", P); if (N % 2) { G.Send("Farm.SuperbHarvest", P); } }
			for (int N = 0; N < Chores; ++N) { static const char* const Jobs[] = { "Farm.Watered", "Farm.Planted", "Farm.Watered", "Farm.Weeded", "Farm.JobDone", "Farm.Tilled" }; G.Send(Jobs[N % 6], P); }
			for (int N = 0; N < Collections; ++N) { G.Send("Animal.Collected", P, "Chicken"); }
		}
		G.Forget();
		S.SetTables(2 + static_cast<int>(std::lround(G.Add("Dining.Tables", -1))));
		S.pantry.clear();
		for (size_t Index = 0; Index < D.items.size(); ++Index) { if (D.items[Index].kind == ItemKind::Ingredient) { const auto Few = Stock.find(static_cast<int>(Index)); S.Deposit(static_cast<int>(Index), 1, Few != Stock.end() ? Few->second : 400); } }
		WriteMenu(S, D, Missing, Day);
		std::map<int, int> Before;
		for (const Batch& B : S.pantry) { Before[B.item] += B.count; }
		Crew.Prep(4);
		G.Flush();
		if (!S.Open(Why)) { std::printf("can't open: %s\n", Why.c_str()); return 1; }
		const int CoinsBefore = G.coins;
		for (int T = 0; T < 20000 && !S.IsServiceOver(); ++T) { Crew.Step(.2f); G.now += .2; G.Flush(); if (T % 25 == 0) { G.Forget(); G.rules.Tick(G.team, G.now); for (Fx::Owner& P : G.crew) { G.rules.Tick(P, G.now); } } }
		std::map<int, int> After;
		for (const Batch& B : S.pantry) { After[B.item] += B.count; }
		std::string Used;
		for (const auto& Entry : Before) { const int Gone = Entry.second - After[Entry.first]; if (Gone > 0) { Used += D.items[Entry.first].id + ":" + std::to_string(Gone) + " "; } }
		if (!S.EndDay()) { std::printf("day %d never ended, %d groups left, first in state %d\n", Day, static_cast<int>(S.parties.size()), static_cast<int>(S.parties.front().state)); return 1; }
		G.Flush();
		const int Earned = G.coins - CoinsBefore;
		// A skipped night pays nothing, and the blight puts some guests off the next day (0.2 stars, GDD 05).
		const bool bSkipped = std::floor(Day * Skips + 1e-9) > std::floor((Day - 1) * Skips + 1e-9);
		const int EssenceNight = bSkipped ? 0 : EssenceWon;
		G.guestRate = bSkipped ? .975f : 1.f;
		for (Fx::Owner& P : G.crew) { P.Essence += EssenceNight; }

		// Shopping. The team buys the cheapest thing it can, like most players do, and saves for land when that is next.
		G.rules.UpdateAreas(G.team);
		int Bought = 0, Spent = 0, Personal[2] = {};
		for (;;)
		{
			const Fx::Upgrade* Best = nullptr;
			int Price = 0;
			for (const Fx::Upgrade& U : Catalog.Upgrades)
			{
				if (U.Personal()) { continue; }
				const Fx::Buy Can = G.rules.CanBuy(U.Id, G.team, nullptr, 1 << 30);
				if (Can != Fx::Buy::Ok) { continue; }
				const int Cost = U.Price(G.team.Level(U.Id) + 1);
				if (!Best || Cost < Price) { Best = &U; Price = Cost; }
			}
			const bool bLand = LandOwned < Land.size() && (!Best || Land[LandOwned] <= Price);
			if (bLand)
			{
				if (G.coins < Land[LandOwned]) { break; }
				G.coins -= Land[LandOwned]; Spent += Land[LandOwned]; ++LandOwned; ++Bought;
				continue;
			}
			if (!Best || G.coins < Price) { break; }
			int Out = 0;
			if (G.rules.BuyLevel(Best->Id, G.team, nullptr, G.coins, Out) != Fx::Buy::Ok) { break; }
			G.coins -= Out; Spent += Out; ++Bought;
			if (!Best->Paths.empty()) { G.rules.ChoosePath(Best->Id, 0, G.team, nullptr); }
			G.rules.UpdateAreas(G.team);
		}
		for (Fx::Owner& P : G.crew)
		{
			for (;;)
			{
				const Fx::Upgrade* Best = nullptr;
				for (const Fx::Upgrade& U : Catalog.Upgrades)
				{
					if (!U.Personal() || G.rules.CanBuy(U.Id, G.team, &P, 0) != Fx::Buy::Ok) { continue; }
					if (!Best || U.Price(P.Level(U.Id) + 1) < Best->Price(P.Level(Best->Id) + 1)) { Best = &U; }
				}
				int Out = 0;
				if (!Best || G.rules.BuyLevel(Best->Id, G.team, &P, 0, Out) != Fx::Buy::Ok) { break; }
				Personal[Best->Currency == "Essence"] += &P == &G.crew.front();
			}
			for (const Fx::Job& J : Catalog.Jobs) { for (const auto& Perk : J.Perks) { G.rules.ChoosePerk(J.Id, Perk.first, 0, P); } }
		}
		int Levels = 0, Unbought = static_cast<int>(Land.size() - LandOwned);
		for (const Fx::Upgrade& U : Catalog.Upgrades) { if (!U.Personal()) { Unbought += U.Levels - G.team.Level(U.Id); } }
		for (const auto& Entry : G.team.Levels) { Levels += Entry.second; }
		int OwnLeft[2] = {};
		for (const Fx::Upgrade& U : Catalog.Upgrades) { if (U.Personal()) { OwnLeft[U.Currency == "Essence"] += U.Levels - G.crew[0].Level(U.Id); } }
		int Tips = 0, BestJob = 0;
		for (const auto& Entry : G.crew[0].TipsToday) { Tips += Entry.second; }
		for (const Fx::Job& J : Catalog.Jobs) { BestJob = std::max(BestJob, G.rules.JobLevel(J.Id, G.crew[0])); }
		std::printf("%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%.2f\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%s\t%d\t%d\t%d\t%d\n", Day, S.Tier(), G.team.Reputation, Earned, Spent, G.coins, Bought, Levels,
			S.lastReport.guests, S.lastReport.lost, static_cast<double>(S.lastReport.Stars()), Tips + static_cast<int>(S.lastReport.tips) / Players, EssenceNight, Personal[0], Personal[1],
			G.rules.AreaLevel("farm", G.team), G.rules.AreaLevel("kitchen", G.team), G.rules.AreaLevel("dining", G.team), BestJob, Used.c_str(), static_cast<int>(LandOwned), Unbought, OwnLeft[0], OwnLeft[1]);
	}
	std::printf("#goals");
	for (const Fx::Goal& Entry : Catalog.Goals) { std::printf("\t%s:%d", Entry.Id.c_str(), G.team.Counters["Goal." + Entry.Id]); }
	std::printf("\n#events");
	for (const auto& Entry : G.seen) { std::printf("\t%s:%d", Entry.first.c_str(), Entry.second); }
	std::printf("\n");
	return 0;
}
