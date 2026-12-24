// What players may see of the restaurant. The server packs it into four short byte strings, and only sends the ones
// that changed. Clients unpack them and let the timers run on until the next one. No Unreal types.
#pragma once

#include "PrSim.h"

#include <string>
#include <vector>

namespace pr
{
	struct SlotView
	{
		SlotState state = SlotState::Empty;
		int op = -1, making = -1, player = -1, heat = 2, serial = 0;
		/** Plating: the group and the wish this plate is for, or -1. */
		int party = -1, request = -1;
		/** Seconds, counted on by the client at Rate. */
		float time = 0.f, rate = 0.f, perfect = 6.f, burn = 12.f;
		std::vector<int> cues;
		bool bNoRoom = false;
	};

	struct StationView
	{
		StationKind kind = StationKind::Board;
		float temp = 20.f;
		std::vector<SlotView> slots;
	};

	/** Pantry, tubs and shelf. Level is the grade (0 to 2) in the pantry and the stars (1 to 5) elsewhere. */
	struct StockView { int item = -1, count = 0, level = 0, days = 0; };

	struct PlateView { int item = -1, stars = 3, salt = 0, garnish = 1; bool bOil = true, bCheese = false; float age = 0.f; };

	struct PartyView
	{
		int id = -1, type = 0, regular = -1, size = 1, table = -1, ticket = 0, hearts = -1, bill = 0, bank = 0;
		PartyState state = PartyState::Arriving;
		float patience = 1.f, drain = 0.f;
		bool bGolden = false, bBread = false, bDessert = false;
		std::vector<Line> lines;
		/** Dishes to suggest to the guest who can't decide. Empty when the next guest knows. */
		std::vector<int> options;
		std::vector<Need> receipt;
		std::string thought;
	};

	struct TableView { int seats = 4, party = -1, dirty = 0; bool bSpill = false, bUnlocked = true; };

	struct MenuView { int item = -1, price = 0, portions = 0, mastery = 1; bool bOn = false, bLocked = false; };

	struct View
	{
		// Kitchen
		std::vector<StationView> stations;
		float ovenCool = 0.f;

		// Stock
		std::vector<StockView> pantry, mise, shelf;
		std::vector<PlateView> pass;
		std::vector<std::vector<PlateView>> hands;
		std::vector<int> carryLimit;
		int cleanPlates = 0, dirtyPlates = 0;

		// Dining
		std::vector<TableView> tables;
		std::vector<PartyView> parties;
		int goodTable = -1;

		// Day
		bool bOpen = false, bLastOrders = false, bServiceOver = false;
		/** Closed for the night. The day stays the old one and dayEvent is already tomorrow's. */
		bool bEvening = false;
		float clock = 9.f, rating = 3.f;
		int day = 1, streak = 0, dayEvent = 0, nextEvent = 0, special = -1, dishLimit = 6, drinkLimit = 4;
		std::vector<MenuView> menu;
		Report report;
		/** How many days ended since the server started, so clients know when to show the report. */
		int reports = 0;

		/** Lets the timers run on between updates. */
		void Tick(const Data& D, float Seconds);

		int CountOf(const Data& D, int Item) const;
		bool HasAll(const Data& D, const std::vector<Need>& Needs) const;
		const PartyView* FindParty(int Id) const;
		const std::vector<PlateView>& Hands(int Player) const;
		/** The slot this player is working at, or null. */
		const SlotView* WorkOf(int Player, int& OutStation) const;
		/** Items the open tickets still need, one entry per item, including the parts that must be made first. */
		std::vector<bool> Wanted(const Data& D) const;
		/** The table number each finished plate goes to, or -1. No guest is counted twice. */
		struct Plan { std::vector<int> pass; std::vector<std::vector<int>> hands; };
		Plan Destinations(const Data& D) const;
		/** Farm goods that are missing before one portion of this can be made. */
		std::vector<int> Missing(const Data& D, int Item) const;
	};

	enum class Section { Kitchen, Stock, Dining, Day, Count };

	/** With bTimers off, running clocks are left out: two strings are equal when nothing really changed. */
	std::string Pack(const Sim& From, Section Part, int Players, int Reports, bool bTimers);
	/** False, and the view unchanged, when the bytes are damaged or from another version. */
	bool Unpack(View& To, const Data& D, Section Part, const uint8_t* Bytes, size_t Size);
}
