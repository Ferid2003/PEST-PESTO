// Shared types of the enemy squad brain. Plain C++17 with no Unreal headers, so the same code
// runs in the game and in the desktop simulator (tools/tactics_sim). Centimetres, seconds, Z up.
#pragma once
#include <cmath>
#include <cstdint>
#include <vector>

namespace pest
{
inline constexpr double Pi = 3.14159265358979323846;

struct Vec
{
	double x = 0, y = 0, z = 0;
	Vec operator+(const Vec& o) const { return {x + o.x, y + o.y, z + o.z}; }
	Vec operator-(const Vec& o) const { return {x - o.x, y - o.y, z - o.z}; }
	Vec operator*(double s) const { return {x * s, y * s, z * s}; }
	double dot(const Vec& o) const { return x * o.x + y * o.y + z * o.z; }
	double len() const { return std::sqrt(dot(*this)); }
	double len2d() const { return std::hypot(x, y); }
	Vec flat() const { return {x, y, 0}; }
	Vec unit() const { const double l = len(); return l > 1e-6 ? *this * (1 / l) : Vec{}; }
	Vec turned(double a) const { const double c = std::cos(a), s = std::sin(a); return {x * c - y * s, x * s + y * c, z}; }
};
inline double dist(const Vec& a, const Vec& b) { return (a - b).len(); }
inline double dist2d(const Vec& a, const Vec& b) { return (a - b).len2d(); }
inline double clamp(double v, double lo, double hi) { return v < lo ? lo : v > hi ? hi : v; }
inline double wrapAngle(double a) { while (a > Pi) a -= 2 * Pi; while (a < -Pi) a += 2 * Pi; return a; }

enum class Kind : uint8_t { Gnawling, Sporemaw, Husk, Tyrant, Count };

// What an enemy is trying to do for the squad.
enum class Role : uint8_t { Press, Flank, CutOff, Ambush, Shoot, Escort, FallBack, Count };

// What its body is doing. Each action has a wind-up the player can read, then a hit moment, then a recovery.
enum class Act : uint8_t { None, Bite, Leap, Spit, Charge, Cleave, Slam, Summon, Traverse, Stagger, Count };

struct ActData
{
	double windup = 0, active = 0, recover = 0, cooldown = 0;
	double minRange = 0, maxRange = 0;
	double damage = 0;
	double speed = 0;        // leap, charge and projectile speed
	double reach = 0;        // hit radius at the end point
};

struct KindData
{
	double radius, height, walk, run, turnRate;      // cm, cm/s, rad/s
	double maxDrop, maxClimb;                        // ledges it may use, cm
	double ringMin, ringMax;                         // distance it keeps while waiting for its turn
	bool dodges;
};

const KindData& kindData(Kind k);
const ActData& actData(Kind k, Act a);
// For loading tuned numbers from a file. Change them only before a fight starts.
KindData& editKind(Kind k);
ActData& editAct(Kind k, Act a);

struct PlayerIn
{
	int id = -1;
	Vec pos;                 // on the floor
	Vec vel;
	Vec aim{1, 0, 0};        // unit view direction
	double health = 1;       // 0..1
	bool downed = false;
	bool grounded = true;
};

struct AgentIn
{
	int id = -1;
	Kind kind = Kind::Gnawling;
	Vec pos;                 // on the floor
	Vec vel;
	double yaw = 0;
	double health = 1;       // 0..1
};

struct AgentOut
{
	int id = -1;
	Role role = Role::Press;
	int target = -1;         // player id
	Vec move;                // wanted velocity, cm/s
	Vec look;                // point to face
	Act act = Act::None;
	uint32_t actSerial = 0;  // changes with every new action
	double actTime = 0;      // seconds since the action started
	double actRate = 1;      // below 1 on a tall ledge, where the climb takes longer
	bool hitNow = false;     // true on the one update where the action lands or fires
	Vec actFrom, actTo;      // leap, charge, traverse and spit end points
	bool token = false;      // allowed to attack now
};

// What the brain needs from the map. The game answers with collision traces, the simulator with boxes.
class World
{
public:
	virtual ~World() = default;
	// Nearest floor from `up` above p down to `down` below it.
	virtual bool floorAt(const Vec& p, double up, double down, Vec& out) const = 0;
	// Is there room for a standing body on this floor point?
	virtual bool fits(const Vec& floor, double radius, double height) const = 0;
	// Nothing solid between two points?
	virtual bool clear(const Vec& a, const Vec& b) const = 0;
	// Could a body pass between them? The same thing, unless the level has barriers that bodies hit and sight does not.
	virtual bool passable(const Vec& a, const Vec& b) const { return clear(a, b); }
};
}
