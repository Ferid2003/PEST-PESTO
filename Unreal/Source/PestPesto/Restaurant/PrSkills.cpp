#include "PrSkills.h"

#include <algorithm>
#include <cmath>

namespace pr
{
	namespace SkillDetail
	{
		static float Limit(float Value, float Low, float High) { return std::max(Low, std::min(High, Value)); }
		static constexpr float Pi2 = 6.2831853f;
	}

	using namespace SkillDetail;

	void SkillGame::Begin(SkillKind Kind, const std::string& Title, const std::string& Hint, float WindowScale, bool bEasyHands)
	{
		*this = SkillGame();
		kind = Kind;
		title = Title;
		hint = Hint;
		scale = std::max(.5f, WindowScale) * (bEasyHands ? 1.8f : 1.f);
		bEasy = bEasyHands;
	}

	void SkillGame::StartOp(const Data& D, int Op, float WindowScale, bool bEasyHands, float Pace)
	{
		const OpDef& Step = D.ops[Op];
		const int Repeats = std::max(2, static_cast<int>(std::lround(static_cast<float>(Step.repeats) / std::max(.5f, Pace))));
		if (Step.skill == Skill::Chop)
		{
			Begin(SkillKind::Rhythm, Step.name, "Cut when the blade meets the line", WindowScale, bEasyHands);
			total = Repeats;
			beat = 60.f / std::max(30.f, Step.pace);
			// One free beat to find the rhythm.
			phase = -beat;
		}
		else if (Step.skill == Skill::Grind)
		{
			Begin(SkillKind::Circle, Step.name, "Circle with a steady hand", WindowScale, bEasyHands);
			wantedTurns = static_cast<float>(Repeats);
			wantedSpeed = std::max(.4f, Step.pace);
		}
		else
		{
			Begin(SkillKind::Press, Step.name, "Press as the ring closes", WindowScale, bEasyHands);
			total = Repeats;
			beat = .85f;
			phase = -beat * .5f;
		}
		for (const Need& Entry : Step.inputs) { if (foods.size() < 3 && D.items[Entry.item].kind != ItemKind::Basic) { foods.push_back(D.items[Entry.item].id); } }
	}

	void SkillGame::StartDrink(const Data& D, int Drink, float WindowScale, bool bEasyHands)
	{
		const DrinkDef& Def = D.drinks[Drink];
		if (Def.skill == Skill::Pour)
		{
			Begin(SkillKind::Pour, Def.name, "Hold to pour, let go at the line", WindowScale, bEasyHands);
			target = Def.fill;
			rate = Def.rate * .5f;
			window = .035f;
		}
		else if (Def.skill == Skill::Press)
		{
			Begin(SkillKind::Press, Def.name, "Press as the ring closes", WindowScale, bEasyHands);
			total = std::max(1, Def.presses);
			beat = .7f;
			phase = -beat * .5f;
		}
		else
		{
			Begin(SkillKind::Stop, Def.name, Def.skill == Skill::Espresso ? "Stop the shot while it runs golden" : "Lift it out when the colour is right", WindowScale, bEasyHands);
			target = Def.time;
			window = Def.window * .5f;
			rate = 1.f;
		}
		foods.push_back(Def.id);
	}

	void SkillGame::StartPlating(const Data& D, int Dish, float WindowScale, bool bEasyHands, bool bHint, int Wish, int Table)
	{
		const DishDef& Def = D.dishes[Dish];
		Begin(SkillKind::Plating, Def.name, "Place each part in the middle of the plate", WindowScale, bEasyHands);
		// Oil is drizzled with its own key, so a guest can ask for none.
		for (const Need& Entry : Def.inputs) { if (parts.size() < 3 && D.items[Entry.item].id != "OliveOil") { parts.push_back(D.items[Entry.item].name); foods.push_back(D.items[Entry.item].id); } }
		total = static_cast<int>(parts.size());
		const RequestDef* Asked = Wish >= 0 ? &D.requests[Wish] : nullptr;
		wantedSalt = SaltFor(Def, Asked);
		if (Asked) { wish = (Table >= 0 ? "Table " + std::to_string(Table + 1) + ": " : std::string()) + Asked->say; }
		plate = PlatingInput();
		// Someone who asked for less salt notices a pinch too much, so the cook does too.
		bExact = bHint || (Asked && Asked->check == "salt");
		plate.garnish = 0;
		plate.bWiped = false;
		Taste();
	}

	void SkillGame::Mark(float Value)
	{
		marks.push_back(Value);
		lastHit = Value >= 92.f ? 2 : (Value >= 45.f ? 1 : 0);
		lastHitAge = 0.f;
	}

	void SkillGame::Close()
	{
		if (!marks.empty())
		{
			float Sum = 0.f;
			for (const float Entry : marks) { Sum += Entry; }
			score = Sum / static_cast<float>(marks.size());
		}
		// Easy hands is a comfort setting: always decent food, perfect still takes care.
		if (bEasy) { score = std::max(75.f, score); }
		score = Limit(score, 0.f, 100.f);
		bDone = true;
	}

	void SkillGame::Tick(float Seconds)
	{
		if (!IsActive()) { return; }
		time += Seconds;
		lastHitAge += Seconds;
		switch (kind)
		{
		case SkillKind::Rhythm:
		case SkillKind::Press:
			phase += Seconds;
			// Beat number N falls at N * beat. Half a beat late counts as missed.
			while (!bDone && phase > (static_cast<float>(done) + .5f) * beat)
			{
				Mark(0.f);
				++done;
				if (done >= total) { Close(); }
			}
			break;
		case SkillKind::Circle:
			quiet += Seconds;
			if (quiet > .12f) { speed = std::max(0.f, speed - Seconds * 4.f); }
			if (turned >= wantedTurns)
			{
				score = 30.f + 70.f * Limit(inBand / wantedTurns * 1.08f, 0.f, 1.f);
				Close();
			}
			break;
		case SkillKind::Pour:
			if (bHolding) { level += rate * Seconds * Limit(.35f + level * 1.6f, .35f, 1.f); }
			if (level >= 1.f) { level = 1.f; score = 20.f; Close(); }
			break;
		case SkillKind::Stop:
			level += Seconds;
			if (level > target + window * scale * 5.f) { score = 25.f; Close(); }
			break;
		case SkillKind::Plating:
			swayX = std::sin(time * 1.9f) * .62f + std::sin(time * 3.1f + 1.f) * .22f;
			swayY = std::cos(time * 1.5f) * .5f + std::sin(time * 2.7f) * .2f;
			break;
		default: break;
		}
	}

	void SkillGame::Press()
	{
		if (!IsActive()) { return; }
		if (kind == SkillKind::Rhythm || kind == SkillKind::Press)
		{
			if (phase < -.5f * beat) { return; }
			const float Off = std::fabs(phase - static_cast<float>(done) * beat) / scale;
			// Within 60 ms is perfect, a fifth of a second is sloppy.
			Mark(Off <= .06f ? 100.f : Limit(100.f - (Off - .06f) * 420.f, 15.f, 100.f));
			if (++done >= total) { Close(); }
		}
		else if (kind == SkillKind::Pour) { bHolding = true; }
		else if (kind == SkillKind::Stop)
		{
			const float Off = std::fabs(level - target);
			score = Off <= window * scale ? 100.f : Limit(100.f - (Off - window * scale) * 28.f, 25.f, 100.f);
			Close();
		}
		else if (kind == SkillKind::Plating && done < total)
		{
			const float Off = std::sqrt(swayX * swayX + swayY * swayY) / scale;
			Mark(Off <= .16f ? 100.f : Limit(108.f - Off * 90.f, 20.f, 100.f));
			if (++done >= total) { hint = "Season and garnish, then send it"; }
		}
	}

	void SkillGame::Release()
	{
		if (!IsActive() || kind != SkillKind::Pour || !bHolding) { return; }
		bHolding = false;
		// A short pour can be topped up. Over the line it's done.
		if (level < target - window * scale * 2.5f) { return; }
		const float Off = std::fabs(level - target);
		score = Off <= window * scale ? 100.f : Limit(100.f - (Off - window * scale) * 420.f, 20.f, 100.f);
		Close();
	}

	void SkillGame::Move(float X, float Y, float Seconds)
	{
		if (!IsActive() || kind != SkillKind::Circle || Seconds <= 0.f) { return; }
		const float Length = std::sqrt(X * X + Y * Y);
		if (Length < 1e-3f) { return; }
		X /= Length;
		Y /= Length;
		if (lastX != 0.f || lastY != 0.f)
		{
			// The direction of a circling hand turns once per circle, wherever the hand is.
			const float Turn = std::fabs(std::atan2(lastX * Y - lastY * X, lastX * X + lastY * Y)) / Pi2;
			if (Turn < .3f)
			{
				angle += Turn * Pi2;
				const float Now = Turn / Seconds;
				speed += (Now - speed) * Limit(Seconds * 8.f, 0.f, 1.f);
				const float Before = turned;
				turned = std::min(wantedTurns, turned + Turn);
				if (std::fabs(speed - wantedSpeed) <= wantedSpeed * .35f * scale) { inBand += turned - Before; }
				if (Turn > .002f) { quiet = 0.f; }
			}
		}
		lastX = X;
		lastY = Y;
	}

	void SkillGame::Taste()
	{
		const int Off = plate.salt - wantedSalt;
		if (!bExact) { taste = Off < 0 ? "Needs salt" : (Off <= 1 ? "Tastes good" : "Too salty"); return; }
		taste = Off == 0 ? "Just right" : (Off < -1 ? "Bland" : (Off == -1 ? "Needs a pinch" : (Off == 1 ? "A little salty" : "Far too salty")));
	}

	void SkillGame::AddSalt() { if (IsActive() && kind == SkillKind::Plating) { plate.salt = plate.salt >= 4 ? 0 : plate.salt + 1; Taste(); } }
	void SkillGame::AddGarnish() { if (IsActive() && kind == SkillKind::Plating) { plate.garnish = plate.garnish >= 3 ? 0 : plate.garnish + 1; } }
	void SkillGame::ToggleOil() { if (IsActive() && kind == SkillKind::Plating) { plate.bOil = !plate.bOil; } }
	void SkillGame::ToggleCheese() { if (IsActive() && kind == SkillKind::Plating) { plate.bCheese = !plate.bCheese; } }
	void SkillGame::Wipe() { if (IsActive() && kind == SkillKind::Plating) { plate.bWiped = true; } }

	void SkillGame::FinishPlating()
	{
		if (!IsActive() || kind != SkillKind::Plating || done < total) { return; }
		Close();
		plate.placement = score;
	}
}
