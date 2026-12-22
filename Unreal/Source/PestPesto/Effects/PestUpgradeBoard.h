// The upgrade board: a trattoria menu of everything the team and the player can buy or choose. Opens with K.
#pragma once

#include "CoreMinimal.h"
#include "Styling/SlateTypes.h"
#include "Widgets/SCompoundWidget.h"

class APestEffectsOwner;
class APlayerController;
class SBox;
class UPestEffectsSubsystem;

class SPestUpgradeBoard : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPestUpgradeBoard) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, APlayerController* InPlayer);

	/** Opens the board for a local player, unless it is open already. */
	static void Open(APlayerController* Player);

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Key) override;
	virtual void Tick(const FGeometry& Geometry, const double Time, const float Delta) override;

private:
	void Close();
	void Rebuild();
	void SetTab(int32 NewTab);
	void Select(FName Id);
	void Step(int32 By);

	TSharedRef<SWidget> MakeTabs();
	TSharedRef<SWidget> MakeUpgradeList();
	TSharedRef<SWidget> MakeJobList();
	TSharedRef<SWidget> MakeUpgradeDetail();
	TSharedRef<SWidget> MakeJobDetail();
	TSharedRef<SWidget> MakeRow(FName Id, const FString& Name, int32 Level, int32 Levels, const FString& Right, const FLinearColor& RightColour, bool bLocked);
	TSharedRef<SWidget> MakeChoice(const FString& Name, const FString& Desc, bool bChosen, FSimpleDelegate OnChoose);

	UPestEffectsSubsystem* Effects() const;
	APestEffectsOwner* Me() const;

	TWeakObjectPtr<APlayerController> Player;
	TSharedPtr<SBox> TabBox, ListBox, DetailBox;
	TArray<FName> Order;      // selectable rows of this tab, top to bottom
	FName Selected;
	int32 Tab = 0;
	int32 SeenVersion = -1;
	int32 SeenCoins = -1;
};
