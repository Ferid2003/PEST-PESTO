#include "Combat/TacticsBrain.h"
#include <algorithm>
#include <limits>

namespace pest
{
static const Vec Eye{0, 0, 160};

KindData& editKind(Kind k)
{
	static KindData data[] = {
		//  radius height walk run  turn drop climb ring        dodges
		{38, 100, 220, 620, 9.0, 650, 480, 480, 780, true},        // Gnawling
		{60, 200, 170, 330, 5.0, 480, 0, 1000, 1900, true},        // Sporemaw
		{60, 220, 150, 300, 3.2, 480, 0, 350, 650, false},         // Husk
		{120, 290, 170, 360, 2.4, 0, 0, 450, 1100, false},         // Tyrant; its horns reach higher, and the body ducks under arches
	};
	return data[size_t(k)];
}
const KindData& kindData(Kind k) { return editKind(k); }

struct ActTable
{
	ActData of[size_t(Kind::Count)][size_t(Act::Count)];
	ActTable()
	{
		//                   windup active recover cool  min   max  dmg  speed reach
		const ActData bite{0.28, 0.12, 0.45, 1.2, 0, 170, 8, 0, 130};
		const ActData leap{0.42, 0.55, 0.55, 3.5, 300, 850, 12, 1150, 130};
		const ActData spit{0.65, 0.05, 0.60, 2.4, 500, 2400, 14, 1700, 160};
		const ActData spray{0.80, 0.05, 0.80, 5.0, 700, 2600, 18, 1700, 220};
		const ActData cleave{0.55, 0.15, 0.70, 1.6, 0, 260, 25, 0, 200};
		const ActData charge{0.80, 1.40, 0.90, 8.0, 500, 1800, 35, 1050, 150};
		const ActData slam{0.75, 0.10, 0.90, 5.0, 0, 380, 30, 0, 420};
		const ActData summon{1.20, 0.10, 0.80, 14.0, 0, 99999, 0, 0, 0};
		auto set = [this](Kind k, Act a, const ActData& d) { of[size_t(k)][size_t(a)] = d; };
		set(Kind::Gnawling, Act::Bite, bite); set(Kind::Gnawling, Act::Leap, leap);
		set(Kind::Sporemaw, Act::Bite, bite); set(Kind::Sporemaw, Act::Spit, spit);
		for (Kind k : {Kind::Husk, Kind::Tyrant}) { set(k, Act::Cleave, cleave); set(k, Act::Charge, charge); set(k, Act::Slam, slam); }
		set(Kind::Tyrant, Act::Spit, spray); set(Kind::Tyrant, Act::Summon, summon);
		for (size_t k = 0; k < size_t(Kind::Count); ++k)
		{
			// Heavy bodies need a moment to get up after a drop.
			set(Kind(k), Act::Traverse, {0.12, 0.45, k == 0 ? 0.12 : 0.45, 0.3, 0, 0, 0, 0, 0});
			set(Kind(k), Act::Stagger, {0.0, 0.0, 0.70, 3.0, 0, 0, 0, 0, 0});
		}
	}
};
ActData& editAct(Kind k, Act a)
{
	static ActTable table;
	return table.of[size_t(k)][size_t(a)];
}
const ActData& actData(Kind k, Act a) { return editAct(k, a); }

static bool isRanged(Kind k) { return k == Kind::Sporemaw; }
static bool isHeavy(Kind k) { return k == Kind::Husk || k == Kind::Tyrant; }
static double bearing(const Vec& from, const Vec& to) { return std::atan2(to.y - from.y, to.x - from.x); }

Brain::Player* Brain::player(int id) { for (Player& p : players) if (p.alive && p.in.id == id) return &p; return nullptr; }
const Brain::Player* Brain::player(int id) const { for (const Player& p : players) if (p.alive && p.in.id == id) return &p; return nullptr; }
Brain::Agent* Brain::agent(int id) { for (Agent& a : agents) if (a.alive && a.in.id == id) return &a; return nullptr; }
Vec Brain::predict(int id, double t) const { const Player* p = player(id); return p ? predict(*p, t) : Vec{}; }

// --- Watching the players ----------------------------------------------------------------------

bool Brain::sees(const Agent& a, const Player& p) const
{
	const double h = kindData(a.in.kind).height * 0.8;
	return map.world->clear(a.in.pos + Vec{0, 0, h}, p.in.pos + Vec{0, 0, 120});
}

void Brain::sense(double dt)
{
	const size_t count = map.nodes.size();
	if (danger.size() != count) danger.assign(count, 0);
	for (float& d : danger) d *= float(std::exp(-dt / 12));

	for (Player& p : players)
	{
		if (!p.alive) continue;
		if (p.visible.size() != count) { p.visible.assign(count, -1); p.traffic.assign(count, 0); }
		p.track.push_back({now, p.in.pos, p.in.vel, p.in.aim});
		while (p.track.size() > 2 && p.track.front().t < now - 2) p.track.erase(p.track.begin());

		// Can anyone see this player? Enemies share what they see, and they can smell a hidden player after 4 s.
		bool seen = false;
		for (const Agent& a : agents)
			if (!seen && a.alive && dist(a.in.pos, p.in.pos) < 4500) seen = sees(a, p);
		if (seen || now - p.lastSeen > 4 || p.track.size() < 3)
		{
			if (seen) p.lastSeen = now;
			// Act on slightly old news, like a person would.
			const Sample* s = &p.track.front();
			for (const Sample& q : p.track) if (q.t <= now - tuning.reaction) s = &q;
			p.known = s->pos; p.knownAim = s->aim;
			// Smooth the speed over half a second, so jiggling left and right doesn't fool the prediction much.
			const Sample* old = s;
			for (const Sample& q : p.track) if (q.t <= s->t - 0.5) old = &q;
			p.knownVel = s->t - old->t > 0.2 ? (s->pos - old->pos) * (1 / (s->t - old->t)) : s->vel;
			p.knownVel.z = 0;
			const double turned = old->vel.len2d() > 150 && s->vel.len2d() > 150 ? wrapAngle(bearing({}, s->vel) - bearing({}, old->vel)) : 0;
			const double rate = s->t - old->t > 0.2 ? clamp(turned / (s->t - old->t), -2.0, 2.0) : 0;
			p.turn += (rate - p.turn) * clamp(dt * 2.5, 0, 1);
		}

		const int node = map.nearest(p.known);
		if (node >= 0)
		{
			if (node != p.node || p.toMe.size() != count) { p.node = node; map.distances(node, kindData(Kind::Gnawling), p.toMe, true); }
			for (float& t : p.traffic) t *= float(std::exp(-dt / 20));
			p.traffic[node] += float(dt);
		}
		// Refresh a slice of what the player can see. The whole map is renewed about once a second.
		const size_t slice = std::min(count, size_t(count * dt) + 1);
		for (size_t n = 0; n < slice; ++n)
		{
			p.visCursor = (p.visCursor + 1) % count;
			const Vec at = map.nodes[p.visCursor].pos + Vec{0, 0, 90};
			p.visible[p.visCursor] = dist(at, p.in.pos) < 6000 && map.world->clear(p.in.pos + Eye, at) ? float(now) : -1.f;
		}
	}
}

// Runs the player's own movement forward: same speed, same curve, and along walls instead of through them.
Vec Brain::predict(const Player& p, double t) const
{
	Vec at = p.known, v = p.knownVel * tuning.leadSkill;
	t += tuning.reaction;                                   // the news is that old already
	if (v.len2d() < 80) return at;
	const double step = 0.2;
	for (double s = 0; s < t; s += step)
	{
		const double fade = std::exp(-s / 2.5);              // a curve can't be trusted for long
		v = v.turned(p.turn * step * fade);
		Vec best = at;
		for (double bend : {0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5})
		{
			const Vec dir = v.turned(bend);
			Vec floor;
			if (map.world->floorAt(at + dir * step, 60, 500, floor) && map.world->fits(floor, 40, 180)) { best = floor; v = dir; break; }
		}
		at = best;
	}
	return at;
}

Vec Brain::lead(const Agent& a, const Player& p, double speed, double delay, double flight)
{
	double t = delay + (flight > 0 ? flight : dist(a.in.pos, p.known) / std::max(speed, 1.0));
	Vec at = predict(p, t);
	if (flight <= 0)
	{
		t = delay + dist(a.in.pos, at) / std::max(speed, 1.0);
		at = predict(p, t);
	}
	const double err = tuning.aimError * clamp(t, 0.3, 1.5);
	return at + Vec{rnd(-err, err), rnd(-err, err), 0};
}

// --- Jobs --------------------------------------------------------------------------------------

void Brain::assignRoles()
{
	// Who goes after whom: near players first, spread over the team, a little more on someone who is alone.
	std::vector<Agent*> pool;
	for (Agent& a : agents) if (a.alive) pool.push_back(&a);
	std::vector<Player*> prey;
	for (Player& p : players) if (p.alive && !p.in.downed) prey.push_back(&p);
	if (prey.empty() || pool.empty()) { for (Agent* a : pool) { a->target = -1; a->token = false; } return; }

	auto weight = [](Kind k) { return k == Kind::Tyrant ? 6.0 : k == Kind::Husk ? 3.0 : k == Kind::Sporemaw ? 1.5 : 1.0; };
	double total = 0;
	for (Agent* a : pool) total += weight(a->in.kind);
	const double fair = total / double(prey.size());
	std::vector<double> load(prey.size(), 0);
	std::sort(pool.begin(), pool.end(), [&](Agent* a, Agent* b) { return weight(a->in.kind) != weight(b->in.kind) ? weight(a->in.kind) > weight(b->in.kind) : a->in.id < b->in.id; });
	for (Agent* a : pool)
	{
		if (a->act != Act::None) { for (size_t i = 0; i < prey.size(); ++i) if (prey[i]->in.id == a->target) load[i] += weight(a->in.kind); continue; }
		double best = 1e18;
		size_t pick = 0;
		for (size_t i = 0; i < prey.size(); ++i)
		{
			const Player& p = *prey[i];
			double friends = 1e9;
			for (Player* q : prey) if (q != &p) friends = std::min(friends, dist(q->known, p.known));
			const float walk = a->node >= 0 && !p.toMe.empty() ? p.toMe[a->node] : 0;
			double c = std::isfinite(walk) ? walk : 6000 + dist(a->in.pos, p.known);
			c += 2500 * std::max(0.0, (load[i] + weight(a->in.kind)) / fair - 1);
			if (friends > 1500 && prey.size() > 1) c -= 400;
			if (a->target == p.in.id) c -= 500;
			if (c < best) { best = c; pick = i; }
		}
		if (a->target != prey[pick]->in.id) { a->target = prey[pick]->in.id; a->goal = -1; a->token = false; }
		load[pick] += weight(a->in.kind);
	}

	for (Player* p : prey)
	{
		std::vector<Agent*> gnaw, rest;
		Agent* tank = nullptr;
		for (Agent* a : pool)
		{
			if (a->target != p->in.id) continue;
			(a->in.kind == Kind::Gnawling ? gnaw : rest).push_back(a);
			if (isHeavy(a->in.kind) && (!tank || dist(a->in.pos, p->known) < dist(tank->in.pos, p->known))) tank = a;
		}
		for (Agent* a : rest)
		{
			const bool weak = a->in.health < 0.35 && isRanged(a->in.kind);
			const Role r = weak ? Role::FallBack : isRanged(a->in.kind) ? Role::Shoot : Role::Press;
			if (r != a->role) { a->role = r; a->goal = -1; }
		}
		// Gnawlings split into jobs by how many there are and by what the player does.
		const int n = int(gnaw.size());
		if (!n) continue;
		const bool running = p->knownVel.len2d() > 300;
		int want[size_t(Role::Count)] = {};
		want[size_t(Role::CutOff)] = running ? std::max(1, int(n * 0.25)) : 0;
		if (n < 3) want[size_t(Role::CutOff)] = 0;
		want[size_t(Role::Ambush)] = n >= 6 ? std::max(1, int(n * tuning.ambushShare)) : 0;
		want[size_t(Role::Escort)] = tank && n >= 5 ? 2 : 0;
		want[size_t(Role::Flank)] = n >= 2 ? std::max(1, int(n * 0.35)) : 0;
		int used = 0;
		for (int w : want) used += w;
		want[size_t(Role::Press)] = std::max(0, n - used);

		std::vector<Agent*> open;
		for (Agent* a : gnaw)
		{
			// Keep a job until it is stale, so enemies commit instead of dithering.
			int& w = want[size_t(a->role)];
			if (w > 0 && now < a->roleUntil) --w; else open.push_back(a);
		}
		const Vec heading = running ? p->knownVel.unit() : p->knownAim.flat().unit();
		for (Role r : {Role::CutOff, Role::Escort, Role::Ambush, Role::Flank, Role::Press})
		{
			while (want[size_t(r)] > 0 && !open.empty())
			{
				size_t pick = 0;
				double best = 1e18;
				for (size_t i = 0; i < open.size(); ++i)
				{
					const Vec d = open[i]->in.pos - p->known;
					const double ahead = d.flat().unit().dot(heading), away = d.len();
					double c = away;
					if (r == Role::CutOff) c = away * 0.3 - 1500 * ahead;               // already in front of the runner
					if (r == Role::Escort && tank) c = dist(open[i]->in.pos, tank->in.pos);
					if (r == Role::Ambush) c = -away;                                   // the ones still far away can hide
					if (r == Role::Flank) c = away * 0.5 + 800 * d.flat().unit().dot(p->knownAim.flat().unit());
					if (c < best) { best = c; pick = i; }
				}
				Agent* a = open[pick];
				open.erase(open.begin() + long(pick));
				if (a->role != r) { a->role = r; a->goal = -1; a->sprung = false; a->waitSince = 0; }
				a->roleUntil = now + rnd(3.5, 6);
				--want[size_t(r)];
			}
		}
	}

	// Spread the waiting enemies round each player: every one gets its own bearing, nearest free slot first.
	for (Player* p : prey)
	{
		std::vector<Agent*> ring;
		for (Agent* a : pool) if (a->target == p->in.id && a->role != Role::Shoot) ring.push_back(a);
		if (ring.empty()) continue;
		std::sort(ring.begin(), ring.end(), [&](Agent* a, Agent* b) { return bearing(p->known, a->in.pos) < bearing(p->known, b->in.pos); });
		const double gap = 2 * Pi / double(ring.size());
		double shift = 0;                                  // rotate the slots to fit where they already are
		for (size_t i = 0; i < ring.size(); ++i) shift += wrapAngle(bearing(p->known, ring[i]->in.pos) - (-Pi + gap * double(i))) / double(ring.size());
		for (size_t i = 0; i < ring.size(); ++i) ring[i]->slot = wrapAngle(-Pi + gap * double(i) + shift);
	}
}

// Attack turns. Few at once, one start at a time, from different sides.
void Brain::giveTokens()
{
	for (Player& p : players)
	{
		if (!p.alive || p.in.downed) continue;
		double melee = tuning.meleeTokens, ranged = tuning.rangedTokens, heavy = tuning.heavyTokens;
		if (p.in.health < tuning.mercyHealth) { melee = std::max(1.0, melee - 1); ranged = std::max(1.0, ranged - 1); }
		std::vector<Agent*> holders;
		for (Agent& a : agents)
		{
			if (!a.alive || !a.token) continue;
			if (a.target != p.in.id) continue;
			if (now > a.tokenUntil && a.act == Act::None) { a.token = false; continue; }
			holders.push_back(&a);
			(isRanged(a.in.kind) ? ranged : isHeavy(a.in.kind) ? heavy : melee) -= 1;
		}
		if (now < p.nextToken) continue;
		Agent* pick = nullptr;
		double best = 1e18;
		for (Agent& a : agents)
		{
			if (!a.alive || a.token || a.target != p.in.id || a.act != Act::None || a.role == Role::FallBack) continue;
			if ((isRanged(a.in.kind) ? ranged : isHeavy(a.in.kind) ? heavy : melee) < 1) continue;
			const double d = dist(a.in.pos, p.known);
			if (d > (isRanged(a.in.kind) ? 2600 : isHeavy(a.in.kind) ? 2000 : 1100)) continue;
			if (a.role == Role::Ambush && !a.sprung) continue;
			const Act main = isRanged(a.in.kind) ? Act::Spit : isHeavy(a.in.kind) ? Act::Cleave : Act::Bite;
			if (now < a.cool[size_t(main)]) continue;
			double c = d;
			const Vec dir = (a.in.pos - p.known).flat().unit();
			for (const Agent* h : holders) c += 500 * std::max(0.0, dir.dot((h->in.pos - p.known).flat().unit()));   // come from another side
			if (dir.dot(p.knownAim.flat().unit()) < -0.2) c += 250;      // attacks from behind are allowed, but rarer
			if (a.sprung) c -= 800;
			if (c < best) { best = c; pick = &a; }
		}
		if (!pick) continue;
		pick->token = true;
		pick->tokenUntil = now + (isHeavy(pick->in.kind) ? 6 : isRanged(pick->in.kind) ? 3 : 3.5);
		pick->goal = -1;
		pick->repath = 0;
		p.nextToken = now + tuning.tokenGap;
	}
}

// --- Places ------------------------------------------------------------------------------------

double Brain::score(const Agent& a, const Player& p, int n, const std::vector<float>& reach, const Vec& ahead)
{
	const KindData& k = kindData(a.in.kind);
	const Node& node = map.nodes[n];
	if (node.room + 1 < k.radius || !std::isfinite(reach[n])) return -1e18;
	const Vec d = node.pos - p.known;
	const double away = d.len();
	const bool unseen = hidden(p, n);
	const Vec aim = p.knownAim.flat().unit(), side = d.flat().unit();
	double s = -reach[n] * 0.35 - danger[n] * 120;
	for (const Agent& o : agents)
		if (o.alive && &o != &a && o.goal >= 0) { const double g = dist(map.nodes[o.goal].pos, node.pos); if (g < 350) s -= (350 - g) * 1.2; }

	if (!isRanged(a.in.kind) && a.role != Role::Ambush && !p.toMe.empty())
	{
		// Near means near on foot. A spot one storey below the player is far away, even right under their feet.
		const double walk = std::isfinite(p.toMe[n]) ? p.toMe[n] : 4000;
		s -= clamp(walk - away * 1.4, 0, 3000) * 0.7;
	}
	switch (a.role)
	{
	case Role::Press: case Role::Escort:
	{
		if (away < k.ringMin * 0.8 || away > k.ringMax * 1.3) s -= 900;
		s -= std::abs(wrapAngle(bearing(p.known, node.pos) - a.slot)) * 420;
		break;
	}
	case Role::Flank:
	{
		if (away < k.ringMin || away > k.ringMax * 1.5) s -= 900;
		s -= 700 * side.dot(aim);                          // to the side and behind
		s += unseen ? 250 : 0;
		break;
	}
	case Role::CutOff:
	{
		s = -dist(node.pos, ahead) * 1.2 - reach[n] * 0.2 + (unseen ? 200 : 0);
		if (away < 350) s -= 600;
		break;
	}
	case Role::Ambush:
	{
		if (!unseen) s -= 1500;
		if (away < 500 || away > 2200) s -= 800;
		double heat = 0;                                   // next to a lane the player likes to use
		for (const Link& l : node.links) { heat = std::max(heat, double(p.traffic[l.to])); for (const Link& m : map.nodes[l.to].links) heat = std::max(heat, double(p.traffic[m.to])); }
		s += std::min(heat, 1.5) * 500;
		int walls = 0;
		for (int b = 0; b < 8; ++b) walls += node.cover >> b & 1;
		s += std::min(walls, 3) * 80;
		break;
	}
	case Role::Shoot:
	{
		if (unseen) s -= 1200;
		if (away < k.ringMin) s -= (k.ringMin - away) * 1.5;
		if (away > k.ringMax) s -= (away - k.ringMax) * 0.8;
		s += clamp(node.pos.z - p.known.z, -400, 500) * 0.9;     // high ground
		s -= 350 * std::max(0.0, side.dot(aim));                 // not straight in the sights
		for (const Link& l : node.links) if (l.type == LinkType::Walk && hidden(p, l.to)) { s += 300; break; }   // a hiding place one step away
		break;
	}
	case Role::FallBack:
		s += (unseen ? 1500 : 0) + clamp(away, 0, 2500) * 0.4;
		break;
	default: break;
	}
	return s;
}

void Brain::pickGoal(Agent& a)
{
	const Player* p = player(a.target);
	if (!p || a.node < 0) return;
	const KindData& k = kindData(a.in.kind);
	if (a.token && !isRanged(a.in.kind))
	{
		// Its turn: run to where the player will be, not where they are.
		const double t = clamp(dist(a.in.pos, p->known) / k.run, 0, 1.6);
		int n = map.nearest(predict(*p, t));
		a.goal = n >= 0 && map.nodes[n].room + 1 >= k.radius ? n : p->node;
		a.goalUntil = now + 0.35;
		return;
	}
	std::vector<float> reach;
	map.distances(a.node, k, reach, false);
	const Vec ahead = predict(*p, 2.0), centre = a.role == Role::CutOff ? ahead : p->known;
	double best = -1e17;
	int pick = -1;
	for (int n = 0; n < int(map.nodes.size()); ++n)
	{
		if (dist2d(map.nodes[n].pos, centre) > (a.role == Role::Shoot || a.role == Role::FallBack ? 2600 : 2000)) continue;
		const double s = score(a, *p, n, reach, ahead) + rnd(0, 60) + (n == a.goal ? 150 : 0);
		if (s > best) { best = s; pick = n; }
	}
	a.goal = pick >= 0 ? pick : p->node;
	const double hold = a.role == Role::Shoot ? rnd(3, 5) : a.role == Role::Ambush ? 6 : a.role == Role::CutOff ? 0.8 : rnd(1.0, 1.8);
	a.goalUntil = now + hold;
	a.repath = 0;
}

void Brain::repath(Agent& a)
{
	const Player* p = player(a.target);
	if (!p || a.node < 0 || a.goal < 0) return;
	const bool sneaky = a.role == Role::Flank || a.role == Role::Ambush || a.role == Role::CutOff || a.role == Role::FallBack;
	const bool charging = a.token && !isRanged(a.in.kind);
	std::vector<int> path;
	const bool ok = map.route(a.node, a.goal, kindData(a.in.kind), [&](int n)
	{
		double c = crowd[n] * 45.0 + danger[n] * 60;          // use different ramps and doors, stay off killing grounds
		if (sneaky && !charging && !hidden(*p, n)) c += 160;
		if (sneaky && !charging && dist(map.nodes[n].pos, p->known) < 450) c += 300;
		return c;
	}, path);
	a.path = ok ? path : std::vector<int>{};
	a.step = 0;
	a.repath = now + rnd(0.5, 0.8);
	if (!ok) a.goalUntil = 0;
}

// --- Attacks -----------------------------------------------------------------------------------

void Brain::start(Agent& a, Act act, const Vec& to)
{
	a.act = act; ++a.serial; a.actTime = 0; a.hit = false;
	a.actFrom = a.in.pos; a.actTo = to;
	a.actRate = act == Act::Traverse ? clamp(260 / std::max(1.0, std::abs(to.z - a.in.pos.z)), 0.45, 1) : 1;
	a.cool[size_t(act)] = now + actData(a.in.kind, act).cooldown * rnd(0.85, 1.25);
}

void Brain::attack(Agent& a, AgentOut& o)
{
	Player* p = player(a.target);
	if (a.act != Act::None)
	{
		const ActData& d = actData(a.in.kind, a.act);
		// Aim keeps following for the first part of the wind-up, then locks. That lock is the player's chance to dodge.
		if (p && a.actTime < d.windup * 0.6)
		{
			if (a.act == Act::Leap || a.act == Act::Charge) a.actTo = lead(a, *p, d.speed, d.windup - a.actTime, a.act == Act::Leap ? d.active : 0);
			else if (a.act == Act::Bite || a.act == Act::Cleave || a.act == Act::Slam) a.actTo = p->known;
		}
		if (!a.hit && a.actTime >= d.windup && a.act != Act::Stagger)
		{
			a.hit = true; o.hitNow = true;
			if (a.act == Act::Spit) ++a.shots;
		}
		if (a.actTime >= d.windup + d.active + d.recover)
		{
			const Act ended = a.act;
			a.act = Act::None;
			if (ended != Act::Traverse && ended != Act::Stagger)
			{
				a.sprung = false;
				if (!isRanged(a.in.kind)) { a.token = false; a.goal = -1; }       // hit and run: back to the ring
				else { a.token = false; if (a.shots % 3 == 0) a.goalUntil = 0; }  // move after three shots
			}
		}
		return;
	}
	if (!p || p->in.downed) return;
	const double d = dist(a.in.pos, p->in.pos), rise = p->in.pos.z - a.in.pos.z;
	auto ready = [&](Act act, double range) { const ActData& t = actData(a.in.kind, act); return t.maxRange > 0 && now >= a.cool[size_t(act)] && range >= t.minRange && range <= t.maxRange; };

	if (a.in.kind == Kind::Tyrant && ready(Act::Summon, d) && a.in.health < 0.95) { start(a, Act::Summon, a.in.pos); return; }
	// Someone standing right on top of an enemy gets hit whether it is its turn or not.
	const bool close = d < 200 && std::abs(rise) < 120;
	if (!a.token && !close) return;
	if (std::abs(rise) < 150)
	{
		if (ready(Act::Slam, d) && (d < 220 || rnd(0, 1) < 0.02)) { start(a, Act::Slam, p->in.pos); return; }
		if (ready(Act::Cleave, d)) { start(a, Act::Cleave, p->in.pos); return; }
		if (ready(Act::Bite, d)) { start(a, Act::Bite, p->in.pos); return; }
	}
	if (!sees(a, *p)) return;
	if (ready(Act::Leap, d) && std::abs(rise) < 420) { const ActData& t = actData(a.in.kind, Act::Leap); start(a, Act::Leap, lead(a, *p, 0, t.windup, t.active)); return; }
	if (ready(Act::Charge, d) && std::abs(rise) < 60)
	{
		const ActData& t = actData(a.in.kind, Act::Charge);
		const Vec to = lead(a, *p, t.speed, t.windup);
		if (map.walkLine(a.in.pos, a.in.pos + (to - a.in.pos) * 0.9, kindData(a.in.kind).radius, 200)) { start(a, Act::Charge, to); return; }
	}
	if (ready(Act::Spit, d))
	{
		// Two in three shots lead the player. The third lands further along their path, to close it.
		const double extra = a.shots % 3 == 2 ? 0.7 : 0;
		const ActData& t = actData(a.in.kind, Act::Spit);
		start(a, Act::Spit, lead(a, *p, t.speed, t.windup + extra));
	}
}

// --- Moving ------------------------------------------------------------------------------------

void Brain::steer(Agent& a, double dt, AgentOut& o)
{
	const KindData& k = kindData(a.in.kind);
	Player* p = player(a.target);
	o.look = p ? p->in.pos : a.in.pos + Vec{std::cos(a.in.yaw), std::sin(a.in.yaw), 0};
	if (a.act != Act::None)
	{
		if (a.act != Act::Stagger) o.look = a.actTo;
		return;                                              // the body plays the action
	}
	if (!p) return;

	Vec want;
	double speed = k.run * (a.token || a.role == Role::CutOff ? 1.15 : 1);
	const double away = dist(a.in.pos, p->known);
	while (a.step + 1 < a.path.size() && dist2d(a.in.pos, map.nodes[a.path[a.step]].pos) < 90 + k.radius * 0.5) ++a.step;
	if (a.step < a.path.size())
	{
		// Ledges on the route: walk to the edge, then drop or climb.
		for (size_t s = a.step; s > 0 && s < a.path.size() && s <= a.step + 1; ++s)
		{
			const int from = a.path[s - 1], to = a.path[s];
			for (const Link& l : map.nodes[from].links)
				if (l.to == to && l.type != LinkType::Walk && dist(a.in.pos, map.nodes[from].pos) < 110)
				{
					a.linkFrom = from; a.linkTo = to;
					start(a, Act::Traverse, map.nodes[to].pos);
					o.look = a.actTo;
					return;
				}
		}
		// Cut corners: head for the furthest of the next points that a body can reach in a straight line.
		size_t aim = a.step;
		for (size_t s = std::min(a.step + 5, a.path.size() - 1); s > a.step; --s)
			if (map.walkLine(a.in.pos, map.nodes[a.path[s]].pos, k.radius * 0.95, std::min(k.height, 200.0))) { aim = s; break; }
		for (size_t s = a.step + 1; s <= aim; ++s)            // never cut across a ledge link
		{
			bool ledge = false;
			for (const Link& l : map.nodes[a.path[s - 1]].links) ledge |= l.to == a.path[s] && l.type != LinkType::Walk;
			if (ledge) { aim = s - 1; break; }
		}
		want = map.nodes[a.path[aim]].pos - a.in.pos;
		const double left = want.len2d();
		if (aim + 1 == a.path.size() && left < 120 && !a.token) want = {};
		want.z = 0;
	}
	if (a.token && !isRanged(a.in.kind) && away < 700 && map.walkLine(a.in.pos, p->in.pos, k.radius * 0.9, std::min(k.height, 200.0)))
		want = (predict(*p, clamp(away / k.run, 0, 0.6)) - a.in.pos).flat();

	const bool arrived = want.len2d() < 1;
	if (arrived && (a.role == Role::Press || a.role == Role::Flank || a.role == Role::Escort) && away < k.ringMax * 1.6)
	{
		// Waiting for a turn is not standing still: prowl sideways round the player.
		const Vec out = (a.in.pos - p->known).flat().unit();
		Vec prowl = Vec{-out.y, out.x, 0} * a.side;
		if (!map.walkLine(a.in.pos, a.in.pos + prowl * 130, k.radius, std::min(k.height, 200.0))) a.side = -a.side;
		else want = prowl;
		speed = k.walk;
	}
	else if (!a.token && away < k.ringMax * 1.2 && a.role != Role::CutOff && a.role != Role::FallBack) speed = k.run * 0.7;

	// Step out of the sights. Only sometimes, and never twice in a row.
	if (k.dodges && now > a.nextDodge && away > 450 && away < 3500)
	{
		const Vec to = (a.in.pos + Vec{0, 0, k.height * 0.5} - (p->in.pos + Eye));
		if (to.unit().dot(p->in.aim) > std::cos(0.06) && sees(a, *p))
		{
			a.dodgeSide = rnd(0, 1) < 0.5 ? -1 : 1;
			const Vec s = to.flat().unit().turned(Pi / 2 * a.dodgeSide);
			if (!map.walkLine(a.in.pos, a.in.pos + s * 160, k.radius, std::min(k.height, 200.0))) a.dodgeSide = -a.dodgeSide;
			a.dodgeUntil = now + 0.28;
			a.nextDodge = now + rnd(1.2, 2.6);
		}
	}
	Vec v = want.unit() * speed;
	if (now < a.dodgeUntil)
	{
		const Vec s = (a.in.pos - p->in.pos).flat().unit().turned(Pi / 2 * a.dodgeSide);
		if (map.walkLine(a.in.pos, a.in.pos + s * 80, k.radius, std::min(k.height, 200.0))) v = v * 0.35 + s * k.run;
	}
	// Keep off each other.
	for (const Agent& b : agents)
	{
		if (!b.alive || &b == &a) continue;
		const Vec d = (a.in.pos - b.in.pos);
		const double room = k.radius + kindData(b.in.kind).radius + 45, l = d.len2d();
		if (l < room && std::abs(d.z) < 150) v = v + (l > 1 ? d.flat().unit() : Vec{rnd(-1, 1), rnd(-1, 1), 0}) * ((room - l) / room * k.run * 0.9);
	}
	const double top = k.run * (a.token || a.role == Role::CutOff ? 1.15 : 1);
	if (v.len2d() > top) v = v.flat().unit() * top;
	o.move = v;
	if (v.len2d() > 200 && away > 500 && !a.token) o.look = a.in.pos + v;

	a.stuck = v.len2d() > 100 && dist2d(a.in.pos, a.lastPos) < 20 * dt ? a.stuck + dt : 0;
	if (a.stuck > 0.6) { a.stuck = 0; a.goal = -1; a.side = -a.side; a.dodgeUntil = 0; }
	a.lastPos = a.in.pos;
}

// --- One step ----------------------------------------------------------------------------------

void Brain::update(double dt, const std::vector<PlayerIn>& inPlayers, const std::vector<AgentIn>& inAgents, std::vector<AgentOut>& out)
{
	now += dt;
	for (Player& p : players) p.alive = false;
	for (const PlayerIn& in : inPlayers)
	{
		Player* p = nullptr;
		for (Player& q : players) if (q.in.id == in.id) p = &q;
		if (!p) { players.push_back({}); p = &players.back(); p->known = in.pos; p->lastSeen = now; }
		p->in = in; p->alive = true;
	}
	std::vector<size_t> index(inAgents.size());
	for (Agent& a : agents) a.alive = false;
	for (size_t i = 0; i < inAgents.size(); ++i)
	{
		Agent* a = nullptr;
		for (Agent& b : agents) if (b.in.id == inAgents[i].id) a = &b;
		if (!a)
		{
			agents.push_back({}); a = &agents.back();
			a->side = rnd(0, 1) < 0.5 ? -1 : 1;
			a->lastPos = inAgents[i].pos;
			for (double& c : a->cool) c = now + rnd(0.2, 1.2);
			a->cool[size_t(Act::Summon)] = now + 6;
		}
		a->in = inAgents[i]; a->alive = true;
		a->actTime += dt * a->actRate;
		index[i] = size_t(a - agents.data());
	}
	out.assign(inAgents.size(), {});
	if (!map.ready() || map.nodes.empty()) return;

	for (Agent& a : agents) if (a.alive) { const int n = map.nearest(a.in.pos); if (n >= 0) a.node = n; }
	sense(dt);
	if (now >= nextRoles) { assignRoles(); nextRoles = now + 0.4; }
	giveTokens();

	crowd.assign(map.nodes.size(), 0);
	for (const Agent& a : agents)
		if (a.alive) for (size_t s = a.step; s < a.path.size() && s < a.step + 14; ++s) crowd[a.path[s]] = uint8_t(std::min(255, crowd[a.path[s]] + 1));

	// The costly choices are rationed: a few enemies per step, in turn.
	int budget = std::max(3, int(inAgents.size()) / 4);
	for (size_t i = 0; i < agents.size() && budget > 0; ++i)
	{
		thinkCursor = (thinkCursor + 1) % agents.size();
		Agent& a = agents[thinkCursor];
		if (!a.alive || a.target < 0 || a.act != Act::None) continue;
		const Player* p = player(a.target);
		if (a.role == Role::Ambush && p && a.goal == a.node && a.goal >= 0)
		{
			// Waiting in hiding. Spring when the player comes close, give up when it takes too long.
			if (a.waitSince == 0) a.waitSince = now;
			if (dist(a.in.pos, p->in.pos) < 750) { a.sprung = true; a.goal = -1; a.role = Role::Press; a.roleUntil = now + 3; }
			else if (now - a.waitSince > 7) { a.roleUntil = 0; a.waitSince = 0; a.role = Role::Flank; a.goal = -1; }
		}
		const bool newGoal = a.goal < 0 || now > a.goalUntil;
		if (newGoal) pickGoal(a);
		if (newGoal || now > a.repath) { repath(a); --budget; }
	}

	for (size_t i = 0; i < inAgents.size(); ++i)
	{
		Agent& a = agents[index[i]];
		AgentOut& o = out[i];
		o.id = a.in.id;
		attack(a, o);
		steer(a, dt, o);
		o.role = a.role; o.target = a.target; o.token = a.token;
		o.act = a.act; o.actSerial = a.serial; o.actTime = a.actTime; o.actRate = a.actRate; o.actFrom = a.actFrom; o.actTo = a.actTo;
	}
	agents.erase(std::remove_if(agents.begin(), agents.end(), [](const Agent& a) { return !a.alive; }), agents.end());
}

void Brain::mapLevel(const World& world, const std::vector<Vec>& seeds)
{
	map.begin(world, seeds);
	danger.clear(); crowd.clear();
	for (Agent& a : agents) { a.node = a.goal = a.linkFrom = a.linkTo = -1; a.path.clear(); a.step = 0; }
	for (Player& p : players) { p.node = -1; p.toMe.clear(); p.traffic.clear(); p.visible.clear(); p.visCursor = 0; }
}

void Brain::onDamaged(int id, double part, int playerId)
{
	Agent* a = agent(id);
	if (!a) return;
	a->hurt += part;
	if (a->role == Role::Ambush) { a->sprung = true; a->role = Role::Press; a->goal = -1; }
	if (isRanged(a->in.kind) && a->act == Act::None) a->goalUntil = std::min(a->goalUntil, now + 0.3);     // found, so move
	const double limit = a->in.kind == Kind::Gnawling ? 0.5 : a->in.kind == Kind::Tyrant ? 0.2 : 0.3;
	if (a->hurt > limit && now > a->cool[size_t(Act::Stagger)] && a->act != Act::Traverse)
	{
		a->hurt = 0; a->token = false;
		start(*a, Act::Stagger, a->in.pos);
	}
	if (playerId >= 0 && a->target != playerId && player(playerId) && a->act == Act::None && rnd(0, 1) < 0.15) { a->target = playerId; a->goal = -1; }
}

void Brain::onDied(int id, const Vec& pos)
{
	const int n = map.ready() && danger.size() == map.nodes.size() ? map.nearest(pos) : -1;
	if (n >= 0) { danger[n] += 1; for (const Link& l : map.nodes[n].links) danger[l.to] += 0.6f; }
	if (Agent* a = agent(id)) a->alive = false;
}

void Brain::onBlocked(int id)
{
	Agent* a = agent(id);
	if (a && a->act == Act::Charge) { a->token = false; start(*a, Act::Stagger, a->in.pos); }     // a missed charge into a wall is an opening
}

void Brain::onTraversed(int id)
{
	Agent* a = agent(id);
	if (a && a->act == Act::Traverse) { a->actTime = std::max(a->actTime, actData(a->in.kind, Act::Traverse).windup + actData(a->in.kind, Act::Traverse).active); }
}
}
