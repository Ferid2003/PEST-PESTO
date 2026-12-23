#include "Combat/TacticsMap.h"
#include <algorithm>
#include <limits>
#include <queue>

namespace pest
{
static const int Dirs[8][2] = {{1, 0}, {1, 1}, {0, 1}, {-1, 1}, {-1, 0}, {-1, -1}, {0, -1}, {1, -1}};
static constexpr double SmallRadius = 38, SmallHeight = 100, DeepestDrop = 650;

void Map::begin(const World& w, const std::vector<Vec>& seeds)
{
	world = &w;
	nodes.clear(); grid.clear(); reverse.clear();
	next = finished = 0;
	done = false;
	origin = seeds.empty() ? Vec{} : seeds[0];
	for (const Vec& s : seeds)
	{
		// Seeds snap to the shared grid, so floods from different spawns join up.
		const double gx = std::round((s.x - origin.x) / Step) * Step + origin.x, gy = std::round((s.y - origin.y) / Step) * Step + origin.y;
		static const int Near[5][2] = {{0, 0}, {1, 0}, {0, 1}, {-1, 0}, {0, -1}};
		for (const auto& d : Near)
		{
			Vec f;
			if (world->floorAt({gx + d[0] * Step, gy + d[1] * Step, s.z}, 60, 200, f) && world->fits(f, SmallRadius, SmallHeight)) { addNode(f); break; }
		}
	}
}

int Map::addNode(const Vec& p)
{
	const int i = int(std::lround((p.x - origin.x) / Step)), j = int(std::lround((p.y - origin.y) / Step));
	auto& column = grid[key(i, j)];
	for (int n : column) if (std::abs(nodes[n].pos.z - p.z) < 60) return n;
	nodes.push_back({});
	nodes.back().pos = p;
	column.push_back(int(nodes.size()) - 1);
	return column.back();
}

bool Map::build(int budget)
{
	while (!done && budget-- > 0)
	{
		if (next < nodes.size() && nodes.size() < MaxNodes) expand(int(next++));
		else if (finished < nodes.size()) finishNode(int(finished++));
		else
		{
			reverse.assign(nodes.size(), {});
			for (int n = 0; n < int(nodes.size()); ++n) for (const Link& l : nodes[n].links) reverse[l.to].push_back({n, l.cost, l.type});
			done = true;
		}
	}
	return done;
}

void Map::expand(int n)
{
	const Vec from = nodes[n].pos;
	for (const auto& d : Dirs)
	{
		const Vec flat{from.x + d[0] * Step, from.y + d[1] * Step, from.z};
		Vec floor;
		// 1. A level step or a ramp. The probe starts high enough for a 40 degree slope.
		if (world->floorAt(flat, 130, 130, floor) && world->fits(floor, SmallRadius, SmallHeight) && walkLine(from, floor, SmallRadius, SmallHeight))
		{
			const int to = addNode(floor);
			if (to != n) nodes[n].links.push_back({to, float(dist(from, floor)), LinkType::Walk});
			continue;
		}
		// 2. A ledge: nothing in the way at body height, and a floor further down. Straight directions only.
		if (d[0] && d[1]) continue;
		const Vec chest{0, 0, 70};
		if (!world->passable(from + chest, flat + chest) || !world->floorAt(flat, 40, DeepestDrop, floor)) continue;
		const double fall = from.z - floor.z;
		if (fall < 100 || !world->fits(floor, SmallRadius, SmallHeight)) continue;
		const int to = addNode(floor);
		nodes[n].links.push_back({to, float(Step + fall * 0.4), LinkType::Drop});
		nodes[to].links.push_back({n, float(Step + fall * 1.6), LinkType::Climb});
	}
}

void Map::finishNode(int n)
{
	Node& node = nodes[n];
	node.room = float(SmallRadius);
	for (double r : {60.0, 85.0, 120.0})
	{
		if (!world->fits(node.pos, r, r < 100 ? 200 : 300)) break;
		node.room = float(r);
	}
	const Vec chest = node.pos + Vec{0, 0, 100};
	for (int d = 0; d < 8; ++d)
	{
		const Vec dir = Vec{double(Dirs[d][0]), double(Dirs[d][1]), 0}.unit();
		if (!world->clear(chest, chest + dir * 160)) node.cover |= uint8_t(1 << d);
	}
}

bool Map::walkLine(const Vec& a, const Vec& b, double radius, double height) const
{
	const int steps = std::max(1, int(std::ceil(dist2d(a, b) / 40)));
	Vec at = a;
	for (int s = 1; s <= steps; ++s)
	{
		Vec p = a + (b - a) * (double(s) / steps), floor;
		p.z = at.z;
		if (!world->floorAt(p, StepUp, StepUp, floor) || !world->fits(floor, radius, height)) return false;
		at = floor;
	}
	return std::abs(at.z - b.z) < StepUp;
}

int Map::nearest(const Vec& p, double maxDist) const
{
	const int ci = int(std::lround((p.x - origin.x) / Step)), cj = int(std::lround((p.y - origin.y) / Step));
	int best = -1;
	double bestD = maxDist;
	for (int ring = 0; ring <= int(maxDist / Step) + 1; ++ring)
	{
		for (int i = -ring; i <= ring; ++i) for (int j = -ring; j <= ring; ++j)
		{
			if (std::max(std::abs(i), std::abs(j)) != ring) continue;
			const auto it = grid.find(key(ci + i, cj + j));
			if (it == grid.end()) continue;
			for (int n : it->second)
			{
				// Height counts double, so a player on a rampart maps to the rampart and not the yard below.
				const Vec d = nodes[n].pos - p;
				const double c = std::hypot(d.len2d(), d.z * 2);
				if (c < bestD) { bestD = c; best = n; }
			}
		}
		if (best >= 0 && ring * Step > bestD) break;
	}
	return best;
}

bool Map::usable(const Link& l, int to, const KindData& k, double rise) const
{
	if (nodes[to].room + 1 < k.radius) return false;
	if (l.type == LinkType::Drop) return -rise <= k.maxDrop;
	if (l.type == LinkType::Climb) return rise <= k.maxClimb;
	return true;
}

using Entry = std::pair<double, int>;
using Heap = std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>>;

bool Map::route(int from, int to, const KindData& k, const NodeCost& extra, std::vector<int>& out) const
{
	out.clear();
	if (from < 0 || to < 0) return false;
	const double inf = std::numeric_limits<double>::infinity();
	std::vector<double> cost(nodes.size(), inf);
	std::vector<int> prev(nodes.size(), -1);
	Heap open;
	cost[from] = 0;
	open.push({0, from});
	while (!open.empty())
	{
		const auto [f, n] = open.top(); open.pop();
		if (n == to) break;
		if (f > cost[n] + dist(nodes[n].pos, nodes[to].pos) + 1e-6) continue;
		for (const Link& l : nodes[n].links)
		{
			if (!usable(l, l.to, k, nodes[l.to].pos.z - nodes[n].pos.z)) continue;
			const double c = cost[n] + l.cost + (extra ? extra(l.to) : 0);
			if (c < cost[l.to]) { cost[l.to] = c; prev[l.to] = n; open.push({c + dist(nodes[l.to].pos, nodes[to].pos), l.to}); }
		}
	}
	if (from != to && prev[to] < 0) return false;
	for (int n = to; n >= 0; n = prev[n]) out.push_back(n);
	std::reverse(out.begin(), out.end());
	return true;
}

void Map::distances(int from, const KindData& k, std::vector<float>& out, bool towards) const
{
	out.assign(nodes.size(), std::numeric_limits<float>::infinity());
	if (from < 0) return;
	Heap open;
	out[from] = 0;
	open.push({0, from});
	while (!open.empty())
	{
		const auto [c, n] = open.top(); open.pop();
		if (c > out[n] + 1e-3) continue;
		for (const Link& l : towards ? reverse[n] : nodes[n].links)
		{
			const int src = towards ? l.to : n, dst = towards ? n : l.to;
			if (!usable(l, dst, k, nodes[dst].pos.z - nodes[src].pos.z)) continue;
			const float d = float(c + l.cost);
			if (d < out[l.to]) { out[l.to] = d; open.push({d, l.to}); }
		}
	}
}
}
