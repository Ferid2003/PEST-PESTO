#include "Settings/PestGameViewport.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Fonts/SlateFontInfo.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "Misc/App.h"
#include "Restaurant/PestChefComponent.h"
#include "Settings/PestSettings.h"
#include "Settings/PestSettingsMenu.h"

APlayerController* UPestGameViewport::Player() const
{
	const UWorld* Level = GetWorld();
	const UGameInstance* Game = Level ? Level->GetGameInstance() : nullptr;
	return Game ? Game->GetFirstLocalPlayerController() : nullptr;
}

/** Cutting, stirring and the order cards use the keys and the mouse in their own way. */
static bool PestIsCooking(const APlayerController& PC)
{
	const UPestChefComponent* Chef = PC.FindComponentByClass<UPestChefComponent>();
	return Chef && Chef->IsBusy();
}

FKey UPestGameViewport::GameKeyFor(const FKey& Pressed, const APlayerController& PC) const
{
	const UPestSettings* Mine = UPestSettings::Get();
	if (!Mine) return Pressed;
	// With a menu open these two are for clicking. The other mouse buttons keep their job.
	if ((Pressed == EKeys::LeftMouseButton || Pressed == EKeys::RightMouseButton) && (PC.bShowMouseCursor || PestIsCooking(PC))) return Pressed;
	const std::string Name = Mine->Values().ToGame(TCHAR_TO_UTF8(*Pressed.GetFName().ToString()), Mine->InArena(&PC));
	return Name.empty() ? FKey() : FKey(FName(UTF8_TO_TCHAR(Name.c_str())));
}

bool UPestGameViewport::InputKey(const FInputKeyEventArgs& In)
{
	APlayerController* PC = Player();
	if (!PC || IgnoreInput() || In.Key.IsGamepadKey() || In.bIsTouchEvent) return Super::InputKey(In);

	if (In.Event == IE_Pressed && (In.Key == EKeys::F10 || In.Key == EKeys::Escape))
	{
		// Whatever is open has to be closed first. In the editor Escape stops the game, so F10 is the key there.
		const bool bEscape = In.Key == EKeys::Escape;
		if (!PC->bShowMouseCursor && (!bEscape || (!GIsEditor && !PestIsCooking(*PC))))
		{
			SPestSettingsMenu::Open(PC);
			return true;
		}
	}

	FInputKeyEventArgs Out = In;
	const UPestSettings* Mine = UPestSettings::Get();
	// A quick second click of a mouse button has its own name.
	if (In.Event == IE_Pressed || In.Event == IE_DoubleClick)
	{
		Out.Key = GameKeyFor(In.Key, *PC);
		const char* Way = Out.Key == EKeys::LeftShift ? "SprintKey" : Out.Key == EKeys::RightMouseButton && Mine && Mine->InArena(PC) ? "AimKey" : nullptr;
		const pestset::Row* Row = Way && Mine ? Mine->Values().Find(Way) : nullptr;
		if (Row && Row->value == "Toggle" && !PC->bShowMouseCursor)
		{
			// The key stays down for the game until the next press.
			Held.Add(In.Key, FKey());
			if (PC->IsInputKeyDown(Out.Key)) Out.Event = IE_Released;
			return Super::InputKey(Out);
		}
		Held.Add(In.Key, Out.Key);
	}
	else if (const FKey* Told = Held.Find(In.Key))
	{
		Out.Key = *Told;
		if (In.Event == IE_Released) Held.Remove(In.Key);
	}
	// A key that was given away and does nothing now
	if (!Out.Key.IsValid()) return true;
	return Super::InputKey(Out);
}

bool UPestGameViewport::InputAxis(const FInputKeyEventArgs& In)
{
	const bool bUpDown = In.Key == EKeys::MouseY;
	const UPestSettings* Mine = UPestSettings::Get();
	const APlayerController* PC = Player();
	if (!Mine || !PC || (!bUpDown && In.Key != EKeys::MouseX) || PC->bShowMouseCursor || PestIsCooking(*PC)) return Super::InputAxis(In);

	const pestset::Settings& Values = Mine->Values();
	float Speed = Values.Find("MouseSpeed") ? Values.Number("MouseSpeed") / 100.f : 1.f;
	if (Values.Find("AimSpeed") && Mine->InArena(PC) && PC->IsInputKeyDown(EKeys::RightMouseButton)) Speed *= Values.Number("AimSpeed") / 100.f;
	if (bUpDown && Values.IsOn("InvertY")) Speed = -Speed;
	FInputKeyEventArgs Out = In;
	Out.AmountDepressed *= Speed;
	return Super::InputAxis(Out);
}

void UPestGameViewport::LostFocus(FViewport* InViewport)
{
	Held.Reset();
	Super::LostFocus(InViewport);
}

// ---------------------------------------------------------------- every frame

static double PestFrameSpan = 0.0, PestFrameFrom = 0.0;
static uint64 PestFrameAt = 0;
static float PestFrameRate = 0.f;

float UPestGameViewport::GetFrameRate() { return PestFrameRate; }

void UPestGameViewport::Tick(float Seconds)
{
	Super::Tick(Seconds);

	const double Now = FPlatformTime::Seconds();
	PestFrameSpan = Now - PestFrameFrom;
	if (PestFrameSpan >= 0.5)
	{
		if (PestFrameFrom > 0.0) PestFrameRate = static_cast<float>(static_cast<double>(GFrameCounter - PestFrameAt) / PestFrameSpan);
		PestFrameFrom = Now;
		PestFrameAt = GFrameCounter;
	}

	UPestSettings* Mine = UPestSettings::Get();
	UWorld* Level = GetWorld();
	if (!Mine || !Level) return;
	// While it starts, the engine puts its own frame limit over ours.
	if (!bStarted) { bStarted = true; Mine->SetInBackground(bBackground); }
	if (bBackground == FApp::HasFocus())
	{
		bBackground = !bBackground;
		Mine->SetInBackground(bBackground);
	}
	APlayerController* PC = Player();
	UObject* Pawn = PC ? PC->GetPawn() : nullptr;
	SinceApply += Seconds;
	const bool bNew = SeenVersion != Mine->GetVersion();
	// Levels stream in, and bring their own picture settings with them.
	const bool bLevel = SeenWorld != Level;
	if (bLevel) SPestSettingsMenu::CloseAny();
	if (bNew || bLevel || SinceApply > 3.f) { SinceApply = 0.f; Mine->ApplyToWorld(Level, !bNew && !bLevel); }
	if (bNew || SeenPawn != Pawn) Mine->ApplyToPlayer(PC);
	SeenVersion = Mine->GetVersion();
	SeenWorld = Level;
	SeenPawn = Pawn;
}

void UPestGameViewport::PostRender(UCanvas* Canvas)
{
	Super::PostRender(Canvas);
	const UPestSettings* Mine = UPestSettings::Get();
	if (!Canvas || !Mine || !Mine->Values().IsOn("ShowFps") || PestFrameRate <= 0.f || !GEngine) return;
	const FString Text = FString::Printf(TEXT("%d FPS   %.1f ms"), FMath::RoundToInt(PestFrameRate), 1000.f / PestFrameRate);
	const float Size = FMath::Max(1.f, Canvas->SizeY / 1080.f);
	FFontRenderInfo Look;
	Look.bEnableShadow = true;
	Canvas->SetDrawColor(FColor(255, 241, 208));
	Canvas->DrawText(GEngine->GetSmallFont(), Text, 14.f * Size, 10.f * Size, 1.3f * Size, 1.3f * Size, Look);
}
