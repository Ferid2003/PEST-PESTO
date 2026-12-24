// The player's slots on screen: hotbar, consumables and, while the inventory is open, the backpack.
#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateBrush.h"
#include "Widgets/SCompoundWidget.h"

class APlayerController;
class SBox;
class UGameViewportClient;
class UPestInventoryComponent;
class UPestPlayerBodyComponent;

class SPestPlayerHud : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPestPlayerHud) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, APlayerController* InPlayer, UPestPlayerBodyComponent* InBody);

	static TSharedPtr<SPestPlayerHud> Open(APlayerController* Player, UPestPlayerBodyComponent* Body);
	void Close();

	virtual void Tick(const FGeometry& Geometry, const double Time, const float Delta) override;

private:
	TSharedRef<SWidget> MakeSlot(int32 Slot, float Size, const FString& Key);
	TSharedRef<SWidget> MakeBar();
	TSharedRef<SWidget> MakeBackpack();
	TSharedRef<SWidget> MakeQuick(float Size);
	TSharedRef<SWidget> MakeCursor();
	TSharedRef<SWidget> MakePrompt();

	UPestInventoryComponent* Bag() const;
	int32 ItemIn(int32 Slot) const;
	int32 CountIn(int32 Slot) const;
	int32 GradeIn(int32 Slot) const;
	bool Matches(int32 Slot) const;
	const FSlateBrush* IconOf(int32 Item) const;
	bool CanClick() const;
	/** True while the backpack page of the inventory shows. */
	bool WantsBackpack() const;

	TWeakObjectPtr<APlayerController> Player;
	TWeakObjectPtr<UPestPlayerBodyComponent> Body;
	TWeakObjectPtr<UGameViewportClient> Viewport;
	TSharedPtr<SBox> BarBox, BackpackBox;
	mutable TMap<int32, TSharedPtr<FSlateBrush>> Icons;
	int32 SeenSlots = -1, SeenQuick = -1, SeenTabs = -1, SeenSettings = -1;
	bool bOpen = false, bHighFive = false;
	double NextLook = 0.0;
};
