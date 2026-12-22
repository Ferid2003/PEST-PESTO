// The brain's own map of an arena. It floods outward from the spawn points, so any level works
// without hand-placed markers: it finds floors on every storey, ramps, drops and climbable ledges.
#pragma once
#include "Combat/TacticsTypes.h"
#include <functional>
#include <unordered_map>

namespace pest
{
enum class LinkType : uint8_t { Walk, Drop, Climb };

struct Link
{
	int to;
	float cost;
	LinkType type;
};

struct Node
{
	Vec pos;
	float room = 0;              // biggest body radius that fits here
	uint8_t cover = 0;           // bit per 45 degree direction with a wall within 1.6 m at chest height
	std::vector<Link> links;
};

class Map
{
public:
	static constexpr double Step = 125;          // node spacing
	static constexpr double StepUp = 45;         // the tallest kerb a body walks over
	static constexpr size_t MaxNodes = 8000;     // stops the flood if a level leaks into open country

	void begin(const World& world, const std::vector<Vec>& seeds);
	// Does up to `budget` nodes of work. Returns true when the map is finished.
	bool build(int budget);
	bool ready() const { return done; }

	int nearest(const Vec& p, double maxDist = 400) const;
	// Can a body walk the straight line? Follows ramps and refuses ledges.
	bool walkLine(const Vec& a, const Vec& b, double radius, double height) const;
	bool usable(const Link& l, int to, const struct KindData& k, double rise) const;

	using NodeCost = std::function<double(int)>;
	// Cheapest route for this kind of body. Extra cost per node steers it round danger and crowds.
	bool route(int from, int to, const KindData& k, const NodeCost& extra, std::vector<int>& out) const;
	// Walking distance from one node to all others, ignoring extra costs. Unreachable = infinity.
	// `towards` measures the way to the start instead of away from it.
	void distances(int from, const KindData& k, std::vector<float>& out, bool towards) const;

	const World* world = nullptr;
	std::vector<Node> nodes;

private:
	int addNode(const Vec& p);
	void expand(int n);
	void finishNode(int n);
	static int64_t key(int i, int j) { return (int64_t(i) << 32) ^ uint32_t(j); }
	std::unordered_map<int64_t, std::vector<int>> grid;
	std::vector<std::vector<Link>> reverse;
	Vec origin;
	size_t next = 0, finished = 0;
	bool done = false;
};
}
