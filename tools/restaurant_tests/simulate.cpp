// Plays service days with scripted cooks to check pacing. Hands-on times are estimates of a real player.
#include "common.h"

#include <algorithm>

using namespace pr;

struct Cook { float busy = 0.f; int station = -1; bool bPlate = false, bDrink = false; };

struct Setup { int tier; std::vector<const char*> menu, drinks; int tables; };

class Bots
{
public:
	Bots(Sim& InSim, int Size, float InSkill, int Stoves) : S(InSim), D(InSim.Defs()), crew(static_cast<size_t>(Size)), skill(InSkill)
	{
		for (int Kind = 0; Kind <= static_cast<int>(StationKind::Bar); ++Kind) { at[Kind] = S.AddStation(static_cast<StationKind>(Kind)); }
		for (int Extra = 1; Extra < Stoves; ++Extra) { S.AddStation(StationKind::Stove); }
	}

	void Step(float Seconds)
	{
		S.Tick(Seconds);
		for (size_t P = S.parties.size(); P-- > 0;)
		{
			const Party& Who = S.parties[P];
			const int Id = Who.id;
			if ((Who.state == PartyState::Arriving && Who.time > 12.f) || (Who.state == PartyState::ToTable && Who.time > 5.f)) { S.NotifyArrived(Id); }
			else if (Who.state == PartyState::Leaving || Who.state == PartyState::StormedOut) { S.NotifyGone(Id); }
		}
		for (size_t Index = 0; Index < crew.size(); ++Index)
		{
			Cook& Me = crew[Index];
			Me.busy -= Seconds;
			if (Me.busy > 0.f) { continue; }
			Finish(static_cast<int>(Index), Me);
			Decide(static_cast<int>(Index), Me);
		}
	}

	/** Frozen morning: prepares parts for the board without a clock. */
	void Prep(int Portions)
	{
		for (int Round = 0; Round < 400; ++Round)
		{
			bool bAny = false;
			for (const std::vector<int>* Board : { &S.menu, &S.drinkMenu })
			{
				for (const int Item : *Board) { bAny = PrepFor(Item, Portions) || bAny; }
			}
			if (!bAny) { break; }
		}
	}

private:
	Sim& S;
	const Data& D;
	std::vector<Cook> crew;
	float skill;
	int at[9] = {};
	Random rng;

	float Score() { return std::max(5.f, std::min(100.f, skill + 24.f * (rng.Unit() - .5f))); }
	const std::vector<Need>& Needs(int Item) const { return D.items[Item].kind == ItemKind::Dish ? D.dishes[D.items[Item].def].inputs : D.drinks[D.items[Item].def].inputs; }

	int Have(int Item) const
	{
		if (D.items[Item].kind == ItemKind::Basic) { return 999; }
		int Total = S.PantryCount(Item);
		for (const Tub& T : S.mise) { if (T.item == Item) { Total += T.count; } }
		for (const Tub& T : S.shelf) { if (T.item == Item) { Total += T.count; } }
		return Total;
	}

	bool Cooking(int Item) const
	{
		for (const StationInst& Inst : S.stations) { for (const Slot& W : Inst.slots) { if (W.op >= 0 && W.state != SlotState::Empty && W.state != SlotState::Burnt && D.ops[W.op].output == Item) { return true; } } }
		return false;
	}

	bool Uses(int Item, int Part, int Depth) const
	{
		if (Item == Part) { return true; }
		const ItemKind Kind = D.items[Item].kind;
		const int Step = D.OpFor(Item);
		if (Depth > 8 || (Step < 0 && Kind != ItemKind::Dish && Kind != ItemKind::Drink)) { return false; }
		for (const Need& Entry : (Step >= 0 ? D.ops[Step].inputs : Needs(Item))) { if (Uses(Entry.item, Part, Depth + 1)) { return true; } }
		return false;
	}

	/** Careless cooks pick the wrong heat now and then. */
	int Heat(const OpDef& Op) { return rng.Unit() * 100.f < skill ? Op.heat : std::min(3, Op.heat + 1); }

	/** First step that can start now on the way to Item. */
	int NextStep(int Item, int Count, bool bColdOnly, int Depth = 0) const
	{
		if (Have(Item) >= Count || Cooking(Item)) { return -1; }
		const int Step = D.OpFor(Item);
		if (Step < 0 || Depth > 8) { return -1; }
		for (const Need& Entry : D.ops[Step].inputs)
		{
			if (Have(Entry.item) < Entry.count) { return NextStep(Entry.item, Entry.count, bColdOnly, Depth + 1); }
		}
		if (bColdOnly && D.items[Item].kind == ItemKind::Part && !D.items[Item].bCold) { return -1; }
		return Step;
	}

	bool PrepFor(int Item, int Portions)
	{
		for (const Need& Entry : Needs(Item))
		{
			const int Step = NextStep(Entry.item, Portions, true);
			if (Step < 0) { continue; }
			std::string Why;
			const OpDef& Op = D.ops[Step];
			const int Station = at[static_cast<int>(Op.station)];
			if (!S.StartOp(Station, Step, 0, Why)) { continue; }
			if (Op.skill != Skill::Heat && Op.skill != Skill::Bake) { S.FinishSkill(Station, 0, Score()); }
			if (Op.skill == Skill::Heat) { S.SetHeat(Station, 0, Op.heat); }
			for (int T = 0; T < 3000; ++T)
			{
				if (Op.skill == Skill::Bake && S.stations[Station].temp < Op.tempLow + 8.f) { S.AddLog(Station); }
				S.Tick(.1f);
				S.DoCue(Station, 0, 0);
				const SlotState State = S.stations[Station].slots[0].state;
				if (State == SlotState::Empty) { break; }
				if (State == SlotState::Ready && !S.Take(Station, 0, 0, Why)) { return false; }
			}
			return true;
		}
		return false;
	}

	void Finish(int Index, Cook& Me)
	{
		if (Me.station < 0) { return; }
		if (Me.bPlate)
		{
			PlatingInput Input;
			Input.placement = Score();
			for (const Slot& W : S.stations[Me.station].slots)
			{
				if (W.player != Index || W.making < 0) { continue; }
				const DishDef& Dish = D.dishes[D.items[W.making].def];
				Input.salt = Dish.salt + (rng.Unit() * 100.f > skill + 10.f ? 1 : 0);
				// Reads the oldest open ticket for this dish and follows its request.
				for (const Party& Who : S.parties)
				{
					for (const Line& L : Who.lines)
					{
						if (L.bServed || L.item != Dish.item || L.request < 0 || rng.Unit() * 100.f > skill + 15.f) { continue; }
						const RequestDef& Ask = D.requests[L.request];
						if (Ask.check == "garnish") { Input.garnish = Ask.value; }
						if (Ask.check == "salt") { Input.salt = std::max(0, Dish.salt - 1); }
						if (Ask.check == "oil") { Input.bOil = false; }
						if (Ask.check == "cheese") { Input.bCheese = true; }
					}
				}
			}
			S.FinishPlate(Me.station, Index, Input);
		}
		else if (Me.bDrink) { S.FinishDrink(Me.station, Index, Score()); }
		else { S.FinishSkill(Me.station, Index, Score()); }
		Me = Cook();
	}

	void Work(Cook& Me, float Seconds, int Station = -1) { Me.busy = Seconds; Me.station = Station; }

	void Decide(int Index, Cook& Me)
	{
		std::string Why;
		// Heat first: cues, finished pans, fires.
		for (StationInst& Inst : S.stations)
		{
			for (size_t Slot = 0; Slot < Inst.slots.size(); ++Slot)
			{
				const int Number = static_cast<int>(Slot);
				const SlotState State = Inst.slots[Slot].state;
				if (State == SlotState::Fire && S.PutOutFire(Inst.id, Number, Index)) { Work(Me, 3.f); return; }
				if ((State == SlotState::Ready || State == SlotState::Overcooking || State == SlotState::Burnt) && S.Take(Inst.id, Number, Index, Why)) { Work(Me, 2.5f); return; }
				if (State == SlotState::Cooking && rng.Unit() * 100.f < skill + 5.f && S.DoCue(Inst.id, Number, Index)) { Work(Me, 2.f); return; }
				if (State == SlotState::Cooking && Inst.kind == StationKind::Oven && Inst.temp < D.ops[Inst.slots[Slot].op].tempLow + 10.f && S.AddLog(Inst.id)) { Work(Me, 2.f); return; }
			}
		}
		// Hands full: serve.
		if (!S.Hands(Index).empty())
		{
			for (const Party& Who : S.parties)
			{
				if (Who.state == PartyState::Waiting && S.Serve(Who.id, Index, Why) > 0) { Work(Me, 4.f); return; }
			}
			S.PutBack(Index);
		}
		std::vector<int> Order;
		for (const Party& Who : S.parties) { Order.push_back(Who.id); }
		std::sort(Order.begin(), Order.end(), [&](int A, int B) { return S.FindParty(A)->patience < S.FindParty(B)->patience; });
		for (const int Id : Order)
		{
			const Party* Who = S.FindParty(Id);
			if (Who->state != PartyState::Waiting) { continue; }
			for (const Line& L : Who->lines)
			{
				if (L.bServed) { continue; }
				for (size_t P = 0; P < S.pass.size(); ++P)
				{
					if (S.pass[P].item == L.item && S.PickUp(static_cast<int>(P), Index, Why)) { break; }
				}
			}
			if (!S.Hands(Index).empty()) { Work(Me, 3.5f); return; }
		}
		for (const int Id : Order)
		{
			const Party* Who = S.FindParty(Id);
			if (Who->state == PartyState::Waiting && std::any_of(Who->lines.begin(), Who->lines.end(), [](const Line& L) { return L.bGone; }) && S.OfferElse(Id, Index, Why)) { Work(Me, 3.f); return; }
			if (Who->state == PartyState::WantsBill && S.Pay(Id, Who->bill, Index, Why)) { Work(Me, 5.f); return; }
			if (Who->state == PartyState::ReadyToOrder && S.TakeOrder(Id, Index) >= 0) { S.Suggest(Id, 0, Index); Work(Me, Who->ticket ? 3.f : 2.2f); return; }
		}
		// Cook what the tickets ask for.
		std::map<int, int> Open;
		for (const Party& Who : S.parties) { for (const Line& L : Who.lines) { if (!L.bServed) { ++Open[L.item]; } } }
		for (const Plate& P : S.pass) { --Open[P.item]; }
		for (const StationInst& Inst : S.stations) { for (const Slot& W : Inst.slots) { if (W.making >= 0) { --Open[W.making]; } } }
		for (const int Id : Order)
		{
			for (const Line& L : S.FindParty(Id)->lines)
			{
				if (L.bServed || Open[L.item] <= 0) { continue; }
				if (L.bDrink) { if (S.StartDrink(at[7], L.item, Index, Why)) { Work(Me, 6.f, at[7]); Me.bDrink = true; return; } }
				else if (S.StartPlate(at[6], L.item, Index, Why)) { Work(Me, 7.f, at[6]); Me.bPlate = true; return; }
				for (const Need& Entry : Needs(L.item))
				{
					const int Step = NextStep(Entry.item, Entry.count, false);
					if (Step < 0) { continue; }
					const OpDef& Op = D.ops[Step];
					int Station = at[static_cast<int>(Op.station)];
					for (const StationInst& Inst : S.stations) { if (Inst.kind == Op.station && S.CanStart(Inst.id, Step, Index, Why)) { Station = Inst.id; break; } }
					if (Op.skill == Skill::Bake && S.stations[Station].temp < Op.tempLow + 10.f) { if (S.AddLog(Station)) { Work(Me, 1.5f); return; } }
					if (!S.StartOp(Station, Step, Index, Why)) { continue; }
					if (Op.skill == Skill::Heat || Op.skill == Skill::Bake)
					{
						for (size_t W = 0; W < S.stations[Station].slots.size(); ++W) { if (S.stations[Station].slots[W].op == Step) { S.SetHeat(Station, static_cast<int>(W), Heat(Op)); } }
						Work(Me, 3.f);
					}
					else { Work(Me, 7.5f, Station); }
					return;
				}
			}
		}
		// Clear what nobody is waiting for when a full shelf or full tubs block the cooking.
		const auto Needed = [&](int Part) { for (const auto& Wanted : Open) { if (Wanted.second > 0 && Uses(Wanted.first, Part, 0)) { return true; } } return false; };
		if (S.shelf.size() >= static_cast<size_t>(D.cfg.shelfSlots))
		{
			for (size_t T = 0; T < S.shelf.size(); ++T) { if (!Needed(S.shelf[T].item)) { S.DiscardShelf(static_cast<int>(T)); Work(Me, 2.f); return; } }
		}
		if (S.mise.size() >= static_cast<size_t>(D.cfg.miseSlots) && !Order.empty())
		{
			for (size_t T = 0; T < S.mise.size(); ++T) { if (!Needed(S.mise[T].item)) { S.DiscardTub(static_cast<int>(T)); Work(Me, 2.f); return; } }
		}
		if (S.cleanPlates < 3 && S.WashPlate(Index)) { Work(Me, 1.8f); return; }
		for (size_t T = 0; T < S.tables.size(); ++T)
		{
			if (S.ClearTable(static_cast<int>(T), Index)) { Work(Me, 4.f); return; }
			if (S.Mop(static_cast<int>(T), Index)) { Work(Me, 4.f); return; }
		}
		if (S.WashPlate(Index)) { Work(Me, 1.8f); return; }
		Work(Me, .5f);
	}
};

int main(int Count, char** Args)
{
	const Data D = LoadData(Args[1]);
	const std::vector<Setup> Setups = {
		{ 1, { "TomatoSoup", "Caprese", "Omelette", "Bruschetta" }, { "WellWater", "Lemonade" }, 2 },
		{ 2, { "PizzaMargherita", "PestoSpaghetti", "TomatoSoup", "GnocchiPomodoro", "Caprese" }, { "Lemonade", "HoneyMilk", "GrainCoffee" }, 6 },
		{ 3, { "MushroomRisotto", "Parmigiana", "PizzaMargherita", "PumpkinSoup", "Tiramisu", "LemonTart" }, { "BasilSpritz", "Cappuccino", "Lemonade" }, 12 } };
	std::printf("tier players skill | guests lost  stars  income  tips  rep  burnt streak | averages over 6 days\n");
	for (const Setup& Case : Setups)
	{
		if (Count > 2 && std::atoi(Args[2]) != Case.tier) { continue; }
		for (int Players = 1; Players <= 4; ++Players)
		{
			for (const float Skill : { 50.f, 75.f, 92.f })
			{
				float Guests = 0, Lost = 0, Stars = 0, Income = 0, Tips = 0, Rep = 0, Burnt = 0, Streak = 0;
				const int Days = 6;
				for (int Seed = 1; Seed <= Days; ++Seed)
				{
					TestHost H;
					H.reputation = static_cast<int>(D.cfg.reputationTiers[static_cast<size_t>(Case.tier - 1)]) + 100;
					Sim S(D, H, static_cast<uint32_t>(Seed * 7919));
					Bots Crew(S, Players, Skill, Case.tier > 1 ? 2 : 1);
					S.SetPlayers(Players);
					for (int T = 0; T < Case.tables; ++T) { S.AddTable(4); }
					for (size_t Index = 0; Index < D.items.size(); ++Index) { if (D.items[Index].kind == ItemKind::Ingredient) { S.Deposit(static_cast<int>(Index), 1, 90); } }
					std::string Why;
					for (const char* Id : Case.menu) { S.SetOnMenu(D.Item(Id), true, Why); }
					for (const char* Id : Case.drinks) { S.SetOnMenu(D.Item(Id), true, Why); }
					Crew.Prep(4);
					if (!S.Open(Why)) { std::printf("can't open: %s\n", Why.c_str()); return 1; }
					for (int T = 0; T < 40000 && !S.IsServiceOver(); ++T) { Crew.Step(.1f); }
					if (!S.EndDay()) { std::printf("day never ended (seed %d)\n", Seed); return 1; }
					const Report& R = S.lastReport;
					Guests += R.guests; Lost += R.lost; Stars += R.Stars(); Income += R.earned; Tips += R.tips; Rep += R.reputation; Burnt += R.burnt; Streak += R.bestStreak;
				}
				std::printf("%4d %7d %5.0f | %6.1f %4.1f  %5.2f  %6.0f %5.0f %4.0f  %5.1f %6.1f\n", Case.tier, Players, Skill, Guests / Days, Lost / Days, Stars / Days, Income / Days, Tips / Days, Rep / Days, Burnt / Days, Streak / Days);
			}
		}
	}
	return 0;
}
