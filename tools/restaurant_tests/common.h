#pragma once

#include "PrSim.h"

#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <map>
#include <sstream>

struct TestHost : pr::Host
{
	int reputation = 0;
	std::map<std::string, int> seen;
	std::map<std::string, float> total;
	std::map<std::string, float> mult, add;
	std::map<std::string, bool> flags;
	pr::GameEvent snack;

	float Mult(const char* Stat, int) const override { const auto It = mult.find(Stat); return It == mult.end() ? 1.f : It->second; }
	float Add(const char* Stat, int) const override { const auto It = add.find(Stat); return It == add.end() ? 0.f : It->second; }
	bool Flag(const char* Id, int) const override { const auto It = flags.find(Id); return It != flags.end() && It->second; }
	int Reputation() const override { return reputation; }
	void OnEvent(const pr::GameEvent& Event) override
	{
		++seen[Event.id];
		total[Event.id] += Event.value;
		if (Event.id == "Restaurant.Snack") { snack = Event; }
		if (Event.id == "Restaurant.Reputation") { reputation = std::max(0, reputation + static_cast<int>(Event.value)); }
	}
};

inline pr::Data LoadData(const char* Path)
{
	std::ifstream File(Path);
	std::stringstream Text;
	Text << File.rdbuf();
	pr::Data Out;
	std::string Error;
	if (!Out.Load(Text.str(), Error)) { std::printf("Data error: %s\n", Error.c_str()); std::exit(1); }
	return Out;
}
