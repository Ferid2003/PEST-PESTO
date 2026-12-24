// The rules behind upgrades, consumables and job levels, in plain C++17 without Unreal headers,
// so tools/tests/effects_test.cpp can test them anywhere. PestEffectsState.cpp connects them to the game.
#pragma once

#include <functional>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace PestFx
{
using Str = std::string;

/** What is true for a player right now. Used by modifiers with a condition. */
enum Condition : unsigned { None = 0, OnFarm = 1, InKitchen = 2, NearTeammate = 4, LastOrders = 8 };

struct Mod
{
	Str Stat;
	std::vector<double> Value;   // one value = per level, more = total at each level
	unsigned When = None;
	double At(int Level) const;
};

struct Trigger
{
	Str On, Do, Match, Status, Item, Scope;
	std::vector<double> Every{1}, Chance{1}, Cooldown{0}, Percent{0}, Power{1}, Count{1}, Radius{0}, Amount{0};
};

struct Path { Str Name, Desc; std::vector<Mod> Mods; std::vector<Trigger> Triggers; };

struct Upgrade
{
	Str Id, Name, Desc, Look, Area, Currency;
	int Tier = 1, Levels = 1;
	bool ComingLater = false;   // shown, but not for sale yet
	double Base = 0, Growth = 1;
	std::vector<Mod> Mods;
	std::vector<Trigger> Triggers;
	std::vector<Path> Paths;
	std::vector<Str> Requires;
	bool Personal() const { return Area == "player"; }
	/** True when every level repeats the first: only plain "per level" stats. */
	bool SameEachLevel() const;
	int Price(int NextLevel) const;
};

struct Status { Str Id, Name, Scope, Until; double Seconds = 0; int Stacks = 1; std::vector<Mod> Mods; };

struct Consumable
{
	Str Id, Name, Desc, Rarity, Scope, UseStyle, Source, Then;
	double Seconds = 0, UseSeconds = 1;
	bool bDay = false, bMeal = false;
	int Cost = 0;
	std::vector<Mod> Mods;
	std::vector<Trigger> Actions;   // only Do and its values are used
};

struct Job { Str Id; std::map<Str, double> Xp; Mod Passive; std::map<int, std::vector<Path>> Perks; };
/** One rarity of the arena drop table: a random item, or Essence when it has no items. */
struct DropTier { Str Rarity; double Weight = 0; int Essence = 0; std::vector<Str> Items; };
/** Something that makes every player roll once, such as a cleared arena. */
struct DropRoll { Str Name; size_t Lowest = 0; };
/** The team counts an event, and every player gets the item at each step. */
struct Goal { Str Id, Name, On, Item; std::vector<int> Steps; };
/** What one roll gave: an item or Essence. Neither when the event has no roll. */
struct Gift { Str Item, Rarity; int Essence = 0; };
struct AreaLevel { Str Name, Gift; bool bHasMod = false; Mod Bonus; };

struct Catalog
{
	std::vector<Upgrade> Upgrades;
	std::map<Str, Status> Statuses;
	std::map<Str, Consumable> Consumables;
	std::vector<Job> Jobs;
	std::map<Str, std::vector<AreaLevel>> Areas;
	std::vector<double> ReputationGates, JobXp;
	std::map<Str, std::pair<int, int>> TaskTips;   // event: Tips, most per day (0 = no cap)
	std::vector<DropTier> DropTiers;               // from Common up
	size_t LuckyFrom = 0;                          // luck helps this tier and the ones above
	double CommonFloor = 0;
	std::map<Str, DropRoll> DropRolls;             // by event
	std::vector<Goal> Goals;
	std::set<Str> Uncapped;
	double ConsumableCap = 3, UpgradeFloor = 0.2;
	int UpgradesPerLevel = 4;
	/** Every stat, event and id as it is spelled here. Unreal names don't keep upper and lower case. */
	std::set<Str> Names;

	const Upgrade* Find(const Str& Id) const;
	const Job* FindJob(const Str& Id) const;
	/** Reads upgrades.json. On failure returns false and says why. */
	bool Load(const Str& Json, Str& Error);
};

/** A running status or consumable. */
struct Active
{
	Str Id;
	bool bConsumable = false;
	double Ends = -1;     // game time, or -1 when an event or the next morning ends it
	int Days = 0;         // mornings left for "until tomorrow" effects
	int Stacks = 1;
	double Power = 1;
};

/** Everything saved and replicated for the team, or for one player. */
struct Owner
{
	std::map<Str, int> Levels;         // upgrade -> level
	std::map<Str, int> Choices;        // upgrade or "Job:5" -> chosen path (0, 1, ...)
	std::set<Str> ChangedToday;        // paths switched since this morning
	std::vector<Active> Actives;
	std::map<Str, int> AreaLevels;     // team only
	std::map<Str, double> Xp;          // players only
	std::map<Str, Str> Variants;       // swappable thing -> the version chosen for it, lower case
	std::set<Str> Unlocks;             // versions earned as a reward, lower case
	int Reputation = 0, Tips = 0, Essence = 0;
	int Day = 0;                       // the team counts days; a player who was away catches up

	std::map<Str, int> Counters;       // server only from here
	std::map<Str, double> LastFired;
	std::map<Str, int> TipsToday;

	int Level(const Str& Id) const;
	/** One line per fact. bServer adds the counters, for the save game. Times are written relative to Now. */
	Str Write(bool bServer, double Now) const;
	void Read(const Str& Text, double Now);
};

/** The part of a swappable thing's version that the rules need. See Swap/PestSwappable.h. */
struct Variant { Str Id, Needs; int Level = 1; };

/** Unreal names ignore upper and lower case, so names that aren't in the catalogue are kept in lower case. */
Str Lower(Str In);
/** Free, bought (Needs is an upgrade at this level) or earned (Needs is in Unlocks). */
bool IsUnlocked(const Variant& What, const Owner& Team, const Owner* Player);
/** Which version to use: the chosen one if it's open, else the last one that was bought or earned, else the one it has now, else the first. -1 = empty list. */
int PickVariant(const std::vector<Variant>& All, const Str& Chosen, const Str& Now, const Owner& Team, const Owner* Player);

/** Something another system has to do. */
struct Action { Str Do, Item, Scope; double Percent = 0, Radius = 0; int Count = 0; };

struct Event
{
	Str Name, Kind;
	Owner* Player = nullptr;     // who did it
	Owner* Other = nullptr;      // the second player of a high five
	double Now = 0;
	std::function<double()> Random;   // 0 to 1
};

enum class Buy { Ok, Unknown, MaxLevel, AreaLocked, NeedsOther, TooExpensive, ComingLater };

struct Rules
{
	const Catalog& Data;
	explicit Rules(const Catalog& In) : Data(In) {}

	double Mult(const Str& Stat, const Owner& Team, const Owner* Player, unsigned Conditions) const;
	double Add(const Str& Stat, const Owner& Team, const Owner* Player, unsigned Conditions) const;

	std::vector<Action> Notify(const Event& What, Owner& Team) const;
	/** One player's drop for this event. */
	Gift Roll(const Str& EventName, const Owner& Team, const Owner* Player, const std::function<double()>& Random) const;
	void CountGoals(const Str& EventName, Owner& Team) const;
	/** Goal steps the team reached that this player hasn't been paid for, one entry per step. Marks them as paid.
	 *  So someone who was still loading, or away for an evening, gets the reward later. */
	std::vector<const Goal*> CollectGoals(const Owner& Team, Owner& Player) const;
	/** False when it can't be used now, and the item stays. */
	bool Use(const Str& Id, Owner& Team, Owner& Player, double Now, std::vector<Action>& Out) const;
	/** Ends effects that ran out. True when something changed. */
	bool Tick(Owner& Who, double Now) const;

	/** Coins is the team bank; personal upgrades are paid from the player's Tips or Essence. */
	Buy CanBuy(const Str& Id, const Owner& Team, const Owner* Player, int Coins) const;
	/** Takes Tips or Essence itself. OutCoins is what the caller must take from the bank. */
	Buy BuyLevel(const Str& Id, Owner& Team, Owner* Player, int Coins, int& OutCoins) const;
	/** Team paths can be switched once a day; the first choice is always free. */
	bool ChoosePath(const Str& UpgradeId, int Index, Owner& Team, Owner* Player) const;
	bool ChoosePerk(const Str& JobId, int AtLevel, int Index, Owner& Player) const;

	int AreaLevel(const Str& Area, const Owner& Team) const;
	/** Raises area levels whose conditions are met. Returns the areas that went up. */
	std::vector<Str> UpdateAreas(Owner& Team) const;
	int JobLevel(const Str& JobId, const Owner& Player) const;

private:
	using ModFn = std::function<void(const Mod&, int Level, double Scale)>;
	using TriggerFn = std::function<void(const Trigger&, int Level, const Str& Key)>;
	void EachMod(const Owner& Who, bool bTeam, const ModFn& Fn) const;
	void EachTrigger(const Owner& Who, const TriggerFn& Fn) const;
	void Grant(Owner& Who, const Active& New, int MaxStacks) const;
	void GrantStatus(const Str& Id, double Power, Owner& Team, Owner* Player, Owner* Other, double Now) const;
	double Total(const Str& Stat, const Owner& Team, const Owner* Player, unsigned Conditions) const;
};
}
