#include "Settings/PestSettings.h"

#include "AudioDevice.h"
#include "Camera/CameraComponent.h"
#include "Engine/Engine.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/InputSettings.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PestPesto.h"
#include "RHIGlobals.h"
#include "Settings/PestSettingsMenu.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"
#include "UObject/UnrealType.h"

namespace PestSettingsFile
{
static const TCHAR* const Section = TEXT("PestPesto.Settings");
static const TCHAR* const Key = TEXT("Values");
static const TCHAR* const Audio = TEXT("/Game/Audio/");
}

static FString PestStr(const std::string& In) { return UTF8_TO_TCHAR(In.c_str()); }
static std::string PestStd(const FString& In) { return TCHAR_TO_UTF8(*In); }

static FAutoConsoleCommand PestSettingsCommand(TEXT("Pest.Settings"), TEXT("Writes all settings and the console variables behind them to the log."),
	FConsoleCommandDelegate::CreateLambda([] { if (const UPestSettings* Mine = UPestSettings::Get()) Mine->Report(); }));

UPestSettings* UPestSettings::Get() { return GEngine ? GEngine->GetEngineSubsystem<UPestSettings>() : nullptr; }

void UPestSettings::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	const FString File = FPaths::ProjectContentDir() / TEXT("Data/settings.json");
	FString Text;
	std::string Why = "not found";
	if (!FFileHelper::LoadFileToString(Text, *File) || !Core.Load(PestStd(Text), Why))
	{
		UE_LOG(LogPest, Error, TEXT("Can't read %s (%s), so there are no settings."), *File, *PestStr(Why));
		return;
	}
	TArray<FString> Lines;
	if (GConfig->GetArray(PestSettingsFile::Section, PestSettingsFile::Key, Lines, GGameUserSettingsIni) > 0)
	{
		std::vector<std::string> Saved;
		for (const FString& Line : Lines) Saved.push_back(PestStd(Line));
		Core.Restore(Saved);
	}
	else if (!GIsEditor && (GRHIDeviceIsIntegrated || pestset::IsIntegrated(PestStd(GRHIAdapterName))))
	{
		UE_LOG(LogPest, Log, TEXT("%s is part of the processor, so the game starts with light graphics."), *GRHIAdapterName);
		Core.Use(Core.integratedPreset);
	}
	// The editor keeps its own picture until somebody changes a graphics row in the menu.
	if (!GIsEditor) ApplyGraphics();
	if (GEngine) ApplyVars(Core.Find("EasyHands") ? Core.Vars(*Core.Find("EasyHands")) : std::vector<pestset::Var>());
}

void UPestSettings::Save()
{
	TArray<FString> Lines;
	for (const std::string& Line : Core.Save()) Lines.Add(PestStr(Line));
	// An empty list would look like a first start, and could switch to light graphics by itself.
	if (Lines.IsEmpty()) Lines.Add(TEXT("Normal"));
	GConfig->SetArray(PestSettingsFile::Section, PestSettingsFile::Key, Lines, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

// ---------------------------------------------------------------- changes

void UPestSettings::Set(const pestset::Row& Row, const FString& Value)
{
	const std::string Before = Row.value;
	if (!Core.Set(Row.id, PestStd(Value)) || Row.value == Before) return;
	if (Row.bPreset && !bGraphicsApplied) ApplyGraphics();
	else ApplyVars(Core.Vars(Row));
	Changed();
}

void UPestSettings::Step(const pestset::Row& Row, int32 By)
{
	pestset::Settings Try = Core;
	if (Try.Step(Row.id, By)) Set(Row, PestStr(Try.Find(Row.id)->value));
}

void UPestSettings::UsePreset(const FString& Id)
{
	if (!Core.Use(PestStd(Id))) return;
	ApplyGraphics();
	Changed();
}

void UPestSettings::ResetTab(const FString& Id)
{
	// The window only changes through ApplyWindow.
	std::vector<std::pair<std::string, std::string>> Window;
	for (const pestset::Tab& Page : Core.tabs) for (const pestset::Row& Row : Page.rows) if (Row.use == "Window") Window.emplace_back(Row.id, Row.value);
	Core.Reset(PestStd(Id));
	for (const auto& Entry : Window) Core.Set(Entry.first, Entry.second);
	for (const pestset::Tab& Page : Core.tabs)
	{
		if (PestStr(Page.id) != Id) continue;
		std::vector<pestset::Var> All;
		for (const pestset::Row& Row : Page.rows) for (const pestset::Var& Var : Core.Vars(Row)) All.push_back(Var);
		ApplyVars(All);
	}
	Changed();
}

pestset::Bind UPestSettings::SetKey(const FString& Action, const FKey& Key)
{
	const pestset::Bind Result = Core.SetKey(PestStd(Action), PestStd(Key.GetFName().ToString()));
	if (Result == pestset::Bind::Ok) Changed();
	return Result;
}

// ---------------------------------------------------------------- console variables

void UPestSettings::ApplyGraphics()
{
	bGraphicsApplied = true;
	std::vector<pestset::Var> All;
	for (const pestset::Tab& Page : Core.tabs)
		for (const pestset::Row& Row : Page.rows) for (const pestset::Var& Var : Core.Vars(Row)) All.push_back(Var);
	ApplyVars(All);
}

void UPestSettings::ApplyVars(const std::vector<pestset::Var>& Vars)
{
	// In the editor a script has typed the quality groups in the console, and nothing weaker can change them.
	const EConsoleVariableFlags By = GIsEditor ? ECVF_SetByConsole : ECVF_SetByCode;
	// Quality groups first: they also set the variables that the other rows refine.
	for (const bool bGroups : { true, false })
	{
		for (const pestset::Var& Var : Vars)
		{
			const FString Name = PestStr(Var.name);
			if (Name.StartsWith(TEXT("sg.")) != bGroups) continue;
			IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(*Name);
			if (!Found) { UE_LOG(LogPest, Warning, TEXT("settings.json names %s, which this engine doesn't have."), *Name); continue; }
			if (!Var.bReset)
			{
				if (!Originals.Contains(Name)) Originals.Add(Name, Found->GetString());
				Found->Set(*PestStr(Var.value), By);
				continue;
			}
			if (!Originals.Contains(Name)) continue;
			Found->Unset(By);
			// Without a history the value stays ours, so put back the one we found.
			if ((Found->GetFlags() & ECVF_SetByMask) == By) Found->Set(*Originals[Name], By);
			else Originals.Remove(Name);
		}
	}
	if (bBackground) SetInBackground(true);
}

void UPestSettings::SetInBackground(bool bNow)
{
	bBackground = bNow;
	// In the editor, two players in two windows would slow each other down.
	const pestset::Row* Limit = Core.Find("FrameLimit");
	IConsoleVariable* Max = IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
	if (GIsEditor || !Limit || !Max) return;
	const int32 Normal = Limit->value == "None" ? 0 : FMath::RoundToInt(Limit->Number());
	const int32 Away = FMath::RoundToInt(Core.Number("BackgroundLimit"));
	Max->Set(!bBackground ? Normal : Normal == 0 ? Away : FMath::Min(Normal, Away), ECVF_SetByCode);
}

// ---------------------------------------------------------------- window

static EWindowMode::Type PestWindowMode(const FString& Id)
{
	return Id == TEXT("Fullscreen") ? EWindowMode::Fullscreen : Id == TEXT("Windowed") ? EWindowMode::Windowed : EWindowMode::WindowedFullscreen;
}

static FString PestSize(const FIntPoint& Size) { return FString::Printf(TEXT("%d x %d"), Size.X, Size.Y); }

FString UPestSettings::DesktopSize()
{
	const UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	return PestSize(User ? User->GetDesktopResolution() : FIntPoint(1920, 1080));
}

TArray<FString> UPestSettings::WindowSizes(bool bFullscreen)
{
	TArray<FIntPoint> Sizes;
	if (bFullscreen) UKismetSystemLibrary::GetSupportedFullscreenResolutions(Sizes);
	else UKismetSystemLibrary::GetConvenientWindowedResolutions(Sizes);
	TArray<FString> Out;
	for (const FIntPoint& Size : Sizes) if (Size.X >= 1024 && Size.Y >= 720) Out.AddUnique(PestSize(Size));
	if (bFullscreen || Out.IsEmpty()) Out.AddUnique(DesktopSize());
	return Out;
}

void UPestSettings::ApplyWindow(const FString& Mode, const FString& Size)
{
	UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (GIsEditor || !User) return;
	Core.Set("WindowMode", PestStd(Mode));
	Core.Set("Resolution", PestStd(Size));
	FString Wide, High;
	const EWindowMode::Type Wanted = PestWindowMode(Mode);
	if (Wanted == EWindowMode::Windowed && Size.IsEmpty()) WindowSizes(false).Last().Split(TEXT(" x "), &Wide, &High);
	else if (Wanted == EWindowMode::WindowedFullscreen || !Size.Split(TEXT(" x "), &Wide, &High)) DesktopSize().Split(TEXT(" x "), &Wide, &High);
	User->SetFullscreenMode(Wanted);
	User->SetScreenResolution(FIntPoint(FCString::Atoi(*Wide), FCString::Atoi(*High)));
	User->ApplyResolutionSettings(false);
	Changed();
}

void UPestSettings::KeepWindow()
{
	UGameUserSettings* User = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (GIsEditor || !User) return;
	// The engine opens the window from its own file at the next start.
	User->ConfirmVideoMode();
	User->SaveSettings();
	Save();
}

// ---------------------------------------------------------------- what the game has to do itself

static bool PestIsInk(const UObject* Look) { return Look && Look->GetName().Contains(TEXT("PP_SoftInk")); }

static FWeightedBlendable* PestInkOf(APostProcessVolume* Volume)
{
	for (FWeightedBlendable& Look : Volume->Settings.WeightedBlendables.Array) if (PestIsInk(Look.Object)) return &Look;
	return nullptr;
}

/** setup_settings.py makes these. Without them only the main volume works. */
template <class T>
static T* PestAudio(const FString& Name) { return LoadObject<T>(nullptr, *(PestSettingsFile::Audio + Name + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet); }

bool UPestSettings::IsShown(const pestset::Row& Row, const UWorld* World) const
{
	if (Row.use != "InkLine") return true;
	if (World) for (TActorIterator<APostProcessVolume> It(World); It; ++It) if (PestInkOf(*It)) return true;
	return false;
}

bool UPestSettings::IsAvailable(const pestset::Row& Row, const UWorld* World) const
{
	if (Row.use == "Window" || Row.use == "BackgroundLimit") return !GIsEditor;
	if (Row.use == "SoundClass") return Mix && Classes.Contains(PestStr(Row.id));
	return true;
}

void UPestSettings::ApplyToWorld(UWorld* World, bool bPictureOnly)
{
	if (!World) return;
	// ink line: remember the weight the level gave it
	const bool bInk = !Core.Find("InkLine") || Core.IsOn("InkLine");
	for (TActorIterator<APostProcessVolume> It(World); It; ++It)
	{
		FWeightedBlendable* Ink = PestInkOf(*It);
		if (!Ink) continue;
		if (!bInk && !HiddenInk.Contains(*It)) { HiddenInk.Add(*It, Ink->Weight); Ink->Weight = 0.f; }
		float Weight = 1.f;
		if (bInk && HiddenInk.RemoveAndCopyValue(*It, Weight)) Ink->Weight = Weight;
	}
	if (bPictureOnly) return;

	// sound
	if (FAudioDevice* Device = World->GetAudioDeviceRaw()) Device->SetTransientPrimaryVolume(Core.Number("VolumeAll") / 100.f);
	if (!bAudioLoaded)
	{
		bAudioLoaded = true;
		Mix = PestAudio<USoundMix>(TEXT("SM_Settings"));
		for (const pestset::Tab& Page : Core.tabs)
			for (const pestset::Row& Row : Page.rows)
				if (Row.use == "SoundClass")
					if (USoundClass* Class = PestAudio<USoundClass>(PestStr(Row.asset))) Classes.Add(PestStr(Row.id), Class);
	}
	if (Mix)
	{
		for (const TPair<FString, TObjectPtr<USoundClass>>& Entry : Classes)
			UGameplayStatics::SetSoundMixClassOverride(World, Mix, Entry.Value, Core.Number(PestStd(Entry.Key)) / 100.f, 1.f, 0.1f, true);
		UGameplayStatics::SetBaseSoundMix(World, Mix);
	}
	if (!GIsEditor) FApp::SetUnfocusedVolumeMultiplier(Core.IsOn("BackgroundSound") ? 1.f : 0.f);

	if (GEngine && Core.Find("Brightness")) GEngine->DisplayGamma = 2.2f * Core.Number("Brightness") / 100.f;
	if (Core.Find("MouseSmoothing")) GetMutableDefault<UInputSettings>()->bEnableMouseSmoothing = Core.IsOn("MouseSmoothing");
}

void UPestSettings::ApplyToPlayer(APlayerController* Player)
{
	APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	if (!Pawn) return;
	for (auto It = NormalView.CreateIterator(); It; ++It) if (!It->Key.IsValid()) It.RemoveCurrent();
	const double Wider = Core.Number("FieldOfView");
	// BP_CombatCharacter works out its own view every frame, from BaseFOV and the gun's zoom.
	if (const FNumericProperty* Base = FindFProperty<FNumericProperty>(Pawn->GetClass(), TEXT("BaseFOV")))
	{
		void* At = Base->ContainerPtrToValuePtr<void>(Pawn);
		if (!NormalView.Contains(Pawn)) NormalView.Add(Pawn, Base->GetFloatingPointPropertyValue(At));
		Base->SetFloatingPointPropertyValue(At, FMath::Clamp(NormalView[Pawn] + Wider, 50.0, 130.0));
		return;
	}
	if (UCameraComponent* Camera = Pawn->FindComponentByClass<UCameraComponent>())
	{
		if (!NormalView.Contains(Camera)) NormalView.Add(Camera, Camera->FieldOfView);
		Camera->SetFieldOfView(static_cast<float>(FMath::Clamp(NormalView[Camera] + Wider, 50.0, 130.0)));
	}
}

// ---------------------------------------------------------------- keys

bool UPestSettings::InArena(const APlayerController* Player) const
{
	const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	return Pawn && Pawn->GetClass()->GetName().StartsWith(PestStr(Core.arenaPawn));
}

FString UPestSettings::NameOf(const FKey& Key)
{
	static const TMap<FKey, FString> Short = {
		{EKeys::LeftControl, TEXT("Ctrl")}, {EKeys::RightControl, TEXT("Right Ctrl")}, {EKeys::LeftShift, TEXT("Shift")}, {EKeys::RightShift, TEXT("Right Shift")},
		{EKeys::SpaceBar, TEXT("Space")}, {EKeys::LeftMouseButton, TEXT("Left mouse")}, {EKeys::RightMouseButton, TEXT("Right mouse")},
		{EKeys::MiddleMouseButton, TEXT("Middle mouse")}, {EKeys::ThumbMouseButton, TEXT("Mouse 4")}, {EKeys::ThumbMouseButton2, TEXT("Mouse 5")},
		{EKeys::One, TEXT("1")}, {EKeys::Two, TEXT("2")}, {EKeys::Three, TEXT("3")}, {EKeys::Four, TEXT("4")}, {EKeys::Five, TEXT("5")},
		{EKeys::Six, TEXT("6")}, {EKeys::Seven, TEXT("7")}, {EKeys::Eight, TEXT("8")}, {EKeys::Nine, TEXT("9")}, {EKeys::Zero, TEXT("0")}};
	const FString* Found = Short.Find(Key);
	return Found ? *Found : Key.GetDisplayName(false).ToString();
}

FString UPestSettings::KeyText(const FKey& GameKey, bool bArena) const
{
	return NameOf(FKey(FName(UTF8_TO_TCHAR(Core.ToPlayer(PestStd(GameKey.GetFName().ToString()), bArena).c_str()))));
}

void UPestSettings::Report() const
{
	UE_LOG(LogPest, Display, TEXT("Settings on %s%s, preset %s"), *GRHIAdapterName, GRHIDeviceIsIntegrated ? TEXT(" (integrated)") : TEXT(""), *PestStr(Core.Current()));
	for (const pestset::Tab& Page : Core.tabs)
	{
		for (const pestset::Row& Row : Page.rows)
		{
			FString Line;
			for (const pestset::Var& Var : Core.Vars(Row))
			{
				const IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(*PestStr(Var.name));
				Line += FString::Printf(TEXT("  %s=%s"), *PestStr(Var.name), Found ? *Found->GetString() : TEXT("missing"));
			}
			UE_LOG(LogPest, Display, TEXT("  %s = %s%s"), *PestStr(Row.id), *PestStr(Row.value), *Line);
		}
	}
}

// ---------------------------------------------------------------- Blueprint

void UPestSettingsLibrary::OpenSettings(APlayerController* Player) { SPestSettingsMenu::Open(Player); }

FString UPestSettingsLibrary::GetKeyText(FKey GameKey, bool bArena)
{
	const UPestSettings* Mine = UPestSettings::Get();
	return Mine ? Mine->KeyText(GameKey, bArena) : UPestSettings::NameOf(GameKey);
}

float UPestSettingsLibrary::GetHudScale()
{
	const UPestSettings* Mine = UPestSettings::Get();
	return Mine && Mine->Values().Find("HudSize") ? Mine->Values().Number("HudSize") / 100.f : 1.f;
}
