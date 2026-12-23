// Numbers for the player from Content/Data/player.json. Missing values keep the defaults below.
#pragma once

#include "CoreMinimal.h"

struct FPestPlayerColour
{
	FName Name;
	FLinearColor Apron = FLinearColor::White, Scarf = FLinearColor::White;
};

struct FPestPlayerTuning
{
	float SprintFactor = 1.55f, CarryFactor = 0.85f, WorkFactor = 0.45f, UseFactor = 0.6f;
	float DashSpeed = 1500.f, DashLift = 160.f, DashCooldown = 4.f;
	float HangSeconds = 0.7f, HangGravity = 0.18f;
	float WallJumpReach = 65.f, WallJumpPush = 520.f, WallJumpUp = 480.f;
	int32 QuickSlots = 4, QuickSlotsMax = 6;
	float UseSeconds = 1.2f, ThrowReach = 1200.f, PlaceReach = 350.f;
	float HighFiveReach = 150.f, HighFiveClapAt = 0.45f, HighFiveCooldown = 1.5f;
	TArray<FPestPlayerColour> Colours;

	static const FPestPlayerTuning& Get();
};
