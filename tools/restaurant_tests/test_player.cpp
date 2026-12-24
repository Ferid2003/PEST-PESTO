// A scripted player works a whole day through the same prompts, keys and panels a real player uses, with the server
// state arriving late and in packets. It fails when something can't be reached, gets stuck or reads damaged data.
#include "common.h"
#include "PrChef.h"

#include <algorithm>
#include <cmath>

using namespace pr;

static int Failures = 0;
#define EXPECT(Condition) do { if (!(Condition)) { ++Failures; std::printf("FAIL line %d: %s\n", __LINE__, #Condition); } } while (false)

struct AllSeeing : Eyes
{
	bool Pan(int, int, bool, float& X, float& Y) const override { X = 900.f; Y = 500.f; return true; }
	bool Guests(int, float& X, float& Y, float& Near) const override { X = 800.f; Y = 400.f; Near = 1.f; return true; }
	bool PassPlate(int, float& X, float& Y) const override { X = 700.f; Y = 400.f; return true; }
	bool Mate(int, float& X, float& Y) const override { X = 600.f; Y = 400.f; return true; }
};

/** Draws nothing, but walks every layout path. Text that is empty or too long for its place would show here. */
struct NullPainter : Painter
{
	int calls = 0;
	void Box(float, float, float W, float H, float, Color, Color, float) override { ++calls; EXPECT(std::isfinite(W) && std::isfinite(H) && W >= 0.f && H >= 0.f); }
	void Line(const std::vector<Point>& Points, Color, float) override { ++calls; for (const Point& P : Points) { EXPECT(std::isfinite(P.x) && std::isfinite(P.y)); } }
	void Text(float X, float Y, const std::string&, float, Face, Color, Align, float) override { ++calls; EXPECT(std::isfinite(X) && std::isfinite(Y)); }
};

struct Person
{
	Chef chef;
	View view;
	HudView hud;
	Focus at;
	float walk = 0.f, stuck = 0.f, turn = 0.f;
	bool bHold = false;
	/** Keeps the use key down. */
	bool bUse = false;
	std::vector<Command> late;
	Person(const Data& D, const Host& H) : chef(D, H) {}
};

class Shift
{
public:
	Shift(const Data& InData, Sim& InSim, TestHost& InHost, int People) : D(InData), S(InSim), H(InHost)
	{
		for (int Kind = 0; Kind < static_cast<int>(StationKind::Count); ++Kind) { S.AddStation(static_cast<StationKind>(Kind)); }
		for (int Table = 0; Table < 4; ++Table) { S.AddTable(Table < 2 ? 2 : 4); }
		S.SetPlayers(People);
		for (int Index = 0; Index < People; ++Index) { crew.emplace_back(D, H); crew.back().chef.player = Index; }
		Send(true);
	}

	std::vector<Person> crew;
	int reports = 0, rests = 0, sent = 0, largest = 0, commands = 0, refused = 0;
	size_t bytes = 0;
	std::map<std::string, int> why;

	void Step(float Seconds, bool bCook)
	{
		S.Tick(Seconds);
		for (size_t Index = S.parties.size(); Index-- > 0;)
		{
			const Party& Who = S.parties[Index];
			const int Id = Who.id;
			if ((Who.state == PartyState::Arriving && Who.time > 8.f) || (Who.state == PartyState::ToTable && Who.time > 4.f)) { S.NotifyArrived(Id); }
			else if ((Who.state == PartyState::Leaving || Who.state == PartyState::StormedOut) && Who.time > 5.f) { S.NotifyGone(Id); }
		}
		since += Seconds;
		if (since >= .2f) { since = 0.f; Send(false); }
		for (size_t Index = 0; Index < crew.size(); ++Index)
		{
			Person& Me = crew[Index];
			// Commands arrive a step later, as over a network.
			for (const Command& Do : Me.late)
			{
				std::string Why;
				++commands;
				if (Do.act == Act::Deposit) { continue; }
				if (Do.act == Act::Rest && Perform(S, static_cast<int>(Index), Do, Why)) { ++rests; continue; }
				if (!Perform(S, static_cast<int>(Index), Do, Why)) { ++refused; ++why[std::to_string(static_cast<int>(Do.act)) + " " + Why]; }
				if (!Why.empty()) { Me.chef.Say(Why); }
			}
			Me.view.Tick(D, Seconds);
			ChefInput Input;
			if (bCook) { Think(Me, Input, Seconds); }
			if (Me.bUse) { Input.bUseHeld = true; }
			Me.chef.Update(Me.view, Me.at, Input, Seconds);
			Me.late = Me.chef.Take();
			Me.chef.Compose(Me.view, Me.at, eyes, Me.hud);
			if (++frames % 10 == 0) { DrawHud(paint, Me.hud); }
		}
	}

	void Go(Person& Me, FocusKind Kind, int Index, int Slot = 0)
	{
		if (Me.at.kind != Kind || Me.at.index != Index) { Me.walk = 1.6f; }
		Me.at.kind = Kind;
		Me.at.index = Index;
		Me.at.slot = Slot;
	}

	const Data& D;
	Sim& S;
	TestHost& H;
	/** Prep steps for the morning, worked off before opening. */
	std::vector<int> prep;

private:
	AllSeeing eyes;
	NullPainter paint;
	float since = 0.f;
	int frames = 0;
	std::string last[4];

	void Send(bool bAll)
	{
		for (int Part = 0; Part < 4; ++Part)
		{
			const std::string Shape = Pack(S, static_cast<Section>(Part), static_cast<int>(crew.size()), reports, false);
			if (!bAll && Shape == last[Part] && ++quiet[Part] < 10) { continue; }
			quiet[Part] = 0;
			last[Part] = Shape;
			const std::string Whole = Pack(S, static_cast<Section>(Part), static_cast<int>(crew.size()), reports, true);
			++sent;
			bytes += Whole.size();
			largest = std::max(largest, static_cast<int>(Whole.size()));
			for (Person& Me : crew) { EXPECT(Unpack(Me.view, D, static_cast<Section>(Part), reinterpret_cast<const uint8_t*>(Whole.data()), Whole.size())); }
		}
	}
	int quiet[4] = {};

	static void Tap(ChefInput& Input, Key What) { Input.pressed.push_back(What); }

	void PlayGame(Person& Me, ChefInput& Input, float Seconds)
	{
		const SkillGame& G = Me.chef.game;
		switch (G.kind)
		{
		case SkillKind::Rhythm:
		case SkillKind::Press: if (G.phase + Seconds * .5f >= static_cast<float>(G.done) * G.beat) { Tap(Input, Key::Click); } break;
		case SkillKind::Circle:
			Me.turn += Seconds * G.wantedSpeed * 6.2832f;
			Input.mouseX = std::cos(Me.turn) * 9.f;
			Input.mouseY = std::sin(Me.turn) * 9.f;
			break;
		case SkillKind::Pour:
			if (!G.bHolding && G.level <= 0.f) { Tap(Input, Key::Click); Me.bHold = true; }
			if (G.level >= G.target - .01f) { Me.bHold = false; }
			Input.bClickHeld = Me.bHold;
			break;
		case SkillKind::Stop: if (G.level >= G.target) { Tap(Input, Key::Use); } break;
		case SkillKind::Plating:
			if (G.done < G.total) { if (G.swayX * G.swayX + G.swayY * G.swayY < .05f) { Tap(Input, Key::Click); } break; }
			{
				int Salt = G.wantedSalt, Garnish = 1;
				bool bOil = true, bCheese = false;
				for (const HudTicket& Ticket : Me.hud.tickets)
				{
					for (const HudLine& Line : Ticket.lines)
					{
						if (Line.bServed || Line.name != G.title || Line.request.empty()) { continue; }
						if (Line.request.find("salt") != std::string::npos) { Salt = std::max(0, Salt - 1); }
						if (Line.request.find("basil") != std::string::npos) { Garnish = 2; }
						if (Line.request.find("oil") != std::string::npos) { bOil = false; }
						if (Line.request.find("cheese") != std::string::npos) { bCheese = true; }
					}
				}
				if (!G.plate.bWiped) { Tap(Input, Key::Num5); }
				else if (G.plate.salt < Salt) { Tap(Input, Key::Num1); }
				else if (G.plate.garnish < Garnish) { Tap(Input, Key::Num2); }
				else if (G.plate.bOil != bOil) { Tap(Input, Key::Num3); }
				else if (bCheese && !G.plate.bCheese && Me.view.CountOf(D, D.Item("Pecorino")) > 0) { Tap(Input, Key::Num4); }
				else { Tap(Input, Key::Use); }
			}
			break;
		default: break;
		}
	}

	/** Moves the highlight to a row, then starts it. */
	void Choose(Person& Me, ChefInput& Input, int Row)
	{
		if (Row < 0) { Tap(Input, Key::Back); return; }
		Tap(Input, Me.hud.selected == Row ? Key::Use : (Me.hud.selected < Row ? Key::WheelDown : Key::WheelUp));
	}

	void Think(Person& Me, ChefInput& Input, float Seconds)
	{
		if (Me.chef.game.IsActive()) { PlayGame(Me, Input, Seconds); return; }
		Me.bHold = false;
		Me.walk -= Seconds;
		if (Me.walk > 0.f) { return; }
		Me.walk = .25f;
		const View& V = Me.view;
		if (Me.chef.panel != HudPanel::None)
		{
			switch (Me.chef.panel)
			{
			case HudPanel::Recipes:
			{
				int Row = -1;
				for (size_t Index = 0; Index < Me.hud.recipes.size() && Row < 0; ++Index)
				{
					const HudRecipe& Entry = Me.hud.recipes[Index];
					const bool bPrep = !prep.empty() && Entry.name == D.ops[prep.front()].name;
					if (Entry.bReady && (prep.empty() ? Entry.bWanted : bPrep)) { Row = static_cast<int>(Index); }
				}
				if (Row >= 0 && Me.hud.selected == Row && !prep.empty()) { prep.erase(prep.begin()); }
				Choose(Me, Input, Row);
				break;
			}
			case HudPanel::Order: Tap(Input, Me.hud.options.empty() ? Key::Use : Key::Num1); break;
			case HudPanel::Terminal:
			{
				const std::string Bill = std::to_string(Me.hud.bill);
				EXPECT(Me.hud.bank == S.BankPart(Me.hud.bill));
				if (Me.hud.typed.size() < Bill.size()) { Tap(Input, static_cast<Key>(static_cast<int>(Key::Num0) + (Bill[Me.hud.typed.size()] - '0'))); }
				else { Tap(Input, Key::Enter); }
				break;
			}
			default: Tap(Input, Key::Use); break;
			}
			return;
		}
		// Hot pans first. The view knows everything a player could see on the gauges.
		for (size_t Station = 0; Station < V.stations.size(); ++Station)
		{
			for (size_t Slot = 0; Slot < V.stations[Station].slots.size(); ++Slot)
			{
				const SlotView& W = V.stations[Station].slots[Slot];
				if (W.op < 0 && W.state != SlotState::Fire) { continue; }
				if (W.state == SlotState::Working || (W.state == SlotState::Resting && !W.bNoRoom) || W.state == SlotState::Empty) { continue; }
				const OpDef* Step = W.op >= 0 ? &D.ops[W.op] : nullptr;
				const bool bMine = W.player == Me.chef.player || W.state == SlotState::Burnt || W.state == SlotState::Fire;
				if (!bMine) { continue; }
				if (Step && Step->skill == Skill::Heat && W.state == SlotState::Cooking && W.heat != Step->heat)
				{
					Go(Me, FocusKind::Station, static_cast<int>(Station), static_cast<int>(Slot));
					if (Me.walk <= .3f) { Tap(Input, W.heat < Step->heat ? Key::WheelUp : Key::WheelDown); }
					return;
				}
				if (Step && Step->skill == Skill::Bake && V.stations[Station].temp < Step->tempLow + 10.f)
				{
					Go(Me, FocusKind::Station, static_cast<int>(Station), static_cast<int>(Slot));
					if (Me.walk <= .3f) { Tap(Input, Key::Second); }
					return;
				}
				bool bCue = false;
				for (size_t Index = 0; Step && Index < W.cues.size(); ++Index) { bCue = bCue || (W.cues[Index] == 0 && W.time > Step->cues[Index].at * Step->time - 2.f); }
				if (bCue || !Step || W.state == SlotState::Fire || W.time > Step->time - 2.f || W.bNoRoom)
				{
					Go(Me, FocusKind::Station, static_cast<int>(Station), static_cast<int>(Slot));
					if (Me.walk > .3f) { return; }
					Input.bUseHeld = W.state == SlotState::Fire;
					if (Input.bUseHeld) { Me.walk = 0.f; }
					bool bDue = false;
					for (size_t Index = 0; Step && Index < W.cues.size(); ++Index) { bDue = bDue || (W.cues[Index] == 0 && W.time >= Step->cues[Index].at * Step->time); }
					if (bDue || !Step || W.time >= Step->time + .1f) { Tap(Input, Key::Use); }
					return;
				}
			}
		}
		if (!prep.empty())
		{
			if (Me.chef.player != 0) { return; }
			Go(Me, FocusKind::Station, static_cast<int>(D.ops[prep.front()].station), FreeSlot(V, static_cast<int>(D.ops[prep.front()].station)));
			if (Me.walk <= .3f) { Tap(Input, Key::Use); }
			return;
		}
		if (V.bServiceOver) { Go(Me, FocusKind::Sign, 0); if (Me.walk <= .3f && Me.chef.player == 0) { Tap(Input, Key::Use); } return; }
		if (!V.bOpen) { return; }
		// Serve what is in the hands
		if (!V.Hands(Me.chef.player).empty())
		{
			const int Table = V.Destinations(D).hands[static_cast<size_t>(Me.chef.player)].front();
			if (Table >= 0) { Go(Me, FocusKind::Table, Table); if (Me.walk <= .3f) { Tap(Input, Key::Use); } }
			else { Go(Me, FocusKind::Pass, 0, -1); if (Me.walk <= .3f) { Tap(Input, Key::Second); } }
			return;
		}
		for (const PartyState State : { PartyState::WantsBill, PartyState::ReadyToOrder, PartyState::Queueing })
		{
			for (const PartyView& Who : V.parties)
			{
				if (Who.state != State || Busy(Me, Who.id)) { continue; }
				if (State == PartyState::Queueing)
				{
					bool bFree = false;
					for (const TableView& T : V.tables) { bFree = bFree || (T.party < 0 && T.dirty == 0 && !T.bSpill && T.seats >= Who.size); }
					if (!bFree) { continue; }
					Go(Me, FocusKind::Party, Who.id);
				}
				else { Go(Me, FocusKind::Table, Who.table); }
				if (Me.walk <= .3f) { Tap(Input, Key::Use); }
				return;
			}
		}
		const std::vector<int> Where = V.Destinations(D).pass;
		for (size_t Index = 0; Index < V.pass.size(); ++Index)
		{
			if (Where[Index] < 0) { continue; }
			Go(Me, FocusKind::Pass, 0, static_cast<int>(Index));
			if (Me.walk <= .3f) { Tap(Input, Key::Use); }
			return;
		}
		// Cook what the tickets need: plates and drinks first, then their parts.
		const std::vector<bool> Wanted = V.Wanted(D);
		for (int Round = 0; Round < 2; ++Round)
		{
			for (size_t Item = 0; Item < Wanted.size(); ++Item)
			{
				if (!Wanted[Item]) { continue; }
				const ItemDef& Def = D.items[Item];
				const bool bDish = Def.kind == ItemKind::Dish, bDrink = Def.kind == ItemKind::Drink;
				if ((bDish || bDrink) != (Round == 0)) { continue; }
				const int Step = D.OpFor(static_cast<int>(Item));
				if (!bDish && !bDrink && Step < 0) { continue; }
				const std::vector<Need>& Needs = bDish ? D.dishes[Def.def].inputs : (bDrink ? D.drinks[Def.def].inputs : D.ops[Step].inputs);
				if (!V.HasAll(D, Needs)) { continue; }
				if (bDish && V.cleanPlates == 0) { Wash(Me, Input); return; }
				if (static_cast<int>(V.pass.size()) >= D.cfg.passSlots && (bDish || bDrink)) { continue; }
				const int Station = static_cast<int>(bDish ? StationKind::Plating : (bDrink ? StationKind::Bar : D.ops[Step].station));
				const int Slot = FreeSlot(V, Station);
				if (Slot < 0) { continue; }
				Go(Me, FocusKind::Station, Station, Slot);
				if (Me.walk <= .3f) { Tap(Input, Key::Use); }
				return;
			}
		}
		for (size_t Table = 0; Table < V.tables.size(); ++Table)
		{
			if (V.tables[Table].dirty == 0 && !V.tables[Table].bSpill) { continue; }
			Go(Me, FocusKind::Table, static_cast<int>(Table));
			if (Me.walk <= .3f) { Input.bUseHeld = true; Me.walk = 0.f; }
			return;
		}
		if (V.dirtyPlates > 2) { Wash(Me, Input); }
	}

	void Wash(Person& Me, ChefInput& Input)
	{
		Go(Me, FocusKind::Station, static_cast<int>(StationKind::Sink));
		if (Me.walk <= .3f) { Input.bUseHeld = true; Me.walk = 0.f; }
	}

	bool Busy(const Person& Me, int Party) const
	{
		for (const Person& Other : crew)
		{
			if (&Other == &Me) { continue; }
			const PartyView* Who = Other.view.FindParty(Party);
			if (Who && ((Other.at.kind == FocusKind::Table && Other.at.index == Who->table && Who->table >= 0) || (Other.at.kind == FocusKind::Party && Other.at.index == Party))) { return true; }
		}
		return false;
	}

	static int FreeSlot(const View& V, int Station)
	{
		const std::vector<SlotView>& Slots = V.stations[static_cast<size_t>(Station)].slots;
		for (size_t Index = 0; Index < Slots.size(); ++Index) { if (Slots[Index].state == SlotState::Empty) { return static_cast<int>(Index); } }
		return Slots.empty() ? 0 : -1;
	}
};

static void PlayDay(const Data& D, int People, uint32_t Seed)
{
	TestHost H;
	Sim S(D, H, Seed);
	for (const ItemDef& Def : D.items) { if (Def.kind == ItemKind::Ingredient && Def.tier <= 2) { S.Deposit(D.Item(Def.id), 1, 60); } }
	std::string Why;
	Shift Day(D, S, H, People);
	Person& First = Day.crew[0];

	// The menu board, with the keys a player has.
	Day.Go(First, FocusKind::MenuBoard, 0);
	const auto Press = [&](Key What)
	{
		ChefInput Input;
		Input.pressed.push_back(What);
		Input.bUseHeld = First.bUse;
		First.chef.Update(First.view, First.at, Input, .03f);
		for (const Command& Do : First.chef.Take()) { Why.clear(); if (!Perform(S, 0, Do, Why)) { EXPECT(!"a menu key was refused"); std::printf("  %s %s\n", D.items[Do.a].id.c_str(), Why.c_str()); } }
		for (int I = 0; I < 10; ++I) { Day.Step(.05f, false); }
	};
	Press(Key::Use);
	EXPECT(First.chef.panel == HudPanel::Menu);
	for (const char* Id : { "TomatoSoup", "Caprese", "Omelette", "Minestrone" })
	{
		for (int I = 0; I < 40 && First.view.menu[static_cast<size_t>(First.hud.selected)].item != D.Item(Id); ++I) { Press(Key::Down); }
		Press(Key::Use);
	}
	Press(Key::Third);
	Press(Key::Right);
	for (const char* Id : { "Lemonade", "WellWater" })
	{
		for (int I = 0; I < 40 && First.view.menu[static_cast<size_t>(First.hud.selected)].item != D.Item(Id); ++I) { Press(Key::Down); }
		Press(Key::Use);
	}
	EXPECT(S.menu.size() == 4 && S.drinkMenu.size() == 2);
	EXPECT(S.special == D.Dish("Minestrone"));
	Press(Key::Back);
	EXPECT(First.chef.panel == HudPanel::None);

	// Morning prep through the recipe lists.
	for (const char* Id : { "ChopTomato", "ChopTomato", "MakeSoffritto", "ChopVeg", "SliceTomato", "MakeMozzarella", "ChurnButter", "CookSoup", "CookSyrup" }) { Day.prep.push_back(D.Op(Id)); }
	float Time = 0.f;
	for (; Time < 400.f && !Day.prep.empty(); Time += .05f) { Day.Step(.05f, true); }
	EXPECT(Day.prep.empty());
	if (!Day.prep.empty()) { for (Person& Me : Day.crew) { std::printf("  next %s, at %d/%d/%d, panel %d, game %d, work %d, walk %.2f, title %s, sel %d\n", D.ops[Day.prep.front()].id.c_str(), static_cast<int>(Me.at.kind), Me.at.index, Me.at.slot, static_cast<int>(Me.chef.panel), static_cast<int>(Me.chef.game.kind), static_cast<int>(S.stations[0].slots.empty() ? -1 : S.stations[0].slots[0].player), static_cast<double>(Me.walk), Me.hud.promptTitle.c_str(), Me.hud.selected); } return; }
	for (float T = 0.f; T < 60.f; T += .05f) { Day.Step(.05f, true); }
	EXPECT(S.mise.size() + S.shelf.size() >= 5);

	Day.Go(First, FocusKind::Sign, 0);
	Press(Key::Use);
	EXPECT(S.IsOpen());
	for (Time = 0.f; Time < 1500.f && S.IsOpen(); Time += .05f)
	{
		Day.Step(.05f, true);
		if (S.day == 2 && Day.reports == 0) { Day.reports = 1; }
	}
	Day.reports = 1;
	EXPECT(!S.IsOpen());
	for (int I = 0; I < 30; ++I) { Day.Step(.05f, false); }
	for (Person& Me : Day.crew) { EXPECT(Me.chef.panel == HudPanel::Report && Me.hud.report.guests == S.lastReport.guests); }
	const Report& R = S.lastReport;
	std::printf("%d players: %d guests, %d lost, %.2f stars, %d earned | %d commands, %d refused | %.0f bytes/s, largest packet %d\n", People, R.guests, R.lost, static_cast<double>(R.Stars()), R.earned, Day.commands, Day.refused, static_cast<double>(Day.bytes) / static_cast<double>(Time), Day.largest);
	for (const auto& Entry : Day.why) { std::printf("   refused %d x %s\n", Entry.second, Entry.first.c_str()); }
	EXPECT(R.guests >= 8 && R.lost <= R.guests / 2 && R.Stars() > 3.5f);
	EXPECT(Day.largest < 4000);

	// The evening: the trattoria stays closed, and holding the key at the sign skips the night.
	const auto Hold = [&](float Seconds)
	{
		First.bUse = true;
		for (float Held = 0.f; Held < Seconds; Held += .05f) { Day.Step(.05f, false); }
		First.bUse = false;
		for (int I = 0; I < 5; ++I) { Day.Step(.05f, false); }
	};
	for (Person& Me : Day.crew) { Me.chef.Leave(); }
	const int Tomorrow = S.dayEvent;
	S.bEvening = true;
	Day.Go(First, FocusKind::Sign, 0);
	for (int I = 0; I < 10; ++I) { Day.Step(.05f, false); }
	EXPECT(!S.Open(Why) && !Why.empty() && !S.IsOpen());
	EXPECT(First.view.bEvening && First.view.day == 1 && First.view.report.day == 1 && First.view.dayEvent == Tomorrow);
	Hold(.5f);
	EXPECT(Day.rests == 0);
	Hold(2.f);
	EXPECT(Day.rests == 1 && !S.IsOpen());
	// In the morning a late second request changes nothing, and the sign opens again.
	S.bEvening = S.bServed = false;
	Command Late;
	Late.act = Act::Rest;
	EXPECT(!Perform(S, 0, Late, Why));
	for (int I = 0; I < 10; ++I) { Day.Step(.05f, false); }
	EXPECT(!First.view.bEvening && First.view.day == 2);
	// Turning the sign and keeping the key down must not call last orders a second later.
	First.bUse = true;
	Press(Key::Use);
	EXPECT(S.IsOpen());
	for (int I = 0; I < 40; ++I) { Day.Step(.05f, false); }
	EXPECT(!S.IsLastOrders());
	First.bUse = false;

	// While guests are served nobody can rest, whatever the hour.
	S.bEvening = true;
	EXPECT(!Perform(S, 0, Late, Why));
}

int main(int, char** Args)
{
	const Data D = LoadData(Args[1]);
	PlayDay(D, 1, 5);
	PlayDay(D, 2, 6);

	{ // Damaged or old packets change nothing and never crash.
		TestHost H;
		Sim S(D, H, 3);
		S.AddStation(StationKind::Stove);
		S.AddTable(4);
		S.Deposit(D.Item("Tomato"), 2, 3);
		Random R;
		for (int Part = 0; Part < 4; ++Part)
		{
			const std::string Good = Pack(S, static_cast<Section>(Part), 2, 0, true);
			for (int Try = 0; Try < 3000; ++Try)
			{
				std::string Bad = Good;
				const int Hits = R.Range(1, 4);
				for (int Hit = 0; Hit < Hits; ++Hit) { Bad[static_cast<size_t>(R.Range(0, static_cast<int>(Bad.size()) - 1))] = static_cast<char>(R.Range(0, 255)); }
				if (Try % 3 == 0) { Bad.resize(static_cast<size_t>(R.Range(0, static_cast<int>(Bad.size())))); }
				View V;
				Unpack(V, D, static_cast<Section>(Part), reinterpret_cast<const uint8_t*>(Bad.data()), Bad.size());
				V.Tick(D, .1f);
				V.Wanted(D);
			}
			View V;
			EXPECT(Unpack(V, D, static_cast<Section>(Part), reinterpret_cast<const uint8_t*>(Good.data()), Good.size()));
		}
	}

	{ // Walking away in the middle gives the food back.
		TestHost H;
		Sim S(D, H, 9);
		Shift One(D, S, H, 1);
		S.Deposit(D.Item("Tomato"), 1, 3);
		for (int I = 0; I < 10; ++I) { One.Step(.05f, false); }
		Person& Me = One.crew[0];
		Me.at.kind = FocusKind::Station;
		Me.at.index = 0;
		std::string Why;
		EXPECT(S.StartOp(0, D.Op("ChopTomato"), 0, Why) && S.PantryCount(D.Item("Tomato")) == 0);
		for (int I = 0; I < 10; ++I) { One.Step(.05f, false); }
		EXPECT(Me.chef.game.IsActive() && Me.chef.IsBusy() && Me.chef.WorkAction() == "Chop");
		Me.chef.Leave();
		for (int I = 0; I < 10; ++I) { One.Step(.05f, false); }
		EXPECT(!Me.chef.IsBusy() && S.PantryCount(D.Item("Tomato")) == 3);
	}

	if (Failures == 0) { std::printf("A scripted player can work whole days\n"); }
	return Failures == 0 ? 0 : 1;
}
