// Plays service days with scripted cooks to check pacing. Extra arguments such as Dining.GuestRate=1.5 show what an upgrade or consumable is worth.
#include "bots.h"

#include <cctype>

struct Setup { int tier; std::vector<const char*> menu, drinks; int tables; };

int main(int Count, char** Args)
{
	const Data D = LoadData(Args[1]);
	const std::vector<Setup> Setups = {
		{ 1, { "TomatoSoup", "Caprese", "Omelette", "Bruschetta" }, { "WellWater", "Lemonade" }, 2 },
		{ 2, { "PizzaMargherita", "PestoSpaghetti", "TomatoSoup", "GnocchiPomodoro", "Caprese" }, { "Lemonade", "HoneyMilk", "GrainCoffee" }, 6 },
		{ 3, { "MushroomRisotto", "Parmigiana", "PizzaMargherita", "PumpkinSoup", "Tiramisu", "LemonTart" }, { "BasilSpritz", "Cappuccino", "Lemonade" }, 12 } };
	std::printf("tier players skill | guests lost  stars  income  tips  rep  burnt streak | averages over 6 days\n");
	for (const Setup& Case : Setups)
	{
		if (Count > 2 && std::isdigit(static_cast<unsigned char>(Args[2][0])) && std::atoi(Args[2]) != Case.tier) { continue; }
		for (int Players = 1; Players <= 4; ++Players)
		{
			for (const float Skill : { 50.f, 75.f, 92.f })
			{
				float Guests = 0, Lost = 0, Stars = 0, Income = 0, Tips = 0, Rep = 0, Burnt = 0, Streak = 0;
				const int Days = 6;
				for (int Seed = 1; Seed <= Days; ++Seed)
				{
					TestHost H;
					H.reputation = static_cast<int>(D.cfg.reputationTiers[static_cast<size_t>(Case.tier - 1)]) + 100;
					for (int Arg = 2; Arg < Count; ++Arg) { const std::string Text = Args[Arg]; const size_t At = Text.find('='); if (At != std::string::npos) { H.mult[Text.substr(0, At)] = static_cast<float>(std::atof(Text.c_str() + At + 1)); } }
					Sim S(D, H, static_cast<uint32_t>(Seed * 7919));
					Bots Crew(S, Players, Skill, Case.tier > 1 ? 2 : 1);
					S.SetPlayers(Players);
					for (int T = 0; T < Case.tables; ++T) { S.AddTable(4); }
					for (size_t Index = 0; Index < D.items.size(); ++Index) { if (D.items[Index].kind == ItemKind::Ingredient) { S.Deposit(static_cast<int>(Index), 1, 90); } }
					std::string Why;
					for (const char* Id : Case.menu) { S.SetOnMenu(D.Item(Id), true, Why); }
					for (const char* Id : Case.drinks) { S.SetOnMenu(D.Item(Id), true, Why); }
					Crew.Prep(4);
					if (!S.Open(Why)) { std::printf("can't open: %s\n", Why.c_str()); return 1; }
					for (int T = 0; T < 40000 && !S.IsServiceOver(); ++T) { Crew.Step(.1f); }
					if (!S.EndDay()) { std::printf("day never ended (seed %d)\n", Seed); return 1; }
					const Report& R = S.lastReport;
					Guests += R.guests; Lost += R.lost; Stars += R.Stars(); Income += R.earned; Tips += R.tips; Rep += R.reputation; Burnt += R.burnt; Streak += R.bestStreak;
				}
				std::printf("%4d %7d %5.0f | %6.1f %4.1f  %5.2f  %6.0f %5.0f %4.0f  %5.1f %6.1f\n", Case.tier, Players, Skill, Guests / Days, Lost / Days, Stars / Days, Income / Days, Tips / Days, Rep / Days, Burnt / Days, Streak / Days);
			}
		}
	}
	return 0;
}
