// Writes the restaurant screens as canvas drawing calls. A staged service goes through the same rules, packets, prompts
// and layout code as the game, so a picture can only show what a player can really get.
#include "common.h"
#include "PrChef.h"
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

/** Fixed places on the screen for everything that floats in the room. */
struct Stage : Eyes
{
	std::map<std::pair<int, int>, Point> pans;
	std::map<int, Point> guests;
	std::vector<Point> plates;
	bool Pan(int Station, int Slot, bool, float& X, float& Y) const override
	{
		const auto Found = pans.find({ Station, Slot });
		if (Found == pans.end()) { return false; }
		X = Found->second.x; Y = Found->second.y;
		return true;
	}
	bool Guests(int Party, float& X, float& Y, float& Near) const override
	{
		const auto Found = guests.find(Party);
		if (Found == guests.end()) { return false; }
		X = Found->second.x; Y = Found->second.y; Near = 1.f;
		return true;
	}
	bool PassPlate(int Slot, float& X, float& Y) const override
	{
		if (Slot >= static_cast<int>(plates.size())) { return false; }
		X = plates[static_cast<size_t>(Slot)].x; Y = plates[static_cast<size_t>(Slot)].y;
		return true;
	}
	bool Mate(int, float&, float&) const override { return false; }
};

struct Scene
{
	const Data& D;
	TestHost H;
	Sim S;
	Chef C;
	View V;
	Focus At;
	Stage see;

	explicit Scene(const Data& InD, int Reputation = 620) : D(InD), S(InD, Rich(Reputation), 4), C(InD, H)
	{
		for (int Kind = 0; Kind < static_cast<int>(StationKind::Count); ++Kind) { S.AddStation(static_cast<StationKind>(Kind)); }
		for (int Table = 0; Table < 6; ++Table) { S.AddTable(4); }
		for (const ItemDef& Def : D.items) { if (Def.kind == ItemKind::Ingredient && Def.tier <= 2) { S.Deposit(D.Item(Def.id), 1, 14); } }
		C.player = 0;
		Tub Entry;
		for (const char* Id : { "Soffritto", "SlicedTomato", "Pecorino", "Mozzarella", "Butter", "LemonSyrup", "GroundGrain", "TomatoSauce", "Dough" }) { Entry.item = D.Item(Id); Entry.count = 4; Entry.quality = 86.f; S.mise.push_back(Entry); }
		for (const char* Id : { "SoupPot", "MinestronePot", "OmeletteHot" }) { Entry.item = D.Item(Id); Entry.count = 2; S.shelf.push_back(Entry); }
		for (const char* Id : { "TomatoSoup", "Caprese", "PizzaMargherita", "Omelette", "Minestrone", "Lemonade", "WellWater", "GrainCoffee" }) { S.SetOnMenu(D.Item(Id), true, why); }
		S.SetSpecial(D.Dish("PizzaMargherita"));
	}

	TestHost& Rich(int Reputation) { H.reputation = Reputation; return H; }

	Party& Table(int Number, const char* Guest, PartyState State, float Patience, std::vector<Line> Lines = {})
	{
		Party Who;
		Who.id = 100 + Number;
		Who.type = D.Guest(Guest);
		Who.guests.resize(2);
		Who.table = Number - 1;
		Who.ticket = 13 + Number;
		Who.state = State;
		Who.patience = Patience;
		Who.lines = std::move(Lines);
		S.tables[static_cast<size_t>(Number - 1)].party = Who.id;
		S.parties.push_back(Who);
		return S.parties.back();
	}
	Line Wants(const char* Id, bool bServed = false, const char* Wish = "") const
	{
		Line Out;
		Out.item = D.Item(Id);
		Out.bServed = bServed;
		Out.bDrink = D.items[Out.item].kind == ItemKind::Drink;
		for (size_t Index = 0; Index < D.requests.size(); ++Index) { if (D.requests[Index].id == Wish) { Out.request = static_cast<int>(Index); } }
		return Out;
	}
	void Serve()
	{
		S.Open(why);
		Table(2, "Tourists", PartyState::Waiting, .82f, { Wants("Lemonade", true), Wants("Lemonade", true), Wants("Caprese", false, "NoOil"), Wants("TomatoSoup") });
		Table(1, "Nonna", PartyState::Waiting, .46f, { Wants("Canarino"), Wants("TomatoSoup", false, "LightSalt") });
		Table(3, "Family", PartyState::Waiting, .21f, { Wants("PizzaMargherita", true), Wants("PizzaMargherita", false, "ExtraBasil"), Wants("Omelette") }).bGolden = true;
	}

	void Step(std::vector<Key> Keys = {}, bool bHeld = false, float Seconds = .016f, float MouseX = 0.f, float MouseY = 0.f)
	{
		for (int Part = 0; Part < 4; ++Part)
		{
			const std::string Bytes = Pack(S, static_cast<Section>(Part), 1, 0, true);
			if (!Unpack(V, D, static_cast<Section>(Part), reinterpret_cast<const uint8_t*>(Bytes.data()), Bytes.size())) { std::fprintf(stderr, "bad packet\n"); }
		}
		ChefInput Input;
		Input.pressed = std::move(Keys);
		Input.bClickHeld = Input.bUseHeld = bHeld;
		Input.mouseX = MouseX;
		Input.mouseY = MouseY;
		C.Update(V, At, Input, Seconds);
		for (const Command& Do : C.Take()) { why.clear(); if (!Perform(S, 0, Do, why)) { std::fprintf(stderr, "refused %d: %s\n", static_cast<int>(Do.act), why.c_str()); } if (!why.empty()) { C.Say(why); } }
	}
	void Look(FocusKind Kind, int Index = 0, int Slot = 0) { At.kind = Kind; At.index = Index; At.slot = Slot; }
	void LookAt(StationKind Kind, int Slot = 0) { Look(FocusKind::Station, static_cast<int>(Kind), Slot); }

	void Emit(const char* Name, const char* Back, float Clock = 12.67f)
	{
		Step({}, bKeyDown);
		if (V.bOpen) { V.clock = Clock; V.rating = 4.3f; V.streak = 6; }
		V.day = 4;
		HudView Hud;
		C.Compose(V, At, see, Hud);
		ScriptPainter P;
		DrawHud(P, Hud);
		std::printf("SCREENS.push({name:%s,back:%s,draw(){\n%s}});\n", Json::Quote(Name).c_str(), Json::Quote(Back).c_str(), P.out.c_str());
	}
	Slot& Cook(StationKind Kind, size_t Number, const char* Op, float Share, int Heat)
	{
		std::vector<Slot>& Slots = S.stations[static_cast<size_t>(Kind)].slots;
		if (Slots.size() <= Number) { Slots.resize(Number + 1); }
		Slot& Work = Slots[Number];
		Work.op = D.Op(Op);
		Work.state = SlotState::Cooking;
		Work.player = 0;
		Work.time = D.ops[Work.op].time * Share;
		Work.heat = Heat;
		Work.cues.assign(D.ops[Work.op].cues.size(), 1);
		return Work;
	}

	std::string why;
	/** The use key is still down in the picture. */
	bool bKeyDown = false;
};

int main(int, char** Args)
{
	const Data D = LoadData(Args[1]);

	{ // Two pans, one on the wrong heat, and an oven
		Scene On(D);
		On.Serve();
		On.Cook(StationKind::Stove, 0, "CookSoup", .72f, 1).cues[1] = 0;
		On.Cook(StationKind::Stove, 1, "CookOmelette", .5f, 3);
		On.Cook(StationKind::Oven, 0, "BakePizza", .55f, 2);
		On.S.stations[static_cast<size_t>(StationKind::Oven)].temp = 300.f;
		On.see.pans = { { { 4, 0 }, { 230.f, 400.f } }, { { 4, 1 }, { 430.f, 400.f } }, { { 5, 0 }, { 870.f, 480.f } } };
		On.LookAt(StationKind::Stove);
		Plate Held;
		Held.item = D.Item("TomatoSoup"); Held.salt = 1; Held.quality = 90.f;
		On.S.Hands(0).push_back(Held);
		Held.item = D.Item("Lemonade");
		On.S.Hands(0).push_back(Held);
		On.Emit("1_stove", "kitchen");
	}
	{ // Recipe list
		Scene On(D);
		On.Serve();
		On.LookAt(StationKind::Board);
		On.Step({ Key::Use });
		On.Step({ Key::Down });
		On.Emit("2_recipes", "kitchen");
	}
	const auto Start = [](Scene& On, StationKind Kind, const char* Op)
	{
		On.LookAt(Kind);
		if (!On.S.StartOp(static_cast<int>(Kind), On.D.Op(Op), 0, On.why)) { std::fprintf(stderr, "%s: %s\n", Op, On.why.c_str()); }
		On.Step();
	};
	{ // Chopping
		Scene On(D);
		On.Serve();
		Start(On, StationKind::Board, "MakeSoffritto");
		for (int I = 0; I < 215; ++I) { const SkillGame& G = On.C.game; const bool bNow = G.phase >= static_cast<float>(G.done) * G.beat + .02f * static_cast<float>(G.done % 4); On.Step(bNow ? std::vector<Key>{ Key::Click } : std::vector<Key>{}, false, .01f); }
		On.Emit("3_chop", "kitchen");
	}
	{ // Mortar
		Scene On(D);
		On.Serve();
		Start(On, StationKind::Mortar, "GrindPesto");
		for (int I = 0; I < 190; ++I) { const float A = static_cast<float>(I) * .016f * 6.2832f * 1.25f; On.Step({}, false, .016f, std::cos(A), std::sin(A)); }
		On.Emit("4_mortar", "kitchen");
	}
	{ // Plating for a guest with a wish
		Scene On(D);
		On.Serve();
		On.LookAt(StationKind::Plating);
		On.S.StartPlate(static_cast<int>(StationKind::Plating), D.Item("Caprese"), 0, On.why);
		for (int I = 0; I < 160; ++I) { On.Step(I == 60 || I == 110 ? std::vector<Key>{ Key::Click } : std::vector<Key>{}); }
		On.Step({ Key::Num1 });
		On.Step({ Key::Num2 });
		On.Emit("5_plating", "kitchen");
	}
	{ // Pouring
		Scene On(D);
		On.Serve();
		On.LookAt(StationKind::Bar);
		On.S.StartDrink(static_cast<int>(StationKind::Bar), D.Item("Lemonade"), 0, On.why);
		On.Step();
		On.Step({ Key::Click }, true);
		for (int I = 0; I < 105; ++I) { On.Step({}, true); }
		On.Emit("6_pour", "kitchen");
	}
	{ // An undecided guest
		Scene On(D);
		On.Serve();
		Party& Who = On.Table(4, "Farmer", PartyState::ReadyToOrder, .9f, { On.Wants("WellWater"), On.Wants("Minestrone", false, "ExtraCheese") });
		Who.guests[0].bOrdered = true;
		Who.guests[1].bUndecided = true;
		Who.guests[1].options = { D.Item("TomatoSoup"), D.Item("Caprese"), D.Item("PizzaMargherita") };
		On.Table(5, "Couple", PartyState::Eating, 1.f);
		On.Table(6, "Worker", PartyState::WantsBill, .25f);
		On.see.guests = { { 102, { 420.f, 420.f } }, { 104, { 760.f, 380.f } }, { 105, { 560.f, 560.f } }, { 106, { 960.f, 450.f } } };
		On.Look(FocusKind::Table, 3);
		On.Step({ Key::Use });
		On.Emit("7_order", "dining");
	}
	{ // Card terminal
		Scene On(D);
		On.Serve();
		Party& Who = On.Table(4, "Farmer", PartyState::WantsBill, .7f);
		for (const auto& Row : { std::make_pair("Caprese", 15), std::make_pair("TomatoSoup", 14), std::make_pair("Lemonade", 7), std::make_pair("Lemonade", 7) }) { Need Entry; Entry.item = D.Item(Row.first); Entry.count = Row.second; Who.receipt.push_back(Entry); Who.bill += Row.second; }
		On.Look(FocusKind::Table, 3);
		On.Step({ Key::Use });
		On.Step({ Key::Num4 });
		On.Emit("8_terminal", "dining");
	}
	{ // Menu board before opening, with a dish that lacks something
		Scene On(D);
		On.S.pantry.clear();
		On.S.mise.clear();
		On.S.shelf.clear();
		for (const char* Id : { "Tomato", "Onion", "Garlic", "Basil", "Carrot", "Lemon", "Flour", "Cabbage" }) { On.S.Deposit(D.Item(Id), 1, 9); }
		On.S.Deposit(D.Item("CowMilk"), 1, 4);
		On.S.masteryXp[static_cast<size_t>(D.Dish("TomatoSoup"))] = 30;
		On.Look(FocusKind::MenuBoard);
		On.Step({ Key::Use });
		for (int I = 0; I < 2; ++I) { On.Step({ Key::Down }); }
		On.Emit("9_menu", "dining");
	}
	{ // Report
		Scene On(D);
		Report& R = On.S.lastReport;
		R.day = 4; R.guests = 23; R.lost = 2; R.earned = 468; R.tips = 52.f; R.starSum = 97.f; R.perfect = 6; R.bestStreak = 7; R.reputation = 61; R.compost = 5;
		R.tomorrow = "Heatwave. Cold drinks and light plates."; R.bestItem = D.Item("TomatoSoup");
		R.reviews = { "5|Signora Bianca|Wonderful. We'll be back.", "4|Valley farmer|A good meal.", "1|Lunch-break worker|Nobody even said hello.", "3|Tourist couple|They forgot what I asked for.", "5|Rosa and Pip|Wonderful. We'll be back.", "4|Tourist couple|A good meal." };
		On.Look(FocusKind::Sign);
		On.Step({ Key::Second });
		On.Step({ Key::Second });
		On.Emit("10_report", "dining");
	}
	{ // Kneading
		Scene On(D);
		On.Serve();
		Start(On, StationKind::Bench, "PastaDough");
		for (int I = 0; I < 225; ++I) { const SkillGame& G = On.C.game; const bool bNow = G.phase >= static_cast<float>(G.done) * G.beat; On.Step(bNow ? std::vector<Key>{ Key::Click } : std::vector<Key>{}, false, .01f); }
		On.Emit("11_knead", "kitchen");
	}
	{ // Coffee
		Scene On(D);
		On.Serve();
		On.LookAt(StationKind::Bar);
		On.S.StartDrink(static_cast<int>(StationKind::Bar), D.Item("GrainCoffee"), 0, On.why);
		On.Step();
		for (int I = 0; I < 1000 && On.C.game.level < On.C.game.target * .8f; ++I) { On.Step(); }
		On.Emit("12_coffee", "kitchen");
	}
	{ // The pass: two soups that differ, one cold leftover
		Scene On(D);
		On.Serve();
		Plate Entry;
		Entry.quality = 90.f;
		Entry.item = D.Item("TomatoSoup"); Entry.salt = 2;
		On.S.pass.push_back(Entry);
		Entry.salt = 1;
		On.S.pass.push_back(Entry);
		Entry.item = D.Item("Caprese"); Entry.salt = 1; Entry.bOil = false; Entry.garnish = 2;
		On.S.pass.push_back(Entry);
		Entry.item = D.Item("Minestrone"); Entry.salt = 2; Entry.bOil = true; Entry.garnish = 1; Entry.age = 150.f;
		On.S.pass.push_back(Entry);
		On.see.plates = { { 620.f, 470.f }, { 840.f, 440.f }, { 1080.f, 470.f }, { 1290.f, 440.f } };
		On.Look(FocusKind::Pass, 0, 3);
		On.Emit("13_pass", "kitchen");
	}
	{ // The kitchen ran out while a table waits
		Scene On(D);
		On.Serve();
		for (std::vector<Batch>::iterator It = On.S.pantry.begin(); It != On.S.pantry.end();) { It = It->item == D.Item("Egg") || It->item == D.Item("CowMilk") ? On.S.pantry.erase(It) : It + 1; }
		On.S.shelf.clear();
		On.S.mise.clear();
		On.S.Tick(1.1f);
		On.see.guests = { { 102, { 560.f, 470.f } }, { 103, { 960.f, 430.f } } };
		On.Look(FocusKind::Table, 2);
		On.Emit("14_ran_out", "dining");
	}
	{ // The sign with everything sold out
		Scene On(D);
		On.Serve();
		On.S.pantry.clear();
		On.S.mise.clear();
		On.S.shelf.clear();
		On.Look(FocusKind::Sign);
		On.Emit("15_last_call", "dining", 18.2f);
	}
	{ // The evening, with the night fight or a rest to choose from
		Scene On(D);
		On.S.lastReport.day = 4;
		On.S.day = 5;
		On.S.bServed = On.S.bEvening = true;
		for (size_t Index = 0; Index < D.dayEvents.size(); ++Index) { if (D.dayEvents[Index].id == "CriticVisit") { On.S.dayEvent = static_cast<int>(Index); } }
		On.Look(FocusKind::Sign);
		On.Step({ Key::Use }, true, .8f);
		On.bKeyDown = true;
		On.Emit("17_evening", "dining");
	}
	{ // The pantry
		Scene On(D);
		On.Look(FocusKind::Pantry);
		On.Step({ Key::Second });
		for (int I = 0; I < 3; ++I) { On.Step({ Key::Down }); }
		On.Emit("16_pantry", "kitchen");
	}
	return 0;
}
