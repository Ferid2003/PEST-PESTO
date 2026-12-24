// Restaurant content (items, cooking steps, dishes, drinks, guests) read from Content/Data/restaurant_data.json.
// Plain C++ without Unreal types: the same code runs in the game and in tools/restaurant_tests.
#pragma once

#include <string>
#include <vector>

namespace pr
{
	/** A Snack is for the team: it goes from the pan into the cook's bag, not to a guest. */
	enum class ItemKind { Ingredient, Basic, Component, Part, Dish, Drink, Snack };
	enum class StationKind { Board, Mortar, Bench, Dairy, Stove, Oven, Plating, Bar, Sink, Count };
	enum class Skill { Chop, Grind, Knead, Heat, Bake, Plate, Pour, Steep, Press, Espresso };

	struct Need { int item = -1; int count = 1; };

	struct ItemDef
	{
		std::string id, name;
		/** Snacks: what it does, in a few words. */
		std::string note;
		ItemKind kind = ItemKind::Ingredient;
		int tier = 1;
		int keepDays = 1;
		/** Served cold, so it never loses heat. */
		bool bCold = false;
		/** A farm machine can use it too, so it only goes into the pantry from the hand, not with the whole bag. */
		bool bFromHand = false;
		/** Index into Data::dishes or Data::drinks for those kinds. */
		int def = -1;
	};

	/** Something the cook must do while a pan or oven is running. */
	struct Cue { float at = 0.f; std::string act; };

	struct OpDef
	{
		std::string id, name;
		StationKind station = StationKind::Board;
		Skill skill = Skill::Chop;
		std::vector<Need> inputs;
		int output = -1;
		int portions = 1;
		/** Seconds the result rests after the skill is done (dough, cheese). */
		float rest = 0.f;
		// Chop: cuts and beats per minute. Grind: turns and turns per second. Knead: presses.
		int repeats = 0;
		float pace = 0.f;
		// Heat and Bake.
		float time = 0.f, burn = 12.f, tempLow = 0.f, tempHigh = 0.f;
		int heat = 0;
		std::vector<Cue> cues;
	};

	struct DishDef
	{
		std::string id, name, italian, course, vessel, mesh;
		int item = -1, tier = 1, price = 0, salt = 0, garnish = -1;
		std::vector<std::string> tags;
		std::vector<Need> inputs;
		std::vector<int> requests;
		bool HasTag(const std::string& Tag) const;
		bool IsDessert() const { return course == "dessert"; }
	};

	struct DrinkDef
	{
		std::string id, name, italian, vessel;
		int item = -1, tier = 1, price = 0, presses = 0;
		Skill skill = Skill::Pour;
		std::vector<std::string> tags;
		std::vector<Need> inputs;
		float fill = 0.f, rate = 0.f, time = 0.f, window = 0.f;
		bool HasTag(const std::string& Tag) const;
	};

	struct RequestDef { std::string id, say, check; int value = 0; };

	struct GuestDef
	{
		std::string id, name, focus, desc;
		std::vector<std::string> likes, dislikes;
		int weight = 0, minTier = 1, partyMin = 1, partyMax = 1, rep = 1;
		float patience = 1.f, eat = 1.f, spend = 1.f, tip = 1.f, spill = .08f, aura = 0.f;
	};

	struct RegularDef { std::string id, name, note; int guest = -1, dish = -1, drink = -1, day = 1; };

	struct DayEventDef
	{
		std::string id, name, desc;
		std::vector<std::string> want;
		int weight = 0, minTier = 1, party = 0;
		float guests = 1.f, patience = 1.f, spill = 1.f;
		bool bCritic = false;
	};

	struct Config
	{
		float patienceQueue = 70, patienceOrder = 75, patienceFood = 200, patienceBill = 60;
		float readTime = 6, eatTime = 22, drinkMoodGain = .25f, breadSlow = .7f;
		float baseArrival = 48, arrivalMin = 12, seatAfter = 15;
		float passFresh = 45, passCold = 120, warmerHold = 180;
		float ovenCool = 2.2f, ovenLog = 120, ovenMax = 450, ovenStart = 20;
		float burnFire = 14, cueWindow = 4, perfectWindow = 6, helperSeconds = 8, dirtyRoom = .5f;
		float hourSeconds = 75, open = 10, lastOrders = 19.5f, close = 20;
		float specialPrice = 1.2f, specialDemand = 2.f, masteryPrice = .04f, masteryWindow = .08f;
		int maxQueue = 4, busyBase = 1, busyPerPlayer = 2, plates = 12, platesPerTable = 3, plateCarry = 2, passSlots = 6, shelfSlots = 8;
		int miseSlots = 12, miseMax = 12, menuMin = 3, menuMax = 6, drinkMax = 4, pantryKeep = 5;
		/** What a new trattoria finds in its pantry. */
		std::vector<Need> starter;
		std::vector<float> reputationTiers, lunch, dinner, playerScale, teamShare, masteryXp, streakSteps, streakTips;
	};

	struct Data
	{
		std::vector<ItemDef> items;
		std::vector<OpDef> ops;
		std::vector<DishDef> dishes;
		std::vector<DrinkDef> drinks;
		std::vector<RequestDef> requests;
		std::vector<GuestDef> guests;
		std::vector<RegularDef> regulars;
		std::vector<DayEventDef> dayEvents;
		Config cfg;

		/** Fills everything from JSON text. Returns false with a readable reason, for example an unknown ingredient id. */
		bool Load(const std::string& JsonText, std::string& Error);

		int Item(const std::string& Id) const;
		int Op(const std::string& Id) const;
		int Dish(const std::string& Id) const;
		int Drink(const std::string& Id) const;
		int Guest(const std::string& Id) const;
		/** Step that makes an item, or -1 when it is farmed. */
		int OpFor(int ItemIndex) const;
	};
}
