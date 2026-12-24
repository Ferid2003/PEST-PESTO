// Rules of the farming system. Plain C++ with no Unreal types, so they can be tested without the engine:
//   tools/farm_sim/run.sh
// The Unreal side (FarmPlotComponent) only feeds these functions and shows the result.
// Numbers are balanced with tools/balance (Docs/Design/Balance.md). Design: Docs/Design/Farming.md
#pragma once

namespace FarmRules
{
	enum EStage : int { Empty = 0, Ripe = 4, Withered = 5 };        // stages 1 to 3 are growing
	enum EGrade : int { Plain = 0, Fine = 1, Superb = 2 };
	enum class EAction : unsigned char { None, Harvest, Pest, Weed, Job, Compost, Till, Plant, Water };

	constexpr float MoistMin = 30.f;           // below this the soil counts as dry
	constexpr float WaterPrompt = 45.f;        // the player is offered water below this
	constexpr float SprinklerLevel = 50.f;     // a sprinkler holds the soil here
	constexpr float DrySpeed = 0.5f, WeedSpeed = 0.85f, PestSpeed = 0.85f, PoorSpeed = 0.85f;
	constexpr float Poor = 25.f, Rich = 60.f;  // fertility limits
	constexpr float HarvestCost = 15.f;        // fertility used by the last harvest of a plant
	constexpr float RepeatCost = 30.f;         // the same, when the family repeats on this plot
	constexpr float PickCost = 5.f;            // fertility used by each earlier picking
	constexpr float RestPerSecond = 0.05f;     // an empty plot slowly recovers
	constexpr float CompostPower = 40.f;
	constexpr float WeedEvery = 30.f, WeedChance = 0.04f;
	constexpr float FineScore = 50.f, SuperbScore = 85.f;
	constexpr float PeakSeconds = 780.f;       // a ripe crop keeps its grade this long
	constexpr float FreshSeconds = 90.f;       // wild finds are superb when picked this soon
	constexpr float WitherSeconds = 1800.f;    // and withers after this long (one game day)

	struct FCrop
	{
		float Grow = 240.f, Regrow = 0.f;      // seconds to ripe when watered
		int Pickings = 1;                      // harvests before the plant is spent; 0 = never spent (trees)
		int Yield = 1;
		float Thirst = 0.45f;                  // moisture lost per second
		bool bHasJob = false, bJobClearsPest = false, bTree = false;
		bool bWild = false;                    // mushrooms and truffles: a place in the woods that needs no care
		int JobStage = 0;
		float PestChance = 0.f;
	};

	// Upgrade and weather multipliers. The defaults change nothing.
	struct FMods
	{
		float Growth = 1.f, WaterUse = 1.f, WeedChance = 1.f, PestChance = 1.f, WitherTime = 1.f, PeakTime = 1.f;
		float QualityAdd = 0.f, GiantChance = 0.f;
		int ExtraPickings = 0;
	};

	struct FPlot
	{
		bool bTilled = false;
		int Stage = Empty;
		float Progress = 0.f;                  // 0 to 1 inside the current stage
		float Moisture = 0.f, Fertility = 50.f;
		bool bWeeds = false, bPest = false, bJobDone = false, bCompanion = false, bRepeat = false, bRegrowing = false, bSprinkled = false, bGiant = false;
		int Picked = 0;
		float Grown = 0.f, Moist = 0.f, Clean = 0.f;   // seconds of growth, and how many were moist and free of weeds and pests
		float RipeFor = 0.f, WeedClock = 0.f;
		float SoilScore = 0.5f;                // 0, 0.5 or 1, fixed when growth starts
	};

	inline float Min(float A, float B) { return A < B ? A : B; }
	inline float Max(float A, float B) { return A > B ? A : B; }
	inline bool IsGrowing(const FPlot& P) { return P.Stage > Empty && P.Stage < Ripe; }
	inline bool IsJobDue(const FPlot& P, const FCrop& C) { return IsGrowing(P) && C.bHasJob && P.Stage >= C.JobStage && !P.bJobDone; }

	// Neglect only slows a crop down. It never kills it.
	inline float GrowthSpeed(const FPlot& P, const FMods& M)
	{
		float S = M.Growth;
		if (P.Moisture < MoistMin) S *= DrySpeed;
		if (P.bWeeds) S *= WeedSpeed;
		if (P.bPest) S *= PestSpeed;
		if (P.Fertility < Poor) S *= PoorSpeed;
		return S;
	}

	// Care score, 0 to 100. A crop without a job gets those points for free.
	inline float Score(const FPlot& P, const FCrop& C, const FMods& M)
	{
		if (C.bWild) return Min(100.f, (P.RipeFor <= FreshSeconds ? 90.f : 60.f) + M.QualityAdd);
		const float Care = P.Grown > 0.f ? (40.f * P.Moist + 20.f * P.Clean) / P.Grown : 60.f;   // grown in an instant by an upgrade
		float S = Care + 20.f * P.SoilScore;
		if (P.bJobDone || !C.bHasJob) S += 20.f;
		if (P.bCompanion) S += 10.f;
		return Min(100.f, S + M.QualityAdd);
	}

	inline int Grade(const FPlot& P, const FCrop& C, const FMods& M)
	{
		if (P.RipeFor > PeakSeconds * M.PeakTime) return Plain;
		const float S = Score(P, C, M);
		return S >= SuperbScore ? Superb : S >= FineScore ? Fine : Plain;
	}

	inline void StartGrowth(FPlot& P)
	{
		P.Progress = P.Grown = P.Moist = P.Clean = P.RipeFor = P.WeedClock = 0.f;
		P.bJobDone = false;
		P.SoilScore = P.Fertility >= Rich ? 1.f : P.Fertility < Poor ? 0.f : 0.5f;
	}

	inline bool Till(FPlot& P)
	{
		if (P.Stage != Empty || P.bTilled) return false;
		return P.bTilled = true;
	}

	inline bool Plant(FPlot& P, bool bSameFamilyAsLast, bool bCompanion)
	{
		if (P.Stage != Empty || !P.bTilled) return false;
		P.Stage = 1;
		P.bRepeat = bSameFamilyAsLast;
		P.bCompanion = bCompanion;
		P.bRegrowing = false;
		P.Picked = 0;
		StartGrowth(P);
		return true;
	}

	inline bool Water(FPlot& P)
	{
		if (P.Moisture >= 95.f) return false;
		P.Moisture = 100.f;
		return true;
	}

	inline bool Compost(FPlot& P, float PowerMult = 1.f)
	{
		if (P.Fertility >= 95.f) return false;
		P.Fertility = Min(100.f, P.Fertility + CompostPower * PowerMult);
		if (P.Stage == 1 && P.Fertility >= Rich) P.SoilScore = 1.f;      // still in time for this crop
		return true;
	}

	inline bool DoJob(FPlot& P, const FCrop& C)
	{
		if (!IsJobDue(P, C)) return false;
		P.bJobDone = true;
		if (C.bJobClearsPest) P.bPest = false;
		return true;
	}

	template <typename TRoll>
	void Ripen(FPlot& P, const FCrop& C, const FMods& M, TRoll&& Roll)
	{
		P.Progress = 0.f;
		P.bWeeds = P.bPest = false;
		P.bGiant = !C.bTree && M.GiantChance > 0.f && Roll() < M.GiantChance && Grade(P, C, M) == Superb;
	}

	// Server only. Roll() returns 0 to 1.
	template <typename TRoll>
	void Tick(FPlot& P, const FCrop* C, float Dt, const FMods& M, TRoll&& Roll)
	{
		if (P.Stage == Empty) P.Fertility = Min(100.f, P.Fertility + RestPerSecond * Dt);
		P.Moisture = Max(P.bSprinkled ? SprinklerLevel : 0.f, P.Moisture - (C ? C->Thirst : 0.2f) * M.WaterUse * Dt);
		if (!C) return;
		if (P.Stage == Ripe)
		{
			P.RipeFor += Dt;
			if (!C->bTree && P.RipeFor >= WitherSeconds * M.WitherTime) P.Stage = Withered;
			return;
		}
		if (!IsGrowing(P)) return;
		P.Grown += Dt;
		if (P.Moisture >= MoistMin) P.Moist += Dt;
		if (!P.bWeeds && !P.bPest) P.Clean += Dt;
		P.WeedClock += Dt;
		if (P.WeedClock >= WeedEvery && !C->bWild)
		{
			P.WeedClock -= WeedEvery;
			if (!P.bWeeds && Roll() < WeedChance * M.WeedChance) P.bWeeds = true;
		}
		const float Length = P.bRegrowing ? C->Regrow : C->Grow / 3.f;     // regrowth is the single step from 3 to ripe
		P.Progress += Dt * (C->bWild ? M.Growth : GrowthSpeed(P, M)) / Length;
		if (P.Progress < 1.f) return;
		P.Progress = 0.f;
		++P.Stage;
		if (P.Stage == 3 && Roll() < C->PestChance * M.PestChance * (P.bCompanion ? 0.5f : 1.f)) P.bPest = true;
		if (P.Stage == Ripe) Ripen(P, *C, M, Roll);
	}

	// An upgrade grows the plant at once by a share of its full growth.
	template <typename TRoll>
	void Boost(FPlot& P, const FCrop& C, float Share, const FMods& M, TRoll&& Roll)
	{
		if (!IsGrowing(P)) return;
		P.Progress += Share * (P.bRegrowing ? 1.f : 3.f) + 0.0001f;
		while (P.Progress >= 1.f && P.Stage < Ripe) { P.Progress -= 1.f; ++P.Stage; }
		if (P.Stage == Ripe) Ripen(P, C, M, Roll);
	}

	struct FHarvest { bool bDone = false; bool bWithered = false; bool bPlantGone = false; int Count = 0; int Grade = Plain; };

	inline void Clear(FPlot& P)
	{
		P.Stage = Empty;
		P.Progress = 0.f;
		P.bTilled = P.bWeeds = P.bPest = P.bCompanion = P.bRegrowing = P.bGiant = false;
	}

	inline FHarvest Harvest(FPlot& P, const FCrop& C, const FMods& M)
	{
		FHarvest H;
		if (P.Stage == Withered)
		{
			Clear(P);
			H.bDone = H.bWithered = H.bPlantGone = true;
			return H;
		}
		if (P.Stage != Ripe) return H;
		H.bDone = true;
		H.Grade = Grade(P, C, M);
		H.Count = C.Yield + (H.Grade == Superb ? 1 : 0);
		if (P.bGiant) H.Count *= 3;
		P.bGiant = false;
		++P.Picked;
		const bool bStays = C.Pickings == 0 || (C.Regrow > 0.f && P.Picked < C.Pickings + M.ExtraPickings);
		P.Fertility = Max(0.f, P.Fertility - (bStays ? PickCost : P.bRepeat ? RepeatCost : HarvestCost));
		if (bStays)
		{
			P.Stage = 3;
			P.bRegrowing = true;
			StartGrowth(P);
		}
		else
		{
			Clear(P);
			H.bPlantGone = true;
		}
		return H;
	}

	// Time spent in the arena. Crops keep growing, but the team never comes home to a withered or stale field.
	template <typename TRoll>
	void Away(FPlot& P, const FCrop* C, float Seconds, const FMods& M, TRoll&& Roll)
	{
		for (float T = 0.f; T < Seconds && P.Stage < Ripe; T += 1.f) Tick(P, C, 1.f, M, Roll);
	}

	// An orchard tree is there from the start: it never needs tilling or planting.
	inline void PlaceTree(FPlot& P)
	{
		P.bTilled = P.bRegrowing = true;
		P.Stage = 3;
		StartGrowth(P);
	}

	// The one thing the use key does on this plot. The right tool comes to the hand by itself.
	inline EAction NextAction(const FPlot& P, const FCrop* C, bool bHoldsSeed, bool bHoldsCompost, bool bHasWater)
	{
		if (P.Stage >= Ripe) return EAction::Harvest;
		if (C && C->bWild) return EAction::None;
		if (P.bPest) return EAction::Pest;
		if (P.bWeeds) return EAction::Weed;
		if (C && IsJobDue(P, *C)) return EAction::Job;
		if (bHoldsCompost && P.Fertility < 95.f) return EAction::Compost;
		if (P.Stage == Empty) return !P.bTilled ? EAction::Till : bHoldsSeed ? EAction::Plant : EAction::None;
		return P.Moisture < WaterPrompt && bHasWater ? EAction::Water : EAction::None;
	}
}
