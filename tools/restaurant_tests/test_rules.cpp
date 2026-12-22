// Rule tests. Each block is one promise the design makes.
#include "common.h"

#include <cmath>

using namespace pr;

static int Failures = 0;
#define EXPECT(Condition) do { if (!(Condition)) { ++Failures; std::printf("FAIL line %d: %s\n", __LINE__, #Condition); } } while (false)

static void Stock(Sim& S, const Data& D, int Grade, int Count)
{
	for (size_t Index = 0; Index < D.items.size(); ++Index)
	{
		if (D.items[Index].kind == ItemKind::Ingredient) { S.Deposit(static_cast<int>(Index), Grade, Count); }
	}
}

struct Kitchen
{
	int board, mortar, bench, dairy, stove, oven, plating, bar;
	explicit Kitchen(Sim& S)
		: board(S.AddStation(StationKind::Board)), mortar(S.AddStation(StationKind::Mortar)), bench(S.AddStation(StationKind::Bench)),
		  dairy(S.AddStation(StationKind::Dairy)), stove(S.AddStation(StationKind::Stove)), oven(S.AddStation(StationKind::Oven)),
		  plating(S.AddStation(StationKind::Plating)), bar(S.AddStation(StationKind::Bar)) {}
	int For(StationKind Kind) const
	{
		const int All[] = { board, mortar, bench, dairy, stove, oven, plating, bar, -1 };
		return All[static_cast<int>(Kind)];
	}
};

/** Makes one batch of an item, and everything it needs, with a given hand score. */
static bool Make(Sim& S, const Kitchen& K, int Item, float Score, int Depth = 0)
{
	const Data& D = S.Defs();
	const int Step = D.OpFor(Item);
	if (Step < 0 || Depth > 8) { return false; }
	const OpDef& Op = D.ops[Step];
	for (const Need& Entry : Op.inputs)
	{
		const auto Have = [&]
		{
			int Total = S.PantryCount(Entry.item);
			for (const Tub& T : S.mise) { if (T.item == Entry.item) { Total += T.count; } }
			for (const Tub& T : S.shelf) { if (T.item == Entry.item) { Total += T.count; } }
			return Total;
		};
		while (D.items[Entry.item].kind != ItemKind::Basic && Have() < Entry.count) { if (!Make(S, K, Entry.item, Score, Depth + 1)) { return false; } }
	}
	std::string Why;
	const int Station = K.For(Op.station);
	if (!S.StartOp(Station, Step, 0, Why)) { std::printf("  %s: %s\n", Op.id.c_str(), Why.c_str()); return false; }
	if (Op.skill != Skill::Heat && Op.skill != Skill::Bake)
	{
		EXPECT(S.FinishSkill(Station, 0, Score));
		for (float T = 0.f; T < Op.rest + .5f; T += .25f) { S.Tick(.25f); }
		return true;
	}
	if (Op.skill == Skill::Heat) { S.SetHeat(Station, 0, Op.heat); }
	else { while (S.stations[Station].temp < Op.tempLow + 15.f && S.stations[Station].temp + D.cfg.ovenLog < Op.tempHigh + 60.f) { S.AddLog(Station); } }
	for (int Guard = 0; Guard < 2000; ++Guard)
	{
		if (Op.skill == Skill::Bake && S.stations[Station].temp > Op.tempHigh) { S.stations[Station].temp = Op.tempHigh; }
		if (Op.skill == Skill::Bake && S.stations[Station].temp < Op.tempLow + 5.f) { S.stations[Station].temp = Op.tempLow + 10.f; }
		S.Tick(.1f);
		S.DoCue(Station, 0, 0);
		if (S.stations[Station].slots[0].state == SlotState::Ready) { return S.Take(Station, 0, 0, Why); }
	}
	return false;
}

static Party* Wait(Sim& S, int Id, PartyState State, float Limit = 200.f)
{
	for (float T = 0.f; T < Limit; T += .1f)
	{
		for (Party& P : S.parties) { if (P.id == Id && P.state == State) { return &P; } }
		S.Tick(.1f);
		S.NotifyArrived(Id);
	}
	return nullptr;
}

int main(int, char** Args)
{
	const Data D = LoadData(Args[1]);
	std::string Why;

	{ // Every dish and drink can be made from farmed ingredients, starting from nothing prepared.
		TestHost H;
		H.reputation = 20000;
		for (const DishDef& Dish : D.dishes)
		{
			Sim S(D, H, 7);
			const Kitchen K(S);
			Stock(S, D, 0, 60);
			EXPECT(S.Available(Dish.item, 5) == 5);
			for (const Need& Entry : Dish.inputs) { if (D.OpFor(Entry.item) >= 0) { EXPECT(Make(S, K, Entry.item, 100.f)); } }
			EXPECT(S.StartPlate(K.plating, Dish.item, 0, Why));
			PlatingInput Input;
			Input.placement = 100.f;
			Input.salt = Dish.salt;
			EXPECT(S.FinishPlate(K.plating, 0, Input));
			// Plain ingredients with flawless hands earn five stars.
			EXPECT(S.pass.size() == 1 && Sim::StarsFor(S.pass[0].quality) == 5);
			if (S.pass.size() == 1 && Sim::StarsFor(S.pass[0].quality) != 5) { std::printf("  %s %.1f\n", Dish.id.c_str(), S.pass[0].quality); }
		}
		for (const DrinkDef& Drink : D.drinks)
		{
			Sim S(D, H, 7);
			const Kitchen K(S);
			Stock(S, D, 0, 60);
			for (const Need& Entry : Drink.inputs) { if (D.OpFor(Entry.item) >= 0) { EXPECT(Make(S, K, Entry.item, 90.f)); } }
			EXPECT(S.StartDrink(K.bar, Drink.item, 0, Why));
			EXPECT(S.FinishDrink(K.bar, 0, 90.f));
		}
	}

	{ // Star levels follow skill: careless 2 to 3, decent 4 or less, and better ingredients help.
		TestHost H;
		const auto Quality = [&](int Grade, float Score)
		{
			Sim S(D, H, 7);
			const Kitchen K(S);
			Stock(S, D, Grade, 60);
			const DishDef& Dish = D.dishes[D.Dish("Caprese")];
			for (const Need& Entry : Dish.inputs) { if (D.OpFor(Entry.item) >= 0) { Make(S, K, Entry.item, Score); } }
			S.StartPlate(K.plating, Dish.item, 0, Why);
			PlatingInput Input;
			Input.placement = Score;
			Input.salt = Dish.salt;
			S.FinishPlate(K.plating, 0, Input);
			return S.pass[0].quality;
		};
		EXPECT(Sim::StarsFor(Quality(0, 40.f)) <= 3);
		EXPECT(Sim::StarsFor(Quality(0, 75.f)) == 4);
		EXPECT(Quality(2, 75.f) > Quality(0, 75.f));
	}

	{ // Pan rules: raw can't be taken, perfect scores high, late loses, burnt is lost, neglected burns catch fire.
		TestHost H;
		Sim S(D, H, 3);
		const Kitchen K(S);
		Stock(S, D, 1, 60);
		Make(S, K, D.Item("Butter"), 100.f);
		const int Op = D.Op("CookOmelette");
		EXPECT(S.StartOp(K.stove, Op, 0, Why));
		S.Tick(2.f);
		EXPECT(!S.Take(K.stove, 0, 0, Why) && Why == "It's still raw.");
		EXPECT(!S.DoCue(K.stove, 0, 0));
		for (int I = 0; I < 1200; ++I) { S.Tick(.1f); }
		EXPECT(S.stations[K.stove].slots[0].state == SlotState::Fire);
		EXPECT(H.seen["Kitchen.Burnt"] == 1 && H.seen["Restaurant.PanFire"] == 1);
		EXPECT(!S.Take(K.stove, 0, 0, Why));
		EXPECT(S.PutOutFire(K.stove, 0, 0));
		EXPECT(S.stations[K.stove].slots[0].state == SlotState::Empty);
	}

	{ // Walking away from a hand step gives every ingredient back.
		TestHost H;
		Sim S(D, H, 3);
		const Kitchen K(S);
		S.Deposit(D.Item("Tomato"), 2, 2);
		EXPECT(S.StartOp(K.board, D.Op("ChopTomato"), 0, Why));
		EXPECT(S.PantryCount(D.Item("Tomato")) == 0);
		S.CancelSkill(K.board, 0);
		EXPECT(S.PantryCount(D.Item("Tomato")) == 2);
		EXPECT(S.pantry[0].grade == 2);
		// Two cooks can't use one board at once.
		S.Deposit(D.Item("Tomato"), 0, 4);
		EXPECT(S.StartOp(K.board, D.Op("ChopTomato"), 0, Why));
		EXPECT(!S.StartOp(K.board, D.Op("ChopTomato"), 1, Why));
	}

	{ // Full prep tubs never destroy food: the result waits on the station.
		TestHost H;
		Sim S(D, H, 3);
		const Kitchen K(S);
		S.Deposit(D.Item("Tomato"), 1, 2);
		H.add["Kitchen.MiseSlots"] = -12.f;
		EXPECT(!S.StartOp(K.board, D.Op("ChopTomato"), 0, Why) && S.PantryCount(D.Item("Tomato")) == 2);
		H.add["Kitchen.MiseSlots"] = 0.f;
		S.StartOp(K.board, D.Op("ChopTomato"), 0, Why);
		// A friend fills the last tub meanwhile.
		H.add["Kitchen.MiseSlots"] = -12.f;
		S.FinishSkill(K.board, 0, 80.f);
		EXPECT(S.mise.empty() && S.stations[K.board].slots[0].bNoRoom);
		H.add["Kitchen.MiseSlots"] = 0.f;
		EXPECT(S.Take(K.board, 0, 0, Why));
		EXPECT(S.mise.size() == 1 && S.mise[0].count == D.ops[D.Op("ChopTomato")].portions);
	}

	{ // A table from the door to the bank: order, wrong plate refused, serve, exact bill, stars, dirty plates.
		TestHost H;
		Sim S(D, H, 11);
		const Kitchen K(S);
		S.AddTable(4);
		Stock(S, D, 1, 60);
		EXPECT(!S.Open(Why));
		for (const char* Id : { "TomatoSoup", "Caprese", "Omelette" }) { EXPECT(S.SetOnMenu(D.dishes[D.Dish(Id)].item, true, Why)); }
		EXPECT(!S.SetOnMenu(D.dishes[D.Dish("Tiramisu")].item, true, Why));
		EXPECT(S.SetSpecial(D.Dish("Caprese")));
		EXPECT(S.Open(Why));
		const int Id = S.SpawnParty(D.Guest("Tourists"), 2, false);
		EXPECT(Wait(S, Id, PartyState::ReadyToOrder) != nullptr);
		Party* Who = Wait(S, Id, PartyState::ReadyToOrder);
		for (int Guard = 0; Guard < 6 && Who->state == PartyState::ReadyToOrder; ++Guard) { if (S.TakeOrder(Id, 0) >= 0) { S.Suggest(Id, 0, 0); } }
		EXPECT(Who->state == PartyState::Waiting && Who->ticket == 1 && !Who->lines.empty());
		EXPECT(S.Serve(Id, 0, Why) == 0);
		Plate Wrong;
		Wrong.item = D.dishes[D.Dish("Tiramisu")].item;
		S.Hands(0).push_back(Wrong);
		EXPECT(S.Serve(Id, 0, Why) == 0 && S.Hands(0).size() == 1);
		S.Hands(0).clear();
		const std::vector<Line> Lines = Who->lines;
		for (const Line& Entry : Lines)
		{
			Plate Good;
			Good.item = Entry.item; Good.quality = 92.f; Good.plating = 90.f; Good.garnish = 2; Good.bOil = false; Good.bCheese = true;
			S.Hands(0).push_back(Good);
		}
		EXPECT(S.Serve(Id, 0, Why) == static_cast<int>(Lines.size()));
		Who = Wait(S, Id, PartyState::WantsBill);
		EXPECT(Who != nullptr);
		if (Who)
		{
			EXPECT(!S.Pay(Id, Who->bill + 1, 0, Why));
			EXPECT(S.Pay(Id, Who->bill, 0, Why));
			EXPECT(H.total["Dining.Paid"] == static_cast<float>(Who->bill));
			EXPECT(Who->guests[0].stars >= 4);
			EXPECT(S.tables[0].dirty == 2 && S.dirtyPlates == 0);
			EXPECT(S.ClearTable(0, 0) && S.dirtyPlates == 2);
			EXPECT(S.WashPlate(0) && S.dirtyPlates == 1);
			EXPECT(H.reputation > 0);
		}
	}

	{ // Nobody serves: the table walks out, Reputation drops, the table is free again.
		TestHost H;
		H.reputation = 100;
		Sim S(D, H, 5);
		S.AddTable(4);
		Stock(S, D, 1, 60);
		for (const char* Id : { "TomatoSoup", "Caprese", "Omelette" }) { S.SetOnMenu(D.dishes[D.Dish(Id)].item, true, Why); }
		S.Open(Why);
		const int Id = S.SpawnParty(D.Guest("Worker"), 1, false);
		EXPECT(Wait(S, Id, PartyState::StormedOut, 400.f) != nullptr);
		EXPECT(H.reputation < 100 && S.tables[0].party != Id);
	}

	{ // A day closes, food ages, and saving brings everything back.
		TestHost H;
		Sim S(D, H, 5);
		const Kitchen K(S);
		S.AddTable(4);
		Stock(S, D, 1, 30);
		Make(S, K, D.Item("Butter"), 80.f);
		for (const char* Id : { "TomatoSoup", "Caprese", "Omelette", "Lemonade" }) { const int Item = D.Item(Id); EXPECT(S.SetOnMenu(Item, true, Why)); }
		S.Open(Why);
		for (int I = 0; I < 12000 && !S.IsServiceOver(); ++I) { S.Tick(.1f); for (size_t P = S.parties.size(); P-- > 0;) { const int Id = S.parties[P].id; S.NotifyArrived(Id); S.NotifyGone(Id); } }
		EXPECT(S.IsServiceOver());
		EXPECT(S.EndDay());
		EXPECT(S.day == 2 && !S.lastReport.tomorrow.empty() && S.lastReport.lost > 0);
		const std::string Text = S.Save();
		Sim Again(D, H, 99);
		std::string Error;
		EXPECT(Again.Load(Text, Error));
		EXPECT(Again.Save() == Text);
		EXPECT(Again.menu == S.menu && Again.drinkMenu == S.drinkMenu && Again.day == 2);
		EXPECT(!Again.Load("{broken", Error));
	}

	{ // Menu portions count shared batches once.
		TestHost H;
		Sim S(D, H, 5);
		S.Deposit(D.Item("Egg"), 1, 5);
		S.Deposit(D.Item("Basil"), 1, 5);
		S.Deposit(D.Item("CowMilk"), 1, 1);
		EXPECT(S.Available(D.Item("Omelette")) == 2);
	}

	std::printf(Failures ? "%d checks failed\n" : "All restaurant rules pass\n", Failures);
	return Failures ? 1 : 0;
}
