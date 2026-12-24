// What a farm of a given size brings in per game day, when the same people also run the restaurant and the arena.
// Farm rules and crop table are the game's own. Output: one line per setup, then harvest per plot and day by crop.
#include "../farm_sim/bots.h"
#include <cstdio>
#include <cstdlib>

int main(int argc, char** argv)
{
	if (argc < 9) { printf("Use run.py\n"); return 1; }
	const auto crops = loadCrops(argv[1]);
	const int plots = atoi(argv[2]), players = atoi(argv[3]);
	const bool sprinklers = atoi(argv[4]) != 0;
	const int morning = atoi(argv[5]), service = atoi(argv[6]), evening = atoi(argv[7]), night = atoi(argv[8]);
	const double pace = atof(argv[9]), share = atof(argv[10]);      // share: farmers during service, 0.4 = one player 40% of the time
	const int day = morning + service + evening + night, days = 8;
	const auto here = [&](int t, int bot)
	{
		const int s = t % day;
		if (s < morning || (s >= morning + service && s < day - night)) return true;
		if (s >= day - night) return false;
		const double mine = share - bot;                           // whole farmers first, then one who comes and goes
		return mine >= 1 || (mine > 0 && s % 120 < 120 * mine);
	};
	const auto away = [&](int t) { return t % day >= day - night; };
	Result sum; const int N = 12;
	for (int i = 0; i < N; ++i)
	{
		const Result r = run(crops, plots, players, Full, sprinklers, i + 1, day * days, pace, here, away);
		sum.food += r.food * day / 60 / N; sum.busy += r.busy / N;
		for (int k = 0; k < 3; ++k) sum.grade[k] += r.grade[k] / N;
		sum.harvests += r.harvests; sum.chores += r.chores;
		for (const auto& c : r.crop) sum.crop[c.first] += c.second;
		for (const auto& c : r.plotTime) sum.plotTime[c.first] += c.second;
	}
	printf("day\t%.1f\t%.2f\t%.2f\t%.2f\t%.1f\t%.1f\n", sum.food, sum.grade[0], sum.grade[1], sum.grade[2], double(sum.harvests) / N / days / players, double(sum.chores) / N / days / players);
	for (const auto& c : sum.crop) printf("%s\t%.2f\n", c.first.c_str(), c.second / (sum.plotTime[c.first] / day));
}
