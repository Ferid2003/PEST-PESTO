// What the pens, trees, vines and forage spots of FarmValley bring in per game day, when somebody looks after them a few times a day.
// Rules and numbers are the game's own. Output: item, amount per day.
#include "../../Unreal/Source/PestPesto/Farm/AnimalRules.h"
#include "../farm_sim/crops.h"
#include <cstdio>
#include <cstdlib>
#include <random>

int main(int argc, char** argv)
{
	if (argc < 6) { printf("Use run.py\n"); return 1; }
	const auto crops = loadCrops(argv[1]);
	const int day = atoi(argv[2]), night = atoi(argv[3]), visits = atoi(argv[4]), days = 40;
	const auto visit = [&](int t) { const int s = t % day, gap = (day - night) / visits; return s < day - night && s % gap == gap / 2; };
	std::mt19937 g(1); std::uniform_real_distribution<float> u(0, 1);
	const auto roll = [&] { return u(g); };
	double meals = 0;
	for (int i = 5; i < argc; ++i)
	{
		const auto row = split(argv[i]);                                // Pen,seconds,item,count,item,count  or  crop,number of places
		if (row[0] == "Pen")
		{
			AnimalRules::FPen p; int rounds = 0;
			const float every = std::stof(row[1]);
			for (int t = 0; t < day * days; ++t)
			{
				if (t % day == day - night) AnimalRules::Away(p, every, float(night), {});
				if (t % day >= day - night) continue;
				AnimalRules::Tick(p, every, 1.f, {});
				if (!visit(t)) continue;
				rounds += p.Ready; p.Ready = 0;
				meals += AnimalRules::Feed(p, false);
				AnimalRules::Pet(p);
			}
			for (size_t k = 2; k + 1 < row.size(); k += 2) printf("%s\t%.1f\n", row[k].c_str(), std::stod(row[k + 1]) * rounds / days);
			continue;
		}
		const Crop& c = crops.at(row[0]);
		double got = 0;
		for (int place = 0; place < std::stoi(row[1]); ++place)
		{
			FarmRules::FPlot p; FarmRules::PlaceTree(p);
			for (int t = 0; t < day * days; ++t)
			{
				if (t % day < day - night || p.Stage < FarmRules::Ripe) FarmRules::Tick(p, &c, 1.f, {}, roll);
				if (!visit(t)) continue;
				p.bWeeds = p.bPest = false;
				if (p.Stage == FarmRules::Ripe) got += FarmRules::Harvest(p, c, {}).Count;
				FarmRules::DoJob(p, c);
				FarmRules::Water(p);
			}
		}
		printf("%s\t%.1f\n", row[0].c_str(), got / days);
	}
	printf("Meals\t%.1f\n", meals / days);
}
