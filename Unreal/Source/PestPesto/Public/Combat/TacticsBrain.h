// The squad brain. One per arena, on the server. It watches the players, predicts where they are going,
// gives every enemy a job, decides who may attack now, and steers each body there.
#pragma once
#include "Combat/TacticsMap.h"
#include <random>

namespace pest
{
struct Tuning
{
	double reaction = 0.35;          // s, how late the squad sees what a player does
	double leadSkill = 0.9;          // 0 aims at where you are, 1 where you will be
	double aimError = 55;            // cm of spread in every prediction
	double meleeTokens = 2;          // melee attackers at once, per standing player
	double rangedTokens = 2;
	double heavyTokens = 1;
	double tokenGap = 0.55;          // s between two attacks starting on the same player
	double mercyHealth = 0.3;        // below this a player gets fewer attackers
	double ambushShare = 0.15;       // part of the Gnawlings that may hide
};

class Brain
{
public:
	explicit Brain(uint32_t seed = 1) : rng(seed) {}

	Map map;
	Tuning tuning;

	// Call at about 10 to 20 Hz. `out` lines up with `agents`.
	void update(double dt, const std::vector<PlayerIn>& players, const std::vector<AgentIn>& agents, std::vector<AgentOut>& out);
	// Starts mapping a level again. Everything that points into the old map is dropped.
	void mapLevel(const World& world, const std::vector<Vec>& seeds);
	void onDamaged(int agentId, double part, int playerId);
	void onDied(int agentId, const Vec& pos);
	// The body hit a wall during a charge, or finished a ledge.
	void onBlocked(int agentId);
	void onTraversed(int agentId);

	// Where the squad thinks a player will be `t` seconds from now.
	Vec predict(int playerId, double t) const;

private:
	struct Sample { double t; Vec pos, vel, aim; };
	struct Player
	{
		PlayerIn in;
		std::vector<Sample> track;           // about two seconds, newest last
		Vec known, knownVel, knownAim{1, 0, 0};
		double turn = 0;                     // rad/s, how a circling player curves
		double lastSeen = 0;
		double nextToken = 0;
		int node = -1;
		bool alive = false;
		std::vector<float> toMe;             // walking distance from every node to the player, for small bodies
		std::vector<float> traffic;          // where this player keeps running
		std::vector<float> visible;          // time a node was last known to be in this player's sight, -1 if hidden
		size_t visCursor = 0;
	};
	struct Agent
	{
		AgentIn in;
		bool alive = false;
		Role role = Role::Press;
		int target = -1;
		int node = -1, goal = -1;
		std::vector<int> path;
		size_t step = 0;
		double repath = 0, goalUntil = 0, roleUntil = 0;
		double slot = 0;                     // bearing round the target
		bool token = false;
		double tokenUntil = 0;
		Act act = Act::None;
		uint32_t serial = 0;
		double actTime = 0, actRate = 1;
		bool hit = false;
		Vec actFrom, actTo;
		int linkFrom = -1, linkTo = -1;
		double cool[size_t(Act::Count)] = {};
		double dodgeUntil = 0, nextDodge = 0, dodgeSide = 1;
		int shots = 0;
		double hurt = 0, waitSince = 0, side = 1, stuck = 0;
		bool sprung = false;
		Vec lastPos;
	};

	double now = 0, nextRoles = 0;
	std::mt19937 rng;
	std::vector<Player> players;
	std::vector<Agent> agents;
	std::vector<float> danger;               // where enemies keep dying
	std::vector<uint8_t> crowd;              // how many routes use a node
	size_t thinkCursor = 0;

	double rnd(double lo, double hi) { return std::uniform_real_distribution<double>(lo, hi)(rng); }
	Player* player(int id);
	const Player* player(int id) const;
	Agent* agent(int id);
	void sense(double dt);
	void assignRoles();
	void giveTokens();
	void pickGoal(Agent& a);
	void repath(Agent& a);
	void steer(Agent& a, double dt, AgentOut& o);
	void attack(Agent& a, AgentOut& o);
	void start(Agent& a, Act act, const Vec& to);
	bool hidden(const Player& p, int node) const { return p.visible[node] < 0; }
	bool sees(const Agent& a, const Player& p) const;
	Vec predict(const Player& p, double t) const;
	// Where to aim something that leaves after `delay`. A fixed flight time wins over a speed.
	Vec lead(const Agent& a, const Player& p, double speed, double delay, double flight = 0);
	double score(const Agent& a, const Player& p, int node, const std::vector<float>& reach, const Vec& ahead);
};
}
