#include "PrData.h"

#include "PrJson.h"

#include <algorithm>

namespace pr
{
	namespace DataDetail
	{
		template <typename T>
		int FindId(const std::vector<T>& List, const std::string& Id)
		{
			for (size_t Index = 0; Index < List.size(); ++Index)
			{
				if (List[Index].id == Id) { return static_cast<int>(Index); }
			}
			return -1;
		}

		static bool Has(const std::vector<std::string>& Tags, const std::string& Tag)
		{
			return std::find(Tags.begin(), Tags.end(), Tag) != Tags.end();
		}

		static std::vector<std::string> Texts(const Json& Node)
		{
			std::vector<std::string> Out;
			for (const Json& Entry : Node.items) { Out.push_back(Entry.Str()); }
			return Out;
		}

		static std::vector<float> Floats(const Json& Node)
		{
			std::vector<float> Out;
			for (const Json& Entry : Node.items) { Out.push_back(Entry.F()); }
			return Out;
		}

		static int EnumByName(const std::string& Name, const char* const* Names, int Count)
		{
			for (int Index = 0; Index < Count; ++Index)
			{
				if (Name == Names[Index]) { return Index; }
			}
			return -1;
		}

		static const char* const KindNames[] = { "ingredient", "basic", "component", "part", "dish", "drink", "snack" };
		static const char* const StationNames[] = { "Board", "Mortar", "Bench", "Dairy", "Stove", "Oven", "Plating", "Bar", "Sink" };
		static const char* const SkillNames[] = { "chop", "grind", "knead", "heat", "bake", "plate", "pour", "steep", "press", "espresso" };
	}

	using namespace DataDetail;

	bool DishDef::HasTag(const std::string& Tag) const { return Has(tags, Tag); }
	bool DrinkDef::HasTag(const std::string& Tag) const { return Has(tags, Tag); }
	int Data::Item(const std::string& Id) const { return FindId(items, Id); }
	int Data::Op(const std::string& Id) const { return FindId(ops, Id); }
	int Data::Dish(const std::string& Id) const { return FindId(dishes, Id); }
	int Data::Drink(const std::string& Id) const { return FindId(drinks, Id); }
	int Data::Guest(const std::string& Id) const { return FindId(guests, Id); }

	int Data::OpFor(int ItemIndex) const
	{
		for (size_t Index = 0; Index < ops.size(); ++Index)
		{
			if (ops[Index].output == ItemIndex) { return static_cast<int>(Index); }
		}
		return -1;
	}

	bool Data::Load(const std::string& JsonText, std::string& Error)
	{
		*this = Data();
		Json Root;
		if (!Json::Parse(JsonText, Root, Error)) { return false; }

		for (const Json& Node : Root["items"].items)
		{
			ItemDef Def;
			Def.id = Node["id"].Str();
			Def.name = Node["name"].Str();
			const int Kind = EnumByName(Node["kind"].Str(), KindNames, 7);
			if (Kind < 0) { Error = "Unknown kind on item " + Def.id; return false; }
			Def.kind = static_cast<ItemKind>(Kind);
			Def.note = Node["note"].Str();
			Def.tier = Node["tier"].I(1);
			Def.keepDays = Node["keep"].I(1);
			Def.bCold = Node["cold"].B();
			Def.bFromHand = Node["fromHand"].B();
			items.push_back(Def);
		}
		// Dishes and drinks are items too, so hands, pass and tickets share one id space.
		for (const Json& Node : Root["dishes"].items)
		{
			DishDef Def;
			Def.id = Node["id"].Str();
			Def.name = Node["name"].Str();
			Def.italian = Node["italian"].Str();
			Def.course = Node["course"].Str();
			Def.vessel = Node["vessel"].Str();
			Def.mesh = Node["mesh"].Str();
			Def.tier = Node["tier"].I(1);
			Def.price = Node["price"].I();
			Def.salt = Node["salt"].I();
			Def.tags = Texts(Node["tags"]);
			Def.item = static_cast<int>(items.size());
			ItemDef AsItem;
			AsItem.id = Def.id; AsItem.name = Def.name; AsItem.kind = ItemKind::Dish;
			AsItem.tier = Def.tier; AsItem.bCold = Def.HasTag("cold"); AsItem.def = static_cast<int>(dishes.size());
			items.push_back(AsItem);
			dishes.push_back(Def);
		}
		for (const Json& Node : Root["drinks"].items)
		{
			DrinkDef Def;
			Def.id = Node["id"].Str();
			Def.name = Node["name"].Str();
			Def.italian = Node["italian"].Str();
			Def.vessel = Node["vessel"].Str();
			Def.tier = Node["tier"].I(1);
			Def.price = Node["price"].I();
			Def.tags = Texts(Node["tags"]);
			Def.fill = Node["fill"].F();
			Def.rate = Node["rate"].F();
			Def.time = Node["time"].F();
			Def.window = Node["window"].F();
			Def.presses = Node["presses"].I();
			const int SkillIndex = EnumByName(Node["skill"].Str(), SkillNames, 10);
			if (SkillIndex < 0) { Error = "Unknown skill on drink " + Def.id; return false; }
			Def.skill = static_cast<Skill>(SkillIndex);
			Def.item = static_cast<int>(items.size());
			ItemDef AsItem;
			AsItem.id = Def.id; AsItem.name = Def.name; AsItem.kind = ItemKind::Drink;
			AsItem.tier = Def.tier; AsItem.bCold = !Def.HasTag("warm"); AsItem.def = static_cast<int>(drinks.size());
			items.push_back(AsItem);
			drinks.push_back(Def);
		}

		// Saves, tickets and the farm all name things by id, so two things must never share one.
		for (size_t Index = 0; Index < items.size(); ++Index)
		{
			if (Item(items[Index].id) != static_cast<int>(Index)) { Error = "Two things are called " + items[Index].id; return false; }
		}

		const auto ReadNeeds = [&](const Json& Node, std::vector<Need>& Out, const std::string& Owner) -> bool
		{
			for (size_t Index = 0; Index < Node.keys.size(); ++Index)
			{
				Need Entry;
				Entry.item = Item(Node.keys[Index]);
				Entry.count = Node.items[Index].I(1);
				if (Entry.item < 0) { Error = Owner + " needs unknown item " + Node.keys[Index]; return false; }
				Out.push_back(Entry);
			}
			return true;
		};

		for (const Json& Node : Root["ops"].items)
		{
			OpDef Def;
			Def.id = Node["id"].Str();
			Def.name = Node["name"].Str();
			const int Station = EnumByName(Node["station"].Str(), StationNames, 9);
			const int SkillIndex = EnumByName(Node["skill"].Str(), SkillNames, 10);
			if (Station < 0 || SkillIndex < 0) { Error = "Unknown station or skill on step " + Def.id; return false; }
			Def.station = static_cast<StationKind>(Station);
			Def.skill = static_cast<Skill>(SkillIndex);
			if (!ReadNeeds(Node["inputs"], Def.inputs, Def.id)) { return false; }
			Def.output = Item(Node["output"].Str());
			if (Def.output < 0) { Error = "Step " + Def.id + " makes unknown item " + Node["output"].Str(); return false; }
			Def.portions = Node["portions"].I(1);
			Def.rest = Node["rest"].F();
			Def.repeats = Node["cuts"].I(Node["turns"].I(Node["presses"].I()));
			Def.pace = Node["bpm"].F(Node["speed"].F());
			Def.time = Node["time"].F();
			Def.burn = Node["burn"].F(12.f);
			Def.heat = Node["heat"].I();
			Def.tempLow = Node["tempLow"].F();
			Def.tempHigh = Node["tempHigh"].F();
			for (const Json& CueNode : Node["cues"].items)
			{
				Cue Entry;
				Entry.at = CueNode["at"].F();
				Entry.act = CueNode["do"].Str();
				Def.cues.push_back(Entry);
			}
			ops.push_back(Def);
		}

		for (const Json& Node : Root["requests"].items)
		{
			RequestDef Def;
			Def.id = Node["id"].Str(); Def.say = Node["say"].Str(); Def.check = Node["check"].Str(); Def.value = Node["value"].I();
			requests.push_back(Def);
		}
		for (size_t Index = 0; Index < dishes.size(); ++Index)
		{
			const Json& Node = Root["dishes"].items[Index];
			DishDef& Def = dishes[Index];
			if (!ReadNeeds(Node["inputs"], Def.inputs, Def.id)) { return false; }
			Def.garnish = Item(Node["garnish"].Str());
			if (Def.garnish < 0) { Error = "Unknown garnish on " + Def.id; return false; }
			for (const Json& Entry : Node["requests"].items)
			{
				const int Request = FindId(requests, Entry.Str());
				if (Request < 0) { Error = "Unknown request on " + Def.id; return false; }
				Def.requests.push_back(Request);
			}
		}
		for (size_t Index = 0; Index < drinks.size(); ++Index)
		{
			if (!ReadNeeds(Root["drinks"].items[Index]["inputs"], drinks[Index].inputs, drinks[Index].id)) { return false; }
		}

		for (const Json& Node : Root["guests"].items)
		{
			GuestDef Def;
			Def.id = Node["id"].Str(); Def.name = Node["name"].Str(); Def.focus = Node["focus"].Str(); Def.desc = Node["desc"].Str();
			Def.likes = Texts(Node["likes"]); Def.dislikes = Texts(Node["dislikes"]);
			Def.weight = Node["weight"].I(); Def.minTier = Node["minTier"].I(1);
			if (Node["party"].items.size() == 2) { Def.partyMin = Node["party"].items[0].I(1); Def.partyMax = Node["party"].items[1].I(1); }
			Def.patience = Node["patience"].F(1.f); Def.eat = Node["eat"].F(1.f); Def.spend = Node["spend"].F(1.f);
			Def.tip = Node["tip"].F(1.f); Def.spill = Node["spill"].F(.08f); Def.aura = Node["aura"].F(); Def.rep = Node["rep"].I(1);
			guests.push_back(Def);
		}
		for (const Json& Node : Root["regulars"].items)
		{
			RegularDef Def;
			Def.id = Node["id"].Str(); Def.name = Node["name"].Str(); Def.note = Node["note"].Str(); Def.day = Node["day"].I(1);
			Def.guest = Guest(Node["guest"].Str()); Def.dish = Dish(Node["dish"].Str()); Def.drink = Drink(Node["drink"].Str());
			if (Def.guest < 0 || Def.dish < 0 || Def.drink < 0) { Error = "Unknown guest, dish or drink on regular " + Def.id; return false; }
			regulars.push_back(Def);
		}
		for (const Json& Node : Root["dayEvents"].items)
		{
			DayEventDef Def;
			Def.id = Node["id"].Str(); Def.name = Node["name"].Str(); Def.desc = Node["desc"].Str(); Def.want = Texts(Node["want"]);
			Def.weight = Node["weight"].I(); Def.minTier = Node["minTier"].I(1); Def.party = Node["party"].I();
			Def.guests = Node["guests"].F(1.f); Def.patience = Node["patience"].F(1.f); Def.spill = Node["spill"].F(1.f); Def.bCritic = Node["critic"].B();
			dayEvents.push_back(Def);
		}

		const Json& C = Root["config"];
		const auto SetF = [&C](const char* Key, float& Out) { Out = C[Key].F(Out); };
		const auto SetI = [&C](const char* Key, int& Out) { Out = C[Key].I(Out); };
		SetF("patienceQueue", cfg.patienceQueue); SetF("patienceOrder", cfg.patienceOrder); SetF("patienceFood", cfg.patienceFood); SetF("patienceBill", cfg.patienceBill);
		SetF("readTime", cfg.readTime); SetF("eatTime", cfg.eatTime); SetF("drinkMoodGain", cfg.drinkMoodGain); SetF("breadSlow", cfg.breadSlow);
		SetF("baseArrival", cfg.baseArrival); SetF("arrivalMin", cfg.arrivalMin); SetF("seatAfter", cfg.seatAfter);
		SetF("passFresh", cfg.passFresh); SetF("passCold", cfg.passCold); SetF("warmerHold", cfg.warmerHold);
		SetF("ovenCool", cfg.ovenCool); SetF("ovenLog", cfg.ovenLog); SetF("ovenMax", cfg.ovenMax); SetF("ovenStart", cfg.ovenStart);
		SetF("burnFire", cfg.burnFire); SetF("cueWindow", cfg.cueWindow); SetF("helperSeconds", cfg.helperSeconds); SetF("perfectWindow", cfg.perfectWindow); SetF("dirtyRoom", cfg.dirtyRoom);
		SetF("hourSeconds", cfg.hourSeconds); SetF("open", cfg.open); SetF("lastOrders", cfg.lastOrders); SetF("close", cfg.close);
		SetF("specialPrice", cfg.specialPrice); SetF("specialDemand", cfg.specialDemand); SetF("masteryPrice", cfg.masteryPrice); SetF("masteryWindow", cfg.masteryWindow);
		SetI("maxQueue", cfg.maxQueue); SetI("busyBase", cfg.busyBase); SetI("busyPerPlayer", cfg.busyPerPlayer); SetI("plates", cfg.plates); SetI("platesPerTable", cfg.platesPerTable); SetI("plateCarry", cfg.plateCarry); SetI("passSlots", cfg.passSlots); SetI("shelfSlots", cfg.shelfSlots);
		SetI("miseSlots", cfg.miseSlots); SetI("miseMax", cfg.miseMax); SetI("menuMin", cfg.menuMin); SetI("menuMax", cfg.menuMax); SetI("drinkMax", cfg.drinkMax); SetI("pantryKeep", cfg.pantryKeep);
		if (!ReadNeeds(C["starter"], cfg.starter, "The starter pantry")) { return false; }
		cfg.reputationTiers = Floats(C["reputationTiers"]); cfg.lunch = Floats(C["lunch"]); cfg.dinner = Floats(C["dinner"]);
		cfg.playerScale = Floats(C["playerScale"]); cfg.teamShare = Floats(C["teamShare"]); cfg.masteryXp = Floats(C["masteryXp"]);
		cfg.streakSteps = Floats(C["streakSteps"]); cfg.streakTips = Floats(C["streakTips"]);
		if (cfg.lunch.size() != 2 || cfg.dinner.size() != 2 || cfg.playerScale.empty() || cfg.masteryXp.empty()
			|| cfg.reputationTiers.empty() || cfg.streakSteps.size() != cfg.streakTips.size())
		{
			Error = "The config section is missing a list";
			return false;
		}
		return true;
	}
}
