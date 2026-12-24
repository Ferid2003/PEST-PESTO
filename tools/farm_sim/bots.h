// Bots that farm. Used by play_sim.cpp and by tools/balance.
// They walk 4.5 m/s and never hesitate, unless pace is above 1.
#pragma once
#include "crops.h"
#include <algorithm>
#include <cmath>
#include <functional>
#include <random>
using namespace FarmRules;

enum Care { Leaves, Waters, Full };
struct Result { double busy = 0, food = 0, grade[3] = {}; int harvests = 0, chores = 0; std::map<std::string, double> crop, plotTime; };
struct Bot { double x = -3, y = 0, free = 0, busy = 0; int can = 8, plot = -1; EAction act = EAction::None; };

static double seconds(EAction a)
{
	switch (a) { case EAction::Till: return 1.0; case EAction::Plant: return .4; case EAction::Pest: return .9; case EAction::Job: return 1.2;
	case EAction::Weed: case EAction::Harvest: return .7; default: return .6; }
}

/** Here(t, bot): is this bot on the farm now? Night(t): the team is in the arena, and ripe crops wait for it. */
static Result run(const std::map<std::string, Crop>& crops, int plots, int players, Care care, bool sprinklers, int seed, int T = 40 * 60, double pace = 1,
	const std::function<bool(int, int)>& Here = {}, const std::function<bool(int)>& Night = {})
{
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
			if (b.plot < 0 && Here && !Here(t, int(&b - bots.data()))) { b.free = t + 1; break; }
			if (b.plot >= 0)
			{
				Slot& s = f[b.plot]; s.taken = false; b.plot = -1; ++(b.act == EAction::Harvest ? r.harvests : r.chores);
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
					const FHarvest h = Harvest(s.p, *s.c, {}); r.food += h.Count; r.crop[s.c->name] += h.Count; r.grade[h.Grade] += h.Count;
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
			cost *= pace;
			b.act = act; b.free = std::max(b.free, double(t)) + cost; b.busy += cost;
			b.x = f[b.plot].x; b.y = f[b.plot].y; f[b.plot].taken = true;
		}
		for (Slot& s : f)
		{
			if (s.c) r.plotTime[s.c->name] += 1;
			if (!Night || !Night(t) || s.p.Stage < Ripe) Tick(s.p, s.c, 1.f, {}, roll);
		}
	}
	for (Bot& b : bots) r.busy += b.busy / players / T;
	for (double& x : r.grade) x /= std::max(1.0, r.food);
	r.food /= T / 60.0;
	return r;
}
