// Notes at the right edge of the screen: what a player got from a drop or an achievement.
#pragma once

#include "CoreMinimal.h"
#include "Effects/EffectsCore.h"
#include "Widgets/SCompoundWidget.h"

class APlayerController;
class SVerticalBox;
class UGameViewportClient;

class SPestGiftNote : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPestGiftNote) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	/** Adds a note for a local player. Item is empty or unknown for Essence. bWaits: the item is handed over at home. */
	static void Show(APlayerController* Player, const PestFx::Catalog& Catalog, const FString& From, const PestFx::Str& Item, int32 Essence, bool bWaits);

	/** Removes all notes. Safe while a level shuts down. */
	static void CloseAll();

	virtual void Tick(const FGeometry& Geometry, const double Time, const float Delta) override;

private:
	struct FNote { TSharedPtr<SWidget> Widget; float Age = 0.f; };

	TArray<FNote> Notes;
	TSharedPtr<SVerticalBox> List;
	TWeakObjectPtr<UGameViewportClient> Viewport;
};
