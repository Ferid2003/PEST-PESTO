// Lays out every restaurant screen: tickets, day strip, prompts, pan gauges, guest bubbles, recipe list, notepad,
// card terminal, menu board, hands-on actions and the daily report. It only knows a Painter, so Unreal draws it with
// Slate and tools/restaurant_tests draws the same screens to a page for review. Coordinates are 1920 x 1080.
#pragma once

#include "PrSkills.h"

#include <string>
#include <utility>
#include <vector>

namespace pr
{
	struct Color { float r = 0.f, g = 0.f, b = 0.f, a = 1.f; };

	enum class Face { Title, Body, Bold };
	enum class Align { Left, Center, Right };

	struct Point { float x = 0.f, y = 0.f; };

	class Painter
	{
	public:
		virtual ~Painter() = default;
		virtual void Box(float X, float Y, float W, float H, float Radius, Color Fill, Color Edge, float EdgeWidth) = 0;
		virtual void Line(const std::vector<Point>& Points, Color Stroke, float Width) = 0;
		/** Y is the top of the text. Width above 0 shrinks long text to fit. */
		virtual void Text(float X, float Y, const std::string& Content, float Size, Face Style, Color Fill, Align Side, float Width) = 0;

		void Arc(float X, float Y, float Radius, float From, float To, Color Stroke, float Width);
		void Disc(float X, float Y, float Radius, Color Fill, Color Edge, float EdgeWidth) { Box(X - Radius, Y - Radius, Radius * 2.f, Radius * 2.f, Radius, Fill, Edge, EdgeWidth); }
	};

	struct HudLine { std::string name, request; bool bServed = false, bDrink = false; /** The kitchen has run out. */ bool bGone = false; };

	struct HudTicket
	{
		int number = 0, table = 0;
		float patience = 1.f;
		bool bGolden = false, bDessert = false;
		std::string guest;
		std::vector<HudLine> lines;
	};

	/** Floats over a pan or oven. Times are shares of the whole scale (cook + perfect + burn). */
	struct HudGauge
	{
		float x = 0.f, y = 0.f;
		std::string name, cue;
		/** What the pan needs: "Low heat", "240 C". Red when bWrong. */
		std::string advice;
		bool bWrong = false;
		float now = 0.f, ready = 0.f, burn = 0.f;
		int heat = 0, wantedHeat = 0;
		/** Oven only: 0 to 1 on a scale that ends at the oven's maximum. */
		float temp = -1.f, tempLow = 0.f, tempHigh = 0.f;
		bool bBurnt = false, bFire = false, bFocus = false;
	};

	enum class BubbleKind { None, Queue, Order, Wait, Eat, Bill, Angry, Talk };

	struct HudBubble { float x = 0.f, y = 0.f, alpha = 1.f, patience = 1.f; BubbleKind kind = BubbleKind::None; std::string text; bool bGolden = false; int hearts = -1; /** Table number for a small tag, 0 for none. */ int table = 0; /** You are carrying something for them. */ bool bWanted = false; };

	/** A small label in the room: what a plate is and where it goes. */
	struct HudTag { float x = 0.f, y = 0.f; std::string text; bool bStrong = false; /** How this plate differs from the usual one: no oil, light salt. */ std::string marks; };

	struct HudRecipe { std::string name, needs, use; /** Replaces "makes N" on the right. */ std::string side; int batch = 1; bool bReady = false; int tub = 0; bool bWanted = false; };

	struct HudMenuRow { std::string name, italian, where; int price = 0, portions = 0, mastery = 1, unlockAt = 0; bool bOn = false, bSpecial = false, bLocked = false; };

	enum class HudPanel { None, Recipes, Order, Terminal, Menu, Report };

	struct HudView
	{
		// Day strip
		bool bOpen = false, bLastOrders = false, bEvening = false;
		float clock = 9.f, rating = 3.f;
		int day = 1, streak = 0, coins = 0, cleanPlates = 0, dirtyPlates = 0;
		std::string event, eventNote, tomorrow;

		std::vector<HudTicket> tickets;
		std::vector<HudGauge> gauges;
		std::vector<HudBubble> bubbles;
		std::vector<HudTag> tags;
		std::vector<HudTag> hands;

		std::string promptTitle, promptNote;
		std::vector<std::pair<std::string, std::string>> keys;
		/** 0 to 1 while a key is held for a longer action, below 0 otherwise. */
		float hold = -1.f;
		std::string toast;
		float toastAge = 99.f;

		HudPanel panel = HudPanel::None;
		int selected = 0;
		std::string panelTitle, panelNote;
		std::vector<HudRecipe> recipes;
		std::vector<HudMenuRow> dishes, drinks;
		int dishLimit = 6, drinkLimit = 4;
		/** Menu board: what the chosen row needs and how it is made. */
		std::string detailTitle, detailMissing, detailSteps;

		// Notepad
		int orderTable = 0;
		std::string orderGuest;
		std::vector<HudLine> orderLines;
		/** Everyone has ordered: the pad stays up a moment so it can be read. */
		bool bOrderDone = false;
		std::vector<std::string> options;

		// Card terminal
		std::vector<std::pair<std::string, int>> receipt;
		int bill = 0;
		/** What the bank gets of it, which depends on the size of the team. */
		int bank = 0;
		std::string typed;

		Report report;
		std::string bestDish;

		const SkillGame* game = nullptr;
		/** Larger text and gauges, from 1 to 1.4. */
		float scale = 1.f;
	};

	void DrawHud(Painter& P, const HudView& View);
}
