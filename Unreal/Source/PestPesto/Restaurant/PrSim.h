// The restaurant's rules: pantry, prep tubs, cooking steps, plating, guests, bills, ratings and the daily report.
// Server only. Unreal actors call the actions, tick it and mirror its state. No Unreal types, so it is unit tested
// and simulated outside the engine (tools/restaurant_tests).
#pragma once

#include "PrData.h"

#include <cstdint>
#include <string>
#include <vector>

namespace pr
{
	/** Something the outside world should react to: pay the bank, play a sound, tell the upgrades. */
	struct GameEvent
	{
		/** Same ids as UPestEffects::Notify (Dining.Paid, Kitchen.Cooked...), plus Restaurant.* for local use. */
		std::string id;
		int player = -1;
		int party = -1;
		int table = -1;
		int station = -1;
		int item = -1;
		float value = 0.f;
		std::string text;
	};

	/** What the simulation needs from the game around it. */
	class Host
	{
	public:
		virtual ~Host() = default;
		virtual float Mult(const char* Stat, int Player) const { (void)Stat; (void)Player; return 1.f; }
		virtual float Add(const char* Stat, int Player) const { (void)Stat; (void)Player; return 0.f; }
		virtual bool Flag(const char* Id, int Player) const { (void)Id; (void)Player; return false; }
		virtual int Reputation() const { return 0; }
		virtual void OnEvent(const GameEvent& Event) { (void)Event; }
	};

	struct Random
	{
		uint32_t state = 0x9E3779B9u;
		uint32_t Next();
		/** 0 (included) to 1 (excluded). */
		float Unit();
		/** Low to High, both included. */
		int Range(int Low, int High);
	};

	/** Raw ingredients in the pantry. */
	struct Batch { int item = -1; int grade = 0; int count = 0; int age = 0; };

	/** A prep tub or a finished pan on the shelf. */
	struct Tub { int item = -1; int count = 0; float quality = 0.f; int age = 0; float held = 0.f; };

	/** One thing a job took, and exactly what it was, so walking away puts the same thing back. */
	struct TakenFood { int item = -1, grade = 0, age = 0; float quality = 80.f, held = 0.f; };

	/** A finished plate or glass. */
	struct Plate
	{
		int item = -1;
		float quality = 0.f;
		float plating = 0.f;
		int salt = 0, garnish = 1;
		bool bOil = true, bCheese = false;
		/** Seconds since it was finished. */
		float age = 0.f;
		int cook = -1;
	};

	enum class SlotState { Empty, Working, Resting, Cooking, Ready, Overcooking, Burnt, Fire };

	/** One place on a station: a pan, an oven deck, a spot on the board. */
	struct Slot
	{
		SlotState state = SlotState::Empty;
		int op = -1;
		/** For Plating and Bar: the dish or drink item being made. */
		int making = -1;
		int player = -1;
		/** Seconds, or cooked seconds while on heat. */
		float time = 0.f;
		int heat = 2;
		float input = 0.f, skill = 0.f, mistakes = 0.f;
		/** 0 waiting, 1 done, 2 missed. */
		std::vector<int> cues;
		std::vector<TakenFood> used;
		/** Plating: the group and the special wish this plate is for, or -1. */
		int party = -1, request = -1;
		/** Ready but there is no free tub yet. */
		bool bNoRoom = false;
		/** New for every start, so a client can tell one job from the next. */
		int serial = 0;
		/** How fast time runs here right now, for clients that count along. */
		float rate = 0.f;
	};

	struct StationInst
	{
		int id = -1;
		StationKind kind = StationKind::Board;
		std::vector<Slot> slots;
		/** Oven only, in degrees C. */
		float temp = 20.f;
	};

	enum class PartyState { Arriving, Queueing, ToTable, Reading, ReadyToOrder, Waiting, Eating, WantsBill, Leaving, StormedOut };

	struct Line
	{
		int guest = 0;
		int item = -1;
		int request = -1;
		bool bDrink = false;
		bool bServed = false;
		/** The kitchen has run out of what this needs. */
		bool bGone = false;
	};

	struct GuestSeat
	{
		int dish = -1, drink = -1, dessert = -1, request = -1;
		bool bUndecided = false, bOrdered = false;
		/** The three dishes offered when undecided. */
		std::vector<int> options;
		std::vector<Plate> had;
		bool bRequestMet = true;
		/** Stars lost to things that went wrong at the table, such as a dessert that never came. */
		float upset = 0.f;
		int stars = 0;
	};

	struct Party
	{
		int id = -1;
		int type = 0;
		int regular = -1;
		bool bGolden = false;
		std::vector<GuestSeat> guests;
		PartyState state = PartyState::Arriving;
		/** Seconds in this state. */
		float time = 0.f;
		float patience = 1.f;
		int table = -1;
		int ticket = 0;
		std::vector<Line> lines;
		bool bBread = false, bDessertRound = false;
		float patienceSum = 0.f, patienceSamples = 0.f;
		int wrongBills = 0;
		int bill = 0;
		/** What each plate cost on the receipt. Adds up to the bill. */
		std::vector<Need> receipt;
		/** Patience lost per second right now. */
		float drain = 0.f;
		std::vector<int> servers;
		std::string thought;
	};

	struct Table
	{
		int seats = 4;
		int party = -1;
		int dirty = 0;
		bool bSpill = false;
		bool bUnlocked = true;
	};

	struct Report
	{
		int day = 0, guests = 0, lost = 0, earned = 0, perfect = 0, dishes = 0, burnt = 0, reputation = 0, bestStreak = 0, compost = 0;
		float tips = 0.f, starSum = 0.f;
		std::vector<std::string> reviews;
		std::vector<int> soldByItem;
		int bestItem = -1;
		std::string tomorrow;
		float Stars() const { return guests > 0 ? starSum / static_cast<float>(guests) : 0.f; }
	};

	/** What the player did at the plating counter. */
	struct PlatingInput
	{
		/** 0 to 100, how neatly the parts were placed. */
		float placement = 75.f;
		int salt = 0;
		int garnish = 1;
		bool bOil = true, bCheese = false, bWiped = true;
	};

	/** What can be seen on a finished plate. Plate and PlateView both turn into this. */
	struct PlateLook { int item = -1, salt = 0, garnish = 1; bool bOil = true, bCheese = false; };

	template <class PlateType> PlateLook LookOf(const PlateType& From) { return { From.item, From.salt, From.garnish, From.bOil, From.bCheese }; }

	/** Pinches of salt a dish wants, with a guest's wish taken into account. */
	int SaltFor(const DishDef& Dish, const RequestDef* Wish);
	/** Whether a plate is what this order line asked for. A line without a wish is always met. */
	bool MeetsWish(const Data& D, const Line& Entry, const PlateLook& Seen);

	/** An open order line: indexes into the list of parties and their lines, or -1. */
	struct PlateClaim { int party = -1, line = -1; };

	/** Decides which guest every plate is for: a met wish first, then a guest without one, then whoever is most impatient.
	 *  No line is given away twice, so two soups on the pass never point at the same guest. Works for Party and PartyView. */
	template <class PartyType> std::vector<PlateClaim> MatchPlates(const Data& D, const std::vector<PartyType>& Parties, const std::vector<PlateLook>& Plates, std::vector<PlateClaim> Used = {})
	{
		std::vector<PlateClaim> Out;
		for (const PlateLook& Seen : Plates)
		{
			PlateClaim Best;
			int BestFit = -1;
			for (size_t Who = 0; Who < Parties.size(); ++Who)
			{
				if (Parties[Who].state != PartyState::Waiting) { continue; }
				for (size_t Row = 0; Row < Parties[Who].lines.size(); ++Row)
				{
					const Line& Entry = Parties[Who].lines[Row];
					if (Entry.bServed || Entry.item != Seen.item) { continue; }
					bool bTaken = false;
					for (const PlateClaim& Other : Used) { bTaken = bTaken || (Other.party == static_cast<int>(Who) && Other.line == static_cast<int>(Row)); }
					if (bTaken) { continue; }
					const int Fit = Entry.request < 0 ? 1 : (MeetsWish(D, Entry, Seen) ? 2 : 0);
					if (Fit > BestFit || (Fit == BestFit && Parties[Who].patience < Parties[static_cast<size_t>(Best.party)].patience))
					{
						BestFit = Fit;
						Best = { static_cast<int>(Who), static_cast<int>(Row) };
					}
				}
			}
			Out.push_back(Best);
			if (Best.party >= 0) { Used.push_back(Best); }
		}
		return Out;
	}

	class Sim
	{
	public:
		Sim(const Data& InData, Host& InHost, uint32_t Seed);

		// ---- Setup
		int AddStation(StationKind Kind, int BaseSlots = 1);
		int AddTable(int Seats, bool bUnlocked = true);
		/** Plates the house owns. A bigger room comes with more of them. */
		int PlateStock() const;
		/** Bills and Reputation gains count this many times for the team that is here now, so small teams keep up. An empty teamShare list switches it off. */
		float TeamShare() const;
		/** What the bank gets of a bill. */
		int BankPart(int Bill) const;
		void SetPlayers(int Count) { players = Count < 1 ? 1 : Count; }
		/** The first Count tables are in use. A table with guests stays until they left. */
		void SetTables(int Count);
		/** A player left the game: their work goes back and their plates return to the pass. */
		void DropPlayer(int Player);

		// ---- Day
		void Tick(float Seconds);
		/** Somebody else in the kitchen: open orders cook themselves from the pantry, one after the other and perfectly. */
		bool bHelper = false;
		/** Flips the OPEN sign. Needs a menu. */
		bool Open(std::string& Why);
		/** Ends the day once the last guest left: ages food, rolls tomorrow and returns the report. */
		bool EndDay();
		/** A day without service: the night passes, food ages, and there is no report. */
		void SkipDay();
		/** Fills the pantry of a new trattoria. */
		void Welcome();
		/** Someone closed early: no new guests, the seated ones stay. */
		void LastCall() { if (bOpen) { clock = clock < data.cfg.lastOrders ? data.cfg.lastOrders : clock; } }
		bool IsOpen() const { return bOpen; }
		bool IsServiceOver() const;
		float Clock() const { return clock; }
		bool IsLastOrders() const { return bOpen && clock >= data.cfg.lastOrders; }

		// ---- Pantry and menu
		void Deposit(int Item, int Grade, int Count);
		int PantryCount(int Item) const;
		/** Portions of a dish or drink that could still be sold: finished ones and those the stock allows, after everything already ordered. Stops counting at Limit. */
		int Available(int Item, int Limit = 30) const;
		/** Available for a list of items. Each is counted on its own, so two dishes can count the same tomatoes. */
		std::vector<int> Portions(const std::vector<int>& Items, int Limit = 30) const;
		bool SetOnMenu(int Item, bool bOn, std::string& Why);
		bool SetSpecial(int Dish);
		bool IsUnlocked(int Item) const;
		int Tier() const;

		// ---- Cooking. Every action returns false and a sentence for the player when it can't be done.
		bool CanStart(int Station, int Op, int Player, std::string& Why) const;
		bool StartOp(int Station, int Op, int Player, std::string& Why);
		/** Ends a hand skill (chop, grind, knead) with its 0 to 100 score. */
		bool FinishSkill(int Station, int Player, float Score);
		/** Walk away from a hand skill: everything goes back where it came from. */
		void CancelSkill(int Station, int Player);
		bool SetHeat(int Station, int SlotIndex, int Level);
		/** Stir, flip, turn... Good when a cue is due. */
		bool DoCue(int Station, int SlotIndex, int Player);
		/** Takes a pan or tray off the heat, or clears a burnt one. */
		bool Take(int Station, int SlotIndex, int Player, std::string& Why);
		bool AddLog(int Station);
		bool PutOutFire(int Station, int SlotIndex, int Player);
		bool StartPlate(int Station, int DishItem, int Player, std::string& Why);
		bool FinishPlate(int Station, int Player, const PlatingInput& Input);
		bool StartDrink(int Station, int DrinkItem, int Player, std::string& Why);
		bool FinishDrink(int Station, int Player, float Score);
		bool WashPlate(int Player);
		bool DiscardTub(int TubIndex);
		bool DiscardShelf(int ShelfIndex);
		/** Scrapes a plate on the pass into the compost, so leftovers never block it. */
		bool DiscardPlate(int PassIndex);

		// ---- Carrying and service
		bool PickUp(int PassIndex, int Player, std::string& Why);
		bool PutBack(int Player);
		/** Gives the first plate that fits to a teammate. */
		bool HandOver(int From, int To, std::string& Why);
		int CarryLimit(int Player) const;
		std::vector<Plate>& Hands(int Player);
		const std::vector<Plate>& HandsOf(int Player) const;
		/** The party walked to its table or to the queue. */
		void NotifyArrived(int PartyId);
		void NotifyGone(int PartyId);
		bool Seat(int PartyId, int TableIndex, int Player, std::string& Why);
		/** Writes down the next guest's order. Returns the guest index, or -1. An undecided guest needs Suggest. */
		int TakeOrder(int PartyId, int Player);
		bool Suggest(int PartyId, int Option, int Player);
		/** Hands over everything this table is waiting for. Returns how many plates and glasses were taken. */
		int Serve(int PartyId, int Player, std::string& Why);
		/** The kitchen can't make something this table waits for: they pick again, or do without. */
		bool OfferElse(int PartyId, int Player, std::string& Why);
		bool GiveBread(int PartyId, int Player, std::string& Why);
		bool GiveTreat(int PartyId, int Player, std::string& Why);
		/** The amount typed on the card terminal. */
		bool Pay(int PartyId, int Typed, int Player, std::string& Why);
		bool ClearTable(int TableIndex, int Player);
		bool Mop(int TableIndex, int Player);
		/** Dining.GoodTable: guests here wait and tip a little better. */
		bool SetGoodTable(int TableIndex, int Player);

		// ---- Actions asked for by upgrades. They never raise events for the upgrades to answer.
		void AddPatience(int PartyId, float Amount);
		void CleanTable(int TableIndex);
		/** Makes the newest plate or batch of an item better, one step per grade. */
		bool RaiseGrade(int Item, int Steps);
		int SpawnParty(int Type, int Size, bool bGolden, int Regular = -1);

		// ---- Reading
		const Data& Defs() const { return data; }
		const Party* FindParty(int Id) const;
		static int StarsFor(float Quality);
		int MasteryLevel(int Dish) const;
		float RoomScore() const;
		float Rating() const;
		float PerfectSeconds(int Player, int OpIndex) const;
		float BurnSeconds(int Player, int OpIndex) const { return data.ops[OpIndex].burn * host.Mult("Kitchen.BurnTime", Player); }
		/** Degrees the oven loses each second. */
		float OvenCooling() const { return data.cfg.ovenCool * host.Mult("Kitchen.HeatLoss", -1); }
		int DishLimit() const;
		int DrinkLimit() const;
		int Price(int Item) const;

		/** Can be called at any time. Saved during service, the guests go home and the next morning follows, so sold food stays sold. */
		std::string Save() const;
		bool Load(const std::string& Text, std::string& Error);

		std::vector<StationInst> stations;
		std::vector<Table> tables;
		std::vector<Party> parties;
		std::vector<Batch> pantry;
		std::vector<Tub> mise, shelf;
		std::vector<Plate> pass;
		std::vector<int> menu, drinkMenu;
		int special = -1;
		int cleanPlates = 0, dirtyPlates = 0;
		int day = 1, dayEvent = 0, nextEvent = 0;
		int streak = 0;
		int goodTable = -1;
		/** Service is done and the night has not passed yet. Saved, so nobody serves the same day twice. The game around this code clears it in the morning. */
		bool bServed = false;
		/** Closed, and the day is over: only the night is left. The game around this code knows the hour and sets it. */
		bool bEvening = false;
		Report today, lastReport;
		std::vector<int> hearts, masteryXp;

	private:
		struct Stock { std::vector<int> counts; };

		const Data& data;
		Host& host;
		Random rng;
		bool bOpen = false;
		float clock = 9.f;
		float nextArrival = 5.f;
		float helperWait = 0.f;
		bool bCriticDue = false;
		bool bStreakSaved = false;
		int players = 1;
		int nextParty = 1, nextTicket = 1, nextSerial = 1;
		std::vector<float> recentStars;
		/** Plates lying on each dirty table. They reach the sink when someone clears it. */
		std::vector<int> pendingPlates;
		std::vector<std::vector<Plate>> hands;
		float checkWait = 0.f;

		void Raise(const char* Id, int Player = -1, float Value = 0.f, int PartyId = -1, int Item = -1, int Station = -1, const std::string& Text = std::string());
		int CountOf(int Item) const;
		bool HasAll(const std::vector<Need>& Needs, std::string& Why) const;
		/** Removes inputs and returns their average quality. */
		float Consume(const std::vector<Need>& Needs, std::vector<TakenFood>* Used);
		TakenFood TakeOne(int Item);
		void Restore(const TakenFood& Entry);
		/** Everything in the kitchen, finished or cooking, minus what the open orders will use. */
		Stock OpenStock(bool bReserve = true) const;
		/** Takes one portion out of the stock, or leaves it alone when there isn't enough. */
		bool Reserve(Stock& Left, int Item) const;
		/** Marks the order lines the kitchen can't make any more. */
		void CheckLines();
		/** The open order line the next plate of a dish should be made for. */
		PlateClaim NextLine(int Item) const;
		void PutMise(int Item, int Count, float Quality);
		bool MiseHasRoom(int Item) const;
		/** Counts pans that are still cooking, so nobody starts one that could never leave the stove. */
		bool ShelfHasRoom(int Item) const;
		void PutShelf(int Item, int Count, float Quality);
		void GiveBack(Slot& Work);
		int MiseSlots() const;
		int SlotCount(const StationInst& Station) const;
		Slot* WorkSlot(int Station, int Player);
		Slot* FreeSlot(int Station);
		/** Rolls Kitchen.IngredientSaveChance for a job that just took its ingredients. */
		void MaybeSave(Slot& Work, int Player);
		bool Store(Slot& Work, int StationId);
		void TickStations(float Seconds);
		void TickHeat(StationInst& Station, Slot& Work, float Seconds);
		void TickGuests(float Seconds);
		void TickArrivals(float Seconds);
		void TickHelper(float Seconds);
		bool HelpWith(int Item);
		void Enter(Party& Who, PartyState State);
		void ChooseOrders(Party& Who);
		int PickDish(const Party& Who, const Stock& Left, bool bDessert);
		int PickDrink(const Party& Who, const Stock& Left);
		void WriteLine(Party& Who, int GuestIndex, int Player);
		void AfterServe(Party& Who);
		void AskBill(Party& Who);
		void FinishMeal(Party& Who);
		void RateParty(Party& Who);
		void WalkOut(Party& Who);
		void FreeTable(Party& Who, bool bAte);
		void CleanDishes(int TableIndex);
		bool MakeOne(Stock& Left, int Item, int Depth) const;
		Party* Find(int Id);
		int RollEvent();
		void Overnight();
		void AddReputation(int Amount);
	};
}
