// Reads the game's own crop table, so tests and simulation always use the real data.
#pragma once
#include "../../Unreal/Source/PestPesto/Farm/FarmRules.h"
#include <fstream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

struct Crop : FarmRules::FCrop { std::string name, family, job, harvest; std::set<std::string> companions; };

inline std::vector<std::string> split(const std::string& line)
{
	std::vector<std::string> out(1);
	bool quoted = false;
	for (char c : line)
		if (c == '"') quoted = !quoted;
		else if (c == ',' && !quoted) out.emplace_back();
		else if (c != '\r') out.back() += c;
	return out;
}

inline std::map<std::string, Crop> loadCrops(const std::string& path)
{
	std::ifstream f(path);
	if (!f) throw std::runtime_error("cannot open " + path);
	std::string line;
	std::getline(f, line);
	const auto head = split(line);
	std::map<std::string, Crop> crops;
	while (std::getline(f, line))
	{
		const auto cells = split(line);
		if (cells.size() != head.size()) throw std::runtime_error("bad row: " + line);
		std::map<std::string, std::string> r;
		for (size_t i = 0; i < head.size(); ++i) r[head[i]] = cells[i];
		Crop c;
		c.name = r.at("Name"); c.family = r.at("Family"); c.job = r.at("Job"); c.harvest = r.at("Harvest");
		c.Grow = std::stof(r.at("GrowSeconds")); c.Regrow = std::stof(r.at("RegrowSeconds"));
		c.Pickings = std::stoi(r.at("Pickings")); c.Yield = std::stoi(r.at("Yield")); c.Thirst = std::stof(r.at("Thirst"));
		c.bHasJob = c.job != "None"; c.bJobClearsPest = c.job == "Check"; c.JobStage = std::stoi(r.at("JobStage"));
		c.PestChance = std::stof(r.at("PestChance")); c.bTree = r.at("bTree") == "True"; c.bWild = r.at("bWild") == "True";
		std::string word;
		for (char ch : r.at("Companions") + ",")
			if (isalpha(ch)) word += ch;
			else if (!word.empty()) { c.companions.insert(word); word.clear(); }
		crops[c.name] = c;
	}
	return crops;
}
