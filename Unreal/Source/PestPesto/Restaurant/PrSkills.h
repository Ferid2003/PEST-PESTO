// The short hands-on actions: chop, grind, knead, pour, steep and plate. Runs on the cook's own screen and ends in a
// 0 to 100 score that is sent to the server. No Unreal types, so the feel can be tested and drawn outside the engine.
#pragma once

#include "PrData.h"
#include "PrSim.h"

#include <string>
#include <vector>

namespace pr
{
	enum class SkillKind { None, Rhythm, Circle, Press, Pour, Stop, Plating };

	struct SkillGame
	{
		SkillKind kind = SkillKind::None;
		std::string title, hint;
		/** Item or drink ids of what is worked on, so the screen can show it in its own colours. */
		std::vector<std::string> foods;
		bool bDone = false;
		/** 0 to 100, final once bDone. */
		float score = 0.f;
		float time = 0.f;

		// Rhythm: a beat every Beat seconds. Press: a ring closes every Beat seconds.
		int total = 0, done = 0;
		float beat = .5f, phase = 0.f;
		std::vector<float> marks;
		/** Last hit for feedback: 2 perfect, 1 good, 0 miss. */
		int lastHit = -1;
		float lastHitAge = 9.f;

		// Circle
		float turned = 0.f, wantedTurns = 0.f, speed = 0.f, wantedSpeed = 1.f, inBand = 0.f, angle = 0.f;

		// Pour and Stop
		float level = 0.f, target = 0.f, rate = 0.f, window = 0.f;
		bool bHolding = false;

		// Plating
		float swayX = 0.f, swayY = 0.f;
		std::vector<std::string> parts;
		PlatingInput plate;
		int wantedSalt = 0;
		std::string taste;
		/** What the guest of this plate asked for, in their words. */
		std::string wish;

		/** WindowScale above 1 makes timing more forgiving (Kitchen.PerfectWindow, Bar.PourWindow). Pace above 1 (Kitchen.PrepSpeed) needs fewer cuts, turns or presses. */
		void StartOp(const Data& D, int Op, float WindowScale, bool bEasyHands, float Pace = 1.f);
		void StartDrink(const Data& D, int Drink, float WindowScale, bool bEasyHands);
		/** With bHint (Kitchen.SeasoningHint) the taste is exact: without it, one pinch too much goes unnoticed. Wish is an index into Data::requests. */
		void StartPlating(const Data& D, int Dish, float WindowScale, bool bEasyHands, bool bHint = false, int Wish = -1, int Table = -1);

		void Tick(float Seconds);
		/** Main button down and up. */
		void Press();
		void Release();
		/** Mouse or stick movement this frame, any unit. Only its direction matters. */
		void Move(float X, float Y, float Seconds);
		// Plating extras
		void AddSalt();
		void AddGarnish();
		void ToggleOil();
		void ToggleCheese();
		void Wipe();
		void FinishPlating();

		bool IsActive() const { return kind != SkillKind::None && !bDone; }

	private:
		float scale = 1.f;
		bool bEasy = false, bExact = false;
		float lastX = 0.f, lastY = 0.f, quiet = 0.f;
		void Begin(SkillKind Kind, const std::string& Title, const std::string& Hint, float WindowScale, bool bEasyHands);
		void Mark(float Value);
		void Close();
		void Taste();
	};
}
