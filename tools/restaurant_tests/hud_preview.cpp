// Writes the restaurant screens as canvas drawing calls, using the same layout code as the game.
#include "common.h"
#include "PrHud.h"
#include "PrJson.h"

#include <cmath>

using namespace pr;

struct ScriptPainter : Painter
{
	std::string out;
	static std::string Css(Color C)
	{
		char Text[64];
		std::snprintf(Text, sizeof(Text), "\"rgba(%d,%d,%d,%.3f)\"", static_cast<int>(C.r * 255.f + .5f), static_cast<int>(C.g * 255.f + .5f), static_cast<int>(C.b * 255.f + .5f), static_cast<double>(C.a));
		return Text;
	}
	static std::string N(float Value) { char Text[32]; std::snprintf(Text, sizeof(Text), "%.1f", static_cast<double>(Value)); return Text; }
	void Box(float X, float Y, float W, float H, float Radius, Color Fill, Color Edge, float EdgeWidth) override
	{
		out += "B(" + N(X) + "," + N(Y) + "," + N(W) + "," + N(H) + "," + N(Radius) + "," + Css(Fill) + "," + Css(Edge) + "," + N(EdgeWidth) + ");\n";
	}
	void Line(const std::vector<Point>& Points, Color Stroke, float Width) override
	{
		out += "L([";
		for (const Point& Entry : Points) { out += N(Entry.x) + "," + N(Entry.y) + ","; }
		out += "]," + Css(Stroke) + "," + N(Width) + ");\n";
	}
	void Text(float X, float Y, const std::string& Content, float Size, Face Style, Color Fill, Align Side, float Width) override
	{
		out += "T(" + N(X) + "," + N(Y) + "," + Json::Quote(Content) + "," + N(Size) + "," + std::to_string(static_cast<int>(Style)) + "," + Css(Fill) + "," + std::to_string(static_cast<int>(Side)) + "," + N(Width) + ");\n";
	}
};

static HudView Service()
{
	HudView V;
	V.bOpen = true; V.clock = 12.67f; V.day = 4; V.rating = 4.3f; V.streak = 6; V.event = "Harvest supper"; V.eventNote = "Farmers celebrate. Hearty food sells best.";
	V.tickets = {
		{ 14, 2, .82f, false, false, "Tourist couple", { { "Lemonade", "", true, true }, { "Lemonade", "", true, true }, { "Caprese salad", "No oil on mine, please.", false, false }, { "Tomato soup", "", false, false } } },
		{ 15, 1, .46f, false, false, "Signora Bianca", { { "Hot lemon canarino", "", false, true }, { "Tomato soup", "Easy on the salt for me.", false, false } } },
		{ 16, 3, .21f, true, false, "Family with kids", { { "Pizza margherita", "", true, false }, { "Pizza margherita", "Extra basil, please.", false, false }, { "Herb omelette", "", false, false } } } };
	return V;
}

int main(int, char** Args)
{
	const Data D = LoadData(Args[1]);
	const auto Emit = [](const char* Name, const HudView& V, const char* Back)
	{
		ScriptPainter P;
		DrawHud(P, V);
		std::printf("SCREENS.push({name:%s,back:%s,draw(){\n%s}});\n", Json::Quote(Name).c_str(), Json::Quote(Back).c_str(), P.out.c_str());
	};

	{ // Cooking on two pans and an oven
		HudView V = Service();
		V.gauges = {
			{ 700.f, 520.f, "Simmer tomato soup", "Stir", .36f, .57f, .68f, 1, 1, -1.f, 0.f, 0.f, false, false, true },
			{ 860.f, 520.f, "Cook herb omelette", "", .55f, .5f, .71f, 2, 2, -1.f, 0.f, 0.f, false, false, false },
			{ 1240.f, 470.f, "Bake pizza", "", .3f, .56f, .75f, 0, 0, .82f, .73f, .93f, false, false, false } };
		V.promptTitle = "Stove"; V.promptNote = "Simmer tomato soup"; V.keys = { { "E", "Stir" }, { "Wheel", "Change heat" }, { "R", "Start another pan" } };
		V.hands = { "Caprese salad", "Tomato soup" };
		Emit("1_stove", V, "kitchen");
	}
	{ // Recipe list
		HudView V = Service();
		V.panel = HudPanel::Recipes; V.panelTitle = "Cutting board"; V.panelNote = "Prep goes into the tubs and keeps until tomorrow.";
		V.recipes = { { "Slice tomatoes", "1 Tomato", "", 2, true, 3, true }, { "Chop tomatoes", "2 Tomato", "", 4, true, 0, true }, { "Chop soffritto", "1 Onion, 1 Carrot", "", 4, true, 5, false },
			{ "Chop garden vegetables", "1 Cabbage, 1 Carrot", "", 4, true, 0, false }, { "Wash and tear salad", "needs Lettuce", "", 3, false, 0, false }, { "Dice pumpkin", "1 Pumpkin", "", 4, true, 0, false } };
		V.selected = 1; V.keys = { { "Wheel", "Choose" }, { "E", "Start" }, { "Esc", "Close" } };
		Emit("2_recipes", V, "kitchen");
	}
	{ // Chopping
		HudView V = Service();
		SkillGame Game;
		Game.StartOp(D, D.Op("MakeSoffritto"), 1.f, false);
		for (int I = 0; I < 220; ++I) { Game.Tick(.01f); if (Game.phase >= static_cast<float>(Game.done) * Game.beat + .02f * static_cast<float>(Game.done % 4)) { Game.Press(); } }
		V.game = &Game; V.keys = { { "Click", "Cut" }, { "Right click", "Walk away" } };
		Emit("3_chop", V, "kitchen");
	}
	{ // Mortar
		HudView V = Service();
		SkillGame Game;
		Game.StartOp(D, D.Op("GrindPesto"), 1.f, false);
		for (int I = 0; I < 200; ++I) { Game.Tick(.016f); const float A = static_cast<float>(I) * .016f * 6.2832f * 1.25f; Game.Move(std::cos(A), std::sin(A), .016f); }
		V.game = &Game; V.keys = { { "Mouse", "Circle" }, { "Right click", "Walk away" } };
		Emit("4_mortar", V, "kitchen");
	}
	{ // Plating
		HudView V = Service();
		SkillGame Game;
		Game.StartPlating(D, D.Dish("Caprese"), 1.f, false);
		for (int I = 0; I < 160; ++I) { Game.Tick(.016f); if (I == 60 || I == 110) { Game.Press(); } }
		Game.Press(); Game.AddSalt(); Game.AddGarnish(); Game.AddGarnish();
		V.game = &Game;
		V.keys = { { "Click", "Place" }, { "E", "Send to the pass" } };
		Emit("5_plating", V, "kitchen");
	}
	{ // Pouring
		HudView V = Service();
		SkillGame Game;
		Game.StartDrink(D, D.Drink("Lemonade"), 1.f, false);
		Game.Press();
		for (int I = 0; I < 170; ++I) { Game.Tick(.016f); }
		V.game = &Game; V.keys = { { "Hold click", "Pour" }, { "Right click", "Walk away" } };
		Emit("6_pour", V, "kitchen");
	}
	{ // Kneading
		HudView V = Service();
		SkillGame Game;
		Game.StartOp(D, D.Op("PastaDough"), 1.f, false);
		for (int I = 0; I < 225; ++I) { Game.Tick(.01f); if (Game.phase >= static_cast<float>(Game.done) * Game.beat) { Game.Press(); } }
		V.game = &Game; V.keys = { { "Click", "Press" }, { "Right click", "Walk away" } };
		Emit("11_knead", V, "kitchen");
	}
	{ // Coffee
		HudView V = Service();
		SkillGame Game;
		Game.StartDrink(D, D.Drink("GrainCoffee"), 1.f, false);
		while (Game.level < Game.target * .8f) { Game.Tick(.016f); }
		V.game = &Game; V.keys = { { "Click", "Stop now" }, { "Right click", "Walk away" } };
		Emit("12_coffee", V, "kitchen");
	}
	{ // Dining room with an order being taken
		HudView V = Service();
		V.bubbles = { { 420.f, 420.f, 1.f, .7f, BubbleKind::Wait, "", false, 2 }, { 760.f, 380.f, 1.f, .9f, BubbleKind::Order, "", false, -1 }, { 960.f, 450.f, .8f, .25f, BubbleKind::Bill, "", false, -1 }, { 560.f, 560.f, 1.f, 1.f, BubbleKind::Eat, "That sounds perfect!", false, -1 } };
		V.panel = HudPanel::Order; V.orderTable = 4; V.orderGuest = "Valley farmer";
		V.orderLines = { { "Minestrone", "Can I have more cheese on that?", false, false }, { "Well water", "", false, true } };
		V.options = { "Tomato soup (today's special)", "Caprese salad", "Bruschetta" };
		V.keys = { { "1-3", "Suggest" }, { "Esc", "Step away" } };
		Emit("7_order", V, "dining");
	}
	{ // Card terminal
		HudView V = Service();
		V.panel = HudPanel::Terminal; V.receipt = { { "Caprese salad", 15 }, { "Tomato soup", 14 }, { "Lemonade", 7 }, { "Lemonade", 7 } }; V.bill = 43; V.typed = "4";
		V.keys = { { "0-9", "Type the total" }, { "Enter", "OK" }, { "Esc", "Cancel" } };
		Emit("8_terminal", V, "dining");
	}
	{ // Menu board, from real stock
		TestHost H;
		H.reputation = 620;
		Sim S(D, H, 4);
		for (const char* Id : { "Tomato", "Onion", "Garlic", "Basil", "Carrot", "Lemon", "OliveOil", "Flour" }) { S.Deposit(D.Item(Id), 1, 9); }
		S.Deposit(D.Item("Egg"), 1, 6); S.Deposit(D.Item("CowMilk"), 1, 4);
		std::string Why;
		for (const char* Id : { "TomatoSoup", "Caprese", "PizzaMargherita", "Omelette", "Lemonade", "WellWater" }) { S.SetOnMenu(D.Item(Id), true, Why); }
		S.SetSpecial(D.Dish("PizzaMargherita"));
		S.masteryXp[static_cast<size_t>(D.Dish("TomatoSoup"))] = 30;
		HudView V;
		V.day = 4; V.event = "Harvest supper"; V.eventNote = "Farmers celebrate. Hearty food sells best.";
		for (size_t I = 0; I < D.dishes.size() && I < 13; ++I)
		{
			const DishDef& Def = D.dishes[I];
			HudMenuRow Row;
			Row.name = Def.name; Row.italian = Def.italian; Row.price = S.Price(Def.item); Row.portions = S.Available(Def.item); Row.mastery = S.MasteryLevel(static_cast<int>(I));
			Row.bLocked = !S.IsUnlocked(Def.item); Row.unlockAt = static_cast<int>(D.cfg.reputationTiers[static_cast<size_t>(Def.tier - 1)]); Row.bSpecial = S.special == static_cast<int>(I);
			for (const int Item : S.menu) { Row.bOn = Row.bOn || Item == Def.item; }
			V.dishes.push_back(Row);
		}
		for (size_t I = 0; I < D.drinks.size() && I < 9; ++I)
		{
			const DrinkDef& Def = D.drinks[I];
			HudMenuRow Row;
			Row.name = Def.name; Row.italian = Def.italian; Row.price = S.Price(Def.item); Row.portions = S.Available(Def.item);
			Row.bLocked = !S.IsUnlocked(Def.item); Row.unlockAt = static_cast<int>(D.cfg.reputationTiers[static_cast<size_t>(Def.tier - 1)]);
			for (const int Item : S.drinkMenu) { Row.bOn = Row.bOn || Item == Def.item; }
			V.drinks.push_back(Row);
		}
		V.panel = HudPanel::Menu; V.selected = 2;
		V.keys = { { "W S", "Choose" }, { "A D", "Column" }, { "E", "On or off" }, { "F", "Make it the special" }, { "Esc", "Close" } };
		Emit("9_menu", V, "dining");
	}
	{ // Report
		HudView V;
		V.day = 5; V.event = "Quiet day"; V.eventNote = "An ordinary day in the valley.";
		V.panel = HudPanel::Report; V.report.day = 4; V.report.guests = 23; V.report.lost = 2; V.report.earned = 468; V.report.tips = 52.f; V.report.starSum = 97.f; V.report.perfect = 6; V.report.bestStreak = 7; V.report.reputation = 61; V.report.compost = 5;
		V.report.tomorrow = "Heatwave. Cold drinks and light plates."; V.bestDish = "Tomato soup";
		V.report.reviews = { "5|Signora Bianca|Wonderful. We'll be back.", "4|Valley farmer|A good meal.", "1|Lunch-break worker|Nobody even said hello.", "3|Tourist couple|They forgot what I asked for.", "5|Rosa and Pip|Wonderful. We'll be back.", "4|Tourist couple|A good meal." };
		V.keys = { { "E", "Good night" } };
		Emit("10_report", V, "dining");
	}
	return 0;
}
