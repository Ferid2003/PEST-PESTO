// Runs the enemy squad brain (Unreal/Source/PestPesto, Combat) without Unreal, against scripted players.
// Reads a map as boxes and ramps, prints a scorecard as JSON and can log every frame for render.py.
// Usage: sim <map.txt> brain|old kite|hold|roam|duo <seconds> <seed> [frames.jsonl]
#include "Combat/TacticsBrain.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <map>
#include <sstream>
#include <string>

using namespace pest;

struct Box { Vec lo, hi; };
struct Ramp { Vec lo, hi; double half, thick; };

struct BoxWorld : World
{
	std::vector<Box> boxes;
	std::vector<Ramp> ramps;

	bool rampTop(const Ramp& r, double x, double y, double& top) const
	{
		const bool ax = std::abs(r.hi.x - r.lo.x) > std::abs(r.hi.y - r.lo.y);
		const double t = ax ? (x - r.lo.x) / (r.hi.x - r.lo.x) : (y - r.lo.y) / (r.hi.y - r.lo.y);
		if (t < 0 || t > 1 || std::abs(ax ? y - r.lo.y : x - r.lo.x) > r.half) return false;
		top = r.lo.z + (r.hi.z - r.lo.z) * t;
		return true;
	}
	bool floorAt(const Vec& p, double up, double down, Vec& out) const override
	{
		double best = -1e9, top;
		for (const Box& b : boxes)
			if (p.x >= b.lo.x && p.x <= b.hi.x && p.y >= b.lo.y && p.y <= b.hi.y && b.hi.z <= p.z + up) best = std::max(best, b.hi.z);
		for (const Ramp& r : ramps) if (rampTop(r, p.x, p.y, top) && top <= p.z + up) best = std::max(best, top);
		if (best < p.z - down) return false;
		out = {p.x, p.y, best};
		return true;
	}
	bool fits(const Vec& f, double r, double h) const override
	{
		for (const Box& b : boxes)
		{
			if (b.hi.z <= f.z + Map::StepUp || b.lo.z >= f.z + h) continue;
			const double dx = f.x - clamp(f.x, b.lo.x, b.hi.x), dy = f.y - clamp(f.y, b.lo.y, b.hi.y);
			if (dx * dx + dy * dy < r * r) return false;
		}
		double top;
		for (const Ramp& q : ramps) for (int i = 0; i < 9; ++i)
		{
			const double a = i * M_PI / 4, s = i < 8 ? r : 0;
			if (rampTop(q, f.x + s * std::cos(a), f.y + s * std::sin(a), top) && top > f.z + Map::StepUp + s * 0.85 && top - q.thick < f.z + h) return false;
		}
		return true;
	}
	bool clear(const Vec& a, const Vec& b) const override
	{
		const Vec d = b - a;
		for (const Box& q : boxes)
		{
			double t0 = 0, t1 = 1;
			const double A[3] = {a.x, a.y, a.z}, D[3] = {d.x, d.y, d.z}, L[3] = {q.lo.x, q.lo.y, q.lo.z}, H[3] = {q.hi.x, q.hi.y, q.hi.z};
			for (int i = 0; i < 3 && t0 <= t1; ++i)
			{
				if (std::abs(D[i]) < 1e-9) { if (A[i] < L[i] || A[i] > H[i]) t1 = -1; continue; }
				double u = (L[i] - A[i]) / D[i], v = (H[i] - A[i]) / D[i];
				if (u > v) std::swap(u, v);
				t0 = std::max(t0, u); t1 = std::min(t1, v);
			}
			if (t0 <= t1) return false;
		}
		const int n = int(d.len() / 30) + 1;
		double top;
		for (const Ramp& r : ramps) for (int i = 0; i <= n; ++i)
		{
			const Vec p = a + d * (double(i) / n);
			if (rampTop(r, p.x, p.y, top) && p.z < top - 2 && p.z > top - r.thick) return false;
		}
		return true;
	}
};

struct Body
{
	AgentIn in;
	double hp, maxHp, cool = 0;
	Act act = Act::None;
	bool struck = false;
	Vec path;                 // old behaviour
	std::vector<int> route;
	size_t step = 0;
	double repath = 0;
	Role role = Role::Press;
	int target = -1;
	bool token = false;
	double actTime = 0;
	Vec actTo;
};
struct Hero
{
	PlayerIn in;
	int policy = 0;
	double damage = 0, angle = 0, nextHop = 0;
	std::vector<int> route;
	size_t step = 0;
	int leg = 0;
	double shootT = 0;
};
struct Shot { Vec from, to; double t0, t1; double damage, reach; };
struct Hit { double t; bool leadHit; };

int main(int argc, char** argv)
{
	if (argc < 6) { std::puts("sim <map.txt> brain|old kite|hold|roam|duo <seconds> <seed> [frames]"); return 2; }
	BoxWorld world;
	std::vector<Vec> spawns, starts, loop, holds;
	std::ifstream f(argv[1]);
	for (std::string line; std::getline(f, line);)
	{
		std::istringstream s(line); std::string k; s >> k;
		if (k == "box") { Box b; s >> b.lo.x >> b.lo.y >> b.lo.z >> b.hi.x >> b.hi.y >> b.hi.z; world.boxes.push_back(b); }
		else if (k == "ramp") { Ramp r; s >> r.lo.x >> r.lo.y >> r.lo.z >> r.hi.x >> r.hi.y >> r.hi.z >> r.half >> r.thick; world.ramps.push_back(r); }
		else { Vec p; s >> p.x >> p.y >> p.z; (k == "spawn" ? spawns : k == "start" ? starts : k == "loop" ? loop : holds).push_back(p); }
	}
	const bool useBrain = !std::strcmp(argv[2], "brain");
	const std::string policy = argv[3];
	const double seconds = std::atof(argv[4]);
	const uint32_t seed = uint32_t(std::atoi(argv[5]));
	std::FILE* log = argc > 6 ? std::fopen(argv[6], "w") : nullptr;
	std::mt19937 rng(seed);
	auto rnd = [&](double lo, double hi) { return std::uniform_real_distribution<double>(lo, hi)(rng); };

	Brain brain(seed);
	std::vector<Vec> seeds = starts;
	seeds.insert(seeds.end(), spawns.begin(), spawns.end());
	const auto b0 = std::chrono::steady_clock::now();
	brain.map.begin(world, seeds);
	while (!brain.map.build(100000)) {}
	const double buildMs = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - b0).count();
	const Map& map = brain.map;

	std::vector<Hero> heroes(policy == "duo" ? 2 : 1);
	for (size_t i = 0; i < heroes.size(); ++i)
	{
		heroes[i].in.id = int(i);
		heroes[i].policy = policy == "hold" ? 1 : policy == "roam" ? 2 : policy == "duo" ? (i ? 1 : 0) : 0;
		heroes[i].in.pos = heroes[i].policy == 1 && !holds.empty() ? holds[0] : loop.empty() ? starts[i] : loop[0];
	}

	std::vector<Body> bodies;
	std::vector<Shot> shots;
	// Wave 4 of the game, repeated so the fight never runs dry.
	std::vector<Kind> queue;
	auto refill = [&] { for (int i = 0; i < 24; ++i) queue.push_back(i < 16 ? Kind::Gnawling : i < 22 ? Kind::Sporemaw : Kind::Husk); std::shuffle(queue.begin(), queue.end(), rng); };
	refill();
	const double hpOf[] = {60, 120, 600, 6000};
	int nextId = 1, kills = 0, attacks = 0, landed = 0, traverses = 0, simultaneous = 0;
	double now = 0, nextSpawn = 1, nextThink = 0, gapSum = 0, packSum = 0, crowdSum = 0, behindSum = 0, thinkMs = 0, thinkMax = 0;
	int samples = 0, thinks = 0;
	int tried[size_t(Act::Count)] = {}, hits[size_t(Act::Count)] = {};
	double roleTime[size_t(Role::Count)] = {}, quiet = 0, longestQuiet = 0, highShare = 0;
	std::vector<PlayerIn> pin; std::vector<AgentIn> ain; std::vector<AgentOut> aout;
	std::map<int, AgentOut> orders;
	const double dt = 1.0 / 60;
	int frame = 0;

	auto hurt = [&](Hero& h, double d) { h.damage += d; ++landed; quiet = 0; h.in.health = std::max(0.15, h.in.health - d / 150); };

	for (; now < seconds; now += dt, ++frame)
	{
		// Spawning, as BP_WaveDirector does it.
		if (now > nextSpawn && bodies.size() < 24)
		{
			nextSpawn = now + 0.4;
			if (queue.empty()) refill();
			Vec best = spawns[rng() % spawns.size()];
			for (int tries = 0; tries < 12; ++tries)
			{
				const Vec s = spawns[rng() % spawns.size()];
				bool good = true;
				for (const Hero& h : heroes) good &= dist(s, h.in.pos) > 1200 && !(world.clear(h.in.pos + Vec{0, 0, 160}, s + Vec{0, 0, 100}) && (s - h.in.pos).unit().dot(h.in.aim) > 0.5);
				if (good) { best = s; break; }
			}
			Body b; b.in.id = nextId++; b.in.kind = queue.back(); queue.pop_back();
			b.in.pos = best + Vec{rnd(-80, 80), rnd(-80, 80), 0};
			b.hp = b.maxHp = hpOf[size_t(b.in.kind)];
			bodies.push_back(b);
		}

		// Players: move by policy, look at the most pressing enemy in sight, shoot it.
		for (Hero& h : heroes)
		{
			h.in.health = std::min(1.0, h.in.health + dt * 0.06);
			Vec want;
			const int here = map.nearest(h.in.pos);
			if (h.policy == 0 && !loop.empty())
			{
				if (dist2d(h.in.pos, loop[size_t(h.leg)]) < 250) h.leg = int((size_t(h.leg) + 1) % loop.size());
				want = loop[size_t(h.leg)] - h.in.pos;
			}
			else if (h.policy == 2 && here >= 0)
			{
				// Backs away from whatever is closest, the way most players fight.
				double best = -1e18;
				for (const Link& l : map.nodes[size_t(here)].links)
				{
					if (l.type == LinkType::Climb || map.nodes[size_t(l.to)].room < 38) continue;
					const Vec p = map.nodes[size_t(l.to)].pos;
					double s = (p - h.in.pos).unit().dot(h.in.vel.unit()) * 60;
					for (const Body& b : bodies) { const double d = dist(b.in.pos, p); if (d < 1500) s -= (1500 - d) * 0.12; }
					s += double(map.nodes[size_t(l.to)].links.size()) * 14;
					if (s > best) { best = s; want = p - h.in.pos; }
				}
			}
			want.z = 0;
			const Vec v = want.unit() * (want.len2d() > 1 ? 650 : 0);
			h.in.vel = h.in.vel + (v - h.in.vel) * std::min(1.0, dt * 10);
			// Slide along walls. Falling off a ledge is allowed.
			for (double bend : {0.0, 0.6, -0.6, 1.2, -1.2})
			{
				Vec floor;
				if (world.floorAt(h.in.pos + h.in.vel.turned(bend) * dt, 45, 700, floor) && world.fits(floor, 40, 180)) { h.in.pos = floor; break; }
			}
			const Vec eye = h.in.pos + Vec{0, 0, 160};
			Body* aim = nullptr; double bd = 1e18;
			for (Body& b : bodies)
			{
				const Vec c = b.in.pos + Vec{0, 0, kindData(b.in.kind).height * 0.6};
				double d = dist(c, eye) * (b.act != Act::None ? 0.6 : 1);
				d *= 1.5 - 0.5 * (c - eye).unit().dot(h.in.aim);
				if (d < bd && d < 4000 && world.clear(eye, c)) { bd = d; aim = &b; }
			}
			if (aim)
			{
				const Vec to = (aim->in.pos + Vec{0, 0, kindData(aim->in.kind).height * 0.6} - eye).unit();
				h.in.aim = (h.in.aim + (to - h.in.aim) * std::min(1.0, dt * 7)).unit();
				h.shootT -= dt;
				if (h.shootT <= 0 && h.in.aim.dot(to) > 0.995)
				{
					h.shootT = 0.25;
					const Vec rel = aim->in.vel - h.in.vel;
					const double across = std::abs(rel.x * -to.y + rel.y * to.x);
					const double p = clamp(0.85 - across / 2500 - bd / 9000, 0.1, 0.9);
					if (rnd(0, 1) < p)
					{
						const double d = aim->in.kind == Kind::Husk && aim->hp > aim->maxHp / 2 ? 20 : 40;
						aim->hp -= d; brain.onDamaged(aim->in.id, d / aim->maxHp, h.in.id);
					}
				}
			}
		}

		for (size_t i = 0; i < bodies.size();)
			if (bodies[i].hp <= 0) { brain.onDied(bodies[i].in.id, bodies[i].in.pos); orders.erase(bodies[i].in.id); bodies.erase(bodies.begin() + long(i)); ++kills; } else ++i;

		if (useBrain && now >= nextThink)
		{
			nextThink = now + 0.066;
			pin.clear(); ain.clear();
			for (const Hero& h : heroes) pin.push_back(h.in);
			for (Body& b : bodies) { b.in.health = b.hp / b.maxHp; ain.push_back(b.in); }
			const auto t0 = std::chrono::steady_clock::now();
			brain.update(0.066, pin, ain, aout);
			const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
			thinkMs += ms; thinkMax = std::max(thinkMax, ms); ++thinks;
			for (AgentOut& o : aout)
			{
				orders[o.id] = o;
				for (Body& b : bodies) if (b.in.id == o.id)
				{
					if (o.act != b.act || o.actTime < b.actTime - 0.1) { b.struck = false; if (o.act == Act::Traverse) ++traverses; if (o.act != Act::None && o.act != Act::Traverse && o.act != Act::Stagger) { ++attacks; ++tried[size_t(o.act)]; } }
					b.act = o.act; b.actTime = o.actTime; b.role = o.role; b.token = o.token; b.target = o.target; b.actTo = o.actTo;
				}
			}
		}

		// Bodies.
		for (Body& b : bodies)
		{
			const KindData& k = kindData(b.in.kind);
			Vec v;
			if (useBrain)
			{
				const auto it = orders.find(b.in.id);
				if (it == orders.end()) continue;
				const AgentOut& o = it->second;
				const ActData& d = actData(b.in.kind, o.act);
				b.actTime += o.act != Act::None ? dt * o.actRate : 0;
				v = o.move;
				if (o.act != Act::None)
				{
					v = {};
					const double t = b.actTime - d.windup;
					const bool active = t >= 0 && t < d.active;
					if (o.act == Act::Traverse) { if (active) { const double u = clamp(t / d.active, 0, 1); b.in.pos = o.actFrom + (o.actTo - o.actFrom) * u; } continue; }
					if (o.act == Act::Charge && active) v = (o.actTo - o.actFrom).flat().unit() * d.speed;
					for (Hero& h : heroes)
					{
						if (b.struck) break;
						const double hd = dist2d(h.in.pos, b.in.pos), dz = std::abs(h.in.pos.z - b.in.pos.z);
						const bool contact = (o.act == Act::Leap || o.act == Act::Charge) && active && hd < d.reach && dz < 200;
						const Vec dir = (o.actTo - b.in.pos).flat().unit();
						const bool swing = (o.act == Act::Bite || o.act == Act::Cleave || o.act == Act::Slam) && active && dz < 130 && hd < (o.act == Act::Slam ? d.reach : d.reach + 60) && (o.act == Act::Slam || (h.in.pos - b.in.pos).flat().unit().dot(dir) > 0.5);
						if (contact || swing) { b.struck = true; ++hits[size_t(o.act)]; hurt(h, d.damage); }
					}
					if (o.act == Act::Spit && t >= 0 && !b.struck) { b.struck = true; const double fl = dist(b.in.pos, o.actTo) / d.speed; shots.push_back({b.in.pos + Vec{0, 0, 150}, o.actTo, now, now + fl, d.damage, d.reach}); }
				}
			}
			else
			{
				// The behaviour in the game today: everyone straight at the nearest player, hits land at once in range.
				Hero* h = &heroes[0];
				for (Hero& q : heroes) if (dist(q.in.pos, b.in.pos) < dist(h->in.pos, b.in.pos)) h = &q;
				const double d = dist2d(h->in.pos, b.in.pos);
				if (now > b.repath) { b.repath = now + 0.4; KindData kk = k; kk.maxDrop = kk.maxClimb = 0; map.route(map.nearest(b.in.pos), map.nearest(h->in.pos), kk, nullptr, b.route); b.step = 0; }
				while (b.step + 1 < b.route.size() && dist2d(b.in.pos, map.nodes[size_t(b.route[b.step])].pos) < 130) ++b.step;
				Vec goal = b.step < b.route.size() ? map.nodes[size_t(b.route[b.step])].pos : h->in.pos;
				if (d < 300) goal = h->in.pos;
				const bool ranged = b.in.kind == Kind::Sporemaw;
				const double range = ranged ? 2400 : b.in.kind == Kind::Husk ? 270 : 150;
				v = (goal - b.in.pos).flat().unit() * (b.in.kind == Kind::Gnawling ? 600 : 320);
				if (ranged && d < 1500) v = d < 1100 ? (b.in.pos - h->in.pos).flat().unit() * 320 : Vec{};
				if (d < range * 0.8 && !ranged) v = {};
				if (d < range && now > b.cool)
				{
					b.cool = now + (ranged ? 2.4 : b.in.kind == Kind::Husk ? 1.6 : 1.0); ++attacks;
					if (ranged) { const Vec to = h->in.pos + h->in.vel * 0.35; shots.push_back({b.in.pos + Vec{0, 0, 150}, to, now, now + dist(b.in.pos, to) / 1700, 15, 160}); }
					else hurt(*h, b.in.kind == Kind::Husk ? 30 : 6);
				}
				for (const Body& c : bodies) { const Vec s = b.in.pos - c.in.pos; const double l = s.len2d(); if (&c != &b && l < 95 && l > 1) v = v + s.flat().unit() * ((95 - l) * 6); }
			}
			b.in.vel = b.act == Act::Leap || b.act == Act::Charge ? v : b.in.vel + (v - b.in.vel) * std::min(1.0, dt * 9);
			if (b.act == Act::Leap)
			{
				// A real arc through the air, so gaps between storeys can be jumped.
				const ActData& d = actData(b.in.kind, Act::Leap);
				const AgentOut& o = orders[b.in.id];
				const double u = (b.actTime - d.windup) / d.active;
				Vec floor;
				if (u >= 0 && u < 1)
				{
					const Vec p = o.actFrom + (o.actTo - o.actFrom) * u;
					if (world.fits(p + Vec{0, 0, 100 * 4 * u * (1 - u)}, k.radius * 0.8, k.height)) b.in.pos = {p.x, p.y, p.z};
				}
				else if (u >= 1 && world.floorAt(b.in.pos, 60, 1000, floor)) b.in.pos = floor;
				b.in.vel = {};
				continue;
			}
			if (b.in.vel.len2d() > 5)
			{
				bool moved = false;
				for (double bend : {0.0, 0.5, -0.5, 1.0, -1.0})
				{
					Vec floor;
					const bool air = b.act == Act::Leap;
					if (world.floorAt(b.in.pos + b.in.vel.turned(bend) * dt, air ? 430 : 45, air ? 650 : 45, floor) && world.fits(floor, k.radius * 0.8, std::min(k.height, 200.0))) { b.in.pos = floor; moved = true; break; }
					if (b.act == Act::Charge) break;
				}
				if (!moved && b.act == Act::Charge) brain.onBlocked(b.in.id);
			}
		}
		for (size_t i = 0; i < shots.size();)
		{
			if (now < shots[i].t1) { ++i; continue; }
			for (Hero& h : heroes) if (dist(h.in.pos, shots[i].to) < shots[i].reach) { ++hits[size_t(Act::Spit)]; hurt(h, shots[i].damage); }
			shots.erase(shots.begin() + long(i));
		}

		// Scorecard, twice a second once the fight is on.
		quiet += dt; if (now > 8) longestQuiet = std::max(longestQuiet, quiet);
		if (now > 8 && frame % 30 == 0)
			for (const Hero& h : heroes)
			{
				std::vector<double> bear; int close = 0, attacking = 0, behind = 0, high = 0;
				for (const Body& b : bodies)
				{
					const Vec d = b.in.pos - h.in.pos;
					if (b.role != Role::Press || !useBrain) roleTime[size_t(b.role)] += 1; else roleTime[0] += 1;
					if (b.in.pos.z > 150) ++high;
					if (b.act != Act::None && b.act != Act::Traverse && b.act != Act::Stagger && d.len() < 900) ++attacking;
					if (d.len() > 2000) continue;
					bear.push_back(std::atan2(d.y, d.x));
					if (d.len() < 350) ++close;
					if (d.flat().unit().dot(h.in.aim.flat().unit()) < 0) ++behind;
				}
				if (bear.size() < 4) continue;
				std::sort(bear.begin(), bear.end());
				double gap = bear.front() + 2 * M_PI - bear.back(); size_t pack = 0;
				for (size_t i = 0; i + 1 < bear.size(); ++i) gap = std::max(gap, bear[i + 1] - bear[i]);
				for (double q : bear) { size_t n = 0; for (double r : bear) { double e = r - q; if (e < 0) e += 2 * M_PI; n += e < M_PI / 2; } pack = std::max(pack, n); }
				gapSum += gap * 180 / M_PI; packSum += double(pack) / double(bear.size()); crowdSum += close; behindSum += double(behind) / double(bear.size());
				simultaneous += attacking; highShare += double(high) / double(std::max<size_t>(1, bodies.size())); ++samples;
			}

		if (log && frame % 2 == 0)
		{
			std::fprintf(log, "{\"t\":%.2f,\"p\":[", now);
			for (size_t i = 0; i < heroes.size(); ++i)
			{
				const Vec g = useBrain ? brain.predict(int(i), 0.9) : heroes[i].in.pos;
				std::fprintf(log, "%s[%.0f,%.0f,%.0f,%.2f,%.0f,%.0f]", i ? "," : "", heroes[i].in.pos.x, heroes[i].in.pos.y, heroes[i].in.pos.z, std::atan2(heroes[i].in.aim.y, heroes[i].in.aim.x), g.x, g.y);
			}
			std::fprintf(log, "],\"e\":[");
			for (size_t i = 0; i < bodies.size(); ++i)
			{
				const Body& b = bodies[i];
				std::fprintf(log, "%s[%d,%d,%.0f,%.0f,%.0f,%d,%d,%.2f,%.0f,%.0f,%d]", i ? "," : "", b.in.id, int(b.in.kind), b.in.pos.x, b.in.pos.y, b.in.pos.z, int(b.role), int(b.act), b.actTime, b.actTo.x, b.actTo.y, int(b.token));
			}
			std::fprintf(log, "],\"s\":[");
			for (size_t i = 0; i < shots.size(); ++i)
			{
				const Shot& s = shots[i]; const Vec p = s.from + (s.to - s.from) * clamp((now - s.t0) / (s.t1 - s.t0), 0, 1);
				std::fprintf(log, "%s[%.0f,%.0f,%.0f,%.0f]", i ? "," : "", p.x, p.y, s.to.x, s.to.y);
			}
			std::fprintf(log, "],\"d\":%.0f,\"k\":%d}\n", heroes[0].damage, kills);
		}
	}
	if (log) std::fclose(log);
	double dmg = 0; for (const Hero& h : heroes) dmg += h.damage;
	const double n = std::max(1, samples);
	double roles = 0; for (double r : roleTime) roles += r;
	std::printf("{\"nodes\":%zu,\"buildMs\":%.0f,\"thinkMs\":%.2f,\"thinkMaxMs\":%.2f,\"openGapDeg\":%.0f,\"shareInOneQuarter\":%.2f,\"within3m\":%.1f,\"behind\":%.2f,\"attackingNow\":%.1f,\"high\":%.2f,\"attacks\":%d,\"landed\":%d,\"damagePerMin\":%.0f,\"longestQuiet\":%.1f,\"kills\":%d,\"traverses\":%d,\"roles\":[",
		map.nodes.size(), buildMs, thinks ? thinkMs / thinks : 0, thinkMax, gapSum / n, packSum / n, crowdSum / n, behindSum / n, simultaneous / n, highShare / n, attacks, landed, dmg / heroes.size() / seconds * 60, longestQuiet, kills, traverses);
	for (size_t r = 0; r < size_t(Role::Count); ++r) std::printf("%s%.2f", r ? "," : "", roleTime[r] / std::max(1.0, roles));
	std::printf("],\"acts\":{");
	const char* names[] = {"none", "bite", "leap", "spit", "charge", "cleave", "slam", "summon"};
	for (int i = 1; i < 8; ++i) std::printf("%s\"%s\":[%d,%d]", i > 1 ? "," : "", names[i], tried[i], hits[i]);
	std::puts("}}");
}
