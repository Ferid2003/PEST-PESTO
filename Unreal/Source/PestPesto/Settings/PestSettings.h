// The player's own settings on this PC: loads and saves them, and puts them to work in the engine.
// Rows, choices and presets are data in Content/Data/settings.json. The rules are in SettingsCore.
#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "Settings/SettingsCore.h"
#include "Subsystems/EngineSubsystem.h"
#include "PestSettings.generated.h"

class APlayerController;
class APostProcessVolume;
class USoundClass;
class USoundMix;
class UWorld;

UCLASS()
class PESTPESTO_API UPestSettings : public UEngineSubsystem
{
	GENERATED_BODY()

public:
	static UPestSettings* Get();

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	const pestset::Settings& Values() const { return Core; }
	/** Goes up with every change. */
	int32 GetVersion() const { return Version; }

	// Changes made in the menu. They work at once.
	void Set(const pestset::Row& Row, const FString& Value);
	void Step(const pestset::Row& Row, int32 By);
	void UsePreset(const FString& Id);
	void ResetTab(const FString& Id);
	pestset::Bind SetKey(const FString& Action, const FKey& Key);
	void Save();

	/** False when this row can't do anything here, such as the window size inside the editor. */
	bool IsAvailable(const pestset::Row& Row, const UWorld* World) const;
	/** False when the row shouldn't be in the list at all. */
	bool IsShown(const pestset::Row& Row, const UWorld* World) const;

	/** Changes the window. Nothing is saved until KeepWindow. */
	void ApplyWindow(const FString& Mode, const FString& Size);
	void KeepWindow();
	static FString DesktopSize();
	static TArray<FString> WindowSizes(bool bFullscreen);

	// Called by the game viewport.
	/** bPictureOnly: only look for picture settings of a level that has streamed in. */
	void ApplyToWorld(UWorld* World, bool bPictureOnly = false);
	void ApplyToPlayer(APlayerController* Player);
	void SetInBackground(bool bBackground);

	/** The player is in a night arena, where some keys do other things. */
	bool InArena(const APlayerController* Player) const;
	/** Short name of the key to press for a key the game listens to: "E", "Mouse 4". */
	FString KeyText(const FKey& GameKey, bool bArena = false) const;
	static FString NameOf(const FKey& Key);

	/** All values and the console variables they touch, for the log. */
	void Report() const;

private:
	void ApplyGraphics();
	void ApplyVars(const std::vector<pestset::Var>& Vars);
	void Changed() { ++Version; }

	pestset::Settings Core;
	/** Values from before we first set a variable, for builds that keep no history of them. */
	TMap<FString, FString> Originals;
	TMap<TWeakObjectPtr<APostProcessVolume>, float> HiddenInk;
	TMap<TWeakObjectPtr<UObject>, double> NormalView;
	UPROPERTY(Transient) TObjectPtr<USoundMix> Mix;
	/** By row. */
	UPROPERTY(Transient) TMap<FString, TObjectPtr<USoundClass>> Classes;
	bool bAudioLoaded = false;
	int32 Version = 1;
	bool bBackground = false;
	bool bGraphicsApplied = false;
};

UCLASS()
class PESTPESTO_API UPestSettingsLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Opens the settings menu for a local player. */
	UFUNCTION(BlueprintCallable, Category = "Settings") static void OpenSettings(APlayerController* Player);
	/** The key to show in a hint, after the player's own key choices. GameKey is the normal key, such as E. */
	UFUNCTION(BlueprintPure, Category = "Settings") static FString GetKeyText(FKey GameKey, bool bArena = false);
	/** How large the player wants the hotbar, 1 is normal. */
	UFUNCTION(BlueprintPure, Category = "Settings") static float GetHudScale();
};
