// Draws the restaurant's screens with Slate. All layout is in PrHud.cpp: this is only the pen.
#pragma once

#include "Brushes/SlateRoundedBoxBrush.h"
#include "CoreMinimal.h"
#include "Widgets/SLeafWidget.h"

class APlayerController;
class UGameViewportClient;
class UPestChefComponent;

class SPestRestaurantHud : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SPestRestaurantHud) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, UPestChefComponent* InChef);

	/** Puts the screen on a local player's view. Null when they have no view yet. */
	static TSharedPtr<SPestRestaurantHud> Open(APlayerController* Player, UPestChefComponent* Chef);
	void Close();

	virtual FVector2D ComputeDesiredSize(float Scale) const override { return FVector2D(1920.0, 1080.0); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const override;

private:
	TWeakObjectPtr<UPestChefComponent> Chef;
	TWeakObjectPtr<UGameViewportClient> Viewport;
	/** Slate keeps pointers to brushes until the frame is drawn, so they live here. */
	mutable TArray<TUniquePtr<FSlateRoundedBoxBrush>> Brushes;
};
