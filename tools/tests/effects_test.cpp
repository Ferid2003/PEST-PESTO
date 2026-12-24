// Tests for the upgrade rules. Run: python tools/tests/run_effects_test.py
#include "Effects/EffectsCore.h"

#include <cmath>
#include <fstream>
#include <iostream>
#include <iterator>

using namespace PestFx;
static int Bad = 0, Count = 0;
#define EXPECT(X) do { ++Count; if (!(X)) { ++Bad; std::cout << "FAIL line " << __LINE__ << ": " #X "\n"; } } while (0)
static bool Near(double A, double B) { return std::fabs(A - B) < 1e-6; }

int main(int, char** Args)
{
	std::ifstream File(Args[1], std::ios::binary);
	const Str Json((std::istreambuf_iterator<char>(File)), {});
	Catalog Data;
	Str Error;
	EXPECT(Data.Load(Json, Error));
	EXPECT(Data.Upgrades.size() > 80 && Data.Consumables.size() > 30 && Data.Jobs.size() == 4 && Data.Areas.size() == 3);
	Catalog Broken;
	EXPECT(!Broken.Load(Json.substr(0, Json.size() / 2), Error) && !Broken.Load("", Error) && !Broken.Load("{}", Error));

	const Rules R(Data);
	double Dice = 0;
	const auto Fire = [&](const Str& Name, Owner& Team, Owner* Who, double Now = 0, const Str& Kind = "", Owner* Other = nullptr)
	{
		Event E; E.Name = Name; E.Kind = Kind; E.Player = Who; E.Other = Other; E.Now = Now; E.Random = [&] { return Dice; };
		return R.Notify(E, Team);
	};

	{   // nothing owned: neutral
		Owner Team, P;
		EXPECT(Near(R.Mult("Farm.GrowthSpeed", Team, &P, None), 1) && Near(R.Add("Player.Jumps", Team, &P, None), 0));
		EXPECT(Near(R.Mult("No.Such.Stat", Team, nullptr, None), 1));
	}
	{   // upgrades add, consumables multiply and are capped, paths only count at the last level
		Owner Team, P;
		Team.Levels["LivingSoil"] = 4;
		Team.Choices["LivingSoil"] = 1;
		EXPECT(Near(R.Mult("Farm.GrowthSpeed", Team, nullptr, None), 1.32));
		Team.Levels["LivingSoil"] = 5;
		EXPECT(Near(R.Mult("Farm.GrowthSpeed", Team, nullptr, None), 1.65));
		std::vector<Action> Out;
		EXPECT(R.Use("FertileMoon", Team, P, 0, Out) && Near(R.Mult("Farm.GrowthSpeed", Team, nullptr, None), 1.65 * 1.4));
		EXPECT(R.Use("SaintsDay", Team, P, 0, Out) && R.Use("RainBottle", Team, P, 0, Out));
		EXPECT(Out.size() == 1 && Out[0].Do == "WaterAll");
		EXPECT(Near(R.Mult("Farm.GrowthSpeed", Team, nullptr, None), 1.65 * 1.4 * 1.25 * 1.2));
		EXPECT(R.Use("HeldBreath", Team, P, 0, Out) && R.Mult("Dining.Patience", Team, nullptr, None) >= 100);
		EXPECT(R.Use("HappyPasture", Team, P, 0, Out) && Near(R.Mult("Animal.HappinessDecay", Team, nullptr, None), 0));
	}
	{   // the cap on consumables, with a made-up strong one
		Catalog Strong = Data;
		Strong.Consumables["FertileMoon"].Mods[0].Value = {9};
		Owner Team, P;
		std::vector<Action> Out;
		Rules(Strong).Use("FertileMoon", Team, P, 0, Out);
		EXPECT(Near(Rules(Strong).Mult("Farm.GrowthSpeed", Team, nullptr, None), 3));
	}
	{   // the same tonic lasts longer, never stronger, three days at most
		Owner Team, P;
		std::vector<Action> Out;
		EXPECT(R.Use("GoldenLadle", Team, P, 0, Out) && R.Use("GoldenLadle", Team, P, 0, Out) && R.Use("GoldenLadle", Team, P, 0, Out));
		EXPECT(!R.Use("GoldenLadle", Team, P, 0, Out) && Near(R.Mult("Kitchen.CookSpeed", Team, nullptr, None), 1.3));
		Fire("Day.Started", Team, nullptr); Fire("Day.Started", Team, nullptr);
		EXPECT(Team.Actives.size() == 1);
		Fire("Day.Started", Team, nullptr);
		EXPECT(Team.Actives.empty());
		R.Use("GoldenLadle", Team, P, 0, Out); R.Use("WarriorsLasagna", Team, P, 0, Out);
		Fire("Day.Started", Team, &P);
		EXPECT(Team.Actives.size() == 1 && P.Actives.empty());
		EXPECT(R.Use("EspressoShot", Team, P, 0, Out) && R.Use("EspressoShot", Team, P, 0, Out) && Near(P.Actives[0].Ends, 180));
	}
	{   // timed effects end, and Doppio Disaster gives the jitters
		Owner Team, P;
		std::vector<Action> Out;
		P.Levels["SlowDigestion"] = 5;
		R.Use("DoubleEspresso", Team, P, 10, Out);
		EXPECT(Near(P.Actives[0].Ends, 100) && !R.Tick(P, 99) && R.Tick(P, 100));
		EXPECT(Near(R.Mult("Player.InteractSpeed", Team, &P, None), .85));
		EXPECT(R.Tick(P, 121) && P.Actives.empty());
		EXPECT(!R.Use("NotAnItem", Team, P, 0, Out));
	}
	{   // meals: one at a time, two with Second Stomach
		Owner Team, P;
		std::vector<Action> Out;
		R.Use("NonnasSoup", Team, P, 0, Out); R.Use("CornFritters", Team, P, 0, Out);
		EXPECT(P.Actives.size() == 1 && P.Actives[0].Id == "CornFritters");
		P.Levels["SecondStomach"] = 1;
		R.Use("NonnasSoup", Team, P, 0, Out); R.Use("EspressoShot", Team, P, 0, Out);
		EXPECT(P.Actives.size() == 3);
	}
	{   // conditions
		Owner Team, P;
		Team.Levels["TwinStations"] = 3; P.Levels["GoodShoes"] = 2;
		EXPECT(Near(R.Mult("Kitchen.CookSpeed", Team, &P, None), 1) && Near(R.Mult("Kitchen.CookSpeed", Team, &P, NearTeammate | InKitchen), 1.24));
		EXPECT(Near(R.Mult("Player.MoveSpeed", Team, &P, OnFarm), 1.08) && Near(R.Mult("Player.MoveSpeed", Team, &P, None), 1));
	}
	{   // counters, stacks and what resets them
		Owner Team, P;
		Team.Levels["DominoHarvest"] = 3; Team.Levels["OnARoll"] = 1; P.Levels["NightAppetite"] = 1;
		int Chains = 0;
		for (int I = 0; I < 24; ++I) for (const Action& A : Fire("Farm.Harvested", Team, &P)) Chains += A.Do == "HarvestPlots" && Near(A.Radius, 3);
		EXPECT(Chains == 3);
		for (int I = 0; I < 40; ++I) Fire("Dining.Served", Team, &P);
		EXPECT(Near(R.Mult("Dining.PriceMult", Team, nullptr, None), 1.15) && Near(R.Add("Player.MaxHealth", Team, &P, None), 30));
		Fire("Dining.WalkedOut", Team, nullptr);
		EXPECT(Near(R.Mult("Dining.PriceMult", Team, nullptr, None), 1));
		Fire("Day.Started", Team, &P);
		EXPECT(Near(R.Add("Player.MaxHealth", Team, &P, None), 0));
	}
	{   // chance, cooldown, filters, two players
		Owner Team, A, B;
		Team.Levels["BottledThunder"] = 2; Team.Levels["NonnaTable"] = 1; Team.Levels["BeeHighway"] = 1; A.Levels["HighFive"] = 1;
		Dice = .19; EXPECT(Fire("Day.Started", Team, nullptr).size() == 1);
		Dice = .2; EXPECT(Fire("Day.Started", Team, nullptr).empty());
		EXPECT(Fire("Dining.PatienceLow", Team, nullptr, 5).size() == 1 && Fire("Dining.PatienceLow", Team, nullptr, 90).empty());
		EXPECT(Fire("Dining.PatienceLow", Team, nullptr, 95).size() == 1);
		Fire("Animal.Collected", Team, &A, 0, "Hen"); EXPECT(Team.Actives.empty());
		Fire("Animal.Collected", Team, &A, 0, "Bee"); EXPECT(Team.Actives.size() == 1);
		Fire("Player.HighFived", Team, &A, 0, "", &B); EXPECT(A.Actives.size() == 1 && B.Actives.size() == 1);
	}
	{   // team upgrades that boost one cook count per cook; players who were away catch up on days
		Owner Team, A, B;
		std::vector<Action> Out;
		Team.Levels["InTheZone"] = 1;
		for (int I = 0; I < 8; ++I) Fire("Kitchen.Cooked", Team, &A);
		Fire("Kitchen.Cooked", Team, &B);
		EXPECT(A.Actives.empty() && B.Actives.empty());
		Fire("Kitchen.Cooked", Team, &A);
		EXPECT(A.Actives.size() == 1 && B.Actives.empty());
		R.Use("WarriorsLasagna", Team, B, 0, Out); R.Use("WarriorsLasagna", Team, B, 0, Out); R.Use("WarriorsLasagna", Team, B, 0, Out);
		Fire("Day.Started", Team, nullptr); Fire("Day.Started", Team, nullptr);
		Fire("Day.Started", Team, &B);
		EXPECT(Team.Day == 2 && B.Day == 2 && B.Actives.size() == 1 && B.Actives[0].Days == 1);
	}
	{   // Tips with a daily cap, job XP, levels and perks
		Owner Team, P;
		for (int I = 0; I < 100; ++I) Fire("Farm.Watered", Team, &P);
		EXPECT(P.Tips == 40 && Near(P.Xp["Farmer"], 100) && R.JobLevel("Farmer", P) == 1);
		P.Xp["Farmer"] = 400;
		EXPECT(R.JobLevel("Farmer", P) == 3);
		EXPECT(!R.ChoosePerk("Farmer", 5, 0, P));
		P.Xp["Farmer"] = 1e9;
		EXPECT(R.JobLevel("Farmer", P) == 20 && R.ChoosePerk("Farmer", 5, 0, P) && Near(R.Mult("Player.MoveSpeed", Team, &P, OnFarm), 1.08));
		EXPECT(R.ChoosePerk("Farmer", 5, 1, P) && Near(R.Mult("Player.MoveSpeed", Team, &P, OnFarm), 1) && !R.ChoosePerk("Farmer", 6, 0, P));
		EXPECT(Near(R.Add("Farm.QualityAdd", Team, &P, None), 9.5));
	}
	{   // buying, paths once a day, area levels
		Owner Team, P;
		int Pay = 0;
		EXPECT(R.BuyLevel("LivingSoil", Team, &P, 79, Pay) == Buy::TooExpensive && Pay == 0);
		EXPECT(R.BuyLevel("LivingSoil", Team, &P, 80, Pay) == Buy::Ok && Pay == 80 && Team.Level("LivingSoil") == 1);
		EXPECT(R.BuyLevel("CopperRain", Team, &P, 1 << 30, Pay) == Buy::AreaLocked);
		EXPECT(R.BuyLevel("Sprint", Team, &P, 1 << 30, Pay) == Buy::TooExpensive);
		P.Tips = 100;
		EXPECT(R.BuyLevel("Sprint", Team, &P, 0, Pay) == Buy::Ok && P.Tips == 20 && Pay == 0);
		EXPECT(R.BuyLevel("Sprint", Team, nullptr, 0, Pay) == Buy::Unknown);
		EXPECT(!R.ChoosePath("LivingSoil", 0, Team, nullptr));
		Team.Levels["LivingSoil"] = 5;
		EXPECT(R.BuyLevel("LivingSoil", Team, &P, 1 << 30, Pay) == Buy::MaxLevel);
		EXPECT(R.ChoosePath("LivingSoil", 0, Team, nullptr) && R.ChoosePath("LivingSoil", 1, Team, nullptr) && !R.ChoosePath("LivingSoil", 0, Team, nullptr));
		Fire("Day.Started", Team, nullptr);
		EXPECT(R.ChoosePath("LivingSoil", 0, Team, nullptr));
		Team.Reputation = 600;
		EXPECT(R.UpdateAreas(Team).empty());
		for (const char* Id : {"LongMemory", "SeedDrawer", "SoftStraw"}) Team.Levels[Id] = 1;
		EXPECT(R.UpdateAreas(Team) == std::vector<Str>{"farm"} && R.AreaLevel("farm", Team) == 2 && Near(R.Add("Farm.SeedReturn", Team, nullptr, None), .15));
	}
	{   // arena drops: the odds follow the ladder, the boss gives an item, luck helps the rare ones only
		Owner Team, P;
		std::vector<double> Dices;
		size_t Next = 0;
		const auto Rolled = [&](const Str& On, std::vector<double> In) { Dices = In; Next = 0; return R.Roll(On, Team, &P, [&] { return Dices[Next++ % Dices.size()]; }); };
		EXPECT(Rolled("Farm.Harvested", {0}).Item.empty() && Rolled("Farm.Harvested", {0}).Essence == 0);
		EXPECT(Rolled("Combat.ArenaCleared", {0}).Essence == 50 && Rolled("Combat.ArenaCleared", {.7}).Essence == 120);
		EXPECT(Rolled("Combat.ArenaCleared", {.9, 0}).Rarity == "Rare" && Rolled("Combat.ArenaCleared", {.96, 0}).Rarity == "Epic");
		// Nothing Legendary or Mythic drops yet, so those give an Epic.
		EXPECT(Rolled("Combat.ArenaCleared", {.995, 0}).Rarity == "Epic" && Rolled("Combat.ArenaCleared", {.99999, .99999}).Rarity == "Epic");
		std::set<Str> Seen;
		for (int A = 0; A < 100; ++A)
			for (int B = 0; B < 100; ++B)
			{
				const Gift Won = Rolled("Combat.BossKilled", {A / 100.0, B / 100.0});
				Seen.insert(Won.Item);
				EXPECT(Data.Consumables.count(Won.Item) && Data.Consumables.at(Won.Item).Source == "Drop");
			}
		size_t Drops = 0;
		for (const auto& C : Data.Consumables) Drops += C.second.Source == "Drop";
		EXPECT(Seen.size() == Drops && Drops == 11);

		const auto Items = [&] { int N = 0; for (int I = 0; I < 10000; ++I) N += !Rolled("Combat.ArenaCleared", {I / 10000.0, 0}).Item.empty(); return N; };
		EXPECT(Items() == 1500);
		std::vector<Action> Out;
		EXPECT(R.Use("FourLeafBasil", Team, P, 0, Out) && std::abs(Items() - 2609) <= 1);   // 30 of 115
		Catalog Lucky = Data;
		Lucky.Consumables["FourLeafBasil"].Mods[0].Value = {1000};
		int Common = 0;
		for (int I = 0; I < 10000; ++I) Common += Rules(Lucky).Roll("Combat.ArenaCleared", Team, &P, [I] { return I / 10000.0; }).Rarity == "Common";
		EXPECT(std::abs(Common - 2000) <= 1);
	}
	{   // achievements: counted by the team, paid at each step and then again and again, kept in the save
		Owner Team, P, Away, Late;
		std::vector<int> Paid;
		for (int I = 1; I <= 600; ++I)
		{
			R.CountGoals("Dining.FiveStar", Team);
			for (const Goal* G : R.CollectGoals(Team, P)) { EXPECT(G->Item == "LuckyCoin"); Paid.push_back(I); }
			if (I == 100) { Owner Copy; Copy.Read(Team.Write(true, 0), 0); Team = Copy; }
		}
		EXPECT((Paid == std::vector<int>{10, 50, 150, 300, 450, 600}));
		EXPECT(R.CollectGoals(Team, Away).size() == 6 && R.CollectGoals(Team, Away).empty());
		R.CollectGoals(Team, Late);
		R.CountGoals("Farm.Watered", Team); R.CountGoals("Dining.FiveStar", Team);
		EXPECT(R.CollectGoals(Team, Late).empty());
		std::set<Str> Given;
		for (const Goal& G : Data.Goals) Given.insert(G.Item);
		for (const auto& C : Data.Consumables) EXPECT((C.second.Source == "Achievement") == (Given.count(C.first) > 0));
	}
	{   // "coming later": not for sale and costs nothing, but levels already owned still count
		Catalog Later = Data;
		for (Upgrade& U : Later.Upgrades) U.ComingLater = U.Id == "LivingSoil" || U.Id == "GoodShoes";
		const Rules Shop(Later);
		Owner Team, P;
		P.Tips = 1000;
		int Pay = 0;
		EXPECT(Shop.BuyLevel("LivingSoil", Team, &P, 1 << 30, Pay) == Buy::ComingLater && Pay == 0 && Team.Level("LivingSoil") == 0);
		EXPECT(Shop.BuyLevel("GoodShoes", Team, &P, 0, Pay) == Buy::ComingLater && P.Tips == 1000 && P.Level("GoodShoes") == 0);
		Team.Levels["LivingSoil"] = 2;
		EXPECT(Near(Shop.Mult("Farm.GrowthSpeed", Team, nullptr, None), 1.16));
		Team.Levels["LivingSoil"] = 5;
		EXPECT(Shop.CanBuy("LivingSoil", Team, &P, 1 << 30) == Buy::MaxLevel);
	}
	{   // every upgrade (also those marked "coming later", once on sale) and consumable can be bought or used and survives a save
		Catalog OnSale = Data;
		for (Upgrade& U : OnSale.Upgrades) U.ComingLater = false;
		const Rules Shop(OnSale);
		Owner Team, P;
		for (const auto& A : Data.Areas) Team.AreaLevels[A.first] = 5;
		int Pay = 0;
		for (const Upgrade& U : Data.Upgrades)
			for (int L = 1; L <= U.Levels; ++L) { P.Tips = P.Essence = 1 << 30; EXPECT(Shop.BuyLevel(U.Id, Team, &P, 1 << 30, Pay) == Buy::Ok); }
		std::vector<Action> Out;
		for (const auto& C : Data.Consumables) EXPECT(R.Use(C.first, Team, P, 50, Out));
		Fire("Farm.Harvested", Team, &P);
		for (const Owner* O : {&Team, &P})
		{
			Owner Copy;
			Copy.Read(O->Write(true, 50), 1000);
			EXPECT(Copy.Write(true, 1000) == O->Write(true, 50) && Copy.Levels == O->Levels && Copy.Tips == O->Tips);
		}
		Owner Junk;
		Junk.Read("nonsense\nL\nA x\nL Gone 3\n", 0);
		EXPECT(Near(R.Mult("Farm.GrowthSpeed", Junk, &Junk, None), 1));
	}
	{   // versions of swappable things
		Owner Team, P;
		const std::vector<Variant> Gun{{"Standard", "", 1}, {"Basilisk", "MawBasilisk", 1}}, Soil{{"Bare", "", 1}, {"Dark", "LivingSoil", 2}, {"Black", "LivingSoil", 3}};
		EXPECT(PickVariant({}, "", "", Team, &P) == -1 && PickVariant(Gun, "", "", Team, &P) == 0 && PickVariant(Gun, "basilisk", "", Team, &P) == 0);
		P.Unlocks.insert(Lower("MawBasilisk"));
		EXPECT(PickVariant(Gun, "", "", Team, &P) == 1 && PickVariant(Gun, "standard", "", Team, &P) == 0 && PickVariant(Gun, "gone", "", Team, &P) == 1);
		EXPECT(PickVariant(Gun, "", "", Team, nullptr) == 0);
		Team.Levels["LivingSoil"] = 1;
		EXPECT(PickVariant(Soil, "", "", Team, nullptr) == 0);
		Team.Levels["LivingSoil"] = 2;
		EXPECT(PickVariant(Soil, "", "", Team, &P) == 1 && !IsUnlocked(Soil[2], Team, &P));
		Team.Levels["LivingSoil"] = 3;
		EXPECT(PickVariant(Soil, "", "", Team, &P) == 2 && PickVariant(Soil, "DARK", "", Team, &P) == 1);
		const std::vector<Variant> Outfit{{"Marco_1", "", 1}, {"Marco_2", "", 1}, {"Lucia_1", "", 1}, {"Regalia", "Slayer", 1}};
		EXPECT(PickVariant(Outfit, "", "Marco_2", Team, &P) == 1 && PickVariant(Outfit, "lucia_1", "Marco_2", Team, &P) == 2);
		P.Unlocks.insert("slayer");
		EXPECT(PickVariant(Outfit, "", "Marco_2", Team, &P) == 3 && PickVariant(Outfit, "marco_1", "Regalia", Team, &P) == 0);
		P.Variants["gun.maw"] = "standard";
		for (const bool bServer : {true, false})
		{
			Owner Copy;
			Copy.Read(P.Write(bServer, 0), 0);
			EXPECT(Copy.Variants == P.Variants && Copy.Unlocks == P.Unlocks);
		}
	}
	std::cout << Count - Bad << " of " << Count << " checks passed\n";
	return Bad ? 1 : 0;
}
