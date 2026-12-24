// Guests, orders, serving, bills, ratings, the day and saving.
#include "PrSim.h"

#include "PrJson.h"

#include <algorithm>
#include <cmath>

namespace pr
{
	namespace ServiceDetail
	{
		static float Clamp01(float Value) { return std::max(0.f, std::min(1.f, Value)); }

		static bool HasTag(const std::vector<std::string>& Tags, const std::string& Tag) { return std::find(Tags.begin(), Tags.end(), Tag) != Tags.end(); }

		static int CountShared(const std::vector<std::string>& A, const std::vector<std::string>& B)
		{
			int Count = 0;
			for (const std::string& Tag : A) { if (HasTag(B, Tag)) { ++Count; } }
			return Count;
		}
	}

	using namespace ServiceDetail;

	int Sim::PlateStock() const
	{
		const int Tables = static_cast<int>(std::count_if(tables.begin(), tables.end(), [](const Table& Entry) { return Entry.bUnlocked; }));
		return std::max(data.cfg.plates, data.cfg.platesPerTable * Tables) + static_cast<int>(host.Add("Dining.PlateStock", -1));
	}

	int Sim::AddTable(int Seats, bool bUnlocked)
	{
		Table Entry;
		Entry.seats = Seats;
		Entry.bUnlocked = bUnlocked;
		tables.push_back(Entry);
		return static_cast<int>(tables.size()) - 1;
	}

	const Party* Sim::FindParty(int Id) const
	{
		for (const Party& Who : parties) { if (Who.id == Id) { return &Who; } }
		return nullptr;
	}

	Party* Sim::Find(int Id)
	{
		for (Party& Who : parties) { if (Who.id == Id) { return &Who; } }
		return nullptr;
	}

	int Sim::StarsFor(float Quality) { return Quality >= 88.f ? 5 : (Quality >= 73.f ? 4 : (Quality >= 56.f ? 3 : (Quality >= 40.f ? 2 : 1))); }

	float Sim::Rating() const
	{
		if (recentStars.empty()) { return 3.f; }
		float Sum = 0.f;
		for (const float Entry : recentStars) { Sum += Entry; }
		return Sum / static_cast<float>(recentStars.size());
	}

	/** 1 to 5: how pleasant the room is right now. */
	float Sim::RoomScore() const
	{
		float Score = 5.f;
		for (const Table& Entry : tables)
		{
			if (!Entry.bUnlocked) { continue; }
			if (Entry.dirty > 0) { Score -= data.cfg.dirtyRoom; }
			if (Entry.bSpill) { Score -= 1.f; }
		}
		for (const StationInst& Inst : stations) { for (const Slot& Work : Inst.slots) { if (Work.state == SlotState::Fire) { Score -= 2.f; } } }
		return std::max(1.f, Score);
	}

	float Sim::TeamShare() const
	{
		const std::vector<float>& Shares = data.cfg.teamShare;
		return Shares.empty() ? 1.f : Shares[std::min(Shares.size(), static_cast<size_t>(players)) - 1];
	}

	int Sim::BankPart(int Bill) const
	{
		return std::max(1, static_cast<int>(std::lround(static_cast<float>(Bill) * TeamShare())));
	}

	void Sim::AddReputation(int Amount)
	{
		if (Amount > 0) { Amount = static_cast<int>(std::lround(static_cast<float>(Amount) * host.Mult("Dining.ReputationGain", -1) * TeamShare())); }
		if (Amount == 0) { return; }
		today.reputation += Amount;
		Raise("Restaurant.Reputation", -1, static_cast<float>(Amount));
	}

	// ---------------------------------------------------------------- Day

	int Sim::RollEvent()
	{
		int Total = 0;
		for (const DayEventDef& Def : data.dayEvents) { if (Def.minTier <= Tier()) { Total += Def.weight; } }
		if (Total <= 0) { return 0; }
		int Roll = rng.Range(1, Total);
		for (size_t Index = 0; Index < data.dayEvents.size(); ++Index)
		{
			if (data.dayEvents[Index].minTier > Tier()) { continue; }
			Roll -= data.dayEvents[Index].weight;
			if (Roll <= 0) { return static_cast<int>(Index); }
		}
		return 0;
	}

	bool Sim::Open(std::string& Why)
	{
		if (bOpen) { return false; }
		if (bEvening) { Why = "The day is over. The trattoria opens again tomorrow."; return false; }
		if (static_cast<int>(menu.size()) < data.cfg.menuMin) { Why = "Put at least " + std::to_string(data.cfg.menuMin) + " dishes on the board first."; return false; }
		const std::vector<int> Ready = Portions(menu, 1);
		if (std::find(Ready.begin(), Ready.end(), 1) == Ready.end()) { Why = "The pantry can't make anything on the board yet."; return false; }

		int InUse = dirtyPlates;
		for (const Plate& Entry : pass) { if (data.items[Entry.item].kind == ItemKind::Dish) { ++InUse; } }
		for (const std::vector<Plate>& Carried : hands) { for (const Plate& Entry : Carried) { if (data.items[Entry.item].kind == ItemKind::Dish) { ++InUse; } } }
		cleanPlates = std::max(0, PlateStock() - InUse);

		bOpen = true;
		clock = data.cfg.open;
		nextArrival = 3.f;
		today = Report();
		today.day = day;
		today.soldByItem.assign(data.items.size(), 0);
		bCriticDue = !data.dayEvents.empty() && data.dayEvents[dayEvent].bCritic;
		streak = 0;
		bStreakSaved = false;
		Raise("Restaurant.Opened");
		return true;
	}

	bool Sim::IsServiceOver() const { return bOpen && clock >= data.cfg.lastOrders && parties.empty(); }

	/** Clears the shelf, ages the stock and turns the page of the calendar. */
	void Sim::Overnight()
	{
		for (const Tub& Entry : shelf) { today.compost += Entry.count; }
		shelf.clear();
		for (Batch& Entry : pantry) { ++Entry.age; }
		for (size_t Index = mise.size(); Index-- > 0;)
		{
			Tub& Entry = mise[Index];
			++Entry.age;
			const int Keep = data.items[Entry.item].keepDays;
			if (Entry.age > Keep) { Entry.quality -= 25.f; }
			if (Entry.age > Keep + 1) { today.compost += Entry.count; mise.erase(mise.begin() + static_cast<long>(Index)); }
		}

		++day;
		dayEvent = nextEvent;
		nextEvent = RollEvent();
		clock = data.cfg.open - 1.f;
	}

	void Sim::SkipDay()
	{
		if (bOpen) { return; }
		Overnight();
	}

	void Sim::Welcome()
	{
		for (const Need& Entry : data.cfg.starter) { Deposit(Entry.item, 1, Entry.count); }
	}

	bool Sim::EndDay()
	{
		if (!bOpen || !parties.empty()) { return false; }
		bOpen = false;
		bServed = true;

		if (RoomScore() >= 4.9f && today.guests > 0) { AddReputation(5); }
		int Best = 0;
		for (size_t Item = 0; Item < today.soldByItem.size(); ++Item)
		{
			if (data.items[Item].kind == ItemKind::Dish && today.soldByItem[Item] > Best) { Best = today.soldByItem[Item]; today.bestItem = static_cast<int>(Item); }
		}

		// Unserved plates go to the compost and the plates come back dirty.
		for (const Plate& Entry : pass) { ++today.compost; if (data.items[Entry.item].kind == ItemKind::Dish) { ++dirtyPlates; } }
		pass.clear();
		for (std::vector<Plate>& Carried : hands)
		{
			for (const Plate& Entry : Carried) { ++today.compost; if (data.items[Entry.item].kind == ItemKind::Dish) { ++dirtyPlates; } }
			Carried.clear();
		}
		Overnight();
		if (!data.dayEvents.empty()) { today.tomorrow = data.dayEvents[dayEvent].name + ". " + data.dayEvents[dayEvent].desc; }
		lastReport = today;
		Raise("Restaurant.DayEnded", -1, lastReport.Stars());
		return true;
	}

	void Sim::Tick(float Seconds)
	{
		if (Seconds <= 0.f) { return; }
		TickStations(Seconds);
		if (!bOpen) { return; }
		clock = std::min(24.f, clock + Seconds / data.cfg.hourSeconds);
		TickArrivals(Seconds);
		TickGuests(Seconds);
		TickHelper(Seconds);
	}

	// ---------------------------------------------------------------- Arrivals

	void Sim::TickArrivals(float Seconds)
	{
		if (clock >= data.cfg.lastOrders) { return; }
		nextArrival -= Seconds;
		if (nextArrival > 0.f) { return; }

		const DayEventDef& Event = data.dayEvents[dayEvent];
		const bool bRush = (clock >= data.cfg.lunch[0] && clock < data.cfg.lunch[1]) || (clock >= data.cfg.dinner[0] && clock < data.cfg.dinner[1]);
		const size_t Crew = std::min(data.cfg.playerScale.size(), static_cast<size_t>(players)) - 1;
		int Seats = 0;
		for (const Table& Entry : tables) { if (Entry.bUnlocked) { ++Seats; } }
		const float Size = std::pow(static_cast<float>(std::max(2, Seats)) / 2.f, .35f);
		const float Pull = (.6f + .13f * Rating()) * Event.guests * (bRush ? 1.5f : .8f) * data.cfg.playerScale[Crew] * Size * host.Mult("Dining.GuestRate", -1);
		nextArrival = std::max(data.cfg.arrivalMin, data.cfg.baseArrival / std::max(.1f, Pull)) * (.75f + .5f * rng.Unit());

		int Outside = 0;
		for (const Party& Who : parties) { if (Who.table < 0 && Who.state != PartyState::StormedOut && Who.state != PartyState::Leaving) { ++Outside; } }
		// A small place only has a short queue, so nobody waits for a table that can't come.
		if (Outside >= std::min(data.cfg.maxQueue, 1 + Seats / 3)) { return; }
		// People look through the window first: a room full of waiting tables turns them away before they cost a bad review.
		int Unserved = 0;
		for (const Party& Who : parties) { if (Who.state == PartyState::Waiting || Who.state == PartyState::ReadyToOrder) { ++Unserved; } }
		if (Unserved >= data.cfg.busyBase + data.cfg.busyPerPlayer * players) { return; }

		if (bCriticDue && clock >= data.cfg.dinner[0])
		{
			const int Critic = data.Guest("Critic");
			if (Critic >= 0) { bCriticDue = false; SpawnParty(Critic, 1, false); return; }
		}

		// A regular who hasn't come today, now and then.
		if (rng.Unit() < .22f)
		{
			std::vector<int> Known;
			for (size_t Index = 0; Index < data.regulars.size(); ++Index)
			{
				const RegularDef& Def = data.regulars[Index];
				if (Def.day > day || data.guests[Def.guest].minTier > Tier() || data.guests[Def.guest].weight <= 0) { continue; }
				// Each of them comes about every other day.
				if ((static_cast<int>(Index) + day) % 2 != 0) { continue; }
				bool bHere = false;
				for (const Party& Who : parties) { bHere = bHere || Who.regular == static_cast<int>(Index); }
				if (!bHere) { Known.push_back(static_cast<int>(Index)); }
			}
			if (!Known.empty())
			{
				const int Pick = Known[static_cast<size_t>(rng.Range(0, static_cast<int>(Known.size()) - 1))];
				const GuestDef& Type = data.guests[data.regulars[Pick].guest];
				SpawnParty(data.regulars[Pick].guest, Type.partyMin, false, Pick);
				return;
			}
		}

		int Total = 0;
		for (const GuestDef& Def : data.guests) { if (Def.minTier <= Tier()) { Total += Def.weight; } }
		int Roll = rng.Range(1, std::max(1, Total));
		int Type = 0;
		for (size_t Index = 0; Index < data.guests.size(); ++Index)
		{
			if (data.guests[Index].minTier > Tier()) { continue; }
			Roll -= data.guests[Index].weight;
			if (Roll <= 0) { Type = static_cast<int>(Index); break; }
		}
		const GuestDef& Def = data.guests[Type];
		const float GoldenChance = std::max(0.f, host.Add("Dining.GoldenGuestChance", -1));
		const int Extra = static_cast<int>(host.Add("Dining.PartySize", -1));
		SpawnParty(Type, std::min(4 + Extra, rng.Range(Def.partyMin, Def.partyMax + (Def.partyMax > 2 ? Extra : 0)) + (Def.partyMax > 1 ? Event.party : 0)), rng.Unit() < GoldenChance);
	}

	int Sim::SpawnParty(int Type, int Size, bool bGolden, int Regular)
	{
		if (!bOpen || Type < 0 || Type >= static_cast<int>(data.guests.size())) { return -1; }
		// Never invite a group no table could ever seat.
		int Largest = 0;
		for (const Table& Entry : tables) { if (Entry.bUnlocked) { Largest = std::max(Largest, Entry.seats); } }
		if (Largest <= 0) { return -1; }
		Party Who;
		Who.id = nextParty++;
		Who.type = Type;
		Who.regular = Regular;
		Who.bGolden = bGolden;
		Who.guests.resize(static_cast<size_t>(std::max(1, std::min(Size, Largest))));
		parties.push_back(Who);
		Raise("Restaurant.PartyArrived", -1, 0.f, Who.id);
		return Who.id;
	}

	void Sim::Enter(Party& Who, PartyState State)
	{
		Who.state = State;
		Who.time = 0.f;
		if (State != PartyState::Leaving && State != PartyState::StormedOut) { Who.thought.clear(); }
		if (State == PartyState::Queueing || State == PartyState::Reading || State == PartyState::ReadyToOrder || State == PartyState::Waiting || State == PartyState::WantsBill) { Who.patience = 1.f; }
	}

	void Sim::NotifyArrived(int PartyId)
	{
		Party* Who = Find(PartyId);
		if (!Who) { return; }
		if (Who->state == PartyState::Arriving) { Enter(*Who, PartyState::Queueing); }
		else if (Who->state == PartyState::ToTable) { Enter(*Who, PartyState::Reading); }
	}

	void Sim::NotifyGone(int PartyId)
	{
		for (size_t Index = 0; Index < parties.size(); ++Index)
		{
			const Party& Who = parties[Index];
			if (Who.id == PartyId && (Who.state == PartyState::Leaving || Who.state == PartyState::StormedOut)) { parties.erase(parties.begin() + static_cast<long>(Index)); return; }
		}
	}

	bool Sim::Seat(int PartyId, int TableIndex, int Player, std::string& Why)
	{
		Party* Who = Find(PartyId);
		if (!Who || Who->state != PartyState::Queueing) { return false; }
		const int Size = static_cast<int>(Who->guests.size());
		if (TableIndex < 0)
		{
			// The smallest table that fits.
			for (size_t Index = 0; Index < tables.size(); ++Index)
			{
				const Table& Entry = tables[Index];
				if (!Entry.bUnlocked || Entry.party >= 0 || Entry.dirty > 0 || Entry.bSpill || Entry.seats < Size) { continue; }
				if (TableIndex < 0 || Entry.seats < tables[TableIndex].seats) { TableIndex = static_cast<int>(Index); }
			}
			if (TableIndex < 0) { Why = "No clean table is free."; return false; }
		}
		if (TableIndex >= static_cast<int>(tables.size())) { return false; }
		Table& Spot = tables[TableIndex];
		if (!Spot.bUnlocked || Spot.party >= 0) { Why = "That table is taken."; return false; }
		if (Spot.dirty > 0 || Spot.bSpill) { Why = "Clean that table first."; return false; }
		if (Spot.seats < Size) { Why = "That table is too small for this group."; return false; }
		Spot.party = PartyId;
		Who->table = TableIndex;
		// The time they waited outside still counts.
		Who->patienceSum += Who->patience;
		Who->patienceSamples += 1.f;
		Enter(*Who, PartyState::ToTable);
		if (Player >= 0) { Who->patienceSum += .15f; }
		Raise("Dining.Seated", Player, 0.f, PartyId);
		return true;
	}

	// ---------------------------------------------------------------- Choosing and ordering

	int SaltFor(const DishDef& Dish, const RequestDef* Wish)
	{
		return Wish && Wish->check == "salt" ? std::max(0, Dish.salt + Wish->value) : Dish.salt;
	}

	bool MeetsWish(const Data& D, const Line& Entry, const PlateLook& Seen)
	{
		if (Entry.request < 0) { return true; }
		const RequestDef& Ask = D.requests[Entry.request];
		if (Ask.check == "garnish") { return Seen.garnish >= Ask.value; }
		if (Ask.check == "salt") { return D.items[Entry.item].kind != ItemKind::Dish || Seen.salt <= SaltFor(D.dishes[D.items[Entry.item].def], &Ask); }
		if (Ask.check == "oil") { return !Seen.bOil; }
		if (Ask.check == "cheese") { return Seen.bCheese; }
		return true;
	}

	int Sim::PickDish(const Party& Who, const Stock& Left, bool bDessert)
	{
		const GuestDef& Type = data.guests[Who.type];
		const DayEventDef& Event = data.dayEvents[dayEvent];
		std::vector<float> Weights;
		float Total = 0.f;
		for (size_t Index = 0; Index < menu.size(); ++Index)
		{
			const DishDef& Dish = data.dishes[data.items[menu[Index]].def];
			float Weight = 0.f;
			Stock Try = Left;
			if (Dish.IsDessert() == bDessert && MakeOne(Try, menu[Index], 0))
			{
				Weight = Dish.course == "starter" ? .8f : 1.2f;
				Weight *= 1.f + .7f * static_cast<float>(CountShared(Dish.tags, Type.likes)) + .9f * static_cast<float>(CountShared(Dish.tags, Event.want));
				if (CountShared(Dish.tags, Type.dislikes) > 0) { Weight *= .25f; }
				if (Type.id == "Foodie" || Type.id == "Critic") { Weight *= static_cast<float>(Dish.price) / 15.f; }
				if (special == data.items[menu[Index]].def) { Weight *= data.cfg.specialDemand; }
				if (Who.regular >= 0 && data.regulars[Who.regular].dish == data.items[menu[Index]].def) { Weight *= 12.f; }
			}
			Weights.push_back(Weight);
			Total += Weight;
		}
		if (Total <= 0.f) { return -1; }
		float Roll = rng.Unit() * Total;
		for (size_t Index = 0; Index < Weights.size(); ++Index)
		{
			if (Weights[Index] <= 0.f) { continue; }
			Roll -= Weights[Index];
			if (Roll <= 0.f) { return menu[Index]; }
		}
		return -1;
	}

	int Sim::PickDrink(const Party& Who, const Stock& Left)
	{
		const GuestDef& Type = data.guests[Who.type];
		const DayEventDef& Event = data.dayEvents[dayEvent];
		std::vector<float> Weights;
		// Some guests are happy without a drink.
		float Total = .5f;
		for (size_t Index = 0; Index < drinkMenu.size(); ++Index)
		{
			const DrinkDef& Drink = data.drinks[data.items[drinkMenu[Index]].def];
			Stock Try = Left;
			float Weight = MakeOne(Try, drinkMenu[Index], 0) ? 1.f : 0.f;
			Weight *= 1.f + .7f * static_cast<float>(CountShared(Drink.tags, Type.likes)) + .9f * static_cast<float>(CountShared(Drink.tags, Event.want));
			if (CountShared(Drink.tags, Type.dislikes) > 0) { Weight *= .1f; }
			if (Who.regular >= 0 && data.regulars[Who.regular].drink == data.items[drinkMenu[Index]].def) { Weight *= 10.f; }
			Weights.push_back(Weight);
			Total += Weight;
		}
		float Roll = rng.Unit() * Total;
		for (size_t Index = 0; Index < Weights.size(); ++Index)
		{
			if (Weights[Index] <= 0.f) { continue; }
			Roll -= Weights[Index];
			if (Roll <= 0.f) { return drinkMenu[Index]; }
		}
		return -1;
	}

	/** Guests read the board, so they only ask for what the kitchen can still make. One stock serves the whole room: the last
	 *  tomato can't be promised as soup to one guest and as salad to the next. */
	void Sim::ChooseOrders(Party& Who)
	{
		Stock Left = OpenStock();
		for (GuestSeat& Seated : Who.guests)
		{
			Seated.dish = PickDish(Who, Left, false);
			if (Seated.dish >= 0) { Reserve(Left, Seated.dish); }
			Seated.drink = PickDrink(Who, Left);
			if (Seated.drink >= 0) { Reserve(Left, Seated.drink); }
			if (Seated.dish < 0) { continue; }
			const DishDef& Dish = data.dishes[data.items[Seated.dish].def];
			if (!Dish.requests.empty() && rng.Unit() < (Tier() >= 2 ? .3f : .18f))
			{
				Seated.request = Dish.requests[static_cast<size_t>(rng.Range(0, static_cast<int>(Dish.requests.size()) - 1))];
			}
			// Undecided guests are a chance to sell the special, never a trap: all three options can be made.
			if (Who.regular < 0 && rng.Unit() < .22f)
			{
				Seated.options.push_back(Seated.dish);
				for (size_t Index = 0; Index < menu.size() && Seated.options.size() < 3; ++Index)
				{
					const DishDef& Other = data.dishes[data.items[menu[Index]].def];
					if (menu[Index] != Seated.dish && !Other.IsDessert() && Reserve(Left, menu[Index])) { Seated.options.push_back(menu[Index]); }
				}
				Seated.bUndecided = Seated.options.size() >= 2;
				if (Seated.bUndecided) { Seated.request = -1; std::sort(Seated.options.begin(), Seated.options.end()); }
			}
		}
	}

	void Sim::WriteLine(Party& Who, int GuestIndex, int Player)
	{
		GuestSeat& Seated = Who.guests[GuestIndex];
		Seated.bOrdered = true;
		if (Seated.drink >= 0) { Line Entry; Entry.guest = GuestIndex; Entry.item = Seated.drink; Entry.bDrink = true; Who.lines.push_back(Entry); }
		if (Seated.dish >= 0) { Line Entry; Entry.guest = GuestIndex; Entry.item = Seated.dish; Entry.request = Seated.request; Who.lines.push_back(Entry); }
		for (const GuestSeat& Other : Who.guests) { if (!Other.bOrdered) { return; } }

		Who.ticket = nextTicket;
		nextTicket = nextTicket % 99 + 1;
		Who.patienceSum += Who.patience;
		Who.patienceSamples += 1.f;
		Raise("Dining.OrderTaken", Player, static_cast<float>(Who.lines.size()), Who.id);
		Enter(Who, PartyState::Waiting);
	}

	int Sim::TakeOrder(int PartyId, int Player)
	{
		Party* Who = Find(PartyId);
		if (!Who || Who->state != PartyState::ReadyToOrder) { return -1; }
		for (size_t Index = 0; Index < Who->guests.size(); ++Index)
		{
			if (Who->guests[Index].bOrdered) { continue; }
			if (!Who->guests[Index].bUndecided) { WriteLine(*Who, static_cast<int>(Index), Player); }
			return static_cast<int>(Index);
		}
		return -1;
	}

	bool Sim::Suggest(int PartyId, int Option, int Player)
	{
		Party* Who = Find(PartyId);
		if (!Who || Who->state != PartyState::ReadyToOrder) { return false; }
		for (size_t Index = 0; Index < Who->guests.size(); ++Index)
		{
			GuestSeat& Seated = Who->guests[Index];
			if (Seated.bOrdered) { continue; }
			if (!Seated.bUndecided || Option < 0 || Option >= static_cast<int>(Seated.options.size())) { return false; }
			Seated.dish = Seated.options[Option];
			Seated.bUndecided = false;
			const DishDef& Dish = data.dishes[data.items[Seated.dish].def];
			const GuestDef& Type = data.guests[Who->type];
			const int Fit = CountShared(Dish.tags, Type.likes) - 2 * CountShared(Dish.tags, Type.dislikes);
			Who->thought = Fit > 0 ? "That sounds perfect!" : (Fit < 0 ? "Hm. If you say so." : "All right, I'll try it.");
			if (Fit > 0) { Who->patienceSum += .5f; Who->patienceSamples += .4f; }
			WriteLine(*Who, static_cast<int>(Index), Player);
			return true;
		}
		return false;
	}

	// ---------------------------------------------------------------- Serving

	int Sim::Serve(int PartyId, int Player, std::string& Why)
	{
		Party* Who = Find(PartyId);
		if (!Who) { return 0; }
		std::vector<Plate>& Carried = Hands(Player);
		if (Carried.empty()) { Why = "You aren't carrying anything."; return 0; }
		if (Who->state != PartyState::Waiting) { Why = "They aren't waiting for food."; return 0; }

		int Taken = 0;
		for (size_t Index = 0; Index < Carried.size();)
		{
			const Plate Given = Carried[Index];
			const auto Meets = [&](const Line& Entry) { return MeetsWish(data, Entry, LookOf(Given)); };
			// Give a plate to the guest it was made for: one whose request it meets, or one without a request.
			Line* Match = nullptr;
			int BestFit = -1;
			for (Line& Entry : Who->lines)
			{
				if (Entry.bServed || Entry.item != Given.item) { continue; }
				const int Fit = Entry.request < 0 ? 1 : (Meets(Entry) ? 2 : 0);
				if (Fit > BestFit) { BestFit = Fit; Match = &Entry; }
			}
			if (!Match) { ++Index; continue; }
			Match->bServed = true;
			GuestSeat& Seated = Who->guests[Match->guest];
			Seated.bRequestMet = Seated.bRequestMet && Meets(*Match);
			Seated.had.push_back(Given);
			Carried.erase(Carried.begin() + static_cast<long>(Index));
			++Taken;
			++today.soldByItem[Given.item];
			const bool bDrink = Match->bDrink;
			Who->patience = Clamp01(Who->patience + (bDrink ? data.cfg.drinkMoodGain / static_cast<float>(Who->guests.size()) : .12f));
			Raise(bDrink ? "Dining.DrinkServed" : "Dining.Served", Player, Given.quality, PartyId, Given.item);
			if (Player >= 0) { Who->servers.push_back(Player); }
		}
		if (Taken == 0) { Why = "This table didn't order that."; Who->thought = "That isn't ours."; return 0; }
		AfterServe(*Who);
		return Taken;
	}

	void Sim::AfterServe(Party& Who)
	{
		for (const Line& Entry : Who.lines) { if (!Entry.bServed) { return; } }
		Who.patienceSum += Who.patience * 2.f;
		Who.patienceSamples += 2.f;
		Enter(Who, PartyState::Eating);
	}

	void Sim::CheckLines()
	{
		// Whoever has waited longest gets the last portion.
		std::vector<Party*> Order;
		for (Party& Who : parties) { if (Who.state == PartyState::Waiting) { Order.push_back(&Who); } }
		std::stable_sort(Order.begin(), Order.end(), [](const Party* A, const Party* B) { return A->patience < B->patience; });
		Stock Left = OpenStock(false);
		for (Party* Who : Order) { for (Line& Entry : Who->lines) { Entry.bGone = !Entry.bServed && !Reserve(Left, Entry.item); } }
	}

	bool Sim::OfferElse(int PartyId, int Player, std::string& Why)
	{
		Party* Who = Find(PartyId);
		if (!Who || Who->state != PartyState::Waiting) { return false; }
		CheckLines();
		bool bAny = false;
		std::string Said;
		for (size_t Index = Who->lines.size(); Index-- > 0;)
		{
			Line& Entry = Who->lines[Index];
			if (!Entry.bGone) { continue; }
			GuestSeat& Seated = Who->guests[Entry.guest];
			const bool bDessert = data.items[Entry.item].kind == ItemKind::Dish && data.dishes[data.items[Entry.item].def].IsDessert();
			const Stock Left = OpenStock();
			const int Other = Entry.bDrink ? PickDrink(*Who, Left) : PickDish(*Who, Left, bDessert);
			bAny = true;
			if (Other >= 0)
			{
				(Entry.bDrink ? Seated.drink : (bDessert ? Seated.dessert : Seated.dish)) = Other;
				Entry.item = Other;
				// The new dish comes the way the house makes it.
				Entry.request = -1;
				Entry.bGone = false;
				if (!Entry.bDrink) { Seated.request = -1; }
				Said = "The " + data.items[Other].name + ", then.";
			}
			else
			{
				// Doing without is a disappointment, most of all when it was the meal itself.
				Seated.upset += Entry.bDrink || bDessert ? .3f : 1.f;
				if (!Entry.bDrink && !bDessert) { Seated.request = -1; }
				Who->lines.erase(Who->lines.begin() + static_cast<long>(Index));
				if (Said.empty()) { Said = "Never mind, then."; }
			}
		}
		if (!bAny) { Why = "The kitchen can still make everything they ordered."; return false; }
		Who->patience = Clamp01(Who->patience - .08f);
		Who->thought = Said;
		Raise("Restaurant.OrderChanged", Player, 0.f, PartyId);
		bool bAte = false;
		for (const GuestSeat& Seated : Who->guests) { bAte = bAte || !Seated.had.empty(); }
		if (Who->lines.empty() && !bAte)
		{
			FreeTable(*Who, false);
			Enter(*Who, PartyState::Leaving);
			Who->thought = "Nothing left? Another day, then.";
			Raise("Restaurant.SoldOut", -1, 0.f, PartyId);
			return true;
		}
		AfterServe(*Who);
		return true;
	}

	bool Sim::GiveBread(int PartyId, int Player, std::string& Why)
	{
		Party* Who = Find(PartyId);
		if (!Who || Who->bBread || (Who->state != PartyState::Waiting && Who->state != PartyState::ReadyToOrder && Who->state != PartyState::Reading)) { return false; }
		if (!host.Flag("Dining.BreadBasket", Player)) { Why = "Buy the bread basket first."; return false; }
		const int Bread = data.Item("GrilledBread");
		if (Bread < 0 || CountOf(Bread) <= 0) { Why = "Grill some bread first."; return false; }
		TakeOne(Bread);
		Who->bBread = true;
		Who->patience = Clamp01(Who->patience + .1f);
		return true;
	}

	/** A dessert or coffee on the house: it calms a table that is close to leaving, and earns nothing. */
	bool Sim::GiveTreat(int PartyId, int Player, std::string& Why)
	{
		Party* Who = Find(PartyId);
		if (!Who || Who->state != PartyState::Waiting) { return false; }
		std::vector<Plate>& Carried = Hands(Player);
		for (size_t Index = 0; Index < Carried.size(); ++Index)
		{
			const ItemDef& Def = data.items[Carried[Index].item];
			const bool bCoffee = Def.kind == ItemKind::Drink && data.drinks[Def.def].HasTag("coffee") && host.Flag("Dining.CoffeeOnHouse", Player);
			const bool bSweet = Def.kind == ItemKind::Dish && data.dishes[Def.def].IsDessert() && host.Flag("Dining.DessertCart", Player);
			if (!bCoffee && !bSweet) { continue; }
			if (bSweet) { ++dirtyPlates; }
			Who->patience = Clamp01(Who->patience + (bSweet ? .6f : .4f));
			Who->thought = "On the house? How kind!";
			Carried.erase(Carried.begin() + static_cast<long>(Index));
			return true;
		}
		Why = "Bring a coffee or a dessert to offer.";
		return false;
	}

	void Sim::FinishMeal(Party& Who)
	{
		const GuestDef& Type = data.guests[Who.type];
		// One dessert round, if the food was good and the board has something sweet.
		if (!Who.bDessertRound)
		{
			Who.bDessertRound = true;
			Stock Left = OpenStock();
			const float Wish = Type.id == "Couple" ? 1.f : (Type.id == "Worker" ? 0.f : .35f + .1f * static_cast<float>(CountShared({ "sweet" }, data.dayEvents[dayEvent].want)) * 3.f);
			bool bAny = false;
			for (size_t Index = 0; Index < Who.guests.size(); ++Index)
			{
				GuestSeat& Seated = Who.guests[Index];
				bool bHappy = !Seated.had.empty();
				for (const Plate& Had : Seated.had) { bHappy = bHappy && StarsFor(Had.quality) >= 3; }
				if (!bHappy || rng.Unit() >= Wish) { continue; }
				const int Sweet = PickDish(Who, Left, true);
				if (Sweet < 0) { break; }
				Reserve(Left, Sweet);
				Seated.dessert = Sweet;
				Line Entry;
				Entry.guest = static_cast<int>(Index);
				Entry.item = Sweet;
				Who.lines.push_back(Entry);
				bAny = true;
			}
			if (bAny)
			{
				Enter(Who, PartyState::Waiting);
				Who.thought = "We saved room for dessert!";
				Raise("Restaurant.DessertOrdered", -1, 0.f, Who.id);
				return;
			}
		}
		AskBill(Who);
	}

	void Sim::AskBill(Party& Who)
	{
		const GuestDef& Type = data.guests[Who.type];
		int Total = 0;
		for (GuestSeat& Seated : Who.guests)
		{
			for (const Plate& Had : Seated.had)
			{
				float Value = static_cast<float>(Price(Had.item)) * Type.spend;
				Value *= .8f + .1f * static_cast<float>(StarsFor(Had.quality) - 1);
				if (!data.items[Had.item].bCold && Had.age > data.cfg.passCold) { Value *= .7f; }
				Need Row;
				Row.item = Had.item;
				Row.count = static_cast<int>(std::lround(Value)) * (Who.bGolden ? 2 : 1);
				Total += Row.count;
				Who.receipt.push_back(Row);
			}
		}
		Who.bill = std::max(1, Total);
		Enter(Who, PartyState::WantsBill);
		Raise("Restaurant.BillAsked", -1, static_cast<float>(Who.bill), Who.id);
	}

	// ---------------------------------------------------------------- Bill and rating

	void Sim::RateParty(Party& Who)
	{
		const GuestDef& Type = data.guests[Who.type];
		const float Calm = Who.patienceSamples > 0.f ? Clamp01(Who.patienceSum / Who.patienceSamples) : 1.f;
		const float SpeedScore = 1.f + 4.f * Clamp01(Calm * 1.1f);
		const float Room = RoomScore();
		for (GuestSeat& Seated : Who.guests)
		{
			float Food = 0.f, Look = 0.f, Extra = 0.f;
			for (const Plate& Had : Seated.had)
			{
				float Quality = Had.quality;
				if (!data.items[Had.item].bCold && Had.age > data.cfg.passFresh)
				{
					Quality -= 25.f * Clamp01((Had.age - data.cfg.passFresh) / (data.cfg.passCold - data.cfg.passFresh));
				}
				Food += 1.f + 4.f * Clamp01((Quality - 40.f) / 52.f);
				Look += 1.f + 4.f * Clamp01(Had.plating / 90.f);
				if (data.items[Had.item].kind == ItemKind::Dish)
				{
					const DishDef& Dish = data.dishes[data.items[Had.item].def];
					Extra += .2f * static_cast<float>(std::min(2, CountShared(Dish.tags, Type.likes))) - .3f * static_cast<float>(CountShared(Dish.tags, Type.dislikes));
				}
			}
			const float Count = static_cast<float>(std::max<size_t>(1, Seated.had.size()));
			Food /= Count;
			Look /= Count;
			const float FoodWeight = Type.focus == "food" ? 7.f : 4.f;
			const float SpeedWeight = Type.focus == "speed" ? 4.f : 2.f;
			const float RoomWeight = Type.focus == "room" ? 2.f : 1.f;
			const float LookWeight = Type.focus == "plating" ? 2.f : 1.f;
			float Stars = (Food * FoodWeight + SpeedScore * SpeedWeight + Room * RoomWeight + Look * LookWeight) / (FoodWeight + SpeedWeight + RoomWeight + LookWeight);
			if (Seated.request >= 0) { Stars += Seated.bRequestMet ? .4f : -.7f; }
			Stars += std::max(-.5f, std::min(.25f, Extra)) - .3f * static_cast<float>(Who.wrongBills) - Seated.upset;
			// Speed and charm can't carry bad food more than one star.
			Stars = std::min(Stars, Food + 1.f);
			Seated.stars = std::max(1, std::min(5, static_cast<int>(std::floor(Stars + .4f))));
		}
	}

	bool Sim::Pay(int PartyId, int Typed, int Player, std::string& Why)
	{
		Party* Who = Find(PartyId);
		if (!Who || Who->state != PartyState::WantsBill) { return false; }
		if (Typed != Who->bill)
		{
			++Who->wrongBills;
			Who->patience = Clamp01(Who->patience - .15f);
			Who->thought = Typed > Who->bill ? "That's too much!" : "That's not the right amount.";
			Why = "The receipt says " + std::to_string(Who->bill) + ".";
			return false;
		}
		Who->patienceSum += Who->patience;
		Who->patienceSamples += 1.f;
		RateParty(*Who);
		const GuestDef& Type = data.guests[Who->type];

		float Sum = 0.f;
		int Lowest = 5;
		for (const GuestSeat& Seated : Who->guests)
		{
			Sum += static_cast<float>(Seated.stars);
			Lowest = std::min(Lowest, Seated.stars);
			recentStars.push_back(static_cast<float>(Seated.stars));
			for (const Plate& Had : Seated.had)
			{
				if (data.items[Had.item].kind != ItemKind::Dish) { continue; }
				const int Dish = data.items[Had.item].def;
				const int Before = MasteryLevel(Dish);
				const int Gain = StarsFor(Had.quality) >= 5 ? 2 : (StarsFor(Had.quality) >= 3 ? 1 : 0);
				masteryXp[Dish] += static_cast<int>(std::lround(static_cast<float>(Gain) * host.Mult("Kitchen.MasteryGain", Had.cook) * (Dish == special && host.Flag("Kitchen.SignatureDish", -1) ? 2.f : 1.f)));
				if (MasteryLevel(Dish) > Before) { Raise("Restaurant.MasteryUp", Had.cook, static_cast<float>(MasteryLevel(Dish)), PartyId, Had.item); }
			}
		}
		while (recentStars.size() > 40) { recentStars.erase(recentStars.begin()); }
		const float Average = Sum / static_cast<float>(Who->guests.size());

		// Streak: happy tables in a row.
		if (Lowest >= 4)
		{
			++streak;
			today.bestStreak = std::max(today.bestStreak, streak);
			for (const float Step : data.cfg.streakSteps) { if (streak == static_cast<int>(Step)) { Raise("Dining.StreakUp", Player, static_cast<float>(streak), PartyId); } }
		}
		else if (Average < 3.f)
		{
			if (host.Add("Dining.StreakHold", -1) >= 1.f && !bStreakSaved) { bStreakSaved = true; }
			else { streak = 0; }
		}
		float StreakTip = 1.f;
		for (size_t Index = 0; Index < data.cfg.streakSteps.size(); ++Index) { if (static_cast<float>(streak) >= data.cfg.streakSteps[Index]) { StreakTip = data.cfg.streakTips[Index]; } }

		static const float TipShare[6] = { 0.f, 0.f, 0.f, .05f, .1f, .18f };
		const int Tip = static_cast<int>(std::lround(static_cast<float>(Who->bill) * TipShare[static_cast<int>(std::lround(Average))] * Type.tip * StreakTip * host.Mult("Dining.TipMult", Player)
			* (Player < 0 ? 0.f : (Who->table == goodTable && goodTable >= 0 ? 1.3f : 1.f))));

		today.guests += static_cast<int>(Who->guests.size());
		today.starSum += Sum;
		// The guests pay what the receipt says. The bank gets the team's share of it.
		const int Paid = BankPart(Who->bill);
		today.earned += Paid;
		today.tips += static_cast<float>(Tip);

		static const int RepShare[6] = { 0, -2, 0, 1, 2, 4 };
		int Rep = 0;
		for (const GuestSeat& Seated : Who->guests) { Rep += RepShare[Seated.stars]; }
		AddReputation(Rep * Type.rep);
		Raise("Dining.Paid", Player, static_cast<float>(Paid), PartyId, -1, -1, Type.id);

		// Everyone who carried something to this table shares the tip in whole coins. The odd ones go to whoever carried most.
		std::vector<std::pair<int, int>> Crew;
		if (Who->servers.empty() && Player >= 0) { Crew.push_back({ 1, Player }); }
		for (const int Server : Who->servers)
		{
			const auto Known = std::find_if(Crew.begin(), Crew.end(), [Server](const std::pair<int, int>& Entry) { return Entry.second == Server; });
			if (Known == Crew.end()) { Crew.push_back({ 1, Server }); }
			else { ++Known->first; }
		}
		std::stable_sort(Crew.begin(), Crew.end(), [](const std::pair<int, int>& A, const std::pair<int, int>& B) { return A.first > B.first; });
		for (size_t Index = 0; Index < Crew.size(); ++Index)
		{
			const int Size = static_cast<int>(Crew.size());
			const int Share = Tip / Size + (static_cast<int>(Index) < Tip % Size ? 1 : 0);
			if (Share > 0) { Raise("Restaurant.Tip", Crew[Index].second, static_cast<float>(Share), PartyId); }
		}

		if (Average >= 4.75f)
		{
			++today.perfect;
			AddReputation(2);
			Raise("Dining.PerfectServe", Player, Average, PartyId);
			Raise("Dining.FiveStar", Player, Average, PartyId);
		}
		std::string Review;
		if (Average >= 4.5f) { Review = "Wonderful. We'll be back."; }
		else if (Average >= 3.5f) { Review = "A good meal."; }
		else if (Average >= 2.5f) { Review = "It was all right."; }
		else { Review = "Not what we hoped for."; }
		for (const GuestSeat& Seated : Who->guests) { if (Seated.request >= 0 && !Seated.bRequestMet) { Review = "They forgot what I asked for."; } }
		Who->thought = Review;
		const std::string Name = Who->regular >= 0 ? data.regulars[Who->regular].name : Type.name;
		today.reviews.push_back(std::to_string(static_cast<int>(std::lround(Average))) + "|" + Name + "|" + Review);
		if (Type.id == "Critic") { Raise("Dining.CriticReview", Player, Average, PartyId, -1, -1, Review); }

		if (Who->regular >= 0)
		{
			const RegularDef& Regular = data.regulars[Who->regular];
			bool bFavourite = false;
			for (const GuestSeat& Seated : Who->guests)
			{
				for (const Plate& Had : Seated.had) { bFavourite = bFavourite || (Had.item == data.dishes[Regular.dish].item && StarsFor(Had.quality) >= 4); }
			}
			int& Heart = hearts[Who->regular];
			if (bFavourite && Average >= 3.5f && Heart < 5)
			{
				++Heart;
				// Friends share their secrets: their favourite dish gets easier.
				masteryXp[Regular.dish] += Heart == 5 ? 20 : 4;
				Raise("Dining.RegularHappy", Player, static_cast<float>(Heart), PartyId, data.dishes[Regular.dish].item, -1, Regular.name);
			}
		}
		FreeTable(*Who, true);
		Enter(*Who, PartyState::Leaving);
		return true;
	}

	void Sim::FreeTable(Party& Who, bool bAte)
	{
		if (Who.table < 0) { return; }
		Table& Spot = tables[Who.table];
		Spot.party = -1;
		int Plates = 0;
		for (const GuestSeat& Seated : Who.guests) { for (const Plate& Had : Seated.had) { if (data.items[Had.item].kind == ItemKind::Dish) { ++Plates; } } }
		// At least one thing to clear: glasses and crumbs.
		if (bAte || Plates > 0) { Spot.dirty = std::max(1, Plates); }
		pendingPlates.resize(tables.size(), 0);
		pendingPlates[Who.table] = Plates;
		if (bAte && rng.Unit() < data.guests[Who.type].spill * data.dayEvents[dayEvent].spill * host.Mult("Dining.SpillChance", -1)) { Spot.bSpill = true; }
	}

	void Sim::WalkOut(Party& Who)
	{
		static const char* const Reasons[] = { "We've waited long enough.", "Nobody even said hello.", "The food never came." };
		const char* Reason = Who.state == PartyState::Waiting ? Reasons[2] : (Who.state == PartyState::ReadyToOrder ? Reasons[1] : Reasons[0]);
		const int Size = static_cast<int>(Who.guests.size());
		today.lost += Size;
		for (int Index = 0; Index < Size; ++Index) { recentStars.push_back(1.f); }
		const std::string Name = Who.regular >= 0 ? data.regulars[Who.regular].name : data.guests[Who.type].name;
		today.reviews.push_back("1|" + Name + "|" + Reason);
		AddReputation(-3 * data.guests[Who.type].rep);
		if (host.Add("Dining.StreakHold", -1) >= 1.f && !bStreakSaved) { bStreakSaved = true; }
		else { streak = 0; }
		Raise("Dining.WalkedOut", -1, static_cast<float>(Size), Who.id);
		FreeTable(Who, false);
		Enter(Who, PartyState::StormedOut);
		Who.thought = Reason;
	}

	bool Sim::ClearTable(int TableIndex, int Player)
	{
		if (TableIndex < 0 || TableIndex >= static_cast<int>(tables.size()) || tables[TableIndex].dirty <= 0) { return false; }
		CleanDishes(TableIndex);
		if (!tables[TableIndex].bSpill) { Raise("Dining.TableCleaned", Player, 0.f, -1, -1, TableIndex); }
		return true;
	}

	void Sim::CleanDishes(int TableIndex)
	{
		tables[TableIndex].dirty = 0;
		if (TableIndex < static_cast<int>(pendingPlates.size())) { dirtyPlates += pendingPlates[TableIndex]; pendingPlates[TableIndex] = 0; }
	}

	bool Sim::Mop(int TableIndex, int Player)
	{
		if (TableIndex < 0 || TableIndex >= static_cast<int>(tables.size()) || !tables[TableIndex].bSpill) { return false; }
		tables[TableIndex].bSpill = false;
		Raise("Dining.SpillMopped", Player, 0.f, -1, -1, TableIndex);
		return true;
	}

	bool Sim::SetGoodTable(int TableIndex, int Player)
	{
		if (TableIndex < 0 || TableIndex >= static_cast<int>(tables.size()) || !tables[TableIndex].bUnlocked || !host.Flag("Dining.GoodTable", Player)) { return false; }
		goodTable = TableIndex == goodTable ? -1 : TableIndex;
		return true;
	}

	void Sim::SetTables(int Count)
	{
		for (size_t Index = 0; Index < tables.size(); ++Index)
		{
			tables[Index].bUnlocked = static_cast<int>(Index) < Count || tables[Index].party >= 0 || tables[Index].dirty > 0;
		}
	}

	void Sim::CleanTable(int TableIndex)
	{
		if (TableIndex < 0 || TableIndex >= static_cast<int>(tables.size())) { return; }
		CleanDishes(TableIndex);
		tables[TableIndex].bSpill = false;
	}

	void Sim::AddPatience(int PartyId, float Amount)
	{
		for (Party& Who : parties) { if (PartyId < 0 || Who.id == PartyId) { Who.patience = Clamp01(Who.patience + Amount); } }
	}

	// ---------------------------------------------------------------- Guest clock

	void Sim::TickGuests(float Seconds)
	{
		float Calm = 1.f;
		for (const Party& Who : parties) { if (Who.table >= 0 && data.guests[Who.type].aura > 0.f) { Calm = std::min(Calm, 1.f - data.guests[Who.type].aura); } }

		checkWait -= Seconds;
		if (checkWait <= 0.f) { checkWait = 1.f; CheckLines(); }

		std::string Ignored;
		for (Party& Who : parties)
		{
			const GuestDef& Type = data.guests[Who.type];
			Who.time += Seconds;
			float Span = 0.f;
			switch (Who.state)
			{
			case PartyState::Queueing:
				Span = data.cfg.patienceQueue * host.Mult("Dining.QueuePatience", -1);
				if (Who.time >= (host.Flag("Dining.HostStand", -1) ? 3.f : data.cfg.seatAfter) && Seat(Who.id, -1, -1, Ignored)) { continue; }
				break;
			case PartyState::Reading:
				if (Who.time >= data.cfg.readTime * Type.eat)
				{
					ChooseOrders(Who);
					bool bAnything = false;
					for (const GuestSeat& Seated : Who.guests) { bAnything = bAnything || Seated.dish >= 0; }
					if (!bAnything)
					{
						// Sold out. They leave without a bad review: the board said so.
						FreeTable(Who, false);
						Enter(Who, PartyState::Leaving);
						Who.thought = "Sold out? Another day, then.";
						Raise("Restaurant.SoldOut", -1, 0.f, Who.id);
						continue;
					}
					Enter(Who, PartyState::ReadyToOrder);
				}
				break;
			case PartyState::ReadyToOrder: Span = data.cfg.patienceOrder; break;
			case PartyState::Waiting: Span = data.cfg.patienceFood * (.8f + .2f * static_cast<float>(Who.guests.size())); break;
			case PartyState::Eating:
				if (Who.time >= data.cfg.eatTime * Type.eat / host.Mult("Dining.EatSpeed", -1)) { FinishMeal(Who); }
				break;
			case PartyState::WantsBill: Span = data.cfg.patienceBill; break;
			default: break;
			}
			Who.drain = 0.f;
			if (Span <= 0.f) { continue; }

			Span *= Type.patience * data.dayEvents[dayEvent].patience * host.Mult("Dining.Patience", -1);
			float Drain = Seconds / Span;
			if (Type.aura <= 0.f) { Drain *= Calm; }
			if (Who.bBread) { Drain *= data.cfg.breadSlow; }
			if (Who.state == PartyState::Waiting)
			{
				// A table without its drinks gets restless faster.
				for (const Line& Entry : Who.lines) { if (Entry.bDrink && !Entry.bServed) { Drain *= 1.3f; break; } }
			}
			if (Who.table >= 0 && Who.table == goodTable) { Drain *= .8f; }
			Who.drain = Drain / Seconds;
			const float Before = Who.patience;
			Who.patience -= Drain;
			if (Before >= .3f && Who.patience < .3f) { Raise("Dining.PatienceLow", -1, Who.patience, Who.id); }
			if (Who.patience > 0.f) { continue; }
			Who.patience = 0.f;
			if (Who.state == PartyState::WantsBill)
			{
				// They ate, so they leave the exact money and no tip. Nobody loses the sale.
				++Who.wrongBills;
				Pay(Who.id, Who.bill, -1, Ignored);
				continue;
			}
			if (Who.state == PartyState::Waiting && Who.bDessertRound)
			{
				// They enjoyed the meal and still pay for it. Only the dessert is off.
				for (size_t Index = Who.lines.size(); Index-- > 0;)
				{
					if (Who.lines[Index].bServed) { continue; }
					Who.guests[Who.lines[Index].guest].upset += .7f;
					Who.lines.erase(Who.lines.begin() + static_cast<long>(Index));
				}
				Who.patienceSamples += 1.f;
				AskBill(Who);
				Who.thought = "No dessert for us. The bill, please.";
				continue;
			}
			WalkOut(Who);
		}
	}

	// ---------------------------------------------------------------- Saving. Guests are never saved.

	std::string Sim::Save() const
	{
		if (bOpen)
		{
			// The save as if everyone had gone home now. Hands-on work goes back to the shelves and what is on the heat is lost.
			Host Quiet;
			Sim Later(data, Quiet, 1u);
			Later.rng = rng;
			Later.bOpen = true;
			Later.day = day; Later.dayEvent = dayEvent; Later.nextEvent = nextEvent;
			Later.pantry = pantry; Later.mise = mise; Later.shelf = shelf; Later.pass = pass; Later.hands = hands;
			Later.menu = menu; Later.drinkMenu = drinkMenu; Later.special = special;
			Later.dirtyPlates = dirtyPlates;
			for (const int Plates : pendingPlates) { Later.dirtyPlates += Plates; }
			Later.hearts = hearts; Later.masteryXp = masteryXp; Later.recentStars = recentStars;
			for (const StationInst& Inst : stations)
			{
				for (const Slot& Work : Inst.slots)
				{
					if (Work.state != SlotState::Working) { continue; }
					for (const TakenFood& Entry : Work.used) { Later.Restore(Entry); }
				}
			}
			// Nobody has paid yet, so nothing is lost by opening again.
			if (today.guests == 0) { Later.bOpen = false; }
			else { Later.EndDay(); }
			return Later.Save();
		}
		std::string Out = "{\"version\":1,\"day\":" + std::to_string(day) + ",\"served\":" + (bServed ? "true" : "false");
		const auto IdOf = [this](int Item) { return Json::Quote(data.items[Item].id); };
		if (!data.dayEvents.empty())
		{
			Out += ",\"event\":" + Json::Quote(data.dayEvents[dayEvent].id) + ",\"nextEvent\":" + Json::Quote(data.dayEvents[nextEvent].id);
		}
		Out += ",\"dirtyPlates\":" + std::to_string(dirtyPlates) + ",\"pantry\":[";
		for (size_t Index = 0; Index < pantry.size(); ++Index)
		{
			const Batch& Entry = pantry[Index];
			Out += (Index ? "," : "") + std::string("[") + IdOf(Entry.item) + "," + std::to_string(Entry.grade) + "," + std::to_string(Entry.count) + "," + std::to_string(Entry.age) + "]";
		}
		Out += "],\"mise\":[";
		for (size_t Index = 0; Index < mise.size(); ++Index)
		{
			const Tub& Entry = mise[Index];
			Out += (Index ? "," : "") + std::string("[") + IdOf(Entry.item) + "," + std::to_string(Entry.count) + "," + std::to_string(static_cast<int>(Entry.quality)) + "," + std::to_string(Entry.age) + "]";
		}
		Out += "],\"menu\":[";
		bool bFirst = true;
		for (const std::vector<int>* Board : { &menu, &drinkMenu })
		{
			for (const int Item : *Board) { Out += (bFirst ? "" : ",") + IdOf(Item); bFirst = false; }
		}
		Out += "],\"special\":" + Json::Quote(special >= 0 ? data.dishes[special].id : std::string()) + ",\"mastery\":{";
		for (size_t Index = 0; Index < masteryXp.size(); ++Index) { Out += (Index ? "," : "") + Json::Quote(data.dishes[Index].id) + ":" + std::to_string(masteryXp[Index]); }
		Out += "},\"hearts\":{";
		for (size_t Index = 0; Index < hearts.size(); ++Index) { Out += (Index ? "," : "") + Json::Quote(data.regulars[Index].id) + ":" + std::to_string(hearts[Index]); }
		Out += "},\"stars\":[";
		for (size_t Index = 0; Index < recentStars.size(); ++Index) { Out += (Index ? "," : "") + std::to_string(static_cast<int>(recentStars[Index])); }
		return Out + "]}";
	}

	bool Sim::Load(const std::string& Text, std::string& Error)
	{
		if (bOpen) { Error = "Can't load during service"; return false; }
		Json Root;
		if (!Json::Parse(Text, Root, Error)) { return false; }
		if (Root["version"].I() != 1) { Error = "Unknown save version"; return false; }
		day = std::max(1, Root["day"].I(1));
		bServed = Root["served"].B();
		for (size_t Index = 0; Index < data.dayEvents.size(); ++Index)
		{
			if (data.dayEvents[Index].id == Root["event"].Str()) { dayEvent = static_cast<int>(Index); }
			if (data.dayEvents[Index].id == Root["nextEvent"].Str()) { nextEvent = static_cast<int>(Index); }
		}
		dirtyPlates = std::max(0, Root["dirtyPlates"].I());
		cleanPlates = std::max(0, PlateStock() - dirtyPlates);
		// Content that no longer exists is skipped, so old saves survive menu changes.
		pantry.clear();
		for (const Json& Node : Root["pantry"].items)
		{
			if (Node.items.size() != 4) { continue; }
			Batch Entry;
			Entry.item = data.Item(Node.items[0].Str());
			Entry.grade = std::max(0, std::min(2, Node.items[1].I()));
			Entry.count = Node.items[2].I();
			Entry.age = Node.items[3].I();
			if (Entry.item >= 0 && Entry.count > 0) { pantry.push_back(Entry); }
		}
		mise.clear();
		for (const Json& Node : Root["mise"].items)
		{
			if (Node.items.size() != 4) { continue; }
			Tub Entry;
			Entry.item = data.Item(Node.items[0].Str());
			Entry.count = Node.items[1].I();
			Entry.quality = Node.items[2].F();
			Entry.age = Node.items[3].I();
			if (Entry.item >= 0 && Entry.count > 0) { mise.push_back(Entry); }
		}
		menu.clear();
		drinkMenu.clear();
		for (const Json& Node : Root["menu"].items)
		{
			const int Item = data.Item(Node.Str());
			if (Item < 0) { continue; }
			if (data.items[Item].kind == ItemKind::Dish) { menu.push_back(Item); }
			else if (data.items[Item].kind == ItemKind::Drink) { drinkMenu.push_back(Item); }
		}
		special = data.Dish(Root["special"].Str());
		for (size_t Index = 0; Index < data.dishes.size(); ++Index) { masteryXp[Index] = Root["mastery"][data.dishes[Index].id.c_str()].I(); }
		for (size_t Index = 0; Index < data.regulars.size(); ++Index) { hearts[Index] = Root["hearts"][data.regulars[Index].id.c_str()].I(); }
		recentStars.clear();
		for (const Json& Node : Root["stars"].items) { recentStars.push_back(Node.F()); }
		return true;
	}
}
