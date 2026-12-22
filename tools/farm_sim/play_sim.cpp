// Bots play the farm, to compare how busy players are and what care is worth. Run: tools/farm_sim/run.sh
// Bots walk 4.5 m/s and never hesitate. Read the numbers as a comparison between setups, not as balancing.
#include "crops.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <random>
using namespace FarmRules;

enum Care { Leaves, Waters, Full };
struct Result { double busy = 0, food = 0, grade[3] = {}; };
struct Bot { double x = -3, y = 0, free = 0, busy = 0; int can = 8, plot = -1; EAction act = EAction::None; };

static double seconds(EAction a)
{
	switch (a) { case EAction::Till: return 1.0; case EAction::Plant: return .4; case EAction::Pest: return .9; case EAction::Job: return 1.2;
	case EAction::Weed: case EAction::Harvest: return .7; default: return .6; }
}

static Result run(const std::map<std::string, Crop>& crops, int plots, int players, Care care, bool sprinklers, int seed)
{
	const int T = 40 * 60;
	std::mt19937 g(seed); std::uniform_real_distribution<float> u(0, 1); auto roll = [&] { return u(g); };
	std::vector<const Crop*> list; for (auto& kv : crops) if (!kv.second.bTree) list.push_back(&kv.second);
	struct Slot { FPlot p; const Crop* c = nullptr; std::string last; double x, y; bool taken = false; };
	std::vector<Slot> f(plots);
	for (int i = 0; i < plots; ++i) { f[i].x = i / 12 * 12 + i % 12 / 4 * 1.9; f[i].y = i % 4; f[i].p.bSprinkled = sprinklers; }
	std::vector<Bot> bots(players);
	Result r;
	auto wants = [&](const Slot& s) {
		FPlot p = s.p;
		if (care != Full) { p.bWeeds = p.bPest = false; p.bJobDone = true; }
		return NextAction(p, s.c, true, care == Full && p.Fertility < 30, care != Leaves);
	};
	for (int t = 0; t < T; ++t)
	{
		for (Bot& b : bots) while (b.free <= t)
		{
			if (b.plot >= 0)
			{
				Slot& s = f[b.plot]; s.taken = false; b.plot = -1;
				switch (b.act)
				{
				case EAction::Till: Till(s.p); break;
				case EAction::Plant: {
					do s.c = list[g() % list.size()]; while (s.c->family == s.last);
					bool mate = false;
					for (Slot& o : f) if (&o != &s && o.c && std::abs(o.x - s.x) + std::abs(o.y - s.y) < 1.95 && s.c->companions.count(o.c->name)) mate = o.p.bCompanion = true;
					Plant(s.p, false, mate); break; }
				case EAction::Water: Water(s.p); --b.can; break;
				case EAction::Weed: s.p.bWeeds = false; break;
				case EAction::Pest: s.p.bPest = false; break;
				case EAction::Job: DoJob(s.p, *s.c); break;
				case EAction::Compost: Compost(s.p); break;
				case EAction::Harvest: {
					const FHarvest h = Harvest(s.p, *s.c, {}); r.food += h.Count; r.grade[h.Grade] += h.Count;
					if (h.bPlantGone) { s.last = s.c->family; s.c = nullptr; } break; }
				default: break;
				}
				continue;
			}
			double best = 1e9; EAction act = EAction::None;
			for (int i = 0; i < plots; ++i) if (!f[i].taken)
			{
				const EAction a = wants(f[i]);
				const double d = std::abs(f[i].x - b.x) + std::abs(f[i].y - b.y);
				if (a != EAction::None && d < best) { best = d; b.plot = i; act = a; }
			}
			if (b.plot < 0) { b.free = t + 1; break; }
			double cost = best / 4.5 + seconds(act);
			if (act == EAction::Water && b.can <= 0) { cost += 4 + 9 / 4.5; b.can = 8; }
			b.act = act; b.free = std::max(b.free, double(t)) + cost; b.busy += cost;
			b.x = f[b.plot].x; b.y = f[b.plot].y; f[b.plot].taken = true;
		}
		for (Slot& s : f) Tick(s.p, s.c, 1.f, {}, roll);
	}
	for (Bot& b : bots) r.busy += b.busy / players / T;
	for (double& x : r.grade) x /= std::max(1.0, r.food);
	r.food /= T / 60.0;
	return r;
}

int main(int, char** argv)
{
	const auto crops = loadCrops(argv[1]);
	const char* names[] = { "plants and leaves", "also waters", "full care" };
	printf("%-44s%6s%10s%8s%7s%8s\n", "setup", "busy", "food/min", "plain", "fine", "superb");
	const int setups[][2] = { {6, 1}, {18, 1}, {18, 2}, {41, 1}, {41, 4} };
	for (auto& s : setups) for (int care = 0; care < 3; ++care) for (int spr = 0; spr <= (care == Full && s[0] > 6); ++spr)
	{
		Result m; const int N = 20;
		for (int i = 0; i < N; ++i)
		{
			const Result r = run(crops, s[0], s[1], Care(care), spr, i + 1);
			m.busy += r.busy / N; m.food += r.food / N; for (int k = 0; k < 3; ++k) m.grade[k] += r.grade[k] / N;
		}
		char label[80]; snprintf(label, sizeof label, "%d plots, %d player%s, %s%s", s[0], s[1], s[1] > 1 ? "s" : "", names[care], spr ? " + sprinklers" : "");
		printf("%-44s%5.0f%%%10.1f%7.0f%%%6.0f%%%7.0f%%\n", label, m.busy * 100, m.food, m.grade[0] * 100, m.grade[1] * 100, m.grade[2] * 100);
	}
}
