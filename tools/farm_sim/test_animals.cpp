// Tests for the rules of the animal pens. Run: tools/farm_sim/run.sh
#include "../../Unreal/Source/PestPesto/Farm/AnimalRules.h"
#include <cmath>
#include <cstdio>
using namespace AnimalRules;

static int fails = 0;
#define CHECK(cond) do { if (!(cond)) { ++fails; printf("FAIL line %d: %s\n", __LINE__, #cond); } } while (0)

static int untilReady(FPen& p, const FMods& m, bool care)
{
	int t = 0;
	for (; t < 9000 && p.Ready == 0; ++t)
	{
		if (care) { Feed(p, true); Pet(p); }
		Tick(p, 60.f, 1.f, m);
	}
	return t;
}

int main()
{
	const FMods none;
	FMods still; still.Loss = 0.f;                       // Happy Pasture
	FPen p;
	CHECK(std::abs(untilReady(p, still, false) - 60) <= 1 && p.Happy == StartHappy && p.ReadyGrade == Fine);

	p = FPen(); p.Happy = 100.f;                         // happy animals are faster and give the best grade
	CHECK(untilReady(p, none, true) < 50 && p.ReadyGrade == Superb);
	p = FPen(); p.Happy = 0.f;                           // sad ones are slow and plain, but never stop
	const int slow = untilReady(p, none, false);
	CHECK(slow > 140 && slow < 160 && p.ReadyGrade == Plain);

	FMods quick; quick.Speed = 2.f; quick.Loss = 0.f;
	p = FPen(); CHECK(std::abs(untilReady(p, quick, false) - 30) <= 1);

	p = FPen(); for (int i = 0; i < 5000; ++i) Tick(p, 60.f, 1.f, none);
	CHECK(p.Ready == MaxReady && p.Happy == 0.f);        // products wait, but don't pile up without end

	p = FPen(); p.Happy = 100.f; Away(p, 60.f, 7200.f, none);
	CHECK(p.Happy == AwayFloor && p.Ready == MaxReady);
	p.Happy = 10.f; Away(p, 60.f, 7200.f, none); CHECK(p.Happy == 10.f);     // being away doesn't cheer them up either

	p = FPen(); p.Happy = 50.f;
	CHECK(Pet(p) && p.Happy == 60.f && !Pet(p));         // one pet, then a pause
	for (int i = 0; i < PetGap; ++i) Tick(p, 60.f, 1.f, still);
	CHECK(Pet(p) && Feed(p, true) && p.Happy == 100.f && !Feed(p, false));

	CHECK(Amount(3, 1, 4, 4, .99f) == 3 && Amount(3, 1, 5, 4, .74f) == 4 && Amount(3, 1, 5, 4, .76f) == 3);
	CHECK(Amount(2, 3, 3, 2, .0f) == 9 && Amount(1, 1, 3, 3, .0f) == 1);

	p = FPen(); p.Happy = 50.f;
	CHECK(NextAction(p, true, true) == EAction::Feed && NextAction(p, false, true) == EAction::Pet && NextAction(p, false, false) == EAction::None);
	p.Ready = 1; CHECK(NextAction(p, true, true) == EAction::Collect);
	printf(fails ? "%d checks failed\n" : "All animal rule tests passed\n", fails);
	return fails != 0;
}
