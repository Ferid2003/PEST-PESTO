// Bots play the farm, to compare how busy players are and what care is worth. Run: tools/farm_sim/run.sh
// Read the numbers as a comparison between setups. Whether a whole day's harvest feeds the kitchen: tools/balance.
#include "bots.h"
#include <cstdio>

int main(int, char** argv)
{
	const auto crops = loadCrops(argv[1]);
	const char* names[] = { "plants and leaves", "also waters", "full care" };
	printf("%-44s%6s%10s%8s%7s%8s\n", "setup", "busy", "food/min", "plain", "fine", "superb");
	const int setups[][2] = { {6, 1}, {18, 1}, {18, 2}, {41, 1}, {41, 4} };
	for (auto& s : setups) for (int care = 0; care < 3; ++care) for (int spr = 0; spr <= (care == Full && s[0] > 6); ++spr)
	{
		Result m; const int N = 20;
		for (int i = 0; i < N; ++i)
		{
			const Result r = run(crops, s[0], s[1], Care(care), spr, i + 1);
			m.busy += r.busy / N; m.food += r.food / N; for (int k = 0; k < 3; ++k) m.grade[k] += r.grade[k] / N;
		}
		char label[80]; snprintf(label, sizeof label, "%d plots, %d player%s, %s%s", s[0], s[1], s[1] > 1 ? "s" : "", names[care], spr ? " + sprinklers" : "");
		printf("%-44s%5.0f%%%10.1f%7.0f%%%6.0f%%%7.0f%%\n", label, m.busy * 100, m.food, m.grade[0] * 100, m.grade[1] * 100, m.grade[2] * 100);
	}
}
