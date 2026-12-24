#include "PrView.h"

#include <algorithm>
#include <cmath>

namespace pr
{
	namespace ViewDetail
	{
		static constexpr int Version = 2;

		/** Small numbers take one byte, so a full service stays around a kilobyte. */
		struct Writer
		{
			std::string out;
			void U(unsigned Value)
			{
				while (Value >= 0x80u) { out.push_back(static_cast<char>((Value & 0x7Fu) | 0x80u)); Value >>= 7; }
				out.push_back(static_cast<char>(Value));
			}
			/** Whole numbers from -1 up. */
			void I(int Value) { U(static_cast<unsigned>(std::max(-1, Value) + 1)); }
			void B(bool bValue) { U(bValue ? 1u : 0u); }
			void F(float Value, float Steps) { U(static_cast<unsigned>(std::max(0.f, std::min(1.0e8f, Value * Steps)) + .5f)); }
			void S(const std::string& Value) { U(static_cast<unsigned>(Value.size())); out += Value; }
		};

		struct Reader
		{
			const uint8_t* at;
			const uint8_t* end;
			bool bOk = true;
			unsigned U()
			{
				unsigned Value = 0;
				for (int Shift = 0; Shift < 35; Shift += 7)
				{
					if (at >= end) { bOk = false; return 0; }
					const unsigned Byte = *at++;
					Value |= (Byte & 0x7Fu) << Shift;
					if (!(Byte & 0x80u)) { return Value; }
				}
				bOk = false;
				return 0;
			}
			int I() { return static_cast<int>(U() & 0x7FFFFFFFu) - 1; }
			bool B() { return U() != 0; }
			float F(float Steps) { return static_cast<float>(U()) / Steps; }
			std::string S()
			{
				const size_t Size = U();
				if (Size > static_cast<size_t>(end - at)) { bOk = false; return std::string(); }
				std::string Out(reinterpret_cast<const char*>(at), Size);
				at += Size;
				return Out;
			}
			/** A list length. Every entry takes at least a byte, so a longer list is damaged. */
			size_t N() { const size_t Size = U(); if (Size > static_cast<size_t>(end - at)) { bOk = false; return 0; } return Size; }
			/** An index into Size entries, or -1. */
			int Index(size_t Size) { const int Value = I(); if (Value >= static_cast<int>(Size)) { bOk = false; return -1; } return Value; }
			/** Like Index, but -1 is not allowed either. */
			int Id(size_t Size) { const int Value = Index(Size); if (Value < 0) { bOk = false; return 0; } return Value; }
		};

		static void PutPlate(Writer& W, const Plate& Entry, bool bTimers)
		{
			W.I(Entry.item);
			W.I(Sim::StarsFor(Entry.quality));
			W.I(Entry.salt);
			W.I(Entry.garnish);
			W.B(Entry.bOil);
			W.B(Entry.bCheese);
			W.F(bTimers ? Entry.age : 0.f, 1.f);
		}

		static PlateView GetPlate(Reader& R, const Data& D)
		{
			PlateView Out;
			Out.item = R.Id(D.items.size());
			Out.stars = R.I();
			Out.salt = R.I();
			Out.garnish = R.I();
			Out.bOil = R.B();
			Out.bCheese = R.B();
			Out.age = R.F(1.f);
			return Out;
		}

		static void PutStock(Writer& W, const std::vector<Tub>& From)
		{
			W.U(static_cast<unsigned>(From.size()));
			for (const Tub& Entry : From) { W.I(Entry.item); W.I(Entry.count); W.I(Sim::StarsFor(Entry.quality)); W.I(Entry.age); }
		}

		static std::vector<StockView> GetStock(Reader& R, const Data& D)
		{
			std::vector<StockView> Out(R.N());
			for (StockView& Entry : Out) { Entry.item = R.Id(D.items.size()); Entry.count = R.I(); Entry.level = R.I(); Entry.days = R.I(); }
			return Out;
		}

		static void PackKitchen(Writer& W, const Sim& From, bool bTimers)
		{
			W.F(From.OvenCooling(), 100.f);
			W.U(static_cast<unsigned>(From.stations.size()));
			for (const StationInst& Inst : From.stations)
			{
				W.U(static_cast<unsigned>(Inst.kind));
				W.F(bTimers ? Inst.temp : 0.f, 1.f);
				W.U(static_cast<unsigned>(Inst.slots.size()));
				for (const Slot& Work : Inst.slots)
				{
					W.U(static_cast<unsigned>(Work.state));
					if (Work.state == SlotState::Empty) { continue; }
					W.I(Work.op);
					W.I(Work.making);
					W.I(Work.player);
					W.I(Work.party);
					W.I(Work.request);
					W.I(Work.heat);
					W.I(Work.serial);
					W.F(bTimers ? Work.time : 0.f, 20.f);
					W.F(Work.rate, 100.f);
					W.F(Work.op >= 0 ? From.PerfectSeconds(Work.player, Work.op) : 0.f, 10.f);
					W.F(Work.op >= 0 ? From.BurnSeconds(Work.player, Work.op) : 0.f, 10.f);
					W.U(static_cast<unsigned>(Work.cues.size()));
					for (const int Entry : Work.cues) { W.I(Entry); }
					W.B(Work.bNoRoom);
				}
			}
		}

		static void UnpackKitchen(Reader& R, View& To, const Data& D)
		{
			To.ovenCool = R.F(100.f);
			To.stations.assign(R.N(), StationView());
			for (StationView& Inst : To.stations)
			{
				Inst.kind = static_cast<StationKind>(std::min(R.U(), static_cast<unsigned>(StationKind::Count) - 1u));
				Inst.temp = R.F(1.f);
				Inst.slots.assign(R.N(), SlotView());
				for (SlotView& Work : Inst.slots)
				{
					const unsigned State = R.U();
					if (State > static_cast<unsigned>(SlotState::Fire)) { R.bOk = false; }
					if (!R.bOk) { return; }
					Work.state = static_cast<SlotState>(State);
					if (Work.state == SlotState::Empty) { continue; }
					Work.op = R.Index(D.ops.size());
					Work.making = R.Index(D.items.size());
					Work.player = R.I();
					Work.party = R.I();
					Work.request = R.Index(D.requests.size());
					Work.heat = R.I();
					Work.serial = R.I();
					Work.time = R.F(20.f);
					Work.rate = R.F(100.f);
					Work.perfect = R.F(10.f);
					Work.burn = R.F(10.f);
					Work.cues.assign(R.N(), 0);
					for (int& Entry : Work.cues) { Entry = R.I(); }
					Work.bNoRoom = R.B();
					// Later code reads the step's cues by this list.
					if (Work.op >= 0 && Work.cues.size() > D.ops[Work.op].cues.size()) { R.bOk = false; }
				}
			}
		}

		static void PackStock(Writer& W, const Sim& From, int Players, bool bTimers)
		{
			W.U(static_cast<unsigned>(From.pantry.size()));
			for (const Batch& Entry : From.pantry) { W.I(Entry.item); W.I(Entry.count); W.I(Entry.grade); W.I(Entry.age); }
			PutStock(W, From.mise);
			PutStock(W, From.shelf);
			W.U(static_cast<unsigned>(From.pass.size()));
			for (const Plate& Entry : From.pass) { PutPlate(W, Entry, bTimers); }
			W.U(static_cast<unsigned>(std::max(0, Players)));
			for (int Player = 0; Player < Players; ++Player)
			{
				const std::vector<Plate>& Carried = From.HandsOf(Player);
				W.I(From.CarryLimit(Player));
				W.U(static_cast<unsigned>(Carried.size()));
				for (const Plate& Entry : Carried) { PutPlate(W, Entry, bTimers); }
			}
			W.I(From.cleanPlates);
			W.I(From.dirtyPlates);
		}

		static void UnpackStock(Reader& R, View& To, const Data& D)
		{
			To.pantry = GetStock(R, D);
			To.mise = GetStock(R, D);
			To.shelf = GetStock(R, D);
			To.pass.assign(R.N(), PlateView());
			for (PlateView& Entry : To.pass) { Entry = GetPlate(R, D); }
			const size_t Players = R.N();
			To.hands.assign(Players, {});
			To.carryLimit.assign(Players, 2);
			for (size_t Player = 0; Player < Players; ++Player)
			{
				To.carryLimit[Player] = R.I();
				To.hands[Player].assign(R.N(), PlateView());
				for (PlateView& Entry : To.hands[Player]) { Entry = GetPlate(R, D); }
			}
			To.cleanPlates = R.I();
			To.dirtyPlates = R.I();
		}

		static void PackDining(Writer& W, const Sim& From, bool bTimers)
		{
			W.I(From.goodTable);
			W.U(static_cast<unsigned>(From.tables.size()));
			for (const Table& Entry : From.tables) { W.I(Entry.seats); W.I(Entry.party); W.I(Entry.dirty); W.B(Entry.bSpill); W.B(Entry.bUnlocked); }
			W.U(static_cast<unsigned>(From.parties.size()));
			for (const Party& Who : From.parties)
			{
				W.I(Who.id);
				W.U(static_cast<unsigned>(Who.type));
				W.I(Who.regular);
				W.I(static_cast<int>(Who.guests.size()));
				W.I(Who.table);
				W.I(Who.ticket);
				W.I(Who.regular >= 0 ? From.hearts[Who.regular] : -1);
				W.I(Who.bill);
				W.I(Who.bill > 0 ? From.BankPart(Who.bill) : 0);
				W.U(static_cast<unsigned>(Who.state));
				W.F(bTimers ? Who.patience : 0.f, 250.f);
				W.F(bTimers ? Who.drain : 0.f, 100000.f);
				W.B(Who.bGolden);
				W.B(Who.bBread);
				W.B(Who.bDessertRound);
				W.U(static_cast<unsigned>(Who.lines.size()));
				for (const Line& Entry : Who.lines) { W.I(Entry.guest); W.I(Entry.item); W.I(Entry.request); W.B(Entry.bDrink); W.B(Entry.bServed); W.B(Entry.bGone); }
				const std::vector<int>* Options = nullptr;
				if (Who.state == PartyState::ReadyToOrder)
				{
					for (const GuestSeat& Seated : Who.guests)
					{
						if (Seated.bOrdered) { continue; }
						if (Seated.bUndecided) { Options = &Seated.options; }
						break;
					}
				}
				W.U(Options ? static_cast<unsigned>(Options->size()) : 0u);
				if (Options) { for (const int Item : *Options) { W.I(Item); } }
				W.U(static_cast<unsigned>(Who.receipt.size()));
				for (const Need& Entry : Who.receipt) { W.I(Entry.item); W.I(Entry.count); }
				W.S(Who.thought);
			}
		}

		static void UnpackDining(Reader& R, View& To, const Data& D)
		{
			To.goodTable = R.I();
			To.tables.assign(R.N(), TableView());
			for (TableView& Entry : To.tables) { Entry.seats = R.I(); Entry.party = R.I(); Entry.dirty = R.I(); Entry.bSpill = R.B(); Entry.bUnlocked = R.B(); }
			To.parties.assign(R.N(), PartyView());
			for (PartyView& Who : To.parties)
			{
				Who.id = R.I();
				const unsigned Type = R.U();
				Who.regular = R.Index(D.regulars.size());
				Who.size = R.I();
				Who.table = R.Index(To.tables.size());
				Who.ticket = R.I();
				Who.hearts = R.I();
				Who.bill = R.I();
				Who.bank = R.I();
				const unsigned State = R.U();
				if (Type >= D.guests.size() || State > static_cast<unsigned>(PartyState::StormedOut)) { R.bOk = false; }
				if (!R.bOk) { return; }
				Who.type = static_cast<int>(Type);
				Who.state = static_cast<PartyState>(State);
				Who.patience = R.F(250.f);
				Who.drain = R.F(100000.f);
				Who.bGolden = R.B();
				Who.bBread = R.B();
				Who.bDessert = R.B();
				Who.lines.assign(R.N(), Line());
				for (Line& Entry : Who.lines) { Entry.guest = R.I(); Entry.item = R.Id(D.items.size()); Entry.request = R.Index(D.requests.size()); Entry.bDrink = R.B(); Entry.bServed = R.B(); Entry.bGone = R.B(); }
				Who.options.assign(R.N(), 0);
				for (int& Item : Who.options) { Item = R.Id(D.items.size()); }
				Who.receipt.assign(R.N(), Need());
				for (Need& Entry : Who.receipt) { Entry.item = R.Id(D.items.size()); Entry.count = R.I(); }
				Who.thought = R.S();
			}
		}

		static void PackDay(Writer& W, const Sim& From, int Reports, bool bTimers)
		{
			const Data& D = From.Defs();
			W.B(From.IsOpen());
			W.B(From.IsLastOrders());
			// Closing turned the page of the calendar already, but for the players it is still the same day.
			const bool bEvening = From.bEvening && !From.IsOpen();
			W.B(From.IsServiceOver());
			W.B(bEvening);
			W.F(bTimers ? From.Clock() : 0.f, 100.f);
			W.F(From.Rating(), 10.f);
			W.I(bEvening && From.bServed ? From.day - 1 : From.day);
			W.I(From.streak);
			W.I(bEvening && !From.bServed ? From.nextEvent : From.dayEvent);
			W.I(From.nextEvent);
			W.I(From.special);
			W.I(From.DishLimit());
			W.I(From.DrinkLimit());
			std::vector<int> Items;
			for (const DishDef& Dish : D.dishes) { Items.push_back(Dish.item); }
			for (const DrinkDef& Drink : D.drinks) { Items.push_back(Drink.item); }
			for (int& Item : Items) { if (!From.IsUnlocked(Item)) { Item = -1; } }
			const std::vector<int> Left = From.Portions(Items, 30);
			size_t At = 0;
			const auto Row = [&](int Item, int Mastery)
			{
				const std::vector<int>& Board = Mastery > 0 ? From.menu : From.drinkMenu;
				const bool bLocked = !From.IsUnlocked(Item);
				W.I(Item);
				W.I(From.Price(Item));
				W.I(Left[At++]);
				W.I(std::max(1, Mastery));
				W.B(std::find(Board.begin(), Board.end(), Item) != Board.end());
				W.B(bLocked);
			};
			W.U(static_cast<unsigned>(D.dishes.size() + D.drinks.size()));
			for (size_t Index = 0; Index < D.dishes.size(); ++Index) { Row(D.dishes[Index].item, From.MasteryLevel(static_cast<int>(Index))); }
			for (const DrinkDef& Drink : D.drinks) { Row(Drink.item, 0); }

			W.I(Reports);
			const Report& Last = From.lastReport;
			W.I(Last.day);
			W.I(Last.guests);
			W.I(Last.lost);
			W.I(Last.earned);
			W.I(Last.perfect);
			W.I(Last.dishes);
			W.I(Last.burnt);
			// Reputation can be lost, so it is shifted.
			W.I(std::max(0, Last.reputation + 10000));
			W.I(Last.bestStreak);
			W.I(Last.compost);
			W.F(Last.tips, 10.f);
			W.F(Last.starSum, 10.f);
			W.I(Last.bestItem);
			W.S(Last.tomorrow);
			const size_t Reviews = std::min<size_t>(6, Last.reviews.size());
			W.U(static_cast<unsigned>(Reviews));
			for (size_t Index = Last.reviews.size() - Reviews; Index < Last.reviews.size(); ++Index) { W.S(Last.reviews[Index]); }
		}

		static void UnpackDay(Reader& R, View& To, const Data& D)
		{
			To.bOpen = R.B();
			To.bLastOrders = R.B();
			To.bServiceOver = R.B();
			To.bEvening = R.B();
			To.clock = R.F(100.f);
			To.rating = R.F(10.f);
			To.day = R.I();
			To.streak = R.I();
			To.dayEvent = R.Id(D.dayEvents.size());
			To.nextEvent = R.Id(D.dayEvents.size());
			To.special = R.Index(D.dishes.size());
			To.dishLimit = R.I();
			To.drinkLimit = R.I();
			To.menu.assign(R.N(), MenuView());
			for (MenuView& Entry : To.menu)
			{
				Entry.item = R.Id(D.items.size());
				Entry.price = R.I();
				Entry.portions = R.I();
				Entry.mastery = R.I();
				Entry.bOn = R.B();
				Entry.bLocked = R.B();
			}
			To.reports = R.I();
			To.report = Report();
			To.report.day = R.I();
			To.report.guests = R.I();
			To.report.lost = R.I();
			To.report.earned = R.I();
			To.report.perfect = R.I();
			To.report.dishes = R.I();
			To.report.burnt = R.I();
			To.report.reputation = R.I() - 10000;
			To.report.bestStreak = R.I();
			To.report.compost = R.I();
			To.report.tips = R.F(10.f);
			To.report.starSum = R.F(10.f);
			To.report.bestItem = R.Index(D.items.size());
			To.report.tomorrow = R.S();
			To.report.reviews.assign(R.N(), std::string());
			for (std::string& Entry : To.report.reviews) { Entry = R.S(); }
		}
	}

	using namespace ViewDetail;

	std::string Pack(const Sim& From, Section Part, int Players, int Reports, bool bTimers)
	{
		Writer W;
		W.U(Version);
		switch (Part)
		{
		case Section::Kitchen: PackKitchen(W, From, bTimers); break;
		case Section::Stock: PackStock(W, From, Players, bTimers); break;
		case Section::Dining: PackDining(W, From, bTimers); break;
		case Section::Day: PackDay(W, From, Reports, bTimers); break;
		default: break;
		}
		return W.out;
	}

	bool Unpack(View& To, const Data& D, Section Part, const uint8_t* Bytes, size_t Size)
	{
		Reader R = { Bytes, Bytes + Size };
		if (R.U() != static_cast<unsigned>(Version)) { return false; }
		View Next = To;
		switch (Part)
		{
		case Section::Kitchen: UnpackKitchen(R, Next, D); break;
		case Section::Stock: UnpackStock(R, Next, D); break;
		case Section::Dining: UnpackDining(R, Next, D); break;
		case Section::Day: UnpackDay(R, Next, D); break;
		default: return false;
		}
		if (!R.bOk || R.at != R.end) { return false; }
		To = std::move(Next);
		return true;
	}

	void View::Tick(const Data& D, float Seconds)
	{
		for (StationView& Inst : stations)
		{
			if (Inst.kind == StationKind::Oven) { Inst.temp = std::max(D.cfg.ovenStart, Inst.temp - ovenCool * Seconds); }
			for (SlotView& Work : Inst.slots)
			{
				if (Work.state != SlotState::Empty && Work.state != SlotState::Working && Work.state != SlotState::Burnt && Work.state != SlotState::Fire && !Work.bNoRoom) { Work.time += Work.rate * Seconds; }
			}
		}
		for (PlateView& Entry : pass) { Entry.age += Seconds; }
		for (std::vector<PlateView>& Carried : hands) { for (PlateView& Entry : Carried) { Entry.age += Seconds; } }
		for (PartyView& Who : parties) { Who.patience = std::max(0.f, Who.patience - Who.drain * Seconds); }
		if (bOpen) { clock = std::min(24.f, clock + Seconds / D.cfg.hourSeconds); }
	}

	int View::CountOf(const Data& D, int Item) const
	{
		if (Item < 0) { return 0; }
		if (D.items[Item].kind == ItemKind::Basic) { return 9999; }
		int Total = 0;
		for (const std::vector<StockView>* Store : { &pantry, &mise, &shelf }) { for (const StockView& Entry : *Store) { if (Entry.item == Item) { Total += Entry.count; } } }
		return Total;
	}

	bool View::HasAll(const Data& D, const std::vector<Need>& Needs) const
	{
		for (const Need& Entry : Needs) { if (CountOf(D, Entry.item) < Entry.count) { return false; } }
		return true;
	}

	const PartyView* View::FindParty(int Id) const
	{
		for (const PartyView& Who : parties) { if (Who.id == Id) { return &Who; } }
		return nullptr;
	}

	const std::vector<PlateView>& View::Hands(int Player) const
	{
		static const std::vector<PlateView> None;
		return Player >= 0 && Player < static_cast<int>(hands.size()) ? hands[Player] : None;
	}

	const SlotView* View::WorkOf(int Player, int& OutStation) const
	{
		for (size_t Station = 0; Station < stations.size(); ++Station)
		{
			for (const SlotView& Work : stations[Station].slots)
			{
				if (Work.state == SlotState::Working && Work.player == Player) { OutStation = static_cast<int>(Station); return &Work; }
			}
		}
		return nullptr;
	}

	std::vector<bool> View::Wanted(const Data& D) const
	{
		std::vector<bool> Out(D.items.size(), false);
		std::vector<int> Left(D.items.size(), 0);
		for (size_t Item = 0; Item < D.items.size(); ++Item) { Left[Item] = CountOf(D, static_cast<int>(Item)); }
		for (const PlateView& Entry : pass) { ++Left[Entry.item]; }
		for (const std::vector<PlateView>& Carried : hands) { for (const PlateView& Entry : Carried) { ++Left[Entry.item]; } }
		for (const StationView& Inst : stations)
		{
			for (const SlotView& Work : Inst.slots)
			{
				if (Work.state == SlotState::Empty || Work.state == SlotState::Burnt || Work.state == SlotState::Fire) { continue; }
				if (Work.op >= 0) { Left[D.ops[Work.op].output] += D.ops[Work.op].portions; }
				if (Work.making >= 0) { ++Left[Work.making]; }
			}
		}
		// Walks the recipe down to what is missing. A list instead of recursion keeps the depth safe for any data.
		std::vector<int> Queue;
		for (const PartyView& Who : parties) { for (const Line& Entry : Who.lines) { if (!Entry.bServed) { Queue.push_back(Entry.item); } } }
		for (size_t At = 0; At < Queue.size() && At < 2000; ++At)
		{
			const int Item = Queue[At];
			if (D.items[Item].kind == ItemKind::Basic || Left[Item]-- > 0) { continue; }
			Out[Item] = true;
			const std::vector<Need>* Needs = nullptr;
			const ItemDef& Def = D.items[Item];
			if (Def.kind == ItemKind::Dish) { Needs = &D.dishes[Def.def].inputs; }
			else if (Def.kind == ItemKind::Drink) { Needs = &D.drinks[Def.def].inputs; }
			else
			{
				const int Step = D.OpFor(Item);
				if (Step >= 0) { Needs = &D.ops[Step].inputs; Left[Item] += D.ops[Step].portions; }
			}
			if (Needs) { for (const Need& Entry : *Needs) { for (int Unit = 0; Unit < Entry.count; ++Unit) { Queue.push_back(Entry.item); } } }
		}
		return Out;
	}

	View::Plan View::Destinations(const Data& D) const
	{
		std::vector<PlateLook> Plates;
		for (const std::vector<PlateView>& Carried : hands) { for (const PlateView& Entry : Carried) { Plates.push_back(LookOf(Entry)); } }
		for (const PlateView& Entry : pass) { Plates.push_back(LookOf(Entry)); }
		const std::vector<PlateClaim> Found = MatchPlates(D, parties, Plates);
		size_t At = 0;
		const auto Next = [&]() { const PlateClaim& Entry = Found[At++]; return Entry.party >= 0 ? parties[static_cast<size_t>(Entry.party)].table : -1; };
		Plan Out;
		for (const std::vector<PlateView>& Carried : hands)
		{
			Out.hands.emplace_back();
			for (size_t Index = 0; Index < Carried.size(); ++Index) { Out.hands.back().push_back(Next()); }
		}
		for (size_t Index = 0; Index < pass.size(); ++Index) { Out.pass.push_back(Next()); }
		return Out;
	}

	std::vector<int> View::Missing(const Data& D, int Item) const
	{
		std::vector<int> Out, Left(D.items.size(), 0), Queue(1, Item);
		for (size_t Entry = 0; Entry < D.items.size(); ++Entry) { Left[Entry] = CountOf(D, static_cast<int>(Entry)); }
		for (size_t At = 0; At < Queue.size() && At < 500; ++At)
		{
			const ItemDef& Def = D.items[Queue[At]];
			if (Def.kind == ItemKind::Basic || Left[Queue[At]]-- > 0) { continue; }
			const std::vector<Need>* Needs = nullptr;
			if (Def.kind == ItemKind::Dish) { Needs = &D.dishes[Def.def].inputs; }
			else if (Def.kind == ItemKind::Drink) { Needs = &D.drinks[Def.def].inputs; }
			else if (D.OpFor(Queue[At]) >= 0)
			{
				const OpDef& Step = D.ops[D.OpFor(Queue[At])];
				Needs = &Step.inputs;
				Left[Queue[At]] += Step.portions;
			}
			else if (std::find(Out.begin(), Out.end(), Queue[At]) == Out.end()) { Out.push_back(Queue[At]); }
			if (Needs) { for (const Need& Entry : *Needs) { for (int Unit = 0; Unit < Entry.count; ++Unit) { Queue.push_back(Entry.item); } } }
		}
		return Out;
	}
}
