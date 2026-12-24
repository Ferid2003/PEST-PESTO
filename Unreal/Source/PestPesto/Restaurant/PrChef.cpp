#include "PrChef.h"

#include <algorithm>
#include <cctype>
#include <cmath>

namespace pr
{
	namespace ChefDetail
	{
		static const char* const StationNames[] = { "Cutting board", "Mortar", "Pastry bench", "Dairy corner", "Stove", "Wood oven", "Plating counter", "Bar", "Sink" };
		static const char* const StationNotes[] = {
			"Prep goes into the tubs and keeps until tomorrow.", "Slow, steady circles make the best pesto.", "Dough rests a moment before it's ready.", "Fresh cheese and butter from this morning's milk.",
			"Set the right heat and stay close.", "Feed the fire. Every dish wants its own heat.", "Choose a dish to plate.", "Choose a drink to make.", "" };
		static const char* const HeatNames[] = { "low", "low", "medium", "high" };

		static bool Pressed(const ChefInput& Input, Key What) { return std::find(Input.pressed.begin(), Input.pressed.end(), What) != Input.pressed.end(); }

		static std::string Count(int Value, const std::string& One, const std::string& Many) { return std::to_string(Value) + " " + (Value == 1 ? One : Many); }

		static bool IsHot(StationKind Kind) { return Kind == StationKind::Stove || Kind == StationKind::Oven; }

		static Command Do(Act What, int A = -1, int B = -1)
		{
			Command Out;
			Out.act = What;
			Out.a = A;
			Out.b = B;
			return Out;
		}

		static std::string GuestName(const Data& D, const PartyView& Who) { return Who.regular >= 0 ? D.regulars[Who.regular].name : D.guests[Who.type].name; }

		/** The board and the bar need no plates or pans in hand, but a cook with full hands can't chop. */
		static bool NeedsFreeHands(StationKind Kind) { return Kind != StationKind::Sink; }
	}

	using namespace ChefDetail;

	// ---------------------------------------------------------------- Server side of a command

	bool Perform(Sim& On, int Player, const Command& Do, std::string& Why)
	{
		if (Player < 0) { return false; }
		const Data& D = On.Defs();
		const auto Station = [&](StationKind Kind) { return Do.a >= 0 && Do.a < static_cast<int>(On.stations.size()) && On.stations[Do.a].kind == Kind; };
		switch (Do.act)
		{
		case Act::Open: return On.Open(Why);
		case Act::EndDay: return On.IsServiceOver() && On.EndDay();
		case Act::ToggleMenu:
		{
			if (Do.a < 0 || Do.a >= static_cast<int>(D.items.size())) { return false; }
			const std::vector<int>& Board = D.items[Do.a].kind == ItemKind::Dish ? On.menu : On.drinkMenu;
			return On.SetOnMenu(Do.a, std::find(Board.begin(), Board.end(), Do.a) == Board.end(), Why);
		}
		case Act::SetSpecial: return On.SetSpecial(Do.a);
		case Act::StartOp: return On.StartOp(Do.a, Do.b, Player, Why);
		case Act::FinishSkill: return On.FinishSkill(Do.a, Player, std::isfinite(Do.value) ? Do.value : 0.f);
		case Act::CancelSkill: On.CancelSkill(Do.a, Player); return true;
		case Act::SetHeat: return On.SetHeat(Do.a, Do.b, static_cast<int>(std::isfinite(Do.value) ? std::max(1.f, std::min(3.f, Do.value)) : 2.f));
		case Act::Cue: return On.DoCue(Do.a, Do.b, Player);
		case Act::Take: return On.Take(Do.a, Do.b, Player, Why);
		case Act::AddLog: if (!Station(StationKind::Oven)) { return false; } if (!On.AddLog(Do.a)) { Why = "The oven can't get any hotter."; return false; } return true;
		case Act::PutOut: return On.PutOutFire(Do.a, Do.b, Player);
		case Act::StartPlate: return On.StartPlate(Do.a, Do.b, Player, Why);
		case Act::FinishPlate:
		{
			PlatingInput Plate = Do.plate;
			if (!std::isfinite(Plate.placement)) { Plate.placement = 0.f; }
			Plate.salt = std::max(0, std::min(4, Plate.salt));
			return On.FinishPlate(Do.a, Player, Plate);
		}
		case Act::StartDrink: return On.StartDrink(Do.a, Do.b, Player, Why);
		case Act::FinishDrink: return On.FinishDrink(Do.a, Player, std::isfinite(Do.value) ? Do.value : 0.f);
		case Act::Wash: return Station(StationKind::Sink) && On.WashPlate(Player);
		case Act::DiscardTub: return On.DiscardTub(Do.a);
		case Act::DiscardShelf: return On.DiscardShelf(Do.a);
		case Act::PickUp: return On.PickUp(Do.a, Player, Why);
		case Act::PutBack: return On.PutBack(Player);
		case Act::HandOver: return On.HandOver(Player, Do.a, Why);
		case Act::Seat: return On.Seat(Do.a, Do.b, Player, Why);
		case Act::TakeOrder: return On.TakeOrder(Do.a, Player) >= 0;
		case Act::Suggest: return On.Suggest(Do.a, Do.b, Player);
		case Act::Serve: return On.Serve(Do.a, Player, Why) > 0;
		case Act::Bread: return On.GiveBread(Do.a, Player, Why);
		case Act::Treat: return On.GiveTreat(Do.a, Player, Why);
		case Act::Pay: return On.Pay(Do.a, Do.b, Player, Why);
		case Act::Clear: return On.ClearTable(Do.a, Player);
		case Act::Mop: return On.Mop(Do.a, Player);
		case Act::GoodTable: return On.SetGoodTable(Do.a, Player);
		case Act::LastCall: if (!On.IsOpen() || On.IsLastOrders()) { return false; } On.LastCall(); return true;
		case Act::DiscardPlate: return On.DiscardPlate(Do.a);
		case Act::OfferElse: return On.OfferElse(Do.a, Player, Why);
		case Act::Rest: return On.bEvening && !On.IsOpen();
		default: return false;
		}
	}

	// ---------------------------------------------------------------- What the keys do here

	int Chef::DueCue(const SlotView& Work) const
	{
		if (Work.op < 0 || Work.state == SlotState::Resting) { return -1; }
		const OpDef& Step = data.ops[Work.op];
		for (size_t Index = 0; Index < Work.cues.size(); ++Index)
		{
			if (Work.cues[Index] == 0) { return Work.time >= Step.cues[Index].at * Step.time ? static_cast<int>(Index) : -1; }
		}
		return -1;
	}

	std::string Chef::OvenAdvice(float Temp, const OpDef* Step) const
	{
		std::string Out = std::to_string(static_cast<int>(Temp / 10.f) * 10) + " degrees";
		if (Step) { Out += Temp < Step->tempLow ? ", too cool. Add a log." : (Temp > Step->tempHigh ? ", too hot. Let it settle." : ", just right."); }
		return Out;
	}

	void Chef::OfferStation(const View& Seen, const Focus& At, Offer& To) const
	{
		if (At.index < 0 || At.index >= static_cast<int>(Seen.stations.size())) { return; }
		const StationView& Inst = Seen.stations[At.index];
		To.title = StationNames[static_cast<int>(Inst.kind)];
		if (Inst.kind == StationKind::Sink)
		{
			To.note = Seen.dirtyPlates > 0 ? Count(Seen.dirtyPlates, "dirty plate", "dirty plates") + ", " + std::to_string(Seen.cleanPlates) + " clean" : "Every plate is clean.";
			if (Seen.dirtyPlates > 0)
			{
				To.use = Do(Act::Wash, At.index);
				To.holdSeconds = 1.1f / std::max(.3f, host.Mult("Kitchen.WashSpeed", player));
				To.holdAction = "Wash";
				To.keys.push_back({ "Hold E", "Wash" });
			}
			return;
		}
		const SlotView Empty;
		const SlotView& Work = At.slot >= 0 && At.slot < static_cast<int>(Inst.slots.size()) ? Inst.slots[At.slot] : Empty;
		const bool bFree = std::any_of(Inst.slots.begin(), Inst.slots.end(), [](const SlotView& Entry) { return Entry.state == SlotState::Empty; });
		const OpDef* Step = Work.op >= 0 ? &data.ops[Work.op] : nullptr;
		const bool bHandsFull = NeedsFreeHands(Inst.kind) && !Seen.Hands(player).empty();
		switch (Work.state)
		{
		case SlotState::Empty:
			To.note = Inst.kind == StationKind::Oven ? OvenAdvice(Inst.temp, nullptr) : StationNotes[static_cast<int>(Inst.kind)];
			if (!bFree && !Inst.slots.empty()) { To.note = "Every place here is in use."; }
			else if (bHandsFull) { To.note = "Your hands are full. Serve or put the plates back first."; }
			else
			{
				To.opens = HudPanel::Recipes;
				To.keys.push_back({ "E", Inst.kind == StationKind::Plating ? "Plate a dish" : (Inst.kind == StationKind::Bar ? "Make a drink" : "Cook") });
			}
			break;
		case SlotState::Working:
			To.note = Work.player == player ? "One moment." : "A teammate is working here.";
			if (Work.player != player && bFree && !bHandsFull) { To.opens = HudPanel::Recipes; To.keys.push_back({ "E", "Work beside them" }); }
			break;
		case SlotState::Resting:
			To.note = Step->name + (Work.bNoRoom ? ": every tub is full. Empty one at the pantry." : ": resting, " + Count(std::max(1, static_cast<int>(std::ceil((Step->rest - Work.time) / std::max(.1f, Work.rate)))), "second", "seconds"));
			if (Work.bNoRoom) { To.use = Do(Act::Take, At.index, At.slot); To.keys.push_back({ "E", "Put it away" }); }
			break;
		case SlotState::Burnt:
			To.note = Step->name + ": burnt!";
			To.use = Do(Act::Take, At.index, At.slot);
			To.keys.push_back({ "E", "Scrape it out" });
			break;
		case SlotState::Fire:
			To.note = "Fire!";
			To.use = Do(Act::PutOut, At.index, At.slot);
			To.holdSeconds = 1.f;
			To.holdAction = "Wash";
			To.keys.push_back({ "Hold E", "Smother the flames" });
			break;
		default:
		{
			const int Cue = DueCue(Work);
			To.note = Step->name;
			if (Inst.kind == StationKind::Oven) { To.note += ". " + OvenAdvice(Inst.temp, Step); }
			else if (Work.heat != Step->heat) { To.note += std::string(". Wants ") + HeatNames[Step->heat] + " heat."; }
			if (Cue >= 0) { To.use = Do(Act::Cue, At.index, At.slot); To.keys.push_back({ "E", Step->cues[Cue].act }); }
			else if (Work.time >= Step->time * .7f)
			{
				To.use = Do(Act::Take, At.index, At.slot);
				To.keys.push_back({ "E", Work.time < Step->time ? "Take it off early" : (Inst.kind == StationKind::Oven ? "Take it out" : "Take it off") });
			}
			if (Inst.kind == StationKind::Stove) { To.keys.push_back({ "Wheel", "Heat" }); }
			break;
		}
		}
		if (Inst.kind == StationKind::Oven && Work.state != SlotState::Working)
		{
			To.second = Do(Act::AddLog, At.index);
			To.keys.push_back({ "R", "Add a log" });
		}
	}

	bool Chef::CarriesFor(const View& Seen, const PartyView& Who) const
	{
		for (const PlateView& Plate : Seen.Hands(player))
		{
			for (const Line& Entry : Who.lines) { if (!Entry.bServed && Entry.item == Plate.item) { return true; } }
		}
		return false;
	}

	bool Chef::CanTreat(const View& Seen) const
	{
		for (const PlateView& Plate : Seen.Hands(player))
		{
			const ItemDef& Def = data.items[Plate.item];
			if (Def.kind == ItemKind::Drink && data.drinks[Def.def].HasTag("coffee") && host.Flag("Dining.CoffeeOnHouse", player)) { return true; }
			if (Def.kind == ItemKind::Dish && data.dishes[Def.def].IsDessert() && host.Flag("Dining.DessertCart", player)) { return true; }
		}
		return false;
	}

	void Chef::OfferParty(const View& Seen, const PartyView& Who, Offer& To) const
	{
		const std::string Name = GuestName(data, Who);
		To.title = Who.table >= 0 ? "Table " + std::to_string(Who.table + 1) : Name;
		const bool bBread = !Who.bBread && host.Flag("Dining.BreadBasket", player) && Seen.CountOf(data, data.Item("GrilledBread")) > 0;
		switch (Who.state)
		{
		case PartyState::Queueing:
			To.note = "Party of " + std::to_string(Who.size) + ", waiting for a table.";
			To.use = Do(Act::Seat, Who.id, -1);
			To.keys.push_back({ "E", "Show them to a table" });
			break;
		case PartyState::Reading: To.note = Name + ". Reading the menu."; break;
		case PartyState::ReadyToOrder:
			To.note = Name + ". Ready to order.";
			To.opens = HudPanel::Order;
			To.keys.push_back({ "E", "Take the order" });
			break;
		case PartyState::Waiting:
		{
			std::string Missing, Gone;
			for (const Line& Entry : Who.lines)
			{
				if (Entry.bServed) { continue; }
				std::string& List = Entry.bGone ? Gone : Missing;
				List += (List.empty() ? "" : ", ") + data.items[Entry.item].name;
			}
			To.note = Gone.empty() ? "Waiting for " + Missing : "The kitchen has run out for: " + Gone;
			if (!Gone.empty()) { To.second = Do(Act::OfferElse, Who.id); }
			if (CarriesFor(Seen, Who)) { To.use = Do(Act::Serve, Who.id); To.keys.push_back({ "E", "Serve" }); }
			if (!Gone.empty()) { To.keys.push_back({ "R", "Offer something else" }); }
			if (CanTreat(Seen)) { To.third = Do(Act::Treat, Who.id); To.keys.push_back({ "F", "On the house" }); }
			break;
		}
		case PartyState::Eating: To.note = Name + ". Enjoying the meal."; break;
		case PartyState::WantsBill:
			To.note = Name + ". Ready to pay.";
			To.opens = HudPanel::Terminal;
			To.keys.push_back({ "E", "Card terminal" });
			break;
		default: To.title.clear(); break;
		}
		if (bBread && To.second.act == Act::None && (Who.state == PartyState::Reading || Who.state == PartyState::ReadyToOrder || Who.state == PartyState::Waiting)) { To.second = Do(Act::Bread, Who.id); To.keys.push_back({ "R", "Bring bread" }); }
	}

	void Chef::OfferTable(const View& Seen, int TableIndex, Offer& To) const
	{
		if (TableIndex < 0 || TableIndex >= static_cast<int>(Seen.tables.size())) { return; }
		const TableView& Spot = Seen.tables[TableIndex];
		if (!Spot.bUnlocked) { return; }
		if (const PartyView* Who = Seen.FindParty(Spot.party)) { OfferParty(Seen, *Who, To); return; }
		To.title = "Table " + std::to_string(TableIndex + 1);
		const float Speed = std::max(.3f, host.Mult("Dining.CleanSpeed", player));
		if (Spot.dirty > 0)
		{
			To.note = "Plates and crumbs.";
			To.use = Do(Act::Clear, TableIndex);
			To.holdSeconds = .7f / Speed;
			To.holdAction = "Wash";
			To.keys.push_back({ "Hold E", "Clear the table" });
		}
		else if (Spot.bSpill)
		{
			To.note = "Someone spilled a drink.";
			To.use = Do(Act::Mop, TableIndex);
			To.holdSeconds = 1.6f / Speed;
			To.holdAction = "Mop";
			To.keys.push_back({ "Hold E", "Mop up" });
		}
		else
		{
			To.note = "Seats " + std::to_string(Spot.seats) + (Seen.goodTable == TableIndex ? ". The Good Table." : ". Clean and ready.");
			if (host.Flag("Dining.GoodTable", player)) { To.second = Do(Act::GoodTable, TableIndex); To.keys.push_back({ "R", Seen.goodTable == TableIndex ? "An ordinary table again" : "Make it the Good Table" }); }
		}
	}

	Chef::Offer Chef::MakeOffer(const View& Seen, const Focus& At) const
	{
		Offer To;
		switch (At.kind)
		{
		case FocusKind::Station: OfferStation(Seen, At, To); break;
		case FocusKind::Table: OfferTable(Seen, At.index, To); break;
		case FocusKind::Party: if (const PartyView* Who = Seen.FindParty(At.index)) { OfferParty(Seen, *Who, To); } break;
		case FocusKind::Pass:
		{
			To.title = "The pass";
			const int Carried = static_cast<int>(Seen.Hands(player).size());
			const int Limit = player >= 0 && player < static_cast<int>(Seen.carryLimit.size()) ? Seen.carryLimit[player] : 2;
			if (At.slot >= 0 && At.slot < static_cast<int>(Seen.pass.size()))
			{
				const PlateView& Plate = Seen.pass[At.slot];
				const int Table = Seen.Destinations(data).pass[static_cast<size_t>(At.slot)];
				const std::string Marks = PlateMarks(Plate);
				const bool bCold = !data.items[Plate.item].bCold && Plate.age > data.cfg.passCold;
				To.note = data.items[Plate.item].name + (Marks.empty() ? "" : " (" + Marks + ")") + (Table >= 0 ? " for table " + std::to_string(Table + 1) : ". Nobody asked for it yet");
				if (!data.items[Plate.item].bCold && Plate.age > data.cfg.passFresh) { To.note += Plate.age > data.cfg.passCold ? ". Gone cold" : ". Cooling down"; }
				if (Carried < Limit) { To.use = Do(Act::PickUp, At.slot); To.keys.push_back({ "E", "Pick up" }); }
				else { To.note = "Your hands are full."; }
				// Only food nobody waits for, or that has gone cold, so a good plate is never binned by accident.
				if (Table < 0 || bCold) { To.third = Do(Act::DiscardPlate, At.slot); To.keys.push_back({ "F", "Into the compost" }); }
			}
			else { To.note = Seen.pass.empty() ? "Finished plates and drinks wait here." : Count(static_cast<int>(Seen.pass.size()), "plate waiting", "plates waiting"); }
			if (Carried > 0) { To.second = Do(Act::PutBack); To.keys.push_back({ "R", "Put everything back" }); }
			break;
		}
		case FocusKind::MenuBoard:
			To.title = "Menu board";
			To.note = Seen.bOpen ? "Guests order what is on the board." : "Choose what the trattoria cooks today.";
			To.opens = HudPanel::Menu;
			To.keys.push_back({ "E", "Read the board" });
			break;
		case FocusKind::Pantry:
			To.title = "Pantry";
			To.note = "Your harvest, the prep tubs and the warm shelf.";
			To.use = Do(Act::Deposit);
			To.keys.push_back({ "E", "Store your harvest" });
			To.secondOpens = HudPanel::Recipes;
			To.keys.push_back({ "R", "Look inside" });
			break;
		case FocusKind::Sign:
			To.title = Seen.bOpen ? "Open" : "Closed";
			if (Seen.bEvening)
			{
				To.note = "The day is done. Rest here, or take the gate to the night fight.";
				To.use = Do(Act::Rest);
				To.holdSeconds = 1.5f;
				To.keys.push_back({ "Hold E", "Rest until morning" });
				if (Seen.report.day > 0) { To.secondOpens = HudPanel::Report; To.keys.push_back({ "R", Seen.report.day == Seen.day ? "Today's report" : "Yesterday's report" }); }
			}
			else if (!Seen.bOpen)
			{
				int Dishes = 0, Empty = 0;
				std::string First;
				for (const MenuView& Entry : Seen.menu)
				{
					if (!Entry.bOn || data.items[Entry.item].kind != ItemKind::Dish) { continue; }
					++Dishes;
					if (Entry.portions <= 0) { if (++Empty == 1) { First = data.items[Entry.item].name; } }
				}
				To.note = Dishes < data.cfg.menuMin ? "Put at least " + Count(data.cfg.menuMin, "dish", "dishes") + " on the menu board first." : Count(Dishes, "dish", "dishes") + " on the board. Guests come as soon as you turn the sign.";
				if (Dishes >= data.cfg.menuMin && Empty > 0) { To.note = std::to_string(Empty) + " of " + Count(Dishes, "dish", "dishes") + " can't be cooked with today's pantry: " + First + (Empty > 1 ? " and more." : "."); }
				if (Dishes >= data.cfg.menuMin) { To.use = Do(Act::Open); To.keys.push_back({ "E", "Open the trattoria" }); }
				if (Seen.report.day > 0) { To.secondOpens = HudPanel::Report; To.keys.push_back({ "R", "Yesterday's report" }); }
			}
			else if (Seen.bServiceOver) { To.note = "The last guest has gone home."; To.use = Do(Act::EndDay); To.keys.push_back({ "E", "Close for today" }); }
			else if (Seen.bLastOrders) { To.note = "Last orders. No new guests come in."; }
			else
			{
				const bool bSoldOut = std::none_of(Seen.menu.begin(), Seen.menu.end(), [&](const MenuView& Entry) { return Entry.bOn && Entry.portions > 0 && data.items[Entry.item].kind == ItemKind::Dish; });
				To.note = bSoldOut ? "Every dish is sold out. Time for last orders?" : "New guests come until the evening.";
				To.use = Do(Act::LastCall);
				To.holdSeconds = 1.f;
				To.keys.push_back({ "Hold E", "Call last orders" });
			}
			break;
		case FocusKind::Mate:
			if (!Seen.Hands(player).empty())
			{
				To.title = "Teammate";
				To.note = data.items[Seen.Hands(player).front().item].name;
				To.use = Do(Act::HandOver, At.index);
				To.keys.push_back({ "E", "Hand it over" });
			}
			break;
		default: break;
		}
		return To;
	}

	// ---------------------------------------------------------------- Input

	void Chef::Send(Act What, int A, int B, float Value)
	{
		Command Entry;
		Entry.act = What;
		Entry.a = A;
		Entry.b = B;
		Entry.value = Value;
		out.push_back(Entry);
	}

	std::vector<Command> Chef::Take()
	{
		std::vector<Command> Sent;
		Sent.swap(out);
		return Sent;
	}

	void Chef::Say(const std::string& Text)
	{
		toast = Text;
		toastAge = 0.f;
	}

	void Chef::ClosePanel()
	{
		panel = HudPanel::None;
		panelStation = panelParty = -1;
		choices.clear();
		typed.clear();
		selected = 0;
		readTime = 0.f;
	}

	void Chef::Leave()
	{
		ClosePanel();
		if (gameStation >= 0 && !bSent) { Send(Act::CancelSkill, gameStation); }
		bSent = gameStation >= 0;
		game = SkillGame();
		held = 0.f;
		holdAction.clear();
	}

	void Chef::ListChoices(const View& Seen, StationKind Kind)
	{
		choices.clear();
		if (Kind == StationKind::Plating || Kind == StationKind::Bar)
		{
			for (const MenuView& Entry : Seen.menu)
			{
				if (!Entry.bLocked && (data.items[Entry.item].kind == ItemKind::Dish) == (Kind == StationKind::Plating)) { choices.push_back(Entry.item); }
			}
		}
		else
		{
			// Only steps that lead to an unlocked dish or drink, so the list never shows what can't be used yet.
			std::vector<bool> Useful(data.items.size(), false);
			std::vector<int> Queue;
			for (const MenuView& Entry : Seen.menu) { if (!Entry.bLocked) { Queue.push_back(Entry.item); } }
			for (size_t Index = 0; Index < Queue.size(); ++Index)
			{
				const ItemDef& Def = data.items[Queue[Index]];
				const std::vector<Need>* Needs = nullptr;
				if (Def.kind == ItemKind::Dish) { Needs = &data.dishes[Def.def].inputs; }
				else if (Def.kind == ItemKind::Drink) { Needs = &data.drinks[Def.def].inputs; }
				else if (data.OpFor(Queue[Index]) >= 0) { Needs = &data.ops[data.OpFor(Queue[Index])].inputs; }
				if (!Needs) { continue; }
				for (const Need& Entry : *Needs) { if (!Useful[Entry.item]) { Useful[Entry.item] = true; Queue.push_back(Entry.item); } }
			}
			// Snacks for the team show as soon as somebody can make them, or has part of what they need.
			const auto Near = [&](const OpDef& Step)
			{
				return data.items[Step.output].kind == ItemKind::Snack
					&& std::any_of(Step.inputs.begin(), Step.inputs.end(), [&](const Need& Entry) { return Seen.CountOf(data, Entry.item) >= Entry.count; });
			};
			for (size_t Index = 0; Index < data.ops.size(); ++Index) { if (data.ops[Index].station == Kind && (Useful[data.ops[Index].output] || Near(data.ops[Index]))) { choices.push_back(static_cast<int>(Index)); } }
		}
		// What the tickets need comes first, then what can be made now, then today's menu. The order stays put while the panel is open.
		const std::vector<bool> Wanted = Seen.Wanted(data);
		const bool bItems = Kind == StationKind::Plating || Kind == StationKind::Bar;
		const auto Rank = [&](int Choice)
		{
			const int Item = bItems ? Choice : data.ops[Choice].output;
			const ItemDef& Def = data.items[Item];
			const std::vector<Need>& Needs = !bItems ? data.ops[Choice].inputs : (Def.kind == ItemKind::Dish ? data.dishes[Def.def].inputs : data.drinks[Def.def].inputs);
			int Score = Wanted[Item] ? 0 : (Def.kind == ItemKind::Snack ? 8 : 4);
			if (!Seen.HasAll(data, Needs)) { Score += 2; }
			if (bItems) { for (const MenuView& Entry : Seen.menu) { if (Entry.item == Item && !Entry.bOn) { Score += 1; } } }
			return Score;
		};
		std::stable_sort(choices.begin(), choices.end(), [&](int A, int B) { return Rank(A) < Rank(B); });
	}

	void Chef::OpenPanel(const View& Seen, HudPanel What, const Focus& At)
	{
		ClosePanel();
		panel = What;
		if (What == HudPanel::Recipes && At.kind == FocusKind::Station) { panelStation = At.index; ListChoices(Seen, Seen.stations[At.index].kind); }
		else if (What == HudPanel::Order || What == HudPanel::Terminal)
		{
			panelParty = At.kind == FocusKind::Party ? At.index : Seen.tables[At.index].party;
			// Walking up to a table with the notepad already starts the first order.
			if (What == HudPanel::Order) { const PartyView* Who = Seen.FindParty(panelParty); if (Who && Who->options.empty()) { Send(Act::TakeOrder, panelParty); } }
		}
	}

	void Chef::UpdatePanel(const View& Seen, const ChefInput& Input, float Seconds)
	{
		if (Pressed(Input, Key::Back)) { ClosePanel(); return; }
		const int Step = (Pressed(Input, Key::Down) || Pressed(Input, Key::WheelDown) ? 1 : 0) - (Pressed(Input, Key::Up) || Pressed(Input, Key::WheelUp) ? 1 : 0);
		const bool bUse = Pressed(Input, Key::Use) || Pressed(Input, Key::Click) || Pressed(Input, Key::Enter);

		if (panel == HudPanel::Report) { if (bUse) { ClosePanel(); } return; }

		if (panel == HudPanel::Menu)
		{
			const int Rows = static_cast<int>(Seen.menu.size());
			const int Dishes = static_cast<int>(std::count_if(Seen.menu.begin(), Seen.menu.end(), [&](const MenuView& Entry) { return data.items[Entry.item].kind == ItemKind::Dish; }));
			if (Rows == 0) { return; }
			const bool bDrinks = selected >= Dishes;
			const int First = bDrinks ? Dishes : 0, Size = bDrinks ? Rows - Dishes : Dishes;
			if (Step != 0 && Size > 0) { selected = First + (selected - First + Step + Size) % Size; }
			if (Pressed(Input, Key::Right) && !bDrinks && Rows > Dishes) { selected = Dishes + std::min(selected, Rows - Dishes - 1); }
			else if (Pressed(Input, Key::Left) && bDrinks && Dishes > 0) { selected = std::min(selected - Dishes, Dishes - 1); }
			selected = std::max(0, std::min(Rows - 1, selected));
			const MenuView& Row = Seen.menu[selected];
			if (bUse) { Send(Act::ToggleMenu, Row.item); }
			else if (Pressed(Input, Key::Third) && data.items[Row.item].kind == ItemKind::Dish)
			{
				if (Seen.bOpen) { Say("The special is set for today."); }
				else if (!Row.bOn) { Say("Put it on the board first."); }
				else { Send(Act::SetSpecial, data.items[Row.item].def); }
			}
			return;
		}

		if (panel == HudPanel::Order)
		{
			const PartyView* Who = Seen.FindParty(panelParty);
			if (Who && Who->state == PartyState::Waiting)
			{
				// The last order was just written down: time to read it.
				readTime += Seconds;
				if (bUse || readTime > 4.f) { ClosePanel(); }
				return;
			}
			if (!Who || Who->state != PartyState::ReadyToOrder) { ClosePanel(); return; }
			if (Who->options.empty()) { if (bUse) { Send(Act::TakeOrder, panelParty); } return; }
			for (int Index = 0; Index < static_cast<int>(Who->options.size()); ++Index)
			{
				if (Pressed(Input, static_cast<Key>(static_cast<int>(Key::Num1) + Index))) { Send(Act::Suggest, panelParty, Index); return; }
			}
			return;
		}

		if (panel == HudPanel::Terminal)
		{
			const PartyView* Who = Seen.FindParty(panelParty);
			if (!Who || Who->state != PartyState::WantsBill) { ClosePanel(); return; }
			for (int Digit = 0; Digit < 10; ++Digit) { if (Pressed(Input, static_cast<Key>(static_cast<int>(Key::Num0) + Digit)) && typed.size() < 5) { typed += static_cast<char>('0' + Digit); } }
			if (Pressed(Input, Key::Erase) && !typed.empty()) { typed.pop_back(); }
			if ((Pressed(Input, Key::Enter) || Pressed(Input, Key::Use)) && !typed.empty())
			{
				int Amount = 0;
				for (const char Digit : typed) { Amount = Amount * 10 + (Digit - '0'); }
				Send(Act::Pay, panelParty, Amount);
				typed.clear();
			}
			return;
		}

		// Recipes, or the inside of the pantry
		if (panelStation < 0)
		{
			const int Tubs = static_cast<int>(Seen.mise.size()), Shelf = static_cast<int>(Seen.shelf.size());
			const int Rows = Tubs + Shelf + static_cast<int>(Seen.pantry.size());
			if (Rows == 0) { return; }
			selected = std::max(0, std::min(Rows - 1, selected + Step));
			if (Pressed(Input, Key::Third))
			{
				if (selected < Tubs) { Send(Act::DiscardTub, selected); }
				else if (selected < Tubs + Shelf) { Send(Act::DiscardShelf, selected - Tubs); }
				else { Say("Raw food stays in the pantry."); }
			}
			return;
		}
		if (choices.empty()) { return; }
		const int Rows = static_cast<int>(choices.size());
		selected = (selected + Step + Rows) % Rows;
		if (!bUse) { return; }
		const StationKind Kind = Seen.stations[panelStation].kind;
		const int Choice = choices[selected];
		const bool bItems = Kind == StationKind::Plating || Kind == StationKind::Bar;
		const ItemDef& Def = data.items[bItems ? Choice : data.ops[Choice].output];
		const std::vector<Need>& Needs = !bItems ? data.ops[Choice].inputs : (Def.kind == ItemKind::Dish ? data.dishes[Def.def].inputs : data.drinks[Def.def].inputs);
		if (!Seen.HasAll(data, Needs)) { Say(NeedsText(Seen, Needs, false)); return; }
		Send(Kind == StationKind::Plating ? Act::StartPlate : (Kind == StationKind::Bar ? Act::StartDrink : Act::StartOp), panelStation, Choice);
		ClosePanel();
	}

	void Chef::UpdateGame(const View& Seen, const ChefInput& Input, float Seconds)
	{
		int Station = -1;
		const SlotView* Work = Seen.WorkOf(player, Station);
		if (!Work)
		{
			if (game.IsActive()) { game = SkillGame(); }
			gameStation = gameSerial = -1;
			bSent = false;
			return;
		}
		if (Work->serial != gameSerial)
		{
			gameSerial = Work->serial;
			gameStation = Station;
			bSent = false;
			ClosePanel();
			const float Window = host.Mult("Kitchen.PerfectWindow", player);
			const PartyView* Diner = Seen.FindParty(Work->party);
			if (Work->op >= 0) { game.StartOp(data, Work->op, Window, bEasyHands, host.Mult("Kitchen.PrepSpeed", player)); }
			else if (Work->making >= 0 && data.items[Work->making].kind == ItemKind::Dish) { game.StartPlating(data, data.items[Work->making].def, Window, bEasyHands, host.Flag("Kitchen.SeasoningHint", player), Work->request, Diner ? Diner->table : -1); }
			else if (Work->making >= 0) { game.StartDrink(data, data.items[Work->making].def, host.Mult("Bar.PourWindow", player), bEasyHands); }
			return;
		}
		if (bSent) { return; }
		if (Pressed(Input, Key::Back)) { Send(Act::CancelSkill, Station); bSent = true; game = SkillGame(); return; }

		const bool bPlating = game.kind == SkillKind::Plating;
		const bool bPress = Pressed(Input, Key::Click) || Pressed(Input, Key::Use);
		game.Move(Input.mouseX, Input.mouseY, Seconds);
		game.Tick(Seconds);
		if (bPlating && game.done >= game.total)
		{
			if (Pressed(Input, Key::Use) || Pressed(Input, Key::Enter)) { game.FinishPlating(); }
		}
		else if (bPress) { game.Press(); }
		if (game.bHolding && !Input.bClickHeld && !Input.bUseHeld) { game.Release(); }
		if (bPlating)
		{
			if (Pressed(Input, Key::Num1)) { game.AddSalt(); }
			if (Pressed(Input, Key::Num2)) { game.AddGarnish(); }
			if (Pressed(Input, Key::Num3)) { game.ToggleOil(); }
			if (Pressed(Input, Key::Num4))
			{
				if (!game.plate.bCheese && Seen.CountOf(data, data.Item("Pecorino")) <= 0) { Say("There is no pecorino. Press some at the dairy corner."); }
				else { game.ToggleCheese(); }
			}
			if (Pressed(Input, Key::Num5)) { game.Wipe(); }
		}
		if (!game.bDone) { return; }
		bSent = true;
		if (bPlating)
		{
			Command Entry;
			Entry.act = Act::FinishPlate;
			Entry.a = Station;
			Entry.plate = game.plate;
			out.push_back(Entry);
		}
		else { Send(Work->op >= 0 ? Act::FinishSkill : Act::FinishDrink, Station, -1, game.score); }
		Say(game.score >= 95.f ? "Perfect!" : (game.score >= 75.f ? "Nicely done" : (game.score >= 45.f ? "It will do" : "A bit rough")));
	}

	void Chef::Update(const View& Seen, const Focus& At, const ChefInput& Input, float Seconds)
	{
		toastAge += Seconds;
		actionTime = std::max(0.f, actionTime - Seconds);
		if (player < 0) { return; }

		// The day ended: everyone gets the report. Joining later doesn't replay an old one.
		if (seenReports >= 0 && Seen.reports > seenReports) { Leave(); panel = HudPanel::Report; }
		seenReports = Seen.reports;

		const bool bPlaying = game.IsActive();
		UpdateGame(Seen, Input, Seconds);
		// A key that is still down from something else never counts as holding. It has to be pressed again.
		if (bPlaying || game.IsActive()) { held = 0.f; bHeldDone = Input.bUseHeld; holdAction.clear(); return; }
		if (panel != HudPanel::None) { held = 0.f; bHeldDone = Input.bUseHeld; holdAction.clear(); UpdatePanel(Seen, Input, Seconds); return; }

		const Offer Here = MakeOffer(Seen, At);
		holdAction.clear();
		if (Here.holdSeconds > 0.f && Here.use.act != Act::None)
		{
			if (!Input.bUseHeld) { held = 0.f; bHeldDone = false; }
			else if (!bHeldDone)
			{
				held += Seconds;
				holdAction = Here.holdAction;
				if (held >= Here.holdSeconds)
				{
					out.push_back(Here.use);
					held = 0.f;
					// Washing goes on while the key is down. Everything else happens once.
					bHeldDone = Here.use.act != Act::Wash;
				}
			}
		}
		else
		{
			held = 0.f;
			if (!Input.bUseHeld) { bHeldDone = false; }
			if (Pressed(Input, Key::Use))
			{
				bHeldDone = Input.bUseHeld;
				if (Here.opens != HudPanel::None) { OpenPanel(Seen, Here.opens, At); return; }
				if (Here.use.act != Act::None)
				{
					out.push_back(Here.use);
					// Everything a hand does at the stove or a table shows on the body for a moment.
					shortAction = Here.use.act == Act::Cue ? "Stir" : (Here.use.act == Act::Take ? "Flip" : "");
					actionTime = shortAction.empty() ? 0.f : .8f;
				}
			}
		}
		if (Pressed(Input, Key::Second))
		{
			if (Here.secondOpens != HudPanel::None) { OpenPanel(Seen, Here.secondOpens, At); return; }
			if (Here.second.act != Act::None) { out.push_back(Here.second); }
		}
		if (Pressed(Input, Key::Third) && Here.third.act != Act::None) { out.push_back(Here.third); }

		const int Turn = (Pressed(Input, Key::WheelUp) ? 1 : 0) - (Pressed(Input, Key::WheelDown) ? 1 : 0);
		if (Turn != 0 && At.kind == FocusKind::Station && At.index >= 0 && At.index < static_cast<int>(Seen.stations.size()) && Seen.stations[At.index].kind == StationKind::Stove && At.slot >= 0 && At.slot < static_cast<int>(Seen.stations[At.index].slots.size()))
		{
			const SlotView& Work = Seen.stations[At.index].slots[At.slot];
			if (Work.state != SlotState::Empty) { Send(Act::SetHeat, At.index, At.slot, static_cast<float>(std::max(1, std::min(3, Work.heat + Turn)))); }
		}
	}

	std::string Chef::WorkAction() const
	{
		if (game.IsActive() && gameStation >= 0)
		{
			switch (game.kind)
			{
			case SkillKind::Rhythm: return "Chop";
			case SkillKind::Circle: return "Grind";
			case SkillKind::Press: return "Knead";
			case SkillKind::Pour: return "Pour";
			case SkillKind::Stop: return "Stir";
			case SkillKind::Plating: return "Plate";
			default: break;
			}
		}
		if (panel == HudPanel::Order) { return "Write"; }
		if (!holdAction.empty()) { return holdAction; }
		return actionTime > 0.f ? shortAction : std::string();
	}

	// ---------------------------------------------------------------- What is on the screen

	/** What sets this plate apart, so two bowls of the same soup can be told from each other. */
	std::string Chef::PlateMarks(const PlateView& Plate) const
	{
		const ItemDef& Def = data.items[Plate.item];
		if (Def.kind != ItemKind::Dish) { return std::string(); }
		std::string Out;
		const auto Note = [&Out](const std::string& Text) { Out += (Out.empty() ? "" : ", ") + Text; };
		const DishDef& Dish = data.dishes[Def.def];
		if (Plate.salt < Dish.salt) { Note("light salt"); }
		if (!Plate.bOil) { Note("no oil"); }
		if (Plate.bCheese) { Note("cheese"); }
		if (Plate.garnish >= 2)
		{
			std::string Leaf = data.items[Dish.garnish].name;
			Leaf[0] = static_cast<char>(std::tolower(static_cast<unsigned char>(Leaf[0])));
			Note("extra " + Leaf);
		}
		return Out;
	}

	/** The stations a dish goes through, in order: Cutting board > Stove > Plating counter. */
	std::string Chef::StepsText(int Item) const
	{
		const ItemDef& Def = data.items[Item];
		std::vector<StationKind> Path(1, Def.kind == ItemKind::Dish ? StationKind::Plating : StationKind::Bar);
		std::vector<int> Queue;
		for (const Need& Entry : Def.kind == ItemKind::Dish ? data.dishes[Def.def].inputs : data.drinks[Def.def].inputs) { Queue.push_back(Entry.item); }
		for (size_t Index = 0; Index < Queue.size() && Index < 60; ++Index)
		{
			const int Step = data.OpFor(Queue[Index]);
			if (Step < 0) { continue; }
			Path.push_back(data.ops[Step].station);
			for (const Need& Entry : data.ops[Step].inputs) { Queue.push_back(Entry.item); }
		}
		// The walk went backwards from the plate. Each station is named once, where it is needed first.
		std::string Out;
		std::vector<StationKind> Named;
		for (size_t Index = Path.size(); Index-- > 0;)
		{
			if (std::find(Named.begin(), Named.end(), Path[Index]) != Named.end()) { continue; }
			Named.push_back(Path[Index]);
			Out += (Out.empty() ? "" : ", then ") + std::string(StationNames[static_cast<int>(Path[Index])]);
		}
		return Out;
	}

	/** Which dishes and drinks on today's board a part goes into. */
	std::string Chef::UseText(const View& Seen, int Part) const
	{
		std::string Out;
		int More = 0;
		for (const MenuView& Entry : Seen.menu)
		{
			if (!Entry.bOn) { continue; }
			std::vector<int> Queue(1, Entry.item);
			bool bUses = false;
			for (size_t Index = 0; Index < Queue.size() && Index < 60 && !bUses; ++Index)
			{
				const ItemDef& Def = data.items[Queue[Index]];
				const int Step = data.OpFor(Queue[Index]);
				const std::vector<Need>* Needs = Def.kind == ItemKind::Dish ? &data.dishes[Def.def].inputs : (Def.kind == ItemKind::Drink ? &data.drinks[Def.def].inputs : (Step >= 0 ? &data.ops[Step].inputs : nullptr));
				if (!Needs) { continue; }
				for (const Need& Other : *Needs) { bUses = bUses || Other.item == Part; Queue.push_back(Other.item); }
			}
			if (!bUses) { continue; }
			if (Out.empty()) { Out = "For " + data.items[Entry.item].name; }
			else { ++More; }
		}
		return More > 0 ? Out + " and " + std::to_string(More) + " more" : Out;
	}

	std::string Chef::NeedsText(const View& Seen, const std::vector<Need>& Needs, bool bReady) const
	{
		std::string Text;
		for (const Need& Entry : Needs)
		{
			const ItemDef& Def = data.items[Entry.item];
			if (bReady)
			{
				if (Def.kind != ItemKind::Basic) { Text += (Text.empty() ? "" : ", ") + std::to_string(Entry.count) + " " + Def.name; }
				continue;
			}
			const int Missing = Entry.count - Seen.CountOf(data, Entry.item);
			if (Missing <= 0) { continue; }
			const int Step = data.OpFor(Entry.item);
			// Say where to go, so nobody has to remember the recipe tree.
			Text += (Text.empty() ? "Needs " : ", ") + std::to_string(Missing) + " " + Def.name + (Step >= 0 ? std::string(" (") + StationNames[static_cast<int>(data.ops[Step].station)] + ")" : "");
		}
		return Text;
	}

	void Chef::Compose(const View& Seen, const Focus& At, const Eyes& See, HudView& Out) const
	{
		Out = HudView();
		Out.bOpen = Seen.bOpen;
		Out.bEvening = Seen.bEvening;
		Out.bLastOrders = Seen.bLastOrders;
		Out.clock = Seen.clock;
		Out.rating = Seen.rating;
		Out.day = Seen.day;
		Out.streak = Seen.streak;
		Out.cleanPlates = Seen.cleanPlates;
		Out.dirtyPlates = Seen.dirtyPlates;
		Out.toast = toast;
		Out.toastAge = toastAge;
		if (!data.dayEvents.empty()) { Out.event = data.dayEvents[Seen.dayEvent].name; Out.eventNote = data.dayEvents[Seen.dayEvent].desc; }

		const auto LineOf = [&](const Line& Entry)
		{
			HudLine Row;
			Row.name = data.items[Entry.item].name;
			if (Entry.request >= 0) { Row.request = data.requests[Entry.request].say; }
			Row.bServed = Entry.bServed;
			Row.bDrink = Entry.bDrink;
			Row.bGone = Entry.bGone;
			return Row;
		};

		// Tickets, oldest first
		std::vector<const PartyView*> Waiting;
		for (const PartyView& Who : Seen.parties) { if (Who.state == PartyState::Waiting) { Waiting.push_back(&Who); } }
		std::stable_sort(Waiting.begin(), Waiting.end(), [](const PartyView* A, const PartyView* B)
		{
			// Ticket numbers start again after 99.
			const int Gap = A->ticket - B->ticket;
			return std::abs(Gap) > 50 ? Gap > 0 : Gap < 0;
		});
		for (const PartyView* Who : Waiting)
		{
			HudTicket Ticket;
			Ticket.number = Who->ticket;
			Ticket.table = Who->table + 1;
			Ticket.patience = Who->patience;
			Ticket.bGolden = Who->bGolden;
			Ticket.bDessert = Who->bDessert;
			Ticket.guest = GuestName(data, *Who);
			for (const Line& Entry : Who->lines) { if (!Who->bDessert || !Entry.bServed) { Ticket.lines.push_back(LineOf(Entry)); } }
			Out.tickets.push_back(Ticket);
		}

		const View::Plan Where = Seen.Destinations(data);
		const std::vector<PlateView>& Mine = Seen.Hands(player);
		for (size_t Index = 0; Index < Mine.size(); ++Index)
		{
			HudTag Tag;
			const int Table = Where.hands[static_cast<size_t>(player)][Index];
			Tag.text = data.items[Mine[Index].item].name + (Table >= 0 ? " > " + std::to_string(Table + 1) : "");
			Tag.marks = PlateMarks(Mine[Index]);
			Out.hands.push_back(Tag);
		}

		// Pans and trays
		for (size_t Station = 0; Station < Seen.stations.size(); ++Station)
		{
			const StationView& Inst = Seen.stations[Station];
			if (!IsHot(Inst.kind)) { continue; }
			for (size_t Index = 0; Index < Inst.slots.size(); ++Index)
			{
				const SlotView& Work = Inst.slots[Index];
				if (Work.op < 0 && Work.state != SlotState::Fire) { continue; }
				if (Work.state == SlotState::Empty || Work.state == SlotState::Resting) { continue; }
				const OpDef* Step = Work.op >= 0 ? &data.ops[Work.op] : nullptr;
				HudGauge Gauge;
				Gauge.bFire = Work.state == SlotState::Fire;
				Gauge.bBurnt = Work.state == SlotState::Burnt;
				const bool bUrgent = Gauge.bFire || Gauge.bBurnt || (Step && Work.time > Step->time + Work.perfect * .5f);
				if (!See.Pan(static_cast<int>(Station), static_cast<int>(Index), bUrgent, Gauge.x, Gauge.y)) { continue; }
				Gauge.bFocus = At.kind == FocusKind::Station && At.index == static_cast<int>(Station) && At.slot == static_cast<int>(Index);
				if (Step)
				{
					const float Whole = std::max(1.f, Step->time + Work.perfect + Work.burn);
					Gauge.name = Step->name;
					Gauge.now = Work.time / Whole;
					Gauge.ready = Step->time / Whole;
					Gauge.burn = (Step->time + Work.perfect) / Whole;
					const int Cue = DueCue(Work);
					if (Cue >= 0) { Gauge.cue = Step->cues[Cue].act; }
					if (Inst.kind == StationKind::Stove)
					{
						Gauge.heat = Work.heat;
						Gauge.wantedHeat = Step->heat;
						Gauge.bWrong = Work.heat != Step->heat;
						Gauge.advice = std::string(Gauge.bWrong ? "Wants " : "On ") + HeatNames[Step->heat] + " heat";
					}
					else
					{
						Gauge.bWrong = Inst.temp < Step->tempLow || Inst.temp > Step->tempHigh;
						Gauge.advice = std::to_string(static_cast<int>(Inst.temp / 10.f) * 10) + " C" + (Inst.temp < Step->tempLow ? ", add a log" : (Inst.temp > Step->tempHigh ? ", too hot" : ""));
						Gauge.temp = Inst.temp / data.cfg.ovenMax; Gauge.tempLow = Step->tempLow / data.cfg.ovenMax; Gauge.tempHigh = Step->tempHigh / data.cfg.ovenMax;
					}
				}
				Out.gauges.push_back(Gauge);
			}
		}

		// Guests
		for (const PartyView& Who : Seen.parties)
		{
			HudBubble Bubble;
			float Near = 1.f;
			if (!See.Guests(Who.id, Bubble.x, Bubble.y, Near)) { continue; }
			Bubble.alpha = Near;
			Bubble.patience = Who.patience;
			Bubble.bGolden = Who.bGolden;
			Bubble.hearts = Who.regular >= 0 ? Who.hearts : -1;
			Bubble.text = Who.thought;
			Bubble.table = Who.table + 1;
			switch (Who.state)
			{
			case PartyState::Queueing: Bubble.kind = BubbleKind::Queue; break;
			case PartyState::ReadyToOrder: Bubble.kind = BubbleKind::Order; break;
			case PartyState::Waiting: Bubble.kind = BubbleKind::Wait; Bubble.bWanted = CarriesFor(Seen, Who); break;
			case PartyState::Eating: Bubble.kind = BubbleKind::Eat; break;
			case PartyState::WantsBill: Bubble.kind = BubbleKind::Bill; break;
			case PartyState::StormedOut: Bubble.kind = BubbleKind::Angry; Bubble.table = 0; break;
			default: Bubble.kind = Who.thought.empty() ? BubbleKind::None : BubbleKind::Talk; Bubble.table = 0; Bubble.hearts = -1; break;
			}
			// A table that is about to leave stays visible from across the room.
			if (Who.patience < .3f && Who.drain > 0.f) { Bubble.alpha = std::max(Bubble.alpha, .8f); }
			if (Bubble.kind != BubbleKind::None) { Out.bubbles.push_back(Bubble); }
		}

		// Where plates go
		for (size_t Index = 0; Index < Seen.pass.size(); ++Index)
		{
			HudTag Tag;
			if (!See.PassPlate(static_cast<int>(Index), Tag.x, Tag.y)) { continue; }
			Tag.text = data.items[Seen.pass[Index].item].name + (Where.pass[Index] >= 0 ? " > " + std::to_string(Where.pass[Index] + 1) : "");
			Tag.marks = PlateMarks(Seen.pass[Index]);
			Tag.bStrong = At.kind == FocusKind::Pass && At.slot == static_cast<int>(Index);
			Out.tags.push_back(Tag);
		}
		for (size_t Mate = 0; Mate < Seen.hands.size(); ++Mate)
		{
			if (static_cast<int>(Mate) == player || Seen.hands[Mate].empty()) { continue; }
			HudTag Tag;
			if (!See.Mate(static_cast<int>(Mate), Tag.x, Tag.y)) { continue; }
			for (const int Table : Where.hands[Mate])
			{
				if (Table >= 0) { Tag.text += (Tag.text.empty() ? "Table " : ", ") + std::to_string(Table + 1); }
			}
			if (!Tag.text.empty()) { Out.tags.push_back(Tag); }
		}

		Out.selected = selected;
		if (game.IsActive())
		{
			Out.game = &game;
			switch (game.kind)
			{
			case SkillKind::Rhythm: Out.keys = { { "Click", "Cut" } }; break;
			case SkillKind::Press: Out.keys = { { "Click", "Press" } }; break;
			case SkillKind::Circle: Out.keys = { { "Mouse", "Circle" } }; break;
			case SkillKind::Pour: Out.keys = { { "Hold click", "Pour" } }; break;
			case SkillKind::Stop: Out.keys = { { "Click", "Stop now" } }; break;
			default:
				if (game.done < game.total) { Out.keys = { { "Click", "Place" } }; }
				else { Out.keys = { { "E", "Send it to the pass" } }; }
				break;
			}
			Out.keys.push_back({ "Right click", "Walk away" });
			return;
		}

		Out.panel = panel;
		if (panel == HudPanel::None)
		{
			const Offer Here = MakeOffer(Seen, At);
			Out.promptTitle = Here.title;
			Out.promptNote = Here.note;
			Out.keys = Here.keys;
			if (held > 0.f && Here.holdSeconds > 0.f) { Out.hold = held / Here.holdSeconds; }
			return;
		}
		if (panel == HudPanel::Report)
		{
			Out.report = Seen.report;
			if (Seen.report.bestItem >= 0) { Out.bestDish = data.items[Seen.report.bestItem].name; }
			Out.keys = { { "E", "Good night" } };
			return;
		}
		if (panel == HudPanel::Menu)
		{
			Out.dishLimit = Seen.dishLimit;
			Out.drinkLimit = Seen.drinkLimit;
			for (const MenuView& Entry : Seen.menu)
			{
				const ItemDef& Def = data.items[Entry.item];
				const bool bDish = Def.kind == ItemKind::Dish;
				HudMenuRow Row;
				Row.name = Def.name;
				Row.italian = bDish ? data.dishes[Def.def].italian : data.drinks[Def.def].italian;
				Row.price = Entry.price;
				Row.portions = Entry.portions;
				Row.mastery = Entry.mastery;
				Row.unlockAt = static_cast<int>(data.cfg.reputationTiers[static_cast<size_t>(Def.tier - 1)]);
				Row.bOn = Entry.bOn;
				Row.bSpecial = bDish && Seen.special == Def.def;
				Row.bLocked = Entry.bLocked;
				(bDish ? Out.dishes : Out.drinks).push_back(Row);
			}
			if (selected >= 0 && selected < static_cast<int>(Seen.menu.size()))
			{
				const MenuView& Entry = Seen.menu[static_cast<size_t>(selected)];
				const ItemDef& Def = data.items[Entry.item];
				Out.detailTitle = Def.name;
				Out.detailSteps = StepsText(Entry.item);
				if (Entry.bLocked) { Out.detailMissing = "Opens at " + std::to_string(static_cast<int>(data.cfg.reputationTiers[static_cast<size_t>(Def.tier - 1)])) + " Reputation."; }
				else
				{
					for (const int Item : Seen.Missing(data, Entry.item)) { Out.detailMissing += (Out.detailMissing.empty() ? "Missing: " : ", ") + data.items[Item].name; }
					if (Out.detailMissing.empty()) { Out.detailMissing = Entry.portions > 0 ? "Enough in the pantry for " + Count(Entry.portions, "more.", "more.") : "Everything for it is promised to other orders."; }
				}
			}
			Out.keys = { { "W S", "Choose" }, { "A D", "Column" }, { "E", "On or off" }, { "F", "Today's special" }, { "Right click", "Close" } };
			return;
		}
		if (panel == HudPanel::Order || panel == HudPanel::Terminal)
		{
			const PartyView* Who = Seen.FindParty(panelParty);
			if (!Who) { Out.panel = HudPanel::None; return; }
			if (panel == HudPanel::Order)
			{
				Out.orderTable = Who->table + 1;
				Out.orderGuest = GuestName(data, *Who);
				for (const Line& Entry : Who->lines) { Out.orderLines.push_back(LineOf(Entry)); }
				for (const int Item : Who->options) { Out.options.push_back(data.items[Item].name + (Seen.special >= 0 && data.items[Item].def == Seen.special ? " (today's special)" : "")); }
				if (Who->state == PartyState::Waiting) { Out.bOrderDone = true; Out.keys.push_back({ "E", "To the kitchen" }); return; }
				if (Who->options.empty()) { Out.keys.push_back({ "E", "Next guest" }); }
				else { Out.keys.push_back({ "1-" + std::to_string(Who->options.size()), "Suggest" }); }
				Out.keys.push_back({ "Right click", "Step away" });
				return;
			}
			for (const Need& Entry : Who->receipt) { Out.receipt.push_back({ data.items[Entry.item].name, Entry.count }); }
			Out.bill = Who->bill;
			Out.bank = Who->bank;
			Out.typed = typed;
			Out.keys = { { "0-9", "Type the total" }, { "Enter", "OK" }, { "Right click", "Cancel" } };
			return;
		}

		// Recipes, or the inside of the pantry
		if (panelStation < 0)
		{
			Out.panelTitle = "Pantry";
			Out.panelNote = Count(static_cast<int>(Seen.mise.size()), "tub", "tubs") + " in use, " + std::to_string(Seen.shelf.size()) + " on the warm shelf.";
			static const char* const Grades[] = { "Plain", "Fine", "Superb" };
			const auto Row = [&](const StockView& Entry, const std::string& About, const std::string& Side)
			{
				HudRecipe Line;
				Line.name = data.items[Entry.item].name;
				Line.needs = About;
				Line.side = Side;
				Line.bReady = true;
				Out.recipes.push_back(Line);
			};
			for (const StockView& Entry : Seen.mise)
			{
				const int Left = data.items[Entry.item].keepDays - Entry.days;
				Row(Entry, "Prep tub, " + Count(Entry.level, "star", "stars") + (Left <= 0 ? ". Use it today." : ". Keeps " + Count(Left, "more day.", "more days.")), std::to_string(Entry.count) + " left");
			}
			for (const StockView& Entry : Seen.shelf) { Row(Entry, "Warm shelf, " + Count(Entry.level, "star", "stars"), Count(Entry.count, "portion", "portions")); }
			for (const StockView& Entry : Seen.pantry) { Row(Entry, std::string(Grades[std::max(0, std::min(2, Entry.level))]) + (Entry.days == 0 ? ", fresh today" : ", " + Count(Entry.days, "day old", "days old")), std::to_string(Entry.count)); }
			Out.keys = { { "Wheel", "Look" }, { "F", "Compost it" }, { "Right click", "Close" } };
			return;
		}
		const StationKind Kind = Seen.stations[panelStation].kind;
		const bool bItems = Kind == StationKind::Plating || Kind == StationKind::Bar;
		Out.panelTitle = StationNames[static_cast<int>(Kind)];
		Out.panelNote = Kind == StationKind::Oven ? OvenAdvice(Seen.stations[panelStation].temp, nullptr) : (Kind == StationKind::Plating ? Count(Seen.cleanPlates, "clean plate", "clean plates") + "." : StationNotes[static_cast<int>(Kind)]);
		const std::vector<bool> Wanted = Seen.Wanted(data);
		for (const int Choice : choices)
		{
			const int Item = bItems ? Choice : data.ops[Choice].output;
			const ItemDef& Def = data.items[Item];
			const std::vector<Need>& Needs = !bItems ? data.ops[Choice].inputs : (Def.kind == ItemKind::Dish ? data.dishes[Def.def].inputs : data.drinks[Def.def].inputs);
			HudRecipe Row;
			Row.name = bItems ? Def.name : data.ops[Choice].name;
			Row.bReady = Seen.HasAll(data, Needs);
			Row.needs = NeedsText(Seen, Needs, Row.bReady);
			if (Row.needs.empty()) { Row.needs = "Always at hand"; }
			Row.batch = bItems ? 1 : data.ops[Choice].portions;
			Row.tub = bItems ? 0 : Seen.CountOf(data, Item);
			Row.bWanted = Wanted[Item];
			if (!bItems) { Row.use = Def.kind == ItemKind::Snack ? "For you: " + Def.note : UseText(Seen, Item); }
			if (Kind == StationKind::Oven) { Row.side = std::to_string(static_cast<int>(data.ops[Choice].tempLow)) + " to " + std::to_string(static_cast<int>(data.ops[Choice].tempHigh)) + " C"; }
			Out.recipes.push_back(Row);
		}
		Out.keys = { { "Wheel", "Choose" }, { "E", "Start" }, { "Right click", "Close" } };
	}
}
