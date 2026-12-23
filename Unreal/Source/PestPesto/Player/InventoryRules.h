// How stacks behave: adding, taking, clicking and resizing. Plain C++, so it is tested without the engine:
//   g++ -std=c++20 -DPEST_STANDALONE_TESTS -I. Tests/InventoryRulesTest.cpp -o /tmp/inv && /tmp/inv
#pragma once

#include <algorithm>
#include <utility>
#include <vector>

namespace PestInventory
{
	struct FStack
	{
		int Item = -1;
		int Count = 0;
		int Grade = 0;      // 0 Plain, 1 Fine, 2 Superb

		bool Empty() const { return Count <= 0 || Item < 0; }
		bool Same(int OtherItem, int OtherGrade) const { return !Empty() && Item == OtherItem && Grade == OtherGrade; }
		void Clear() { Item = -1; Count = 0; Grade = 0; }
	};

	using FStacks = std::vector<FStack>;

	/** Tops up matching stacks first, then fills empty slots. Returns what didn't fit. */
	inline int Add(FStacks& Slots, int Item, int Count, int Grade, int MaxStack, bool bOnlyTopUp = false)
	{
		if (Item < 0 || MaxStack < 1) return Count;
		for (FStack& S : Slots)
		{
			if (Count <= 0) break;
			if (!S.Same(Item, Grade)) continue;
			const int Put = std::clamp(MaxStack - S.Count, 0, Count);
			S.Count += Put;
			Count -= Put;
		}
		if (bOnlyTopUp) return Count;
		for (FStack& S : Slots)
		{
			if (Count <= 0) break;
			if (!S.Empty()) continue;
			const int Put = std::min(MaxStack, Count);
			S = {Item, Put, Grade};
			Count -= Put;
		}
		return std::max(Count, 0);
	}

	inline int CountOf(const FStacks& Slots, int Item)
	{
		int Sum = 0;
		for (const FStack& S : Slots) if (!S.Empty() && S.Item == Item) Sum += S.Count;
		return Sum;
	}

	/** Takes the lowest grade first, so good produce isn't wasted. Returns how many were taken. */
	inline int Remove(FStacks& Slots, int Item, int Count)
	{
		int Taken = 0;
		for (int Grade = 0; Grade <= 2; ++Grade)
			for (FStack& S : Slots)
			{
				if (Taken >= Count) return Taken;
				if (!S.Same(Item, Grade)) continue;
				const int Take = std::min(S.Count, Count - Taken);
				S.Count -= Take;
				Taken += Take;
				if (S.Count == 0) S.Clear();
			}
		return Taken;
	}

	/** A click with the cursor: pick up, put down, merge or swap. */
	inline void Click(FStack& Slot, FStack& Cursor, int MaxStack)
	{
		if (Cursor.Empty() || Slot.Empty() || !Slot.Same(Cursor.Item, Cursor.Grade) || Slot.Count >= MaxStack)
		{
			if (Slot.Empty()) Slot.Clear();
			if (Cursor.Empty()) Cursor.Clear();
			std::swap(Slot, Cursor);
			return;
		}
		const int Put = std::min(MaxStack - Slot.Count, Cursor.Count);
		Slot.Count += Put;
		Cursor.Count -= Put;
		if (Cursor.Count == 0) Cursor.Clear();
	}

	/** A right click: an empty cursor picks up half, a full one puts down one. */
	inline void ClickPart(FStack& Slot, FStack& Cursor, int MaxStack)
	{
		if (Cursor.Empty())
		{
			if (Slot.Empty()) return;
			Cursor = {Slot.Item, (Slot.Count + 1) / 2, Slot.Grade};
			Slot.Count -= Cursor.Count;
			if (Slot.Count == 0) Slot.Clear();
			return;
		}
		if (Slot.Empty()) Slot = {Cursor.Item, 0, Cursor.Grade};
		else if (!Slot.Same(Cursor.Item, Cursor.Grade)) return;
		if (Slot.Count >= MaxStack) return;
		++Slot.Count;
		if (--Cursor.Count == 0) Cursor.Clear();
	}

	/** Grows, or shrinks and moves what was in the lost slots into the remaining ones. Returns what no longer fits. */
	template <typename MaxOf>
	FStacks Resize(FStacks& Slots, int Num, MaxOf&& MaxStackOf)
	{
		FStacks Homeless, Over;
		Num = std::max(Num, 0);
		for (int I = Num; I < static_cast<int>(Slots.size()); ++I) if (!Slots[I].Empty()) Homeless.push_back(Slots[I]);
		Slots.resize(Num);
		for (FStack S : Homeless)
		{
			S.Count = Add(Slots, S.Item, S.Count, S.Grade, MaxStackOf(S.Item));
			if (S.Count > 0) Over.push_back(S);
		}
		return Over;
	}
}
