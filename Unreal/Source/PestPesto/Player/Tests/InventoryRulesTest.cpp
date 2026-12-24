// Not part of the game build (see the guard). Run: g++ -std=c++20 -DPEST_STANDALONE_TESTS -I. Tests/InventoryRulesTest.cpp -o /tmp/inv && /tmp/inv
#ifdef PEST_STANDALONE_TESTS
#include "InventoryRules.h"

#include <cstdio>
#include <random>

using namespace PestInventory;
static int Fails = 0;
#define CHECK(X) do { if (!(X)) { ++Fails; std::printf("FAIL line %d: %s\n", __LINE__, #X); } } while (0)

int main()
{
	FStacks S(3);
	CHECK(Add(S, 5, 70, 0, 64) == 0 && S[0].Count == 64 && S[1].Count == 6);
	CHECK(Add(S, 5, 10, 1, 64) == 0 && S[2].Grade == 1 && S[2].Count == 10);      // another grade takes its own slot
	CHECK(Add(S, 7, 1, 0, 64) == 1);                                                // full
	CHECK(Add(S, 5, 60, 0, 64) == 2);
	CHECK(CountOf(S, 5) == 138);
	CHECK(Remove(S, 5, 130) == 130 && S[2].Count == 8 && S[0].Empty());             // plain goes first
	CHECK(Remove(S, 5, 20) == 8 && CountOf(S, 5) == 0);

	FStack A{1, 60, 0}, C{1, 10, 0};
	Click(A, C, 64); CHECK(A.Count == 64 && C.Count == 6);
	Click(A, C, 64); CHECK(A.Count == 6 && C.Count == 64);                          // full stack: swap
	FStack E; Click(E, C, 64); CHECK(E.Count == 64 && C.Empty());
	Click(E, C, 64); CHECK(E.Empty() && C.Count == 64);
	FStack F{1, 5, 1}; Click(F, C, 64); CHECK(F.Grade == 0 && C.Grade == 1);        // grades never mix

	FStack H{1, 5, 1}, P;
	ClickPart(H, P, 64); CHECK(H.Count == 2 && P.Count == 3 && P.Grade == 1);       // half, rounded up
	ClickPart(H, P, 64); CHECK(H.Count == 3 && P.Count == 2);                       // puts down one
	FStack Other{2, 4, 0}; ClickPart(Other, P, 64); CHECK(Other.Count == 4 && P.Count == 2);
	FStack Fresh; ClickPart(Fresh, P, 64); ClickPart(Fresh, P, 64); CHECK(Fresh.Count == 2 && Fresh.Grade == 1 && P.Empty());
	FStack Full{1, 64, 0}, One{1, 1, 0}; ClickPart(Full, One, 64); CHECK(Full.Count == 64 && One.Count == 1);
	FStack Nothing; ClickPart(Nothing, P, 64); CHECK(Nothing.Empty() && P.Empty());
	ClickPart(One, P, 64); CHECK(One.Empty() && P.Count == 1);

	FStacks R(4); R[0] = {1, 60, 0}; R[1] = {2, 64, 0}; R[3] = {1, 10, 0};
	FStacks Over = Resize(R, 2, [](int) { return 64; });
	CHECK(R.size() == 2 && R[0].Count == 64 && Over.size() == 1 && Over[0].Count == 6);
	CHECK(Resize(R, 5, [](int) { return 64; }).empty() && R.size() == 5);

	// nothing is ever created or lost, whatever the clicks
	std::mt19937 Rng(1);
	for (int Round = 0; Round < 200; ++Round)
	{
		FStacks G(8); FStack Cur; int In = 0, Out = 0;
		for (int I = 0; I < 200; ++I)
		{
			const int Op = Rng() % 4, Item = Rng() % 3, N = 1 + Rng() % 80;
			if (Op == 0) In += N - Add(G, Item, N, Rng() % 3, 64);
			else if (Op == 1) Out += Remove(G, Item, N);
			else if (Op == 2) ClickPart(G[Rng() % 8], Cur, 64);
			else Click(G[Rng() % 8], Cur, 64);
			int Now = Cur.Empty() ? 0 : Cur.Count;
			for (const FStack& X : G) { CHECK(X.Count >= 0 && X.Count <= 64); Now += X.Count; }
			CHECK(Now == In - Out);
		}
	}
	std::printf(Fails ? "%d failed\n" : "all passed\n", Fails);
	return Fails != 0;
}
#endif
