// Tests for the farming rules. Run: tools/farm_sim/run.sh
#include "crops.h"
#include <cmath>
#include <cstdio>
#include <random>
using namespace FarmRules;

static int fails = 0;
#define CHECK(cond, who) do { if (!(cond)) { ++fails; printf("FAIL line %d: %s (%s)\n", __LINE__, #cond, std::string(who).c_str()); } } while (0)
static float never() { return 1.f; }
static float always() { return 0.f; }

static int grow(FPlot& p, const Crop& c, bool care = true, float (*roll)() = never)
{
	int t = 0;
	for (; t < 9000 && p.Stage != Ripe; ++t)
	{
		if (care) { if (p.Moisture < WaterPrompt) Water(p); p.bWeeds = p.bPest = false; DoJob(p, c); }
		Tick(p, &c, 1.f, {}, roll);
	}
	return t;
}
static FPlot planted(float fertility = 50.f) { FPlot p; p.Fertility = fertility; Till(p); Plant(p, false, false); return p; }

int main(int, char** argv)
{
	const auto crops = loadCrops(argv[1]);
	const FMods none;
	for (const auto& [n, c] : crops)
	{
		FPlot p = planted();                                       // good care: on time and superb
		CHECK(std::abs(grow(p, c) - c.Grow) < 6, n);
		CHECK(Grade(p, c, none) == Superb, n);

		if (c.bWild)                                               // no care wanted, best when found early, never lost
		{
			p = FPlot(); PlaceTree(p);
			CHECK(std::abs(grow(p, c, false, always) - c.Regrow) < 4, n);
			CHECK(!p.bWeeds && !p.bPest && Grade(p, c, none) == Superb, n);
			for (int i = 0; i < FreshSeconds + 5; ++i) Tick(p, &c, 1.f, none, always);
			CHECK(Grade(p, c, none) == Fine, n);
			CHECK(NextAction(p, &c, true, true, true) == EAction::Harvest && Harvest(p, c, none).bDone, n);
			CHECK(NextAction(p, &c, true, true, true) == EAction::None, n);
			continue;
		}
		p = planted(0.f);                                          // total neglect: slow and plain, never lost
		CHECK(grow(p, c, false, always) < c.Grow * 4, n);
		FHarvest h = Harvest(p, c, none);
		CHECK(h.bDone && h.Count == c.Yield && h.Grade == Plain, n);

		p = planted();                                             // a night in the arena never spoils a field
		Away(p, &c, 7200, none, never);
		CHECK(p.Stage == Ripe && p.RipeFor == 0.f, n);

		p = planted(); grow(p, c);                                 // overripe loses the grade, then withers (trees don't)
		for (int i = 0; i < PeakSeconds + 5; ++i) Tick(p, &c, 1.f, none, never);
		CHECK(Grade(p, c, none) == Plain, n);
		for (int i = 0; i < WitherSeconds; ++i) Tick(p, &c, 1.f, none, never);
		CHECK(p.Stage == (c.bTree ? int(Ripe) : int(Withered)), n);
		if (!c.bTree) { h = Harvest(p, c, none); CHECK(h.bWithered && h.Count == 0 && p.Stage == Empty, n); }

		p = planted();                                             // regrowing plants give every picking, then the plot is free
		for (int i = 0; i < (c.Pickings ? c.Pickings : 6); ++i)
		{
			const int t = grow(p, c);
			if (i) CHECK(std::abs(t - c.Regrow) < 4, n);
			h = Harvest(p, c, none);
			CHECK(h.bDone && !Harvest(p, c, none).bDone, n);
		}
		CHECK(h.bPlantGone == (c.Pickings > 0), n);
		CHECK(p.bTilled == (c.Pickings == 0), n);

		CHECK(c.bHasJob ? (c.JobStage == 2 || c.JobStage == 3) : c.JobStage == 0, n);
		CHECK(c.Pickings == 1 || c.Regrow > 0, n);
		for (const auto& o : c.companions) CHECK(crops.count(o) && crops.at(o).companions.count(n), n + "+" + o);
	}
	FPlot p;
	CHECK(!Plant(p, false, false), "untilled");
	CHECK(Till(p) && !Till(p) && Plant(p, false, false) && !Plant(p, false, false), "till, plant once");
	const Crop& carrot = crops.at("Carrot");
	FPlot a = planted(), b = planted(); b.bRepeat = true;
	grow(a, carrot); grow(b, carrot); Harvest(a, carrot, none); Harvest(b, carrot, none);
	CHECK(b.Fertility < a.Fertility, "repeating a family drains the soil");
	p = FPlot(); p.Fertility = 20; CHECK(Compost(p) && p.Fertility == 60, "compost");
	p.Fertility = 100; CHECK(!Compost(p), "compost on full soil is not wasted");
	p = planted(); p.bSprinkled = true; Tick(p, &carrot, 1.f, none, never);
	while (p.Stage < Ripe) { DoJob(p, carrot); CHECK(NextAction(p, &carrot, true, false, true) != EAction::Water, "sprinkler"); Tick(p, &carrot, 1.f, none, never); }
	CHECK(Grade(p, carrot, none) == Superb, "sprinkler is full care");

	p = planted(); Boost(p, carrot, 0.5f, none, never); CHECK(p.Stage == 2, "half growth boost");
	Boost(p, carrot, 0.5f, none, never); CHECK(p.Stage == Ripe && p.Progress == 0.f, "full growth boost");
	FMods lucky; lucky.GiantChance = 1.f;
	p = planted(); p.bJobDone = true; Boost(p, carrot, 1.f, lucky, always); CHECK(p.bGiant && Harvest(p, carrot, lucky).Count == 12 && !p.bGiant, "giant crop");
	const Crop& lemon = crops.at("Lemon");
	p = FPlot(); PlaceTree(p); grow(p, lemon); CHECK(Harvest(p, lemon, none).Count == 5 && p.Stage == 3, "tree");

	std::mt19937 g(1); std::uniform_real_distribution<float> u(0, 1); auto roll = [&] { return u(g); };
	std::vector<const Crop*> list; for (auto& kv : crops) list.push_back(&kv.second);
	for (int run = 0; run < 300; ++run)                                // random play never breaks the state
	{
		FPlot q; const Crop* c = nullptr;
		for (int t = 0; t < 3000; ++t)
		{
			if (roll() < .05f) switch (NextAction(q, c, true, roll() < .1f, true))
			{
			case EAction::Till: Till(q); break;
			case EAction::Plant: c = list[g() % list.size()]; Plant(q, roll() < .3f, roll() < .3f); break;
			case EAction::Water: Water(q); break;
			case EAction::Weed: q.bWeeds = false; break;
			case EAction::Pest: q.bPest = false; break;
			case EAction::Job: DoJob(q, *c); break;
			case EAction::Compost: Compost(q); break;
			case EAction::Harvest: if (Harvest(q, *c, none).bPlantGone) c = nullptr; break;
			default: break;
			}
			Tick(q, c, 1.f, none, roll);
			CHECK(q.Moisture >= 0 && q.Moisture <= 100 && q.Fertility >= 0 && q.Fertility <= 100, "range");
			CHECK((q.Stage == Empty) == (c == nullptr) && q.Stage <= Withered, "stage");
		}
	}
	printf(fails ? "%d checks failed\n" : "All farm rule tests passed for %d crops\n", fails ? fails : int(crops.size()));
	return fails != 0;
}
