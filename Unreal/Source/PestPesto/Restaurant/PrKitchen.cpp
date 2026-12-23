// Pantry, menu, prep tubs, cooking steps, plating and drinks.
#include "PrSim.h"

#include <algorithm>
#include <cmath>

namespace pr
{
	namespace KitchenDetail
	{
		/** Plain food is fine food: it can still reach four stars. */
		static const float GradeQuality[3] = { 70.f, 85.f, 100.f };
		static constexpr float SkillShare = .55f;

		static float Clamp(float Value, float Low, float High) { return std::max(Low, std::min(High, Value)); }

		static float Mix(float SkillScore, float Input) { return Clamp(SkillShare * SkillScore + (1.f - SkillShare) * Input, 0.f, 100.f); }
	}

	using namespace KitchenDetail;

	uint32_t Random::Next()
	{
		state ^= state << 13;
		state ^= state >> 17;
		state ^= state << 5;
		return state;
	}

	float Random::Unit() { return static_cast<float>(Next() >> 8) / 16777216.f; }

	int Random::Range(int Low, int High) { return High <= Low ? Low : Low + static_cast<int>(Next() % static_cast<uint32_t>(High - Low + 1)); }

	Sim::Sim(const Data& InData, Host& InHost, uint32_t Seed) : data(InData), host(InHost)
	{
		rng.state = Seed ? Seed : 1u;
		for (int Warm = 0; Warm < 8; ++Warm) { rng.Next(); }
		cleanPlates = data.cfg.plates;
		clock = data.cfg.open - 1.f;
		hearts.assign(data.regulars.size(), 0);
		masteryXp.assign(data.dishes.size(), 0);
		today.day = day;
		today.soldByItem.assign(data.items.size(), 0);
		nextEvent = RollEvent();
	}

	int Sim::AddStation(StationKind Kind, int BaseSlots)
	{
		StationInst Station;
		Station.id = static_cast<int>(stations.size());
		Station.kind = Kind;
		Station.slots.resize(static_cast<size_t>(std::max(1, BaseSlots)));
		Station.temp = data.cfg.ovenStart;
		stations.push_back(Station);
		return Station.id;
	}

	void Sim::Raise(const char* Id, int Player, float Value, int PartyId, int Item, int Station, const std::string& Text)
	{
		GameEvent Event;
		Event.id = Id;
		Event.player = Player;
		Event.value = Value;
		Event.party = PartyId;
		Event.item = Item;
		Event.station = Station;
		Event.text = Text;
		if (const Party* Who = FindParty(PartyId)) { Event.table = Who->table; }
		host.OnEvent(Event);
	}

	// ---------------------------------------------------------------- Pantry

	void Sim::Deposit(int Item, int Grade, int Count)
	{
		if (Item < 0 || Item >= static_cast<int>(data.items.size()) || Count <= 0) { return; }
		Grade = std::max(0, std::min(2, Grade));
		for (Batch& Entry : pantry)
		{
			if (Entry.item == Item && Entry.grade == Grade && Entry.age == 0) { Entry.count += Count; return; }
		}
		Batch Entry;
		Entry.item = Item; Entry.grade = Grade; Entry.count = Count;
		pantry.push_back(Entry);
	}

	int Sim::PantryCount(int Item) const
	{
		int Total = 0;
		for (const Batch& Entry : pantry) { if (Entry.item == Item) { Total += Entry.count; } }
		return Total;
	}

	/** Everything of an item the kitchen can reach: pantry, tubs and shelf. Basics never run out. */
	int Sim::CountOf(int Item) const
	{
		if (data.items[Item].kind == ItemKind::Basic) { return 9999; }
		int Total = PantryCount(Item);
		for (const Tub& Entry : mise) { if (Entry.item == Item) { Total += Entry.count; } }
		for (const Tub& Entry : shelf) { if (Entry.item == Item) { Total += Entry.count; } }
		return Total;
	}

	bool Sim::HasAll(const std::vector<Need>& Needs, std::string& Why) const
	{
		for (const Need& Entry : Needs)
		{
			if (CountOf(Entry.item) < Entry.count) { Why = "You need more: " + data.items[Entry.item].name; return false; }
		}
		return true;
	}

	/** Takes the oldest first, so nothing goes stale at the back of the shelf. */
	TakenFood Sim::TakeOne(int Item)
	{
		TakenFood Out;
		Out.item = Item;
		if (data.items[Item].kind == ItemKind::Basic) { return Out; }
		int Best = -1;
		for (size_t Index = 0; Index < pantry.size(); ++Index)
		{
			if (pantry[Index].item != Item) { continue; }
			if (Best < 0 || pantry[Index].age > pantry[Best].age) { Best = static_cast<int>(Index); }
		}
		if (Best >= 0)
		{
			Batch& Entry = pantry[Best];
			const float Late = static_cast<float>(std::max(0, Entry.age - data.cfg.pantryKeep - static_cast<int>(host.Add("Pantry.KeepDays", -1))));
			Out.grade = Entry.grade;
			Out.age = Entry.age;
			Out.quality = std::max(40.f, GradeQuality[Entry.grade] - 10.f * Late);
			if (--Entry.count <= 0) { pantry.erase(pantry.begin() + Best); }
			return Out;
		}
		for (std::vector<Tub>* Store : { &mise, &shelf })
		{
			for (size_t Index = 0; Index < Store->size(); ++Index)
			{
				Tub& Entry = (*Store)[Index];
				if (Entry.item != Item) { continue; }
				Out.quality = Entry.quality;
				Out.age = Entry.age;
				Out.held = Entry.held;
				if (--Entry.count <= 0) { Store->erase(Store->begin() + static_cast<long>(Index)); }
				return Out;
			}
		}
		Out.quality = 60.f;
		return Out;
	}

	/** The opposite of TakeOne: the same grade, age and quality as before. */
	void Sim::Restore(const TakenFood& Entry)
	{
		const ItemKind Kind = data.items[Entry.item].kind;
		if (Kind == ItemKind::Ingredient)
		{
			for (Batch& Other : pantry) { if (Other.item == Entry.item && Other.grade == Entry.grade && Other.age == Entry.age) { ++Other.count; return; } }
			Batch New;
			New.item = Entry.item; New.grade = Entry.grade; New.count = 1; New.age = Entry.age;
			pantry.push_back(New);
			return;
		}
		std::vector<Tub>& Store = Kind == ItemKind::Part ? shelf : mise;
		for (Tub& Other : Store)
		{
			if (Other.item != Entry.item || (Kind != ItemKind::Part && Other.age != Entry.age)) { continue; }
			const float Count = static_cast<float>(Other.count);
			Other.quality = (Other.quality * Count + Entry.quality) / (Count + 1.f);
			Other.held = (Other.held * Count + Entry.held) / (Count + 1.f);
			++Other.count;
			return;
		}
		Tub New;
		New.item = Entry.item; New.count = 1; New.quality = Entry.quality; New.age = Entry.age; New.held = Entry.held;
		Store.push_back(New);
	}

	float Sim::Consume(const std::vector<Need>& Needs, std::vector<TakenFood>* Used)
	{
		float Sum = 0.f, Weight = 0.f;
		for (const Need& Entry : Needs)
		{
			const bool bBasic = data.items[Entry.item].kind == ItemKind::Basic;
			for (int Unit = 0; Unit < Entry.count; ++Unit)
			{
				if (bBasic) { continue; }
				const TakenFood One = TakeOne(Entry.item);
				Sum += One.quality;
				Weight += 1.f;
				if (Used) { Used->push_back(One); }
			}
		}
		return Weight > 0.f ? Sum / Weight : 80.f;
	}

	int Sim::MiseSlots() const { return data.cfg.miseSlots + static_cast<int>(host.Add("Kitchen.MiseSlots", -1)); }

	bool Sim::MiseHasRoom(int Item) const
	{
		for (const Tub& Entry : mise) { if (Entry.item == Item && Entry.age == 0 && Entry.count < data.cfg.miseMax) { return true; } }
		return static_cast<int>(mise.size()) < MiseSlots();
	}

	void Sim::PutMise(int Item, int Count, float Quality)
	{
		for (Tub& Entry : mise)
		{
			if (Entry.item != Item || Entry.age != 0 || Entry.count >= data.cfg.miseMax) { continue; }
			// One tub can run a little over its size, so a finished batch is never lost.
			Entry.quality = (Entry.quality * static_cast<float>(Entry.count) + Quality * static_cast<float>(Count)) / static_cast<float>(Entry.count + Count);
			Entry.count += Count;
			return;
		}
		Tub Entry;
		Entry.item = Item; Entry.count = Count; Entry.quality = Quality;
		mise.push_back(Entry);
	}

	bool Sim::DiscardTub(int TubIndex)
	{
		if (TubIndex < 0 || TubIndex >= static_cast<int>(mise.size())) { return false; }
		today.compost += mise[TubIndex].count;
		mise.erase(mise.begin() + TubIndex);
		return true;
	}

	bool Sim::DiscardShelf(int ShelfIndex)
	{
		if (ShelfIndex < 0 || ShelfIndex >= static_cast<int>(shelf.size())) { return false; }
		today.compost += shelf[ShelfIndex].count;
		shelf.erase(shelf.begin() + ShelfIndex);
		return true;
	}

	bool Sim::DiscardPlate(int PassIndex)
	{
		if (PassIndex < 0 || PassIndex >= static_cast<int>(pass.size())) { return false; }
		++today.compost;
		if (data.items[pass[PassIndex].item].kind == ItemKind::Dish) { ++dirtyPlates; }
		pass.erase(pass.begin() + PassIndex);
		return true;
	}

	bool Sim::ShelfHasRoom(int Item) const
	{
		std::vector<int> Kinds;
		const auto Note = [&Kinds](int Entry) { if (std::find(Kinds.begin(), Kinds.end(), Entry) == Kinds.end()) { Kinds.push_back(Entry); } };
		for (const Tub& Entry : shelf) { Note(Entry.item); }
		for (const StationInst& Inst : stations)
		{
			for (const Slot& Work : Inst.slots)
			{
				if (Work.op >= 0 && Work.state != SlotState::Empty && data.items[data.ops[Work.op].output].kind == ItemKind::Part) { Note(data.ops[Work.op].output); }
			}
		}
		Note(Item);
		return static_cast<int>(Kinds.size()) <= data.cfg.shelfSlots;
	}

	/** One place per kind of food. A fresh batch joins the old one. */
	void Sim::PutShelf(int Item, int Count, float Quality)
	{
		for (Tub& Entry : shelf)
		{
			if (Entry.item != Item) { continue; }
			const float Total = static_cast<float>(Entry.count + Count);
			Entry.quality = (Entry.quality * static_cast<float>(Entry.count) + Quality * static_cast<float>(Count)) / Total;
			Entry.held *= static_cast<float>(Entry.count) / Total;
			Entry.count += Count;
			return;
		}
		Tub Entry;
		Entry.item = Item; Entry.count = Count; Entry.quality = Quality;
		shelf.push_back(Entry);
	}

	// ---------------------------------------------------------------- Menu

	int Sim::Tier() const
	{
		int Level = 0;
		for (const float Gate : data.cfg.reputationTiers) { if (static_cast<float>(host.Reputation()) >= Gate) { ++Level; } }
		return std::max(1, Level);
	}

	bool Sim::IsUnlocked(int Item) const { return Item >= 0 && Item < static_cast<int>(data.items.size()) && data.items[Item].tier <= Tier(); }

	int Sim::DishLimit() const { return data.cfg.menuMax + static_cast<int>(host.Add("Menu.Slots", -1)); }
	int Sim::DrinkLimit() const { return data.cfg.drinkMax + static_cast<int>(host.Add("Menu.DrinkSlots", -1)); }

	bool Sim::SetOnMenu(int Item, bool bOn, std::string& Why)
	{
		if (Item < 0 || Item >= static_cast<int>(data.items.size())) { return false; }
		const ItemKind Kind = data.items[Item].kind;
		if (Kind != ItemKind::Dish && Kind != ItemKind::Drink) { return false; }
		std::vector<int>& Board = Kind == ItemKind::Dish ? menu : drinkMenu;
		const auto Found = std::find(Board.begin(), Board.end(), Item);
		if (!bOn)
		{
			if (Found == Board.end()) { return false; }
			if (bOpen && Kind == ItemKind::Dish && static_cast<int>(Board.size()) <= data.cfg.menuMin) { Why = "Keep at least " + std::to_string(data.cfg.menuMin) + " dishes while you're open."; return false; }
			Board.erase(Found);
			if (special >= 0 && data.dishes[special].item == Item) { special = -1; }
			return true;
		}
		if (Found != Board.end()) { return false; }
		if (!IsUnlocked(Item)) { Why = "Earn more Reputation to unlock this."; return false; }
		const int Limit = Kind == ItemKind::Dish
			? DishLimit()
			: DrinkLimit();
		if (static_cast<int>(Board.size()) >= Limit) { Why = "The board is full. Take something off first."; return false; }
		Board.push_back(Item);
		return true;
	}

	bool Sim::SetSpecial(int Dish)
	{
		if (Dish < 0 || Dish >= static_cast<int>(data.dishes.size())) { return false; }
		if (bOpen || std::find(menu.begin(), menu.end(), data.dishes[Dish].item) == menu.end()) { return false; }
		special = Dish;
		return true;
	}

	/** Tries to use up stock for one portion, making missing parts from raw ingredients. Left keeps the leftovers of a batch. */
	bool Sim::MakeOne(Stock& Left, int Item, int Depth) const
	{
		const ItemDef& Def = data.items[Item];
		if (Def.kind == ItemKind::Basic) { return true; }
		if (Left.counts[Item] > 0) { --Left.counts[Item]; return true; }
		if (Depth > 8) { return false; }
		const std::vector<Need>* Needs = nullptr;
		int Portions = 1;
		if (Def.kind == ItemKind::Dish) { Needs = &data.dishes[Def.def].inputs; }
		else if (Def.kind == ItemKind::Drink) { Needs = &data.drinks[Def.def].inputs; }
		else
		{
			const int Step = data.OpFor(Item);
			if (Step < 0) { return false; }
			Needs = &data.ops[Step].inputs;
			Portions = data.ops[Step].portions;
		}
		for (const Need& Entry : *Needs)
		{
			for (int Unit = 0; Unit < Entry.count; ++Unit)
			{
				if (!MakeOne(Left, Entry.item, Depth + 1)) { return false; }
			}
		}
		Left.counts[Item] += Portions - 1;
		return true;
	}

	bool Sim::Reserve(Stock& Left, int Item) const
	{
		Stock After = Left;
		if (!MakeOne(After, Item, 0)) { return false; }
		Left = std::move(After);
		return true;
	}

	Sim::Stock Sim::OpenStock(bool bReserve) const
	{
		Stock Left;
		Left.counts.assign(data.items.size(), 0);
		for (const Batch& Entry : pantry) { Left.counts[Entry.item] += Entry.count; }
		for (const Tub& Entry : mise) { Left.counts[Entry.item] += Entry.count; }
		for (const Tub& Entry : shelf) { Left.counts[Entry.item] += Entry.count; }
		for (const Plate& Entry : pass) { ++Left.counts[Entry.item]; }
		for (const std::vector<Plate>& Carried : hands) { for (const Plate& Entry : Carried) { ++Left.counts[Entry.item]; } }
		for (const StationInst& Inst : stations)
		{
			for (const Slot& Work : Inst.slots)
			{
				if (Work.state == SlotState::Empty || Work.state == SlotState::Burnt || Work.state == SlotState::Fire) { continue; }
				if (Work.making >= 0) { ++Left.counts[Work.making]; }
				else if (Work.op >= 0) { Left.counts[data.ops[Work.op].output] += data.ops[Work.op].portions; }
			}
		}
		if (!bReserve) { return Left; }
		for (const Party& Who : parties)
		{
			for (const Line& Entry : Who.lines) { if (!Entry.bServed) { Reserve(Left, Entry.item); } }
			if (Who.state != PartyState::ReadyToOrder) { continue; }
			for (const GuestSeat& Seated : Who.guests)
			{
				if (Seated.bOrdered) { continue; }
				if (Seated.drink >= 0) { Reserve(Left, Seated.drink); }
				// All three suggestions are kept, so none of them is a trap.
				if (Seated.bUndecided) { for (const int Item : Seated.options) { Reserve(Left, Item); } }
				else if (Seated.dish >= 0) { Reserve(Left, Seated.dish); }
			}
		}
		return Left;
	}

	std::vector<int> Sim::Portions(const std::vector<int>& Items, int Limit) const
	{
		const Stock Now = OpenStock();
		std::vector<int> Out;
		for (const int Item : Items)
		{
			Stock Left = Now;
			int Made = 0;
			while (Item >= 0 && Made < Limit && MakeOne(Left, Item, 0)) { ++Made; }
			Out.push_back(Made);
		}
		return Out;
	}

	int Sim::Available(int Item, int Limit) const { return Portions({ Item }, Limit).front(); }

	int Sim::Price(int Item) const
	{
		const ItemDef& Def = data.items[Item];
		if (Def.kind == ItemKind::Drink)
		{
			return static_cast<int>(std::lround(static_cast<float>(data.drinks[Def.def].price) * host.Mult("Dining.PriceMult", -1) * host.Mult("Dining.DrinkPrice", -1)));
		}
		if (Def.kind != ItemKind::Dish) { return 0; }
		float Value = static_cast<float>(data.dishes[Def.def].price);
		Value *= 1.f + data.cfg.masteryPrice * static_cast<float>(MasteryLevel(Def.def) - 1);
		if (special == Def.def) { Value *= data.cfg.specialPrice; }
		return static_cast<int>(std::lround(Value * host.Mult("Dining.PriceMult", -1)));
	}

	int Sim::MasteryLevel(int Dish) const
	{
		int Level = 0;
		for (const float Gate : data.cfg.masteryXp) { if (static_cast<float>(masteryXp[Dish]) >= Gate) { ++Level; } }
		return std::max(1, Level);
	}

	// ---------------------------------------------------------------- Stations

	int Sim::SlotCount(const StationInst& Station) const
	{
		const bool bHot = Station.kind == StationKind::Stove || Station.kind == StationKind::Oven;
		const int Base = Station.kind == StationKind::Stove ? 2 : 1;
		return Base + (bHot ? static_cast<int>(host.Add("Kitchen.StationSlots", -1)) : 0);
	}

	Slot* Sim::FreeSlot(int Station)
	{
		StationInst& Inst = stations[Station];
		const size_t Wanted = std::max(Inst.slots.size(), static_cast<size_t>(std::max(1, SlotCount(Inst))));
		Inst.slots.resize(Wanted);
		for (Slot& Entry : Inst.slots) { if (Entry.state == SlotState::Empty) { return &Entry; } }
		return nullptr;
	}

	Slot* Sim::WorkSlot(int Station, int Player)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size())) { return nullptr; }
		for (Slot& Entry : stations[Station].slots)
		{
			if (Entry.state == SlotState::Working && Entry.player == Player) { return &Entry; }
		}
		return nullptr;
	}

	bool Sim::CanStart(int Station, int Op, int Player, std::string& Why) const
	{
		(void)Player;
		if (Station < 0 || Station >= static_cast<int>(stations.size()) || Op < 0 || Op >= static_cast<int>(data.ops.size())) { return false; }
		const StationInst& Inst = stations[Station];
		const OpDef& Step = data.ops[Op];
		if (Inst.kind != Step.station) { Why = "That isn't made here."; return false; }
		const int Wanted = std::max(static_cast<int>(Inst.slots.size()), SlotCount(Inst));
		int Used = 0;
		for (const Slot& Entry : Inst.slots) { if (Entry.state != SlotState::Empty) { ++Used; } }
		if (Used >= Wanted) { Why = "This station is busy."; return false; }
		if (data.items[Step.output].kind == ItemKind::Part && !ShelfHasRoom(Step.output)) { Why = "The warm shelf is full. Plate or clear something first."; return false; }
		if (!HasAll(Step.inputs, Why)) { return false; }
		if (data.items[Step.output].kind == ItemKind::Component && !MiseHasRoom(Step.output)) { Why = "Every prep tub is full. Use or empty one first."; return false; }
		return true;
	}

	bool Sim::StartOp(int Station, int Op, int Player, std::string& Why)
	{
		if (!CanStart(Station, Op, Player, Why)) { return false; }
		if (WorkSlot(Station, Player)) { Why = "Finish what you're doing first."; return false; }
		const OpDef& Step = data.ops[Op];
		Slot* Work = FreeSlot(Station);
		if (!Work) { Why = "This station is busy."; return false; }
		*Work = Slot();
		Work->serial = nextSerial++;
		Work->op = Op;
		Work->player = Player;
		Work->heat = Step.heat > 0 ? Step.heat : 2;
		// Remember where the food came from, so walking away gives it back at the same quality.
		Work->input = Consume(Step.inputs, &Work->used);
		MaybeSave(*Work, Player);
		Work->cues.assign(Step.cues.size(), 0);
		Work->state = (Step.skill == Skill::Heat || Step.skill == Skill::Bake) ? SlotState::Cooking : SlotState::Working;
		if (Work->state == SlotState::Cooking) { Work->heat = 2; }
		return true;
	}

	bool Sim::FinishSkill(int Station, int Player, float Score)
	{
		Slot* Work = WorkSlot(Station, Player);
		if (!Work || Work->op < 0) { return false; }
		Work->skill = Clamp(Score, 0.f, 100.f);
		Work->time = 0.f;
		Work->state = SlotState::Resting;
		Raise("Kitchen.PrepDone", Player, Work->skill, -1, data.ops[Work->op].output, Station);
		if (data.ops[Work->op].rest <= 0.f) { Store(*Work, Station); }
		return true;
	}

	void Sim::GiveBack(Slot& Work)
	{
		for (const TakenFood& Entry : Work.used) { Restore(Entry); }
		Work.used.clear();
	}

	void Sim::MaybeSave(Slot& Work, int Player)
	{
		const float Chance = host.Add("Kitchen.IngredientSaveChance", Player);
		if (Chance <= 0.f || rng.Unit() >= Chance) { return; }
		GiveBack(Work);
		Raise("Restaurant.IngredientsSaved", Player);
	}

	void Sim::CancelSkill(int Station, int Player)
	{
		Slot* Work = WorkSlot(Station, Player);
		if (!Work) { return; }
		GiveBack(*Work);
		if (stations[Station].kind == StationKind::Plating) { ++cleanPlates; }
		*Work = Slot();
	}

	/** Puts a finished step away. Keeps it in the slot when there is no room. */
	bool Sim::Store(Slot& Work, int StationId)
	{
		const OpDef& Step = data.ops[Work.op];
		const float Quality = Clamp(Mix(Work.skill, Work.input) + host.Add("Kitchen.QualityBonus", Work.player), 0.f, 100.f);
		const int Portions = Step.portions + static_cast<int>(host.Add("Kitchen.BatchSize", Work.player));
		if (data.items[Step.output].kind == ItemKind::Part)
		{
			// StartOp checked for room, so a finished pan always finds its place.
			PutShelf(Step.output, Portions, Quality);
		}
		else if (data.items[Step.output].kind == ItemKind::Snack)
		{
			// The game puts it in the bag of whoever took it off the heat, or at their feet when the bag is full.
			Raise("Restaurant.Snack", Work.player, static_cast<float>(Portions), -1, Step.output, StationId);
		}
		else
		{
			if (!MiseHasRoom(Step.output)) { Work.bNoRoom = true; return false; }
			PutMise(Step.output, Portions, Quality);
		}
		const bool bHot = Step.skill == Skill::Heat || Step.skill == Skill::Bake;
		if (bHot) { Raise("Kitchen.Cooked", Work.player, Quality, -1, Step.output, StationId); }
		if (Work.skill >= 95.f) { Raise("Kitchen.PerfectCook", Work.player, Quality, -1, Step.output, StationId); }
		Work = Slot();
		return true;
	}

	float Sim::PerfectSeconds(int Player, int OpIndex) const
	{
		float Seconds = data.cfg.perfectWindow * host.Mult("Kitchen.PerfectWindow", Player);
		// Cooking a dish often makes its own pans more forgiving.
		for (size_t Dish = 0; Dish < data.dishes.size(); ++Dish)
		{
			for (const Need& Entry : data.dishes[Dish].inputs)
			{
				if (Entry.item == data.ops[OpIndex].output) { return Seconds * (1.f + data.cfg.masteryWindow * static_cast<float>(MasteryLevel(static_cast<int>(Dish)) - 1)); }
			}
		}
		return Seconds;
	}

	bool Sim::SetHeat(int Station, int SlotIndex, int Level)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size()) || stations[Station].kind != StationKind::Stove) { return false; }
		if (SlotIndex < 0 || SlotIndex >= static_cast<int>(stations[Station].slots.size())) { return false; }
		stations[Station].slots[SlotIndex].heat = std::max(1, std::min(3, Level));
		return true;
	}

	bool Sim::AddLog(int Station)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size()) || stations[Station].kind != StationKind::Oven) { return false; }
		StationInst& Oven = stations[Station];
		if (Oven.temp >= data.cfg.ovenMax - 1.f) { return false; }
		Oven.temp = std::min(data.cfg.ovenMax, Oven.temp + data.cfg.ovenLog);
		return true;
	}

	void Sim::TickHeat(StationInst& Station, Slot& Work, float Seconds)
	{
		if (Work.state == SlotState::Burnt)
		{
			Work.time += Seconds;
			if (Work.time >= data.cfg.burnFire && Station.kind == StationKind::Stove && !host.Flag("Kitchen.NoPanFires", -1))
			{
				Work.state = SlotState::Fire;
				Work.time = 0.f;
				Raise("Restaurant.PanFire", -1, 0.f, -1, -1, Station.id);
			}
			return;
		}
		if (Work.state != SlotState::Cooking && Work.state != SlotState::Ready && Work.state != SlotState::Overcooking) { return; }

		const OpDef& Step = data.ops[Work.op];
		float Rate = host.Mult("Kitchen.CookSpeed", Work.player);
		if (Step.skill == Skill::Heat)
		{
			Rate *= host.Mult("Kitchen.StoveSpeed", Work.player);
			const int Off = Work.heat - Step.heat;
			if (Off > 0) { Rate *= 1.f + .35f * static_cast<float>(Off); Work.mistakes += .55f * static_cast<float>(Off) * Seconds; }
			else if (Off < 0) { Rate *= Off == -1 ? .65f : .4f; }
		}
		else
		{
			Rate *= host.Mult("Kitchen.OvenSpeed", Work.player);
			if (Station.temp < Step.tempLow) { Rate *= .4f; }
			else if (Station.temp > Step.tempHigh) { Rate *= 1.4f; Work.mistakes += .7f * Seconds; }
		}
		Work.time += Seconds * Rate;
		Work.rate = Rate;

		for (size_t Index = 0; Index < Step.cues.size(); ++Index)
		{
			if (Work.cues[Index] != 0) { continue; }
			const float Due = Step.cues[Index].at * Step.time;
			if (Work.time >= Due && host.Flag("Kitchen.AutoStir", Work.player)) { Work.cues[Index] = 1; }
			else if (Work.time >= Due + data.cfg.cueWindow * Rate) { Work.cues[Index] = 2; Work.mistakes += 12.f; }
		}

		const float Perfect = PerfectSeconds(Work.player, Work.op);
		const float Burn = BurnSeconds(Work.player, Work.op);
		if (Work.time < Step.time) { Work.state = SlotState::Cooking; }
		else if (Work.time < Step.time + Perfect)
		{
			if (Work.state != SlotState::Ready) { Raise("Restaurant.PanReady", Work.player, 0.f, -1, Step.output, Station.id); }
			Work.state = SlotState::Ready;
		}
		else if (Work.time < Step.time + Perfect + Burn)
		{
			if (Work.state != SlotState::Overcooking) { Raise("Restaurant.PanBurning", Work.player, 0.f, -1, Step.output, Station.id); }
			Work.state = SlotState::Overcooking;
		}
		else
		{
			Work.state = SlotState::Burnt;
			Work.time = 0.f;
			++today.burnt;
			Raise("Kitchen.Burnt", Work.player, 0.f, -1, Step.output, Station.id);
		}
	}

	bool Sim::DoCue(int Station, int SlotIndex, int Player)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size())) { return false; }
		StationInst& Inst = stations[Station];
		if (SlotIndex < 0 || SlotIndex >= static_cast<int>(Inst.slots.size())) { return false; }
		Slot& Work = Inst.slots[SlotIndex];
		if (Work.op < 0) { return false; }
		const OpDef& Step = data.ops[Work.op];
		for (size_t Index = 0; Index < Step.cues.size(); ++Index)
		{
			if (Work.cues[Index] != 0) { continue; }
			if (Work.time < Step.cues[Index].at * Step.time) { return false; }
			Work.cues[Index] = 1;
			Raise("Restaurant.CueDone", Player, 0.f, -1, Step.output, Station, Step.cues[Index].act);
			return true;
		}
		return false;
	}

	bool Sim::Take(int Station, int SlotIndex, int Player, std::string& Why)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size())) { return false; }
		StationInst& Inst = stations[Station];
		if (SlotIndex < 0 || SlotIndex >= static_cast<int>(Inst.slots.size())) { return false; }
		Slot& Work = Inst.slots[SlotIndex];
		if (Work.state == SlotState::Resting)
		{
			if (!Work.bNoRoom) { Why = "It needs to rest a little longer."; return false; }
			if (!Store(Work, Station)) { Why = "Free a tub first."; return false; }
			return true;
		}
		if (Work.state == SlotState::Burnt) { ++today.compost; Work = Slot(); Why = "Burnt. Into the compost."; return true; }
		if (Work.state == SlotState::Fire) { Why = "Put the fire out first!"; return false; }
		if (Work.state != SlotState::Cooking && Work.state != SlotState::Ready && Work.state != SlotState::Overcooking) { return false; }

		const OpDef& Step = data.ops[Work.op];
		const float Done = Work.time / Step.time;
		if (Done < .7f) { Why = "It's still raw."; return false; }
		const float Perfect = PerfectSeconds(Work.player, Work.op);
		float Score = 100.f;
		if (Done < 1.f) { Score = 45.f + 50.f * (Done - .7f) / .3f; }
		else if (Work.time > Step.time + Perfect)
		{
			const float Burn = BurnSeconds(Work.player, Work.op);
			Score = 95.f - 65.f * Clamp((Work.time - Step.time - Perfect) / Burn, 0.f, 1.f);
		}
		// Cues that never came up because the pan left early count as missed.
		for (const int Cued : Work.cues) { if (Cued == 0) { Score -= 12.f; } }
		Work.skill = Clamp(Score - Work.mistakes, 5.f, 100.f);
		const int Cook = Work.player;
		Work.player = Player >= 0 ? Player : Cook;
		if (!Store(Work, Station))
		{
			// A sauce with no free tub leaves the heat and waits on the counter instead of burning.
			Work.state = SlotState::Resting;
			Work.time = Step.rest;
			Why = "Off the heat. Free a tub to put it away.";
		}
		return true;
	}

	bool Sim::PutOutFire(int Station, int SlotIndex, int Player)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size())) { return false; }
		StationInst& Inst = stations[Station];
		if (SlotIndex < 0 || SlotIndex >= static_cast<int>(Inst.slots.size()) || Inst.slots[SlotIndex].state != SlotState::Fire) { return false; }
		Inst.slots[SlotIndex] = Slot();
		Raise("Kitchen.PanFireOut", Player, 0.f, -1, -1, Station);
		return true;
	}

	void Sim::TickStations(float Seconds)
	{
		for (StationInst& Inst : stations)
		{
			if (Inst.kind == StationKind::Oven)
			{
				Inst.temp = std::max(data.cfg.ovenStart, Inst.temp - OvenCooling() * Seconds);
			}
			for (Slot& Work : Inst.slots)
			{
				if (Work.state == SlotState::Resting)
				{
					Work.rate = host.Mult("Kitchen.PrepSpeed", Work.player);
					Work.time += Seconds * Work.rate;
					if (Work.time >= data.ops[Work.op].rest) { Store(Work, Inst.id); }
				}
				else { TickHeat(Inst, Work, Seconds); }
			}
		}
		for (Tub& Entry : shelf)
		{
			Entry.held += Seconds;
			// Hot pans dry out when they stand too long. Cold trays don't.
			if (!data.items[Entry.item].bCold && Entry.held > data.cfg.warmerHold * host.Mult("Kitchen.FreshTime", -1)) { Entry.quality = std::max(25.f, Entry.quality - .15f * Seconds); }
		}
		const float Aging = host.Flag("Kitchen.WarmPass", -1) ? .4f : 1.f;
		for (Plate& Entry : pass) { Entry.age += Seconds * Aging / host.Mult("Kitchen.FreshTime", -1); }
		for (std::vector<Plate>& Carried : hands) { for (Plate& Entry : Carried) { Entry.age += Seconds / host.Mult("Kitchen.FreshTime", -1); } }
	}

	// ---------------------------------------------------------------- Plating, drinks, washing up

	bool Sim::StartPlate(int Station, int DishItem, int Player, std::string& Why)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size()) || stations[Station].kind != StationKind::Plating) { return false; }
		if (DishItem < 0 || data.items[DishItem].kind != ItemKind::Dish) { return false; }
		if (static_cast<int>(pass.size()) >= data.cfg.passSlots) { Why = "The pass is full. Take a plate to its table."; return false; }
		if (cleanPlates <= 0) { Why = "No clean plates. Wash some at the sink."; return false; }
		const DishDef& Dish = data.dishes[data.items[DishItem].def];
		if (!HasAll(Dish.inputs, Why)) { return false; }
		if (WorkSlot(Station, Player)) { Why = "Finish this plate first."; return false; }
		Slot* Work = FreeSlot(Station);
		if (!Work) { Why = "Someone is plating here."; return false; }
		*Work = Slot();
		Work->serial = nextSerial++;
		Work->state = SlotState::Working;
		Work->making = DishItem;
		Work->player = Player;
		const PlateClaim For = NextLine(DishItem);
		if (For.party >= 0)
		{
			Work->party = parties[For.party].id;
			Work->request = parties[For.party].lines[For.line].request;
		}
		Work->input = Consume(Dish.inputs, &Work->used);
		--cleanPlates;
		return true;
	}

	PlateClaim Sim::NextLine(int Item) const
	{
		// Plates that are done or being made by someone else already have their guest.
		std::vector<PlateLook> Plates;
		for (const std::vector<Plate>& Carried : hands) { for (const Plate& Entry : Carried) { if (Entry.item == Item) { Plates.push_back(LookOf(Entry)); } } }
		for (const Plate& Entry : pass) { if (Entry.item == Item) { Plates.push_back(LookOf(Entry)); } }
		std::vector<PlateClaim> Used;
		for (const StationInst& Inst : stations)
		{
			for (const Slot& Work : Inst.slots)
			{
				if (Work.state != SlotState::Working || Work.making != Item || Work.party < 0) { continue; }
				for (size_t Who = 0; Who < parties.size(); ++Who)
				{
					if (parties[Who].id != Work.party) { continue; }
					for (size_t Row = 0; Row < parties[Who].lines.size(); ++Row)
					{
						const Line& Entry = parties[Who].lines[Row];
						const bool bTaken = std::any_of(Used.begin(), Used.end(), [&](const PlateClaim& Other) { return Other.party == static_cast<int>(Who) && Other.line == static_cast<int>(Row); });
						if (!Entry.bServed && Entry.item == Item && Entry.request == Work.request && !bTaken) { Used.push_back({ static_cast<int>(Who), static_cast<int>(Row) }); break; }
					}
				}
			}
		}
		for (const PlateClaim& Entry : MatchPlates(data, parties, Plates, Used)) { if (Entry.party >= 0) { Used.push_back(Entry); } }
		PlateClaim Best;
		for (size_t Who = 0; Who < parties.size(); ++Who)
		{
			if (parties[Who].state != PartyState::Waiting || (Best.party >= 0 && parties[Best.party].patience <= parties[Who].patience)) { continue; }
			for (size_t Row = 0; Row < parties[Who].lines.size(); ++Row)
			{
				const Line& Entry = parties[Who].lines[Row];
				const bool bTaken = std::any_of(Used.begin(), Used.end(), [&](const PlateClaim& Other) { return Other.party == static_cast<int>(Who) && Other.line == static_cast<int>(Row); });
				if (!Entry.bServed && Entry.item == Item && !bTaken) { Best = { static_cast<int>(Who), static_cast<int>(Row) }; break; }
			}
		}
		return Best;
	}

	void Sim::TickHelper(float Seconds)
	{
		if (!bHelper) { helperWait = 0.f; return; }
		helperWait += Seconds;
		if (helperWait < data.cfg.helperSeconds) { return; }
		// Whoever is running out of patience comes first.
		std::vector<const Party*> Order;
		for (const Party& Who : parties) { if (Who.state == PartyState::Waiting) { Order.push_back(&Who); } }
		std::stable_sort(Order.begin(), Order.end(), [](const Party* A, const Party* B) { return A->patience < B->patience; });
		for (const Party* Who : Order)
		{
			for (const Line& Entry : Who->lines) { if (!Entry.bServed && HelpWith(Entry.item)) { helperWait = 0.f; return; } }
		}
	}

	/** Cooks one open order from what is in the kitchen and puts it on the pass. What the players are busy with stays theirs. */
	bool Sim::HelpWith(int Item)
	{
		const bool bDish = data.items[Item].kind == ItemKind::Dish;
		if (static_cast<int>(pass.size()) >= data.cfg.passSlots || (bDish && cleanPlates <= 0)) { return false; }
		const PlateClaim For = NextLine(Item);
		if (For.party < 0) { return false; }
		const int Wish = parties[For.party].lines[For.line].request;

		Stock Before;
		Before.counts.assign(data.items.size(), 0);
		for (const Batch& Entry : pantry) { Before.counts[Entry.item] += Entry.count; }
		for (const Tub& Entry : mise) { Before.counts[Entry.item] += Entry.count; }
		for (const Tub& Entry : shelf) { Before.counts[Entry.item] += Entry.count; }
		Stock After = Before;
		if (!Reserve(After, Item)) { return false; }
		for (size_t Index = 0; Index < Before.counts.size(); ++Index)
		{
			const int Part = static_cast<int>(Index);
			for (int Unit = After.counts[Index]; Unit < Before.counts[Index]; ++Unit) { TakeOne(Part); }
			// The rest of a batch is put away for the next plate, if there is a place for it.
			const int Rest = After.counts[Index] - Before.counts[Index];
			if (Rest <= 0) { continue; }
			if (data.items[Index].kind == ItemKind::Part) { if (ShelfHasRoom(Part)) { PutShelf(Part, Rest, 95.f); } }
			else if (MiseHasRoom(Part)) { PutMise(Part, Rest, 95.f); }
		}

		Plate Out;
		Out.item = Item;
		Out.quality = Out.plating = 100.f;
		if (bDish)
		{
			const RequestDef* Ask = Wish >= 0 ? &data.requests[Wish] : nullptr;
			Out.salt = SaltFor(data.dishes[data.items[Item].def], Ask);
			if (Ask && Ask->check == "garnish") { Out.garnish = Ask->value; }
			if (Ask && Ask->check == "oil") { Out.bOil = false; }
			if (Ask && Ask->check == "cheese") { Out.bCheese = true; }
			--cleanPlates;
			++today.dishes;
		}
		pass.push_back(Out);
		Raise("Restaurant.Helped", -1, 100.f, -1, Item);
		return true;
	}

	bool Sim::FinishPlate(int Station, int Player, const PlatingInput& Input)
	{
		Slot* Work = WorkSlot(Station, Player);
		if (!Work || Work->making < 0 || stations[Station].kind != StationKind::Plating) { return false; }
		const DishDef& Dish = data.dishes[data.items[Work->making].def];
		// Somebody who asked for less salt is right to want it, so that is what the plate is judged by.
		const int SaltOff = std::abs(Input.salt - SaltFor(Dish, Work->request >= 0 ? &data.requests[Work->request] : nullptr));
		const float SaltScore = SaltOff == 0 ? 100.f : (SaltOff == 1 ? 70.f : (SaltOff == 2 ? 30.f : 0.f));
		const float Look = Clamp(Input.placement, 0.f, 100.f) * .7f + (Input.garnish > 0 ? 20.f : 0.f) + (Input.bWiped ? 10.f : 0.f);

		Plate Out;
		Out.item = Work->making;
		Out.plating = Look;
		Out.salt = Input.salt;
		Out.garnish = std::max(0, std::min(3, Input.garnish));
		Out.bOil = Input.bOil;
		Out.cook = Player;
		if (Input.bCheese)
		{
			const int Cheese = data.Item("Pecorino");
			if (Cheese >= 0 && CountOf(Cheese) > 0) { TakeOne(Cheese); Out.bCheese = true; }
		}
		Out.quality = Clamp(Mix(.6f * Look + .4f * SaltScore, Work->input) + host.Add("Kitchen.QualityBonus", Player), 0.f, 100.f);
		pass.push_back(Out);
		++today.dishes;
		Raise("Kitchen.Plated", Player, Out.quality, -1, Out.item, Station);
		*Work = Slot();
		return true;
	}

	bool Sim::StartDrink(int Station, int DrinkItem, int Player, std::string& Why)
	{
		if (Station < 0 || Station >= static_cast<int>(stations.size()) || stations[Station].kind != StationKind::Bar) { return false; }
		if (DrinkItem < 0 || data.items[DrinkItem].kind != ItemKind::Drink) { return false; }
		if (!IsUnlocked(DrinkItem)) { Why = "Earn more Reputation to unlock this."; return false; }
		if (static_cast<int>(pass.size()) >= data.cfg.passSlots) { Why = "The pass is full."; return false; }
		const DrinkDef& Drink = data.drinks[data.items[DrinkItem].def];
		if (!HasAll(Drink.inputs, Why)) { return false; }
		if (WorkSlot(Station, Player)) { Why = "Finish this drink first."; return false; }
		Slot* Work = FreeSlot(Station);
		if (!Work) { Why = "Someone is using the bar."; return false; }
		*Work = Slot();
		Work->serial = nextSerial++;
		Work->state = SlotState::Working;
		Work->making = DrinkItem;
		Work->player = Player;
		Work->input = Consume(Drink.inputs, &Work->used);
		return true;
	}

	bool Sim::FinishDrink(int Station, int Player, float Score)
	{
		Slot* Work = WorkSlot(Station, Player);
		if (!Work || Work->making < 0 || stations[Station].kind != StationKind::Bar) { return false; }
		Plate Out;
		Out.item = Work->making;
		Out.quality = Clamp(Mix(Clamp(Score, 0.f, 100.f), Work->input) + host.Add("Kitchen.QualityBonus", Player), 0.f, 100.f);
		Out.plating = Out.quality;
		Out.cook = Player;
		pass.push_back(Out);
		Raise("Bar.DrinkMade", Player, Out.quality, -1, Out.item, Station);
		*Work = Slot();
		return true;
	}

	bool Sim::WashPlate(int Player)
	{
		if (dirtyPlates <= 0) { return false; }
		--dirtyPlates;
		++cleanPlates;
		Raise("Kitchen.DishWashed", Player);
		return true;
	}

	// ---------------------------------------------------------------- Carrying

	std::vector<Plate>& Sim::Hands(int Player)
	{
		const size_t Index = static_cast<size_t>(std::max(0, Player));
		if (hands.size() <= Index) { hands.resize(Index + 1); }
		return hands[Index];
	}

	const std::vector<Plate>& Sim::HandsOf(int Player) const
	{
		static const std::vector<Plate> None;
		return Player >= 0 && Player < static_cast<int>(hands.size()) ? hands[Player] : None;
	}

	int Sim::CarryLimit(int Player) const { return std::max(1, data.cfg.plateCarry + static_cast<int>(host.Add("Player.PlateCarry", Player))); }

	bool Sim::PickUp(int PassIndex, int Player, std::string& Why)
	{
		if (PassIndex < 0 || PassIndex >= static_cast<int>(pass.size())) { return false; }
		std::vector<Plate>& Carried = Hands(Player);
		if (static_cast<int>(Carried.size()) >= CarryLimit(Player)) { Why = "Your hands are full."; return false; }
		Carried.push_back(pass[PassIndex]);
		pass.erase(pass.begin() + PassIndex);
		return true;
	}

	bool Sim::PutBack(int Player)
	{
		std::vector<Plate>& Carried = Hands(Player);
		if (Carried.empty()) { return false; }
		// The pass may run over its size here: a plate is never lost because the shelf was full.
		pass.insert(pass.end(), Carried.begin(), Carried.end());
		Carried.clear();
		return true;
	}

	bool Sim::HandOver(int From, int To, std::string& Why)
	{
		if (From == To || From < 0 || To < 0) { return false; }
		// Grow the list first: a reference taken before would dangle.
		Hands(std::max(From, To));
		std::vector<Plate>& Mine = Hands(From);
		std::vector<Plate>& Theirs = Hands(To);
		if (Mine.empty()) { return false; }
		if (static_cast<int>(Theirs.size()) >= CarryLimit(To)) { Why = "Their hands are full."; return false; }
		Theirs.push_back(Mine.front());
		Mine.erase(Mine.begin());
		return true;
	}

	void Sim::DropPlayer(int Player)
	{
		for (StationInst& Inst : stations) { CancelSkill(Inst.id, Player); }
		PutBack(Player);
	}

	bool Sim::RaiseGrade(int Item, int Steps)
	{
		const float Better = 12.f * static_cast<float>(std::max(1, Steps));
		for (size_t Index = pass.size(); Index-- > 0;)
		{
			if (pass[Index].item == Item) { pass[Index].quality = std::min(100.f, pass[Index].quality + Better); return true; }
		}
		for (std::vector<Tub>* Store : { &shelf, &mise })
		{
			for (size_t Index = Store->size(); Index-- > 0;)
			{
				Tub& Entry = (*Store)[Index];
				if (Entry.item == Item) { Entry.quality = std::min(100.f, Entry.quality + Better); return true; }
			}
		}
		return false;
	}
}
