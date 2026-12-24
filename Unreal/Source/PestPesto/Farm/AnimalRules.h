// Rules of the animal pens. Plain C++ with no Unreal types, so they can be tested without the engine: tools/farm_sim/run.sh
// Numbers are balanced with tools/balance (Docs/Design/Balance.md). Design: Docs/Design/Farming.md, "Animals"
#pragma once

namespace AnimalRules
{
	enum EGrade : int { Plain = 0, Fine = 1, Superb = 2 };
	enum class EAction : unsigned char { None, Collect, Feed, Pet };

	constexpr float StartHappy = 60.f;         // the pens' listed times are for this happiness
	constexpr float LossPerSecond = 100.f / 900.f;
	constexpr float FeedBelow = 80.f;          // fuller animals refuse food, so none is wasted
	constexpr float PetBelow = 95.f, PetGain = 10.f, PetGap = 60.f;
	constexpr float FeedGain = 25.f, FavouriteGain = 45.f;
	constexpr float FineAt = 45.f, SuperbAt = 75.f;     // average happiness while the product was made
	constexpr float AwayFloor = 40.f;          // time in the arena never makes them sadder than this
	constexpr int MaxReady = 3;                // rounds of products that wait in the pen

	struct FMods { float Speed = 1.f, Loss = 1.f; };      // upgrades. Loss can be 0.

	struct FPen
	{
		float Happy = StartHappy;
		float Progress = 0.f;                  // 0 to 1 of the next round
		float HappyTime = 0.f, Time = 0.f;     // for the average of this round
		float PetWait = 0.f;
		int Ready = 0, ReadyGrade = Superb;    // rounds waiting, and the lowest grade among them
	};

	inline float Clamp100(float V) { return V < 0.f ? 0.f : V > 100.f ? 100.f : V; }

	// 0.4 when miserable, 1 at the start value, 1.4 when happy. Neglect slows animals down, it never stops or hurts them.
	inline float WorkSpeed(const FPen& P) { return 0.4f + P.Happy / 100.f; }

	inline void Tick(FPen& P, float Every, float Dt, const FMods& M)
	{
		P.PetWait = P.PetWait > Dt ? P.PetWait - Dt : 0.f;
		P.Happy = Clamp100(P.Happy - LossPerSecond * M.Loss * Dt);
		if (P.Ready >= MaxReady || Every <= 0.f) return;
		P.HappyTime += P.Happy * Dt;
		P.Time += Dt;
		P.Progress += WorkSpeed(P) * M.Speed * Dt / Every;
		if (P.Progress < 1.f) return;
		const float Average = P.HappyTime / P.Time;
		const int Grade = Average >= SuperbAt ? Superb : Average >= FineAt ? Fine : Plain;
		if (P.Ready == 0 || Grade < P.ReadyGrade) P.ReadyGrade = Grade;
		++P.Ready;
		P.Progress = P.HappyTime = P.Time = 0.f;
	}

	inline void Away(FPen& P, float Every, float Seconds, const FMods& M)
	{
		const float Floor = P.Happy < AwayFloor ? P.Happy : AwayFloor;
		for (float T = 0.f; T < Seconds; T += 1.f)
		{
			Tick(P, Every, 1.f, M);
			if (P.Happy < Floor) P.Happy = Floor;
			if (P.Ready >= MaxReady && P.Happy <= Floor) break;
		}
		P.PetWait = P.PetWait > Seconds ? P.PetWait - Seconds : 0.f;
	}

	inline bool Feed(FPen& P, bool bFavourite)
	{
		if (P.Happy >= FeedBelow) return false;
		P.Happy = Clamp100(P.Happy + (bFavourite ? FavouriteGain : FeedGain));
		return true;
	}

	inline bool Pet(FPen& P)
	{
		if (P.PetWait > 0.f || P.Happy >= PetBelow) return false;
		P.Happy = Clamp100(P.Happy + PetGain);
		P.PetWait = PetGap;
		return true;
	}

	// How many of one product a collection gives. Roll is 0 to 1 and decides about the part of a product that is left over.
	inline int Amount(int Listed, int Rounds, int Animals, int ListedAnimals, float Roll)
	{
		const float Exact = float(Listed * Rounds * Animals) / float(ListedAnimals > 0 ? ListedAnimals : 1);
		const int Whole = int(Exact);
		return Whole + (Roll < Exact - float(Whole) ? 1 : 0);
	}

	inline EAction NextAction(const FPen& P, bool bHasFood, bool bCanPet)
	{
		if (P.Ready > 0) return EAction::Collect;
		if (bHasFood && P.Happy < FeedBelow) return EAction::Feed;
		if (bCanPet && P.PetWait <= 0.f && P.Happy < PetBelow) return EAction::Pet;
		return EAction::None;
	}
}
