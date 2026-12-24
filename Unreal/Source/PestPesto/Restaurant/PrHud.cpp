#include "PrHud.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace pr
{
	namespace HudDetail
	{
		static constexpr float Pi = 3.14159265f;

		static Color Hex(unsigned Value, float Alpha = 1.f)
		{
			return { static_cast<float>((Value >> 16) & 255u) / 255.f, static_cast<float>((Value >> 8) & 255u) / 255.f, static_cast<float>(Value & 255u) / 255.f, Alpha };
		}

		static Color Fade(Color In, float Alpha) { In.a *= Alpha; return In; }

		// Soft Ink palette
		static const Color Ink = Hex(0x3A2418);
		static const Color InkSoft = Hex(0x75553F);
		static const Color Paper = Hex(0xFFF6E2);
		static const Color Cream = Hex(0xF5DCAD);
		static const Color Terracotta = Hex(0xC0633D);
		static const Color Red = Hex(0xAA3931);
		static const Color Bottle = Hex(0x20504A);
		static const Color Sage = Hex(0x518476);
		static const Color Lemon = Hex(0xFBB320);
		static const Color Sea = Hex(0x3B7FB8);
		static const Color White = Hex(0xFFFFFF);
		static const Color None = Hex(0x000000, 0.f);

		static float Limit(float Value, float Low, float High) { return std::max(Low, std::min(High, Value)); }

		static std::string Num(int Value) { return std::to_string(Value); }

		static std::string Clock(float Hours)
		{
			char Text[16];
			const int Minutes = static_cast<int>(Hours * 60.f) / 5 * 5;
			std::snprintf(Text, sizeof(Text), "%02d:%02d", Minutes / 60, Minutes % 60);
			return Text;
		}

		static std::string OneDecimal(float Value)
		{
			char Text[16];
			std::snprintf(Text, sizeof(Text), "%.1f", static_cast<double>(Value));
			return Text;
		}

		static Color Mood(float Patience) { return Patience > .55f ? Sage : (Patience > .3f ? Lemon : Red); }

		/** Paper card with the ink line and a soft shadow. */
		static void Card(Painter& P, float X, float Y, float W, float H, float Radius = 14.f, Color Fill = Paper)
		{
			P.Box(X + 3.f, Y + 6.f, W, H, Radius, Hex(0x3A2418, .22f), None, 0.f);
			P.Box(X, Y, W, H, Radius, Fill, Ink, 2.5f);
		}

		static void Star(Painter& P, float X, float Y, float Radius, Color Stroke, bool bFull)
		{
			std::vector<Point> Points;
			for (int Index = 0; Index <= 10; ++Index)
			{
				const float Angle = -Pi / 2.f + Pi / 5.f * static_cast<float>(Index);
				const float Reach = Index % 2 == 0 ? Radius : Radius * .45f;
				Points.push_back({ X + std::cos(Angle) * Reach, Y + std::sin(Angle) * Reach });
			}
			if (bFull)
			{
				// Thick strokes shrinking to the middle fill the star without a polygon call.
				for (float Scale = .8f; Scale > .1f; Scale -= .22f)
				{
					std::vector<Point> Inner;
					for (const Point& Entry : Points) { Inner.push_back({ X + (Entry.x - X) * Scale, Y + (Entry.y - Y) * Scale }); }
					P.Line(Inner, Stroke, Radius * .34f);
				}
			}
			P.Line(Points, bFull ? Ink : Fade(InkSoft, .6f), 1.8f);
		}

		static void Stars(Painter& P, float X, float Y, float Radius, float Value)
		{
			for (int Index = 0; Index < 5; ++Index) { Star(P, X + static_cast<float>(Index) * Radius * 2.3f, Y, Radius, Lemon, Value >= static_cast<float>(Index) + .5f); }
		}

		static void Heart(Painter& P, float X, float Y, float Size, bool bFull)
		{
			std::vector<Point> Points;
			for (int Index = 0; Index <= 20; ++Index)
			{
				const float T = Pi * 2.f * static_cast<float>(Index) / 20.f;
				const float S = std::sin(T);
				Points.push_back({ X + Size * S * S * S, Y - Size * (13.f * std::cos(T) - 5.f * std::cos(2.f * T) - 2.f * std::cos(3.f * T) - std::cos(4.f * T)) / 16.f });
			}
			if (bFull)
			{
				for (const float Scale : { .7f, .35f })
				{
					std::vector<Point> Inner;
					for (const Point& Entry : Points) { Inner.push_back({ X + (Entry.x - X) * Scale, Y + (Entry.y - Y) * Scale }); }
					P.Line(Inner, Red, Size * .55f);
				}
			}
			P.Line(Points, bFull ? Ink : Fade(InkSoft, .6f), 1.6f);
		}

		static void Tick(Painter& P, float X, float Y, float Size, Color Stroke)
		{
			P.Line({ { X, Y + Size * .55f }, { X + Size * .38f, Y + Size * .9f }, { X + Size, Y + Size * .1f } }, Stroke, 3.f);
		}

		static void Flame(Painter& P, float X, float Y, float Size, bool bLit)
		{
			const std::vector<Point> Shape = { { X, Y - Size * 1.5f }, { X + Size * .5f, Y - Size * .55f }, { X + Size * .42f, Y + Size * .1f }, { X, Y + Size * .35f }, { X - Size * .42f, Y + Size * .1f }, { X - Size * .45f, Y - Size * .5f }, { X - Size * .15f, Y - Size * .75f }, { X, Y - Size * 1.5f } };
			if (bLit)
			{
				P.Line({ { X, Y - Size }, { X + Size * .05f, Y - Size * .1f } }, Terracotta, Size * .8f);
				P.Line({ { X, Y - Size * .2f }, { X, Y } }, Lemon, Size * .4f);
			}
			P.Line(Shape, bLit ? Ink : Fade(InkSoft, .4f), 1.8f);
		}

		/** One key hint: a small key cap followed by what it does. Returns the width used. */
		static float Key(Painter& P, float X, float Y, const std::string& Cap, const std::string& Action, Color TextColor)
		{
			const float CapWidth = std::max(30.f, 16.f + 8.8f * static_cast<float>(Cap.size()));
			P.Box(X, Y + 2.f, CapWidth, 28.f, 6.f, Ink, Ink, 0.f);
			P.Box(X, Y - 1.f, CapWidth, 27.f, 6.f, White, Ink, 2.f);
			P.Text(X + CapWidth * .5f, Y + 2.f, Cap, 18.f, Face::Bold, Ink, Align::Center, 0.f);
			P.Text(X + CapWidth + 8.f, Y + 1.f, Action, 20.f, Face::Body, TextColor, Align::Left, 0.f);
			return CapWidth + 8.f + 9.6f * static_cast<float>(Action.size()) + 24.f;
		}

		static float KeysWidth(const std::vector<std::pair<std::string, std::string>>& Keys)
		{
			float Width = 0.f;
			for (const auto& Entry : Keys) { Width += std::max(30.f, 16.f + 8.8f * static_cast<float>(Entry.first.size())) + 8.f + 9.6f * static_cast<float>(Entry.second.size()) + 24.f; }
			return std::max(0.f, Width - 24.f);
		}

		static void KeyRow(Painter& P, float Middle, float Y, const std::vector<std::pair<std::string, std::string>>& Keys, Color TextColor)
		{
			float X = Middle - KeysWidth(Keys) * .5f;
			for (const auto& Entry : Keys) { X += Key(P, X, Y, Entry.first, Entry.second, TextColor); }
		}

		// ------------------------------------------------------------ Always on screen

		static void DrawTickets(Painter& P, const HudView& View)
		{
			float X = 36.f;
			// The ticket rail
			if (!View.tickets.empty()) { P.Box(24.f, 14.f, std::min(7.f, static_cast<float>(View.tickets.size())) * 206.f + 14.f, 12.f, 6.f, Hex(0xE0A556), Ink, 2.f); }
			for (size_t Index = 0; Index < View.tickets.size() && Index < 7; ++Index)
			{
				const HudTicket& Ticket = View.tickets[Index];
				float Height = 66.f;
				for (const HudLine& Entry : Ticket.lines) { Height += 25.f + (Entry.request.empty() ? 0.f : 18.f) + (Entry.bGone ? 18.f : 0.f); }
				Card(P, X, 20.f, 192.f, Height, 6.f, Ticket.bGolden ? Hex(0xFFE9A8) : Paper);
				P.Text(X + 12.f, 28.f, "Table " + Num(Ticket.table), 23.f, Face::Title, Ink, Align::Left, 110.f);
				P.Text(X + 180.f, 31.f, "#" + Num(Ticket.number), 17.f, Face::Body, InkSoft, Align::Right, 0.f);
				P.Box(X + 12.f, 58.f, 168.f, 7.f, 3.5f, Hex(0x3A2418, .16f), None, 0.f);
				P.Box(X + 12.f, 58.f, std::max(7.f, 168.f * Limit(Ticket.patience, 0.f, 1.f)), 7.f, 3.5f, Mood(Ticket.patience), None, 0.f);
				float Y = 73.f;
				for (const HudLine& Entry : Ticket.lines)
				{
					const Color Words = Entry.bServed ? Fade(InkSoft, .55f) : Ink;
					if (Entry.bServed) { Tick(P, X + 13.f, Y + 5.f, 11.f, Sage); }
					else if (Entry.bDrink) { P.Line({ { X + 13.f, Y + 5.f }, { X + 15.f, Y + 17.f }, { X + 22.f, Y + 17.f }, { X + 24.f, Y + 5.f } }, Sea, 2.f); }
					else { P.Disc(X + 18.5f, Y + 11.5f, 6.f, None, Terracotta, 2.f); }
					P.Text(X + 32.f, Y, Entry.name, 19.f, Entry.bServed ? Face::Body : Face::Bold, Words, Align::Left, 150.f);
					Y += 25.f;
					if (Entry.bGone)
					{
						P.Text(X + 32.f, Y - 4.f, "Ran out! Ask them again", 16.f, Face::Bold, Red, Align::Left, 150.f);
						Y += 18.f;
					}
					if (!Entry.request.empty())
					{
						P.Text(X + 32.f, Y - 4.f, Entry.request, 16.f, Face::Body, Entry.bServed ? Words : Red, Align::Left, 150.f);
						Y += 18.f;
					}
				}
				X += 206.f;
			}
			if (View.tickets.size() > 7) { P.Text(X, 30.f, "+" + Num(static_cast<int>(View.tickets.size()) - 7), 26.f, Face::Title, Paper, Align::Left, 0.f); }
		}

		static void DrawDay(Painter& P, const HudView& View)
		{
			const float X = 1580.f;
			Card(P, X, 20.f, 308.f, View.bOpen ? 128.f : 104.f);
			P.Text(X + 16.f, 27.f, View.bOpen ? Clock(View.clock) : (View.bEvening ? "Evening" : "Prep time"), 30.f, Face::Title, Ink, Align::Left, 0.f);
			P.Text(X + 292.f, 34.f, "Day " + Num(View.day), 20.f, Face::Body, InkSoft, Align::Right, 0.f);
			P.Text(X + 16.f, 66.f, View.bLastOrders ? "Last orders" : (View.bEvening ? "Tomorrow: " + View.event : View.event), 20.f, Face::Bold, View.bLastOrders ? Red : Terracotta, Align::Left, 276.f);
			if (View.bOpen)
			{
				Stars(P, X + 27.f, 110.f, 10.f, View.rating);
				P.Text(X + 138.f, 97.f, OneDecimal(View.rating), 20.f, Face::Bold, Ink, Align::Left, 0.f);
				if (View.streak >= 2) { P.Text(X + 292.f, 97.f, Num(View.streak) + " happy in a row", 18.f, Face::Bold, Sage, Align::Right, 140.f); }
			}
			else { P.Text(X + 16.f, 91.f, View.eventNote, 17.f, Face::Body, InkSoft, Align::Left, 276.f); }
		}

		static void DrawHands(Painter& P, const HudView& View)
		{
			float Y = 1030.f;
			for (const HudTag& Entry : View.hands) { Y -= Entry.marks.empty() ? 40.f : 58.f; }
			if (!View.hands.empty()) { P.Text(36.f, Y - 28.f, "Carrying", 18.f, Face::Bold, Paper, Align::Left, 0.f); }
			for (const HudTag& Entry : View.hands)
			{
				const float H = Entry.marks.empty() ? 34.f : 52.f;
				Card(P, 36.f, Y, 250.f, H, 17.f);
				P.Disc(54.f, Y + 17.f, 9.f, White, Terracotta, 2.5f);
				P.Text(72.f, Y + 5.f, Entry.text, 19.f, Face::Bold, Ink, Align::Left, 204.f);
				if (!Entry.marks.empty()) { P.Text(72.f, Y + 27.f, Entry.marks, 16.f, Face::Body, Red, Align::Left, 204.f); }
				Y += H + 6.f;
			}
		}

		/** The hotbar owns everything below. */
		constexpr float PromptBottom = 930.f;

		static void DrawPrompt(Painter& P, const HudView& View)
		{
			if (View.promptTitle.empty()) { return; }
			const float Width = std::max({ 260.f, KeysWidth(View.keys) + 48.f, 13.f * static_cast<float>(View.promptTitle.size()) + 48.f, 9.4f * static_cast<float>(View.promptNote.size()) + 48.f });
			const float Height = 50.f + (View.promptNote.empty() ? 0.f : 26.f) + (View.keys.empty() ? 0.f : 42.f);
			const float X = 960.f - Width * .5f;
			float Y = PromptBottom - Height;
			Card(P, X, Y, Width, Height, 18.f);
			P.Text(960.f, Y + 9.f, View.promptTitle, 27.f, Face::Title, Ink, Align::Center, Width - 32.f);
			Y += 45.f;
			if (!View.promptNote.empty()) { P.Text(960.f, Y - 2.f, View.promptNote, 19.f, Face::Body, InkSoft, Align::Center, Width - 32.f); Y += 26.f; }
			if (View.hold >= 0.f)
			{
				P.Box(X + 24.f, PromptBottom - 12.f, Width - 48.f, 6.f, 3.f, Hex(0x3A2418, .16f), None, 0.f);
				P.Box(X + 24.f, PromptBottom - 12.f, std::max(6.f, (Width - 48.f) * Limit(View.hold, 0.f, 1.f)), 6.f, 3.f, Terracotta, None, 0.f);
			}
			if (!View.keys.empty()) { KeyRow(P, 960.f, Y + 3.f, View.keys, Ink); }
		}

		static void DrawTags(Painter& P, const HudView& View)
		{
			for (const HudTag& Tag : View.tags)
			{
				const float Width = 22.f + std::max(9.2f * static_cast<float>(Tag.text.size()), 8.2f * static_cast<float>(Tag.marks.size()));
				const float Tall = Tag.marks.empty() ? 26.f : 44.f, Top = Tag.y + 13.f - Tall;
				P.Box(Tag.x - Width * .5f, Top, Width, Tall, 13.f, Tag.bStrong ? Lemon : Paper, Ink, 2.f);
				P.Text(Tag.x, Top + 2.f, Tag.text, 17.f, Face::Bold, Ink, Align::Center, Width - 10.f);
				if (!Tag.marks.empty()) { P.Text(Tag.x, Top + 22.f, Tag.marks, 15.f, Face::Bold, Red, Align::Center, Width - 10.f); }
			}
		}

		static void DrawGauges(Painter& P, const HudView& View)
		{
			for (const HudGauge& Gauge : View.gauges)
			{
				const float R = Gauge.bFocus ? 46.f : 34.f;
				const float From = Pi * .75f, Sweep = Pi * 1.5f;
				P.Disc(Gauge.x, Gauge.y, R + 9.f, Fade(Paper, .95f), Ink, 2.5f);
				if (Gauge.bFire || Gauge.bBurnt)
				{
					P.Text(Gauge.x, Gauge.y - R * .62f, "!", R * 1.05f, Face::Title, Red, Align::Center, 0.f);
					P.Arc(Gauge.x, Gauge.y, R, 0.f, Pi * 2.f, Red, 7.f);
				}
				else
				{
					P.Arc(Gauge.x, Gauge.y, R, From, From + Sweep * Gauge.ready, Hex(0xE9CF9C), 9.f);
					P.Arc(Gauge.x, Gauge.y, R, From + Sweep * Gauge.ready, From + Sweep * Gauge.burn, Sage, 9.f);
					P.Arc(Gauge.x, Gauge.y, R, From + Sweep * Gauge.burn, From + Sweep, Red, 9.f);
					const float Angle = From + Sweep * Limit(Gauge.now, 0.f, 1.f);
					P.Line({ { Gauge.x + std::cos(Angle) * (R - 17.f), Gauge.y + std::sin(Angle) * (R - 17.f) }, { Gauge.x + std::cos(Angle) * (R + 6.f), Gauge.y + std::sin(Angle) * (R + 6.f) } }, Ink, 5.f);
					const bool bReady = Gauge.now >= Gauge.ready && Gauge.now < Gauge.burn;
					if (bReady) { Tick(P, Gauge.x - R * .32f, Gauge.y - R * .35f, R * .64f, Sage); }
					else if (Gauge.heat > 0)
					{
						// Flames for the heat setting. The dot marks the heat this pan wants.
						for (int Index = 1; Index <= 3; ++Index)
						{
							const float X = Gauge.x + (static_cast<float>(Index) - 2.f) * R * .44f;
							Flame(P, X, Gauge.y + R * .16f, R * .3f, Index <= Gauge.heat);
							if (Index == Gauge.wantedHeat) { P.Disc(X, Gauge.y + R * .42f, 3.2f, Index == Gauge.heat ? Sage : Red, None, 0.f); }
						}
					}
				}
				if (Gauge.temp >= 0.f)
				{
					const float X = Gauge.x + R + 20.f, Y = Gauge.y - R, H = R * 2.f;
					P.Box(X, Y, 14.f, H, 7.f, Paper, Ink, 2.f);
					P.Box(X + 2.f, Y + H * (1.f - Gauge.tempHigh), 10.f, H * (Gauge.tempHigh - Gauge.tempLow), 3.f, Fade(Sage, .8f), None, 0.f);
					const float Level = Y + H * (1.f - Limit(Gauge.temp, 0.f, 1.f));
					P.Line({ { X - 5.f, Level }, { X + 19.f, Level } }, Red, 4.f);
				}
				const bool bCue = !Gauge.cue.empty();
				const std::string& Label = bCue ? Gauge.cue : Gauge.name;
				// Three pans side by side need their names even when nobody looks at them. The advice only shows when it matters.
				const bool bAdvice = !Gauge.advice.empty() && !Gauge.bBurnt && !Gauge.bFire && (Gauge.bFocus || Gauge.bWrong);
				const float Big = bCue || Gauge.bFocus ? 19.f : 16.f;
				const float Width = 24.f + Big * .53f * static_cast<float>(Label.size());
				if (!Label.empty())
				{
					P.Box(Gauge.x - Width * .5f, Gauge.y + R + 15.f, Width, Big + 11.f, (Big + 11.f) * .5f, bCue ? Lemon : Paper, Ink, 2.f);
					P.Text(Gauge.x, Gauge.y + R + 18.f, Label, Big, Face::Bold, Ink, Align::Center, Width - 12.f);
				}
				if (bAdvice)
				{
					const float Wide = 22.f + 8.6f * static_cast<float>(Gauge.advice.size()), Top = Gauge.y + R + 20.f + Big + 11.f;
					P.Box(Gauge.x - Wide * .5f, Top, Wide, 26.f, 13.f, Gauge.bWrong ? Red : Paper, Ink, 2.f);
					P.Text(Gauge.x, Top + 3.f, Gauge.advice, 16.f, Face::Bold, Gauge.bWrong ? White : Ink, Align::Center, Wide - 10.f);
				}
			}
		}

		static void DrawBubbles(Painter& P, const HudView& View)
		{
			for (const HudBubble& Bubble : View.bubbles)
			{
				if (Bubble.kind == BubbleKind::None || Bubble.alpha <= .02f) { continue; }
				const float A = Bubble.alpha;
				Color Main = Sea;
				std::string Sign = "...";
				switch (Bubble.kind)
				{
				case BubbleKind::Queue: Main = InkSoft; Sign = "..."; break;
				case BubbleKind::Order: Main = Terracotta; Sign = "!"; break;
				case BubbleKind::Wait: Main = Sea; Sign = ""; break;
				case BubbleKind::Eat: Main = Sage; Sign = ""; break;
				case BubbleKind::Bill: Main = Lemon; Sign = "$"; break;
				case BubbleKind::Angry: Main = Red; Sign = "!!"; break;
				default: Sign = ""; break;
				}
				const float R = 27.f;
				P.Line({ { Bubble.x - 8.f, Bubble.y + R }, { Bubble.x, Bubble.y + R + 14.f }, { Bubble.x + 8.f, Bubble.y + R } }, Fade(Ink, A), 3.f);
				if (Bubble.bWanted) { P.Arc(Bubble.x, Bubble.y, R + 13.f, 0.f, Pi * 2.f, Fade(Lemon, A), 7.f); }
				P.Disc(Bubble.x, Bubble.y, R + 6.f, Fade(Bubble.bGolden ? Hex(0xFFE9A8) : Paper, A), Fade(Ink, A), 2.5f);
				const bool bTimed = Bubble.kind == BubbleKind::Queue || Bubble.kind == BubbleKind::Order || Bubble.kind == BubbleKind::Wait || Bubble.kind == BubbleKind::Bill;
				if (bTimed)
				{
					P.Arc(Bubble.x, Bubble.y, R - 1.f, 0.f, Pi * 2.f, Fade(Hex(0x3A2418, .15f), A), 6.f);
					P.Arc(Bubble.x, Bubble.y, R - 1.f, -Pi / 2.f, -Pi / 2.f + Pi * 2.f * Limit(Bubble.patience, 0.f, 1.f), Fade(Mood(Bubble.patience), A), 6.f);
				}
				if (Bubble.kind == BubbleKind::Wait)
				{
					// A cloche: they are waiting for food.
					P.Arc(Bubble.x, Bubble.y + 5.f, 12.f, Pi, Pi * 2.f, Fade(Main, A), 4.f);
					P.Line({ { Bubble.x - 15.f, Bubble.y + 7.f }, { Bubble.x + 15.f, Bubble.y + 7.f } }, Fade(Main, A), 4.f);
				}
				else if (Bubble.kind == BubbleKind::Eat) { Tick(P, Bubble.x - 10.f, Bubble.y - 10.f, 20.f, Fade(Main, A)); }
				else { P.Text(Bubble.x, Bubble.y - 23.f, Sign, 38.f, Face::Bold, Fade(Bubble.kind == BubbleKind::Bill ? Ink : Main, A), Align::Center, 0.f); }
				if (Bubble.table > 0)
				{
					P.Disc(Bubble.x + R + 3.f, Bubble.y - R + 3.f, 13.f, Fade(Bottle, A), Fade(Ink, A), 2.f);
					P.Text(Bubble.x + R + 3.f, Bubble.y - R - 8.f, Num(Bubble.table), 18.f, Face::Bold, Fade(Paper, A), Align::Center, 0.f);
				}
				if (!Bubble.text.empty())
				{
					const float Width = 30.f + 9.6f * static_cast<float>(Bubble.text.size());
					P.Box(Bubble.x - Width * .5f, Bubble.y - R - 50.f, Width, 34.f, 17.f, Fade(Paper, A), Fade(Ink, A), 2.f);
					P.Text(Bubble.x, Bubble.y - R - 45.f, Bubble.text, 19.f, Face::Body, Fade(Ink, A), Align::Center, Width - 16.f);
				}
				for (int Index = 0; Index < 5 && Bubble.hearts >= 0; ++Index) { Heart(P, Bubble.x + (static_cast<float>(Index) - 2.f) * 17.f, Bubble.y + R + 24.f, 7.f, Index < Bubble.hearts); }
			}
		}

		// ------------------------------------------------------------ Hands-on actions

		static Color Mix(Color From, Color To, float Share)
		{
			Share = Limit(Share, 0.f, 1.f);
			return { From.r + (To.r - From.r) * Share, From.g + (To.g - From.g) * Share, From.b + (To.b - From.b) * Share, From.a + (To.a - From.a) * Share };
		}

		/** The colour of what is being worked on. Ids are matched by a part of their name, so SlicedTomato is as red as Tomato. */
		static Color FoodColor(const SkillGame& Game, size_t Which)
		{
			static const struct { const char* part; unsigned color; } Table[] = {
				{ "Tomato", 0xD2432B }, { "Pomodoro", 0xD2432B }, { "Carrot", 0xEE8A2C }, { "Soffritto", 0xEE8A2C }, { "Pumpkin", 0xE9862B }, { "Onion", 0xF1E3CC }, { "Garlic", 0xF6EEDC },
				{ "Cabbage", 0xA9C76B }, { "Lettuce", 0x8DBB4C }, { "Salad", 0x8DBB4C }, { "Cucumber", 0xB9D88A }, { "Pesto", 0x6E9B3C }, { "Basil", 0x5E9440 }, { "Eggplant", 0x7B4A83 },
				{ "Mushroom", 0xC9A37C }, { "Pepper", 0xC93A2C }, { "Rice", 0xF5EBD3 }, { "Risotto", 0xEAD9AE }, { "Grain", 0x9A6A3A }, { "Wheat", 0xDDB365 }, { "Corn", 0xF2C23E }, { "Truffle", 0x5B4334 },
				{ "Cocoa", 0x6B3F28 }, { "Chocolate", 0x6B3A24 }, { "Coffee", 0x5A3420 }, { "Cappuccino", 0xB98556 }, { "HoneyMilk", 0xF0D9A2 }, { "Honey", 0xE8A62E }, { "Lemonade", 0xF2CB4B },
				{ "Canarino", 0xEDC04A }, { "Lemon", 0xF5D34A }, { "Spritz", 0xC4C85A }, { "Granita", 0xE0564F }, { "Watermelon", 0xE0564F }, { "Red", 0x7A1E2C }, { "White", 0xE8D487 }, { "Water", 0xA9D3DE },
				{ "Tiramisu", 0xC79A6B }, { "Pizza", 0xE2A04A }, { "Omelette", 0xF3C94F }, { "Egg", 0xF6D27A }, { "Bread", 0xD9A25B }, { "Tart", 0xE6AE55 }, { "Lasagna", 0xD87A3E }, { "Parmigiana", 0xC9573A },
				{ "Sauce", 0xCB4530 }, { "Milk", 0xFBF5E6 }, { "Mozzarella", 0xFBF5E6 }, { "Ricotta", 0xFBF5E6 }, { "Butter", 0xF6DE8D }, { "Pecorino", 0xF0D68E }, { "Cream", 0xF8ECCF } };
			const std::string Id = Game.foods.empty() ? std::string() : Game.foods[std::min(Which, Game.foods.size() - 1)];
			for (const auto& Entry : Table) { if (Id.find(Entry.part) != std::string::npos) { return Hex(Entry.color); } }
			// Dough, pasta and everything else made of flour
			return Hex(0xF3DFB3);
		}

		static void WoodBoard(Painter& P, float X, float Y, float W, float H)
		{
			P.Box(X, Y + 5.f, W, H, 14.f, Hex(0x9A6235), None, 0.f);
			P.Box(X, Y, W, H, 14.f, Hex(0xDCA566), Ink, 2.5f);
			for (int Index = 1; Index < 5; ++Index)
			{
				const float Row = Y + H * static_cast<float>(Index) / 5.f, Bend = Index % 2 ? 4.f : -3.f;
				P.Line({ { X + 14.f, Row }, { X + W * .35f, Row + Bend }, { X + W * .7f, Row - Bend }, { X + W - 14.f, Row + Bend * .5f } }, Hex(0xC48A4C, .65f), 2.5f);
			}
		}

		static void DrawGame(Painter& P, const HudView& View)
		{
			if (!View.game || !View.game->IsActive()) { return; }
			const SkillGame& Game = *View.game;
			const float X = 960.f;
			const bool bPlating = Game.kind == SkillKind::Plating;
			const float Y = bPlating ? 450.f : 620.f;
			const float Width = bPlating ? 720.f : 560.f;
			const float Height = bPlating ? 480.f : 300.f;
			Card(P, X - Width * .5f, Y, Width, Height, 22.f);
			P.Text(X, Y + 12.f, Game.title, 30.f, Face::Title, Ink, Align::Center, Width - 40.f);
			if (Game.wish.empty()) { P.Text(X, Y + 50.f, Game.hint, 19.f, Face::Body, InkSoft, Align::Center, Width - 40.f); }
			else
			{
				const float Wide = 40.f + 9.8f * static_cast<float>(Game.wish.size());
				P.Box(X - Wide * .5f, Y + 48.f, Wide, 30.f, 15.f, Lemon, Ink, 2.f);
				P.Text(X, Y + 51.f, Game.wish, 19.f, Face::Bold, Ink, Align::Center, Wide - 16.f);
			}
			const float Glow = Game.lastHitAge < .35f ? 1.f - Game.lastHitAge / .35f : 0.f;
			const Color HitColor = Game.lastHit == 2 ? Sage : (Game.lastHit == 1 ? Lemon : Red);

			if (Game.kind == SkillKind::Rhythm)
			{
				// The food slides under the knife. A line on it shows where the next cut falls.
				const float Blade = X - 120.f, Mid = Y + 158.f, Left = X - 244.f, Right = X + 244.f, Step = 210.f * Game.beat;
				WoodBoard(P, X - 252.f, Mid - 50.f, 504.f, 100.f);
				for (int Index = 0; Index <= Game.total; ++Index)
				{
					// Cut slices drift apart, the rest is still one piece.
					const bool bCut = Index < Game.done;
					const float End = Blade + (static_cast<float>(Index) * Game.beat - Game.phase) * 210.f;
					const float From = std::max(Left, End - Step + (bCut ? 5.f : 0.f)), To = std::min(Right, End - (bCut ? 5.f : 0.f));
					if (To - From < 8.f) { continue; }
					const Color Flesh = FoodColor(Game, static_cast<size_t>(Index) * Game.foods.size() / static_cast<size_t>(Game.total + 1));
					P.Box(From, Mid - 29.f, To - From, 58.f, bCut ? 12.f : 5.f, Flesh, Ink, 2.5f);
					P.Line({ { From + 7.f, Mid - 17.f }, { To - 7.f, Mid - 17.f } }, Fade(White, .45f), 5.f);
				}
				for (int Index = Game.done; Index < Game.total; ++Index)
				{
					const float At = Blade + (static_cast<float>(Index) * Game.beat - Game.phase) * 210.f;
					if (At > Right - 6.f || At < Left + 6.f) { continue; }
					P.Line({ { At, Mid - 35.f }, { At, Mid + 35.f } }, White, 6.f);
					P.Line({ { At, Mid - 35.f }, { At, Mid + 35.f } }, Ink, 2.f);
				}
				// The knife dips with every cut.
				const float Dip = Glow > .4f ? (Glow - .4f) * 26.f : 0.f;
				P.Box(Blade - 8.f, Mid - 62.f + Dip, 16.f, 106.f, 7.f, Hex(0xE9EEF0), Ink, 2.5f);
				P.Line({ { Blade + 3.f, Mid - 50.f + Dip }, { Blade + 3.f, Mid + 32.f + Dip } }, Hex(0xB9C6CB), 3.f);
				P.Box(Blade - 11.f, Mid - 86.f + Dip, 22.f, 34.f, 8.f, Hex(0x7A4A2B), Ink, 2.5f);
				if (Glow > 0.f) { P.Line({ { Blade - 24.f, Mid + 60.f }, { Blade + 24.f, Mid + 60.f } }, Fade(HitColor, Glow), 8.f); }
			}
			else if (Game.kind == SkillKind::Press)
			{
				const float Mid = Y + 160.f;
				const float Left = static_cast<float>(Game.done) * Game.beat - Game.phase;
				const float Squash = Glow * 9.f;
				WoodBoard(P, X - 170.f, Mid - 62.f, 340.f, 124.f);
				static const float Dust[7][3] = { { -118.f, -30.f, 5.f }, { -96.f, 26.f, 7.f }, { -132.f, 8.f, 4.f }, { 104.f, -34.f, 6.f }, { 126.f, 12.f, 5.f }, { 92.f, 34.f, 4.f }, { 140.f, -14.f, 4.f } };
				for (const auto& Speck : Dust) { P.Disc(X + Speck[0], Mid + Speck[1], Speck[2], Hex(0xFFF9EC, .85f), None, 0.f); }
				P.Box(X - 42.f - Squash, Mid - 40.f + Squash * .7f, 84.f + Squash * 2.f, 80.f - Squash * 1.4f, 38.f, FoodColor(Game, 0), Ink, 3.f);
				P.Arc(X - 6.f, Mid - 4.f, 24.f, Pi * 1.05f, Pi * 1.7f, Fade(White, .7f), 5.f);
				P.Arc(X + 4.f, Mid + 2.f, 17.f, .1f, 1.5f, Fade(Ink, .28f), 3.f);
				if (Glow > 0.f) { P.Arc(X, Mid, 50.f + (1.f - Glow) * 12.f, 0.f, Pi * 2.f, Fade(HitColor, Glow), 7.f); }
				if (Left > -.2f) { P.Arc(X, Mid, 44.f + std::max(0.f, Left) * 32.f, 0.f, Pi * 2.f, Terracotta, 6.f); }
			}
			else if (Game.kind == SkillKind::Circle)
			{
				const float Mid = Y + 164.f, Bowl = X - 150.f;
				const Color Paste = FoodColor(Game, 0);
				P.Disc(Bowl, Mid, 74.f, Hex(0xF3EFE8), Ink, 3.f);
				P.Disc(Bowl, Mid, 58.f, Hex(0xD9D2C6), Fade(Ink, .55f), 2.f);
				P.Disc(Bowl, Mid, 47.f, Paste, None, 0.f);
				for (int Index = 0; Index < 11; ++Index)
				{
					// Bits get smaller the longer they are ground.
					const float A = Game.angle * .6f + 2.4f * static_cast<float>(Index), Out = 10.f + 3.f * static_cast<float>(Index);
					const float Bit = 7.f - 4.5f * Limit(Game.turned / std::max(.1f, Game.wantedTurns), 0.f, 1.f);
					P.Disc(Bowl + std::cos(A) * Out, Mid + std::sin(A) * Out, Bit, Index % 3 == 0 ? FoodColor(Game, 1) : Mix(Paste, Index % 2 ? White : Ink, .22f), None, 0.f);
				}
				const float TX = Bowl + std::cos(Game.angle) * 30.f, TY = Mid + std::sin(Game.angle) * 30.f;
				const float HX = Bowl + std::cos(Game.angle) * 62.f + 16.f, HY = Mid + std::sin(Game.angle) * 62.f - 30.f;
				P.Line({ { TX, TY }, { HX, HY } }, Ink, 27.f);
				P.Line({ { TX, TY }, { HX, HY } }, Hex(0xB98A50), 21.f);
				P.Line({ { TX + (HX - TX) * .2f - 4.f, TY + (HY - TY) * .2f - 2.f }, { HX - 4.f, HY - 2.f } }, Hex(0xDDB57C), 4.f);
				P.Disc(HX, HY, 13.f, Hex(0xC99B61), Ink, 2.5f);
				// Speed gauge with the steady band
				const float Bar = 270.f, Base = X - 22.f;
				P.Text(Base, Mid - 66.f, "Speed", 18.f, Face::Bold, InkSoft, Align::Left, 0.f);
				P.Text(Base + Bar, Mid - 66.f, Game.speed < Game.wantedSpeed * .65f ? "Faster" : (Game.speed > Game.wantedSpeed * 1.35f ? "Slower" : "Steady"), 18.f, Face::Bold,
					std::fabs(Game.speed - Game.wantedSpeed) <= Game.wantedSpeed * .35f ? Sage : Red, Align::Right, 0.f);
				P.Box(Base, Mid - 40.f, Bar, 24.f, 12.f, White, Ink, 2.f);
				P.Box(Base + Bar * .325f, Mid - 38.f, Bar * .35f, 20.f, 5.f, Fade(Sage, .75f), None, 0.f);
				const float Needle = Base + Bar * Limit(Game.speed / (Game.wantedSpeed * 2.f), .02f, .98f);
				P.Line({ { Needle, Mid - 47.f }, { Needle, Mid - 9.f } }, Ink, 8.f);
				P.Line({ { Needle, Mid - 46.f }, { Needle, Mid - 10.f } }, Red, 4.f);
				P.Text(Base, Mid + 6.f, "Ground", 18.f, Face::Bold, InkSoft, Align::Left, 0.f);
				P.Box(Base, Mid + 32.f, Bar, 18.f, 9.f, White, Ink, 2.f);
				P.Box(Base + 2.f, Mid + 34.f, std::max(14.f, (Bar - 4.f) * Limit(Game.turned / std::max(.1f, Game.wantedTurns), 0.f, 1.f)), 14.f, 7.f, Lemon, None, 0.f);
			}
			else if (Game.kind == SkillKind::Pour)
			{
				const float Top = Y + 100.f, Tall = 138.f, Wide = 108.f, L = X - Wide * .5f;
				const Color Drink = FoodColor(Game, 0);
				const float Fill = Limit(Game.level, 0.f, 1.f) * Tall, Surface = Top + Tall - Fill;
				if (Game.bHolding)
				{
					P.Line({ { X + 16.f, Top - 18.f }, { X + 16.f, std::max(Top, Surface) + 5.f } }, Mix(Drink, Ink, .25f), 15.f);
					P.Line({ { X + 16.f, Top - 18.f }, { X + 16.f, std::max(Top, Surface) + 5.f } }, Drink, 11.f);
				}
				if (Fill > 4.f)
				{
					P.Box(L + 6.f, Surface, Wide - 12.f, Fill, 8.f, Drink, None, 0.f);
					P.Box(L + 6.f, Surface, Wide - 12.f, std::min(Fill, 8.f), 4.f, Mix(Drink, White, .45f), None, 0.f);
					for (int Index = 0; Index < 4; ++Index)
					{
						const float Rise = std::fmod(Game.time * .35f + .27f * static_cast<float>(Index), 1.f);
						if (Fill > 26.f) { P.Disc(L + 24.f + 20.f * static_cast<float>(Index), Top + Tall - 10.f - Rise * (Fill - 24.f), 3.f, Fade(White, .6f * (1.f - Rise)), None, 0.f); }
					}
				}
				P.Line({ { L + 17.f, Top + 12.f }, { L + 18.f, Top + Tall - 22.f } }, Fade(White, .65f), 6.f);
				P.Line({ { L, Top - 4.f }, { L + 5.f, Top + Tall }, { L + Wide - 5.f, Top + Tall }, { L + Wide, Top - 4.f } }, Ink, 4.f);
				P.Line({ { L + 8.f, Top + Tall + 3.f }, { L + Wide - 8.f, Top + Tall + 3.f } }, Ink, 8.f);
				const float Mark = Top + Tall * (1.f - Game.target), Band = std::max(4.f, Game.window * Tall);
				P.Box(L - 30.f, Mark - Band, Wide + 60.f, Band * 2.f, 4.f, Fade(Sage, .28f), None, 0.f);
				P.Line({ { L - 30.f, Mark }, { L - 6.f, Mark } }, Sage, 5.f);
				P.Line({ { L + Wide + 6.f, Mark }, { L + Wide + 30.f, Mark } }, Sage, 5.f);
			}
			else if (Game.kind == SkillKind::Stop)
			{
				const float Span = std::max(.1f, Game.target + Game.window * 5.f);
				const Color Pale = Hex(0xF3DFB2), Drink = FoodColor(Game, 0), Dark = Mix(Drink, Hex(0x1E0E06), .7f);
				const auto Shade = [&](float At) { return At < Game.target ? Mix(Pale, Drink, At / Game.target) : Mix(Drink, Dark, (At - Game.target) / std::max(.01f, Span - Game.target)); };
				// The cup shows the colour, the bar shows when to stop.
				const float CX = X - 178.f, Mid = Y + 166.f;
				P.Arc(CX + 48.f, Mid - 4.f, 19.f, -1.3f, 1.3f, Ink, 11.f);
				P.Arc(CX + 48.f, Mid - 4.f, 19.f, -1.3f, 1.3f, White, 6.f);
				P.Box(CX - 72.f, Mid + 38.f, 144.f, 13.f, 6.f, White, Ink, 2.5f);
				P.Box(CX - 50.f, Mid - 42.f, 100.f, 84.f, 24.f, White, Ink, 3.f);
				P.Box(CX - 42.f, Mid - 34.f, 84.f, 26.f, 13.f, Shade(Game.level), Ink, 2.f);
				for (int Index = 0; Index < 3; ++Index)
				{
					const float SX = CX - 22.f + 22.f * static_cast<float>(Index), Wave = std::sin(Game.time * 2.2f + static_cast<float>(Index)) * 5.f;
					P.Line({ { SX, Mid - 52.f }, { SX + Wave, Mid - 61.f }, { SX - Wave * .5f, Mid - 70.f } }, Fade(InkSoft, .35f), 4.f);
				}
				const float Bar = 316.f, L = X - 66.f;
				P.Box(L - 3.f, Mid - 23.f, Bar + 6.f, 46.f, 9.f, Ink, None, 0.f);
				for (int Index = 0; Index < 24; ++Index) { P.Box(L + Bar / 24.f * static_cast<float>(Index), Mid - 20.f, Bar / 24.f + .8f, 40.f, 0.f, Shade(Span * (static_cast<float>(Index) + .5f) / 24.f), None, 0.f); }
				const float From = L + Bar * (Game.target - Game.window) / Span, To = L + Bar * (Game.target + Game.window) / Span;
				P.Box(From, Mid - 31.f, To - From, 62.f, 8.f, Fade(White, .22f), Sage, 5.f);
				const float Needle = L + Bar * Limit(Game.level / Span, 0.f, 1.f);
				P.Line({ { Needle, Mid - 38.f }, { Needle, Mid + 38.f } }, Ink, 9.f);
				P.Line({ { Needle, Mid - 36.f }, { Needle, Mid + 36.f } }, White, 4.f);
			}
			else
			{
				const float PX = X - 170.f, PY = Y + 246.f, R = 132.f;
				P.Disc(PX, PY, R, White, Ink, 3.f);
				P.Arc(PX, PY, R - 24.f, 0.f, Pi * 2.f, Hex(0x3A2418, .16f), 2.5f);
				P.Disc(PX, PY, 22.f, Fade(Sage, .16f), Sage, 3.f);
				for (int Index = 0; Index < Game.done; ++Index)
				{
					const float Off = (100.f - Game.marks[static_cast<size_t>(Index)]) * .5f;
					const float Turn = 2.1f * static_cast<float>(Index) + .6f;
					// Each part is a fan of slices, so a crooked plate really looks crooked.
					const float CX = PX + std::cos(Turn) * Off, CY = PY + std::sin(Turn) * Off;
					const float Reach = 38.f - 11.f * static_cast<float>(Index), Size = 25.f - 4.f * static_cast<float>(Index);
					for (int Slice = 0; Slice < 7; ++Slice)
					{
						const float A = Pi * 2.f * static_cast<float>(Slice) / 7.f + .4f * static_cast<float>(Index);
						P.Disc(CX + std::cos(A) * Reach, CY + std::sin(A) * Reach, Size, FoodColor(Game, static_cast<size_t>(Index)), Ink, 2.f);
						P.Arc(CX + std::cos(A) * Reach, CY + std::sin(A) * Reach, Size * .62f, A - .7f, A + 1.2f, Fade(White, .55f), 3.f);
					}
				}
				for (int Index = 0; Index < Game.plate.garnish; ++Index)
				{
					const float Turn = -Pi / 2.f + 2.f * static_cast<float>(Index);
					const float LX = PX + std::cos(Turn) * 9.f, LY = PY + std::sin(Turn) * 9.f, TX = PX + std::cos(Turn) * 32.f, TY = PY + std::sin(Turn) * 32.f;
					P.Line({ { LX, LY }, { TX, TY } }, Ink, 19.f);
					P.Line({ { LX, LY }, { TX, TY } }, Hex(0x4E8A3C), 15.f);
					P.Line({ { LX, LY }, { TX, TY } }, Hex(0x9CC77A), 2.f);
				}
				if (!Game.plate.bWiped && Game.done >= Game.total) { P.Disc(PX + 101.f, PY + 52.f, 6.f, Terracotta, None, 0.f); P.Disc(PX - 88.f, PY + 72.f, 5.f, Terracotta, None, 0.f); }
				if (Game.done < Game.total)
				{
					const float SX = PX + Game.swayX * 108.f, SY = PY + Game.swayY * 108.f;
					P.Arc(SX, SY, 25.f, 0.f, Pi * 2.f, Red, 4.f);
					P.Line({ { SX - 9.f, SY }, { SX + 9.f, SY } }, Red, 3.f);
					P.Line({ { SX, SY - 9.f }, { SX, SY + 9.f } }, Red, 3.f);
				}
				const float SideX = X + 14.f;
				float Row = Y + 100.f;
				for (int Index = 0; Index < Game.total; ++Index)
				{
					const bool bPlaced = Index < Game.done;
					if (bPlaced) { Tick(P, SideX, Row + 4.f, 15.f, Sage); }
					else { P.Disc(SideX + 8.f, Row + 12.f, 7.f, Index == Game.done ? Lemon : None, Ink, 2.f); }
					P.Text(SideX + 28.f, Row, Game.parts[static_cast<size_t>(Index)], 21.f, Index == Game.done ? Face::Bold : Face::Body, bPlaced ? InkSoft : Ink, Align::Left, 290.f);
					Row += 30.f;
				}
				Row += 12.f;
				P.Line({ { SideX, Row }, { SideX + 316.f, Row } }, Fade(InkSoft, .35f), 2.f);
				Row += 14.f;
				const Color Salted = Game.taste == "Just right" || Game.taste == "Tastes good" ? Sage : Red;
				const float KX = SideX;
				Key(P, KX, Row, "1", "Salt", Ink);
				for (int Index = 0; Index < 4; ++Index) { P.Disc(SideX + 112.f + 16.f * static_cast<float>(Index), Row + 13.f, 5.f, Index < Game.plate.salt ? Ink : None, Ink, 2.f); }
				P.Text(SideX + 316.f, Row + 2.f, Game.taste, 18.f, Face::Bold, Salted, Align::Right, 130.f);
				Row += 38.f;
				Key(P, KX, Row, "2", "Garnish", Ink);
				for (int Index = 0; Index < 3; ++Index) { P.Disc(SideX + 142.f + 18.f * static_cast<float>(Index), Row + 13.f, 6.f, Index < Game.plate.garnish ? Hex(0x4E8A3C) : None, Ink, 2.f); }
				Row += 38.f;
				Key(P, KX, Row, "3", Game.plate.bOil ? "Oil: yes" : "Oil: no", Ink);
				Key(P, KX + 160.f, Row, "4", Game.plate.bCheese ? "Cheese: yes" : "Cheese: no", Ink);
				Row += 38.f;
				Key(P, KX, Row, "5", Game.plate.bWiped ? "Rim is clean" : "Wipe the rim", Ink);
				KeyRow(P, X, Y + Height - 50.f, View.keys, Ink);
				return;
			}
			if (Game.total > 0)
			{
				const float Gap = std::min(26.f, 420.f / static_cast<float>(Game.total));
				for (int Index = 0; Index < Game.total; ++Index)
				{
					const bool bDone = Index < static_cast<int>(Game.marks.size());
					const float Mark = bDone ? Game.marks[static_cast<size_t>(Index)] : 0.f;
					P.Disc(X + (static_cast<float>(Index) - static_cast<float>(Game.total - 1) * .5f) * Gap, Y + 238.f, 7.f, !bDone ? None : (Mark >= 92.f ? Sage : (Mark >= 45.f ? Lemon : Red)), Ink, 2.f);
				}
			}
			KeyRow(P, X, Y + Height - 44.f, View.keys, Ink);
		}

		// ------------------------------------------------------------ Panels

		static void DrawRecipes(Painter& P, const HudView& View)
		{
			const int Shown = 7;
			const int Total = static_cast<int>(View.recipes.size());
			const int First = std::max(0, std::min(View.selected - Shown / 2, Total - Shown));
			const int Rows = std::min(Shown, Total);
			const bool bUses = std::any_of(View.recipes.begin(), View.recipes.end(), [](const HudRecipe& Entry) { return !Entry.use.empty(); });
			const float X = 1180.f, W = 560.f, Row = bUses ? 82.f : 66.f;
			const float H = 118.f + Row * static_cast<float>(Rows) + 46.f;
			const float Y = 560.f - H * .5f;
			Card(P, X, Y, W, H, 20.f);
			P.Text(X + 26.f, Y + 14.f, View.panelTitle, 34.f, Face::Title, Ink, Align::Left, 380.f);
			P.Text(X + 26.f, Y + 56.f, View.panelNote, 19.f, Face::Body, InkSoft, Align::Left, W - 52.f);
			float At = Y + 92.f;
			for (int Index = First; Index < First + Rows; ++Index)
			{
				const HudRecipe& Entry = View.recipes[static_cast<size_t>(Index)];
				const bool bPicked = Index == View.selected;
				P.Box(X + 14.f, At, W - 28.f, Row - 6.f, 12.f, bPicked ? Cream : None, bPicked ? Ink : None, bPicked ? 2.f : 0.f);
				const Color Words = Entry.bReady ? Ink : Fade(InkSoft, .75f);
				P.Text(X + 30.f, At + 5.f, Entry.name, 23.f, Face::Bold, Words, Align::Left, 330.f);
				P.Text(X + 30.f, At + 31.f, Entry.needs, 17.f, Face::Body, Entry.bReady ? InkSoft : Red, Align::Left, 390.f);
				if (!Entry.use.empty()) { P.Text(X + 30.f, At + 51.f, Entry.use, 16.f, Face::Body, Sage, Align::Left, 390.f); }
				if (Entry.bWanted) { P.Box(X + W - 128.f, At + 6.f, 98.f, 23.f, 11.5f, Lemon, Ink, 1.5f); P.Text(X + W - 79.f, At + 7.f, "On a ticket", 15.f, Face::Bold, Ink, Align::Center, 0.f); }
				P.Text(X + W - 30.f, At + 32.f, !Entry.side.empty() ? Entry.side : (Entry.tub > 0 ? "have " + Num(Entry.tub) + ", " : "") + "makes " + Num(Entry.batch), 17.f, Face::Body, InkSoft, Align::Right, 0.f);
				At += Row;
			}
			if (Total > Shown) { P.Text(X + W - 26.f, Y + 24.f, Num(View.selected + 1) + " of " + Num(Total), 18.f, Face::Body, InkSoft, Align::Right, 0.f); }
			KeyRow(P, X + W * .5f, Y + H - 44.f, View.keys, Ink);
		}

		static void DrawOrder(Painter& P, const HudView& View)
		{
			const float X = 1210.f, W = 470.f;
			const float H = 164.f + (View.bOrderDone ? 30.f : 0.f) + 54.f * static_cast<float>(std::max<size_t>(1, View.orderLines.size())) + (View.options.empty() ? 0.f : 72.f + 46.f * static_cast<float>(View.options.size()));
			const float Y = 540.f - H * .5f;
			Card(P, X, Y, W, H, 10.f);
			// Spiral binding
			for (int Index = 0; Index < 11; ++Index) { P.Arc(X + 35.f + 40.f * static_cast<float>(Index), Y, 9.f, Pi * .8f, Pi * 2.2f, Ink, 3.f); }
			P.Text(X + 28.f, Y + 24.f, "Table " + Num(View.orderTable), 36.f, Face::Title, Ink, Align::Left, 0.f);
			P.Text(X + W - 28.f, Y + 36.f, View.orderGuest, 20.f, Face::Body, InkSoft, Align::Right, 240.f);
			float At = Y + 84.f;
			for (const HudLine& Entry : View.orderLines)
			{
				P.Text(X + 28.f, At, Entry.name, 24.f, Face::Bold, Ink, Align::Left, W - 56.f);
				if (!Entry.request.empty()) { P.Text(X + 28.f, At + 27.f, Entry.request, 18.f, Face::Body, Red, Align::Left, W - 56.f); }
				P.Line({ { X + 24.f, At + 49.f }, { X + W - 24.f, At + 49.f } }, Hex(0x3B7FB8, .28f), 2.f);
				At += 54.f;
			}
			if (View.orderLines.empty()) { P.Text(X + 28.f, At, "Ask the first guest", 22.f, Face::Body, InkSoft, Align::Left, 0.f); At += 54.f; }
			if (!View.options.empty())
			{
				P.Text(X + 28.f, At + 10.f, "What would you suggest?", 24.f, Face::Title, Terracotta, Align::Left, W - 56.f);
				At += 50.f;
				for (size_t Index = 0; Index < View.options.size(); ++Index)
				{
					Key(P, X + 28.f, At, Num(static_cast<int>(Index) + 1), View.options[Index], Ink);
					At += 46.f;
				}
			}
			if (View.bOrderDone) { P.Text(X + W * .5f, Y + H - 82.f, "That's everyone. The ticket is on the rail.", 19.f, Face::Bold, Sage, Align::Center, W - 40.f); }
			KeyRow(P, X + W * .5f, Y + H - 48.f, View.keys, Ink);
		}

		static void DrawTerminal(Painter& P, const HudView& View)
		{
			const float LineH = 30.f;
			const bool bShare = View.bank != View.bill;
			const float ReceiptH = (bShare ? 160.f : 128.f) + LineH * static_cast<float>(View.receipt.size());
			const float X = 1040.f, Y = 520.f - ReceiptH * .5f;
			Card(P, X, Y, 340.f, ReceiptH, 4.f, White);
			P.Text(X + 170.f, Y + 14.f, "Pest & Pesto", 26.f, Face::Title, Ink, Align::Center, 0.f);
			float At = Y + 56.f;
			for (const auto& Entry : View.receipt)
			{
				P.Text(X + 22.f, At, Entry.first, 19.f, Face::Body, Ink, Align::Left, 230.f);
				P.Text(X + 318.f, At, Num(Entry.second), 19.f, Face::Body, Ink, Align::Right, 0.f);
				At += LineH;
			}
			P.Line({ { X + 20.f, At + 4.f }, { X + 320.f, At + 4.f } }, Ink, 2.f);
			P.Text(X + 22.f, At + 14.f, "Total", 26.f, Face::Bold, Ink, Align::Left, 0.f);
			P.Text(X + 318.f, At + 14.f, Num(View.bill), 26.f, Face::Bold, Ink, Align::Right, 0.f);
			if (bShare)
			{
				P.Text(X + 22.f, At + 52.f, "Goes to our bank", 18.f, Face::Body, Sage, Align::Left, 230.f);
				P.Text(X + 318.f, At + 52.f, Num(View.bank), 18.f, Face::Bold, Sage, Align::Right, 0.f);
			}

			const float TX = 1420.f, TY = 330.f;
			Card(P, TX, TY, 270.f, 400.f, 26.f, Bottle);
			P.Box(TX + 24.f, TY + 26.f, 222.f, 84.f, 10.f, Hex(0xDDE8C8), Ink, 2.5f);
			P.Text(TX + 232.f, TY + 40.f, View.typed.empty() ? "0" : View.typed, 46.f, Face::Bold, View.typed.empty() ? Fade(Ink, .35f) : Ink, Align::Right, 200.f);
			for (int Index = 0; Index < 12; ++Index)
			{
				static const char* const Caps[12] = { "1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "OK" };
				const float BX = TX + 24.f + 76.f * static_cast<float>(Index % 3), BY = TY + 130.f + 62.f * static_cast<float>(Index / 3);
				P.Box(BX, BY, 70.f, 54.f, 12.f, Index == 11 ? Lemon : (Index == 9 ? Hex(0xE59A84) : Paper), Ink, 2.5f);
				P.Text(BX + 35.f, BY + 11.f, Caps[Index], 27.f, Face::Bold, Ink, Align::Center, 0.f);
			}
			const float KW = KeysWidth(View.keys) + 48.f;
			Card(P, 1365.f - KW * .5f, 772.f, KW, 50.f, 18.f);
			KeyRow(P, 1365.f, 784.f, View.keys, Ink);
		}

		static void MenuColumn(Painter& P, const std::vector<HudMenuRow>& Rows, float X, float Y, float W, int Offset, int Selected, int Shown)
		{
			const int Total = static_cast<int>(Rows.size());
			const int Mine = Selected - Offset;
			const int First = std::max(0, std::min((Mine >= 0 && Mine < Total ? Mine : 0) - Shown / 2, Total - Shown));
			const Color Chalk = Hex(0xF6EFDC);
			const float Top = Y;
			for (int Index = First; Index < std::min(Total, First + Shown); ++Index)
			{
				const HudMenuRow& Entry = Rows[static_cast<size_t>(Index)];
				if (Index == Mine) { P.Box(X - 10.f, Y - 4.f, W + 20.f, 58.f, 10.f, Hex(0xFFFFFF, .14f), Lemon, 3.f); }
				const float A = Entry.bLocked ? .4f : (Entry.portions > 0 ? 1.f : .62f);
				P.Box(X, Y + 13.f, 24.f, 24.f, 5.f, Entry.bOn ? Sage : None, Fade(Chalk, A), 2.5f);
				if (Entry.bOn) { Tick(P, X + 4.f, Y + 16.f, 16.f, White); }
				P.Text(X + 38.f, Y, Entry.name, 24.f, Face::Bold, Fade(Entry.bSpecial ? Lemon : Chalk, A), Align::Left, W - (Entry.bSpecial ? 300.f : 210.f));
				if (Entry.bSpecial)
				{
					const float SX = X + 48.f + std::min(W - 300.f, 11.6f * static_cast<float>(Entry.name.size()));
					P.Box(SX, Y + 3.f, 76.f, 24.f, 12.f, Lemon, Ink, 1.5f);
					P.Text(SX + 38.f, Y + 5.f, "Special", 16.f, Face::Bold, Ink, Align::Center, 66.f);
				}
				P.Text(X + 38.f, Y + 28.f, Entry.bLocked ? "Opens at " + Num(Entry.unlockAt) + " Reputation" : Entry.italian, 17.f, Face::Body, Fade(Chalk, A * .8f), Align::Left, W - 210.f);
				if (!Entry.bLocked)
				{
					P.Text(X + W, Y, Num(Entry.price), 24.f, Face::Bold, Fade(Chalk, A), Align::Right, 0.f);
					P.Text(X + W, Y + 28.f, Entry.portions > 0 ? (Entry.portions >= 30 ? "30+ portions" : Num(Entry.portions) + (Entry.portions == 1 ? " portion" : " portions")) : (Entry.bOn ? "can't be made" : "goods missing"), 17.f, Face::Body, Entry.portions > 0 ? Fade(Hex(0xBFE0B0), A) : Hex(0xF0A08A), Align::Right, 170.f);
					for (int Level = 1; Level < Entry.mastery; ++Level) { Star(P, X + W - 44.f - 20.f * static_cast<float>(Level), Y + 15.f, 8.5f, Lemon, true); }
				}
				Y += 62.f;
			}
			const int Below = Total - First - Shown;
			if (First > 0 || Below > 0)
			{
				const std::string More = (First > 0 ? Num(First) + " above" : std::string()) + (First > 0 && Below > 0 ? ", " : "") + (Below > 0 ? Num(Below) + " below" : "");
				P.Text(X + W, Top - 40.f, More, 18.f, Face::Body, Fade(Chalk, .8f), Align::Right, 0.f);
			}
		}

		static void DrawMenu(Painter& P, const HudView& View)
		{
			const float X = 330.f, Y = 150.f, W = 1260.f, H = 780.f;
			P.Box(X + 6.f, Y + 12.f, W, H, 16.f, Hex(0x3A2418, .35f), None, 0.f);
			P.Box(X, Y, W, H, 16.f, Hex(0xB57140), Ink, 3.f);
			P.Box(X + 18.f, Y + 18.f, W - 36.f, H - 36.f, 8.f, Hex(0x2C3A36), Ink, 2.5f);
			const Color Chalk = Hex(0xF6EFDC);
			P.Text(X + W * .5f, Y + 34.f, "Today's menu", 46.f, Face::Title, Chalk, Align::Center, 0.f);
			P.Text(X + W * .5f, Y + 90.f, View.event + ". " + View.eventNote, 21.f, Face::Body, Hex(0xF5DCAD), Align::Center, W - 120.f);
			int OnDishes = 0, OnDrinks = 0;
			for (const HudMenuRow& Entry : View.dishes) { OnDishes += Entry.bOn ? 1 : 0; }
			for (const HudMenuRow& Entry : View.drinks) { OnDrinks += Entry.bOn ? 1 : 0; }
			P.Text(X + 60.f, Y + 132.f, "Dishes " + Num(OnDishes) + " of " + Num(View.dishLimit), 26.f, Face::Title, Lemon, Align::Left, 0.f);
			P.Text(X + 720.f, Y + 132.f, "Drinks " + Num(OnDrinks) + " of " + Num(View.drinkLimit), 26.f, Face::Title, Lemon, Align::Left, 0.f);
			MenuColumn(P, View.dishes, X + 60.f, Y + 178.f, 580.f, 0, View.selected, 7);
			MenuColumn(P, View.drinks, X + 720.f, Y + 178.f, 470.f, static_cast<int>(View.dishes.size()), View.selected, 7);
			// What the chosen row needs, so nobody has to walk to the pantry to find out.
			P.Line({ { X + 50.f, Y + 614.f }, { X + W - 50.f, Y + 614.f } }, Fade(Chalk, .35f), 2.f);
			P.Text(X + 60.f, Y + 624.f, View.detailTitle, 24.f, Face::Title, Lemon, Align::Left, 330.f);
			P.Text(X + 60.f, Y + 656.f, View.detailSteps, 19.f, Face::Body, Chalk, Align::Left, 700.f);
			P.Text(X + W - 60.f, Y + 626.f, View.detailMissing, 20.f, Face::Bold, View.detailMissing.compare(0, 7, "Missing") == 0 ? Hex(0xF0A08A) : Hex(0xBFE0B0), Align::Right, 700.f);
			P.Text(X + W - 60.f, Y + 656.f, "Dishes share the same pantry", 18.f, Face::Body, Fade(Chalk, .7f), Align::Right, 400.f);
			KeyRow(P, X + W * .5f, Y + H - 64.f, View.keys, Chalk);
		}

		static void DrawReport(Painter& P, const HudView& View)
		{
			const Report& R = View.report;
			const float X = 460.f, Y = 130.f, W = 1000.f, H = 800.f;
			Card(P, X, Y, W, H, 12.f);
			P.Text(X + W * .5f, Y + 26.f, "Day " + Num(R.day) + " is done", 48.f, Face::Title, Ink, Align::Center, 0.f);
			Stars(P, X + W * .5f - 128.f, Y + 118.f, 26.f, R.Stars());
			P.Text(X + W * .5f + 160.f, Y + 96.f, OneDecimal(R.Stars()), 34.f, Face::Bold, Ink, Align::Left, 0.f);
			const auto Fact = [&P](float FX, float FY, const std::string& Label, const std::string& Value, Color Fill)
			{
				P.Text(FX, FY, Value, 38.f, Face::Bold, Fill, Align::Left, 190.f);
				P.Text(FX, FY + 44.f, Label, 19.f, Face::Body, InkSoft, Align::Left, 200.f);
			};
			const float Row = Y + 172.f;
			Fact(X + 60.f, Row, "coins earned", Num(R.earned), Ink);
			Fact(X + 285.f, Row, "guests served", Num(R.guests), Ink);
			Fact(X + 510.f, Row, R.lost > 0 ? "guests lost" : "nobody left hungry", Num(R.lost), R.lost > 0 ? Red : Sage);
			Fact(X + 735.f, Row, "Reputation", (R.reputation >= 0 ? "+" : "") + Num(R.reputation), R.reputation >= 0 ? Sage : Red);
			Fact(X + 60.f, Row + 92.f, "coins in tips", Num(static_cast<int>(R.tips)), Ink);
			Fact(X + 285.f, Row + 92.f, "five-star tables", Num(R.perfect), Ink);
			Fact(X + 510.f, Row + 92.f, "best streak", Num(R.bestStreak), Ink);
			Fact(X + 735.f, Row + 92.f, "portions composted", Num(R.compost), Ink);
			P.Line({ { X + 50.f, Row + 186.f }, { X + W - 50.f, Row + 186.f } }, Fade(InkSoft, .4f), 2.f);
			P.Text(X + 60.f, Row + 200.f, "What they said", 28.f, Face::Title, Terracotta, Align::Left, 0.f);
			// The best and the worst reviews say more than the last five.
			std::vector<std::string> Sorted = R.reviews;
			std::sort(Sorted.begin(), Sorted.end());
			std::vector<std::string> Picked;
			for (size_t Index = 0; Index < Sorted.size() && Index < 2; ++Index) { Picked.push_back(Sorted[Index]); }
			for (size_t Index = Sorted.size(); Index-- > 2 && Picked.size() < 5;) { Picked.push_back(Sorted[Index]); }
			std::reverse(Picked.begin(), Picked.end());
			float At = Row + 246.f;
			for (const std::string& Entry : Picked)
			{
				const size_t A = Entry.find('|'), B = Entry.find('|', A + 1);
				if (A == std::string::npos || B == std::string::npos) { continue; }
				Stars(P, X + 72.f, At + 13.f, 9.f, static_cast<float>(std::atoi(Entry.c_str())));
				P.Text(X + 190.f, At, Entry.substr(A + 1, B - A - 1), 21.f, Face::Bold, Ink, Align::Left, 230.f);
				P.Text(X + 440.f, At, Entry.substr(B + 1), 21.f, Face::Body, InkSoft, Align::Left, 500.f);
				At += 36.f;
			}
			if (!View.bestDish.empty()) { P.Text(X + 60.f, Y + H - 146.f, "Best seller: " + View.bestDish, 22.f, Face::Bold, Ink, Align::Left, 0.f); }
			P.Box(X + 50.f, Y + H - 108.f, W - 100.f, 44.f, 12.f, Cream, Ink, 2.f);
			P.Text(X + W * .5f, Y + H - 99.f, "Tomorrow: " + R.tomorrow, 21.f, Face::Body, Ink, Align::Center, W - 130.f);
			KeyRow(P, X + W * .5f, Y + H - 48.f, View.keys, Ink);
		}

		static void DrawToast(Painter& P, const HudView& View)
		{
			if (View.toast.empty() || View.toastAge > 3.2f) { return; }
			const float A = Limit(std::min(View.toastAge * 6.f, (3.2f - View.toastAge) * 2.f), 0.f, 1.f);
			const float Width = 60.f + 11.f * static_cast<float>(View.toast.size());
			P.Box(960.f - Width * .5f, 250.f, Width, 46.f, 23.f, Fade(Ink, A * .92f), Fade(Cream, A), 2.f);
			P.Text(960.f, 259.f, View.toast, 23.f, Face::Bold, Fade(Paper, A), Align::Center, Width - 30.f);
		}
	}

	using namespace HudDetail;

	void Painter::Arc(float X, float Y, float Radius, float From, float To, Color Stroke, float Width)
	{
		const int Steps = std::max(3, static_cast<int>(std::fabs(To - From) * std::max(8.f, std::sqrt(Radius) * 2.2f)));
		std::vector<Point> Points;
		Points.reserve(static_cast<size_t>(Steps) + 1);
		for (int Index = 0; Index <= Steps; ++Index)
		{
			const float Angle = From + (To - From) * static_cast<float>(Index) / static_cast<float>(Steps);
			Points.push_back({ X + std::cos(Angle) * Radius, Y + std::sin(Angle) * Radius });
		}
		Line(Points, Stroke, Width);
	}

	void DrawHud(Painter& P, const HudView& View)
	{
		const bool bFull = View.panel == HudPanel::Menu || View.panel == HudPanel::Report;
		if (!bFull)
		{
			DrawBubbles(P, View);
			DrawTags(P, View);
			DrawGauges(P, View);
		}
		DrawTickets(P, View);
		DrawDay(P, View);
		DrawHands(P, View);
		const bool bGame = View.game && View.game->IsActive();
		if (bGame) { DrawGame(P, View); }
		else if (View.panel == HudPanel::None) { DrawPrompt(P, View); }
		switch (View.panel)
		{
		case HudPanel::Recipes: DrawRecipes(P, View); break;
		case HudPanel::Order: DrawOrder(P, View); break;
		case HudPanel::Terminal: DrawTerminal(P, View); break;
		case HudPanel::Menu: DrawMenu(P, View); break;
		case HudPanel::Report: DrawReport(P, View); break;
		default: break;
		}
		DrawToast(P, View);
	}
}
