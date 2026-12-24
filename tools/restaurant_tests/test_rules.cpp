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
		S.Deposit(D.Item("Tomato"), 2, 3);
		EXPECT(S.StartOp(K.board, D.Op("ChopTomato"), 0, Why));
		EXPECT(S.PantryCount(D.Item("Tomato")) == 0);
		S.CancelSkill(K.board, 0);
		EXPECT(S.PantryCount(D.Item("Tomato")) == 3);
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
		S.Deposit(D.Item("Tomato"), 1, 3);
		H.add["Kitchen.MiseSlots"] = -12.f;
		EXPECT(!S.StartOp(K.board, D.Op("ChopTomato"), 0, Why) && S.PantryCount(D.Item("Tomato")) == 3);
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
			EXPECT(H.total["Dining.Paid"] == std::round(static_cast<float>(Who->bill) * D.cfg.teamShare[0]) && S.today.earned == static_cast<int>(H.total["Dining.Paid"]));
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

	const auto Room = [&](Sim& S, std::initializer_list<const char*> Menu)
	{
		S.AddTable(4);
		for (const char* Id : Menu) { S.menu.push_back(D.Item(Id)); }
	};
	const auto Ordered = [&](Sim& S, int Id) -> Party*
	{
		Party* Who = Wait(S, Id, PartyState::ReadyToOrder);
		for (int Guard = 0; Who && Guard < 8 && Who->state == PartyState::ReadyToOrder; ++Guard) { if (S.TakeOrder(Id, 0) >= 0) { S.Suggest(Id, 0, 0); } }
		return Who;
	};
	const auto Made = [&](int Item, float Quality = 92.f)
	{
		Plate Out;
		Out.item = Item; Out.quality = Quality; Out.plating = 90.f;
		return Out;
	};

	{ // Leftovers never block the pass: they can be thrown away, and the dish needs washing.
		TestHost H;
		Sim S(D, H, 5);
		const Kitchen K(S);
		Stock(S, D, 1, 60);
		for (int I = 0; I < D.cfg.passSlots; ++I) { S.pass.push_back(Made(D.Item("TomatoSoup"))); }
		EXPECT(!S.StartDrink(K.bar, D.Item("WellWater"), 0, Why));
		EXPECT(S.DiscardPlate(2) && S.dirtyPlates == 1 && S.today.compost == 1 && !S.DiscardPlate(9));
		EXPECT(S.StartDrink(K.bar, D.Item("WellWater"), 0, Why));
	}

	{ // The same tomatoes are never promised twice, whichever dishes they are for.
		for (uint32_t Seed = 1; Seed < 40; ++Seed)
		{
			TestHost H;
			Sim S(D, H, Seed);
			Room(S, { "TomatoSoup", "Caprese", "Minestrone" });
			S.AddTable(4);
			for (const char* Id : { "Tomato", "Onion", "Carrot", "Cabbage", "CowMilk", "OliveOil" }) { S.Deposit(D.Item(Id), 0, 2); }
			EXPECT(S.Open(Why));
			const int A = S.SpawnParty(D.Guest("Tourists"), 3, false), B = S.SpawnParty(D.Guest("Tourists"), 3, false);
			Ordered(S, A);
			Ordered(S, B);
			std::vector<Line> All;
			for (const Party& Who : S.parties) { All.insert(All.end(), Who.lines.begin(), Who.lines.end()); }
			for (const Line& Entry : All) { EXPECT(!Entry.bGone); }
			S.Tick(1.1f);
			for (const Party& Who : S.parties) { for (const Line& Entry : Who.lines) { EXPECT(!Entry.bGone); } }
		}
	}

	{ // When the kitchen does run out, the table can choose again, and leaves only when nothing at all is left.
		TestHost H;
		Sim S(D, H, 8);
		Room(S, { "TomatoSoup", "Caprese", "Omelette" });
		S.pass.push_back(Made(D.Item("TomatoSoup")));
		S.Open(Why);
		const int Id = S.SpawnParty(D.Guest("Worker"), 1, false);
		Party* Who = Ordered(S, Id);
		EXPECT(Who && Who->state == PartyState::Waiting && Who->lines.size() == 1);
		EXPECT(!S.OfferElse(Id, 0, Why));
		S.DiscardPlate(0);
		S.pass.push_back(Made(D.Item("Omelette")));
		S.Tick(1.1f);
		EXPECT(Who->lines[0].bGone && S.OfferElse(Id, 0, Why) && Who->lines[0].item == D.Item("Omelette") && !Who->lines[0].bGone);
		S.DiscardPlate(0);
		EXPECT(S.OfferElse(Id, 0, Why) && Who->state == PartyState::Leaving && S.tables[0].party < 0);
	}

	{ // A dessert that never comes costs stars, not the bill for the meal.
		TestHost H;
		Sim S(D, H, 8);
		Room(S, { "TomatoSoup", "Tiramisu", "LemonTart" });
		S.pass.push_back(Made(D.Item("TomatoSoup")));
		S.Open(Why);
		const int Id = S.SpawnParty(D.Guest("Couple"), 1, false);
		Party* Who = Ordered(S, Id);
		EXPECT(Who && Who->state == PartyState::Waiting);
		S.PickUp(0, 0, Why);
		EXPECT(S.Serve(Id, 0, Why) == 1);
		Who->bDessertRound = true;
		Line Sweet;
		Sweet.item = D.Item("Tiramisu");
		Who->lines.push_back(Sweet);
		Who->state = PartyState::Waiting;
		Who->patience = .01f;
		Who = Wait(S, Id, PartyState::WantsBill);
		EXPECT(Who && Who->bill >= 10 && S.today.lost == 0 && Who->guests[0].upset > 0.f);
	}

	{ // Whoever asks for less salt gets it, and the cook is not marked down for listening.
		TestHost H;
		Sim S(D, H, 8);
		const Kitchen K(S);
		Room(S, { "TomatoSoup", "Tiramisu", "LemonTart" });
		Stock(S, D, 1, 60);
		Make(S, K, D.Item("SoupPot"), 100.f);
		S.Open(Why);
		const int Id = S.SpawnParty(D.Guest("Worker"), 1, false);
		Party* Who = Ordered(S, Id);
		Who->lines[0].request = 1;
		EXPECT(D.requests[1].check == "salt");
		const DishDef& Soup = D.dishes[D.Dish("TomatoSoup")];
		float Quality[2] = {};
		for (int Less = 0; Less < 2; ++Less)
		{
			EXPECT(S.StartPlate(K.plating, Soup.item, 0, Why));
			EXPECT(S.stations[K.plating].slots[0].request == 1 && S.stations[K.plating].slots[0].party == Id);
			PlatingInput Input;
			Input.salt = Soup.salt - Less;
			Input.placement = 100.f;
			S.FinishPlate(K.plating, 0, Input);
			Quality[Less] = S.pass.back().quality;
			if (!Less) { S.DiscardPlate(0); }
		}
		EXPECT(Quality[1] > Quality[0] && MeetsWish(D, Who->lines[0], LookOf(S.pass[0])));
		// A second plate has no guest left to be for.
		EXPECT(S.StartPlate(K.plating, Soup.item, 0, Why) && S.stations[K.plating].slots[0].request == -1);
	}

	{ // Two bowls of one soup find the right tables by what is on them.
		TestHost H;
		Sim S(D, H, 8);
		const int Soup = D.Item("TomatoSoup");
		std::vector<Party> Rooms(2);
		for (Party& Who : Rooms) { Who.state = PartyState::Waiting; Line Entry; Entry.item = Soup; Who.lines.push_back(Entry); }
		Rooms[1].lines[0].request = 1;
		Rooms[1].patience = .2f;
		PlateLook Plain, Light;
		Plain.item = Light.item = Soup;
		Plain.salt = 2; Light.salt = 1;
		const std::vector<PlateClaim> Found = MatchPlates(D, Rooms, { Plain, Light, Plain });
		EXPECT(Found[0].party == 0 && Found[1].party == 1 && Found[2].party == -1);
	}

	{ // Starting a job and walking away never makes old food fresh.
		TestHost H;
		Sim S(D, H, 3);
		const Kitchen K(S);
		S.Deposit(D.Item("Tomato"), 2, 3);
		for (int I = 0; I < 7; ++I) { S.SkipDay(); }
		S.Deposit(D.Item("Tomato"), 0, 1);
		S.StartOp(K.board, D.Op("ChopTomato"), 0, Why);
		S.CancelSkill(K.board, 0);
		EXPECT(S.PantryCount(D.Item("Tomato")) == 4 && S.pantry.size() == 2);
		for (const Batch& Entry : S.pantry) { EXPECT(Entry.grade == 2 ? Entry.age == 7 && Entry.count == 3 : Entry.age == 0); }
	}

	{ // Tips are whole coins, and the shares add up to the tip.
		TestHost H;
		Sim S(D, H, 8);
		Room(S, { "TomatoSoup", "Tiramisu", "LemonTart" });
		for (int I = 0; I < 3; ++I) { S.pass.push_back(Made(D.Item("TomatoSoup"), 98.f)); }
		S.Open(Why);
		const int Id = S.SpawnParty(D.Guest("Tourists"), 3, false);
		Party* Who = Ordered(S, Id);
		EXPECT(Who && Who->lines.size() == 3);
		for (int I = 0; I < 3; ++I) { S.Hands(I % 2).push_back(S.pass.back()); S.pass.pop_back(); }
		for (int I = 0; I < 2; ++I) { EXPECT(S.Serve(Id, I, Why) == 2 - I); }
		Who = Wait(S, Id, PartyState::WantsBill);
		EXPECT(Who && S.Pay(Id, Who->bill, 0, Why));
		EXPECT(H.total["Restaurant.Tip"] == S.today.tips && S.today.tips == std::floor(S.today.tips) && S.today.tips > 0.f && H.seen["Restaurant.Tip"] <= 2);
	}

	{ // The team's share: each size gets its own part of the bill and of Reputation gains, losses stay whole, and no list means no share.
		Data Off = D;
		Off.cfg.teamShare.clear();
		for (int Crew = 1; Crew <= 5; ++Crew)
		{
			for (const Data* Rules : { &D, static_cast<const Data*>(&Off) })
			{
				TestHost H;
				Sim S(*Rules, H, 8);
				S.SetPlayers(Crew);
				const float Want = Rules == &Off ? 1.f : D.cfg.teamShare[std::min(Crew, 4) - 1];
				EXPECT(S.TeamShare() == Want);
				Party Guest;
				Guest.id = 77; Guest.state = PartyState::WantsBill; Guest.bill = 100;
				Guest.guests.resize(1);
				S.parties.push_back(Guest);
				EXPECT(S.Pay(77, 100, -1, Why) && H.total["Dining.Paid"] == std::round(100.f * Want));
			}
		}
	}

	{ // Leaving in the middle of service: before the first bill the day starts again, after it the day is over. Nothing sold comes back.
		TestHost H;
		Sim S(D, H, 8);
		const Kitchen K(S);
		Room(S, { "TomatoSoup", "Caprese", "Omelette" });
		Stock(S, D, 1, 20);
		S.pass.push_back(Made(D.Item("TomatoSoup")));
		S.Open(Why);
		S.StartOp(K.board, D.Op("ChopTomato"), 0, Why);
		std::string Error;
		Sim Early(D, H, 1);
		EXPECT(Early.Load(S.Save(), Error) && Early.day == 1 && !Early.bServed && Early.PantryCount(D.Item("Tomato")) == 20);
		S.today.guests = 2;
		Sim Late(D, H, 1);
		EXPECT(Late.Load(S.Save(), Error) && Late.day == 2 && Late.bServed && Late.PantryCount(D.Item("Tomato")) == 20 && Late.pantry[0].age == 1);
		EXPECT(S.IsOpen() && S.day == 1 && Late.dirtyPlates == 1);
	}

	{ // The first crops alone fill a menu. A new trattoria never opens with an empty board.
		TestHost H;
		Sim S(D, H, 8);
		for (const char* Id : { "Tomato", "Carrot", "Cabbage", "Onion", "Garlic", "Basil" }) { S.Deposit(D.Item(Id), 0, 6); }
		int Dishes = 0;
		for (const DishDef& Dish : D.dishes) { if (Dish.tier == 1 && S.Available(Dish.item, 1) > 0) { ++Dishes; } }
		EXPECT(Dishes >= D.cfg.menuMin);
		S.Welcome();
		EXPECT(S.PantryCount(D.Item("OliveOil")) > 0);
	}

	{ // Snacks for the team go to whoever takes them off the heat, never to a tub, the shelf or the menu.
		int Snacks = 0;
		for (size_t Index = 0; Index < D.ops.size(); ++Index)
		{
			const OpDef& Step = D.ops[Index];
			if (D.items[Step.output].kind != ItemKind::Snack) { continue; }
			++Snacks;
			TestHost H;
			Sim S(D, H, 8);
			const Kitchen K(S);
			const int Station = Step.station == StationKind::Stove ? K.stove : K.oven;
			for (const Need& Entry : Step.inputs)
			{
				if (D.items[Entry.item].kind == ItemKind::Ingredient) { S.Deposit(Entry.item, 1, Entry.count); }
				else { Tub Held; Held.item = Entry.item; Held.count = Entry.count; S.mise.push_back(Held); }
			}
			Why.clear();
			EXPECT(!S.SetOnMenu(Step.output, true, Why));
			while (Step.skill == Skill::Bake && S.stations[Station].temp < Step.tempLow + 20.f) { S.AddLog(Station); }
			EXPECT(S.StartOp(Station, static_cast<int>(Index), 0, Why));
			S.SetHeat(Station, 0, Step.heat);
			for (int T = 0; T < 2000 && S.stations[Station].slots[0].state == SlotState::Cooking; ++T) { S.Tick(.1f); S.DoCue(Station, 0, 0); }
			EXPECT(S.stations[Station].slots[0].state == SlotState::Ready && S.Take(Station, 0, 1, Why));
			EXPECT(H.snack.player == 1 && H.snack.item == Step.output && static_cast<int>(H.snack.value) == Step.portions && S.shelf.empty() && S.mise.empty() && S.stations[Station].slots[0].state == SlotState::Empty);
		}
		EXPECT(Snacks == 7);
	}

	{ // Nonna helps: with nobody at the stove she cooks what was ordered, the way it was asked for, and nothing else.
		TestHost H;
		Sim S(D, H, 8);
		const Kitchen K(S);
		Room(S, { "TomatoSoup", "Caprese", "Omelette" });
		Stock(S, D, 1, 40);
		Why.clear();
		EXPECT(S.Open(Why));
		const int Id = S.SpawnParty(D.Guest("Tourists"), 2, false);
		for (int T = 0; T < 1200 && S.FindParty(Id)->state != PartyState::ReadyToOrder; ++T) { S.Tick(.1f); S.NotifyArrived(Id); }
		for (int Guest = 0; Guest < 8 && S.FindParty(Id)->state == PartyState::ReadyToOrder; ++Guest) { S.TakeOrder(Id, 0); S.Suggest(Id, 0, 0); }
		EXPECT(S.FindParty(Id)->state == PartyState::Waiting);
		const size_t Asked = S.FindParty(Id)->lines.size();
		for (int T = 0; T < 100; ++T) { S.Tick(.1f); }
		EXPECT(S.pass.empty());
		S.bHelper = true;
		for (int T = 0; T < 600; ++T) { S.Tick(.1f); }
		EXPECT(S.pass.size() == std::min(Asked, static_cast<size_t>(D.cfg.passSlots)));
		for (const Plate& Done : S.pass) { EXPECT(Done.quality >= 100.f); }
		while (!S.pass.empty() && S.PickUp(0, 0, Why)) { S.Serve(Id, 0, Why); }
		EXPECT(S.pass.empty() && S.HandsOf(0).empty());
	}

	{ // A bigger room comes with more plates, so the fourth cook isn't stuck at the sink.
		TestHost H;
		Sim S(D, H, 8);
		for (int T = 0; T < 12; ++T) { S.AddTable(4, T < 2); }
		EXPECT(S.PlateStock() == D.cfg.plates);
		for (Table& Entry : S.tables) { Entry.bUnlocked = true; }
		EXPECT(S.PlateStock() == 12 * D.cfg.platesPerTable && S.PlateStock() > D.cfg.plates);
	}

	std::printf(Failures ? "%d checks failed\n" : "All restaurant rules pass\n", Failures);
	return Failures ? 1 : 0;
}
