// The settings screen. Opens with Escape or F10. The game goes on behind it, because other players are in it too.
#pragma once

#include "CoreMinimal.h"
#include "Settings/SettingsCore.h"
#include "Widgets/SCompoundWidget.h"

class APlayerController;
class SBox;
class SScrollBox;
class SVerticalBox;
class UGameViewportClient;
class UPestSettings;

class SPestSettingsMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SPestSettingsMenu) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs, APlayerController* InPlayer);

	static void Open(APlayerController* Player);
	/** Closes the open menu, if any. Safe while a level shuts down. */
	static void CloseAny();

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Key) override;
	virtual FReply OnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Key) override;
	virtual FReply OnPreviewMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual FReply OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) override;
	virtual void Tick(const FGeometry& Geometry, const double Time, const float Delta) override;

private:
	/** One line of the list: a setting or a key. */
	struct FLine { std::string Row, Action; TSharedPtr<SWidget> Widget; };

	void Close();
	void SetTab(int32 NewTab);
	void Rebuild();
	void Move(int32 By);
	void Change(int32 By);
	void Listen(const std::string& Action);
	void Heard(const FKey& Key);

	const pestset::Row* RowOf(const std::string& Id) const;
	const pestset::Tab& Page() const;
	bool IsReady(const std::string& Id) const;
	/** Steps a row, or for the window rows only the wish that waits for the button. */
	void StepRow(const std::string& Id, int32 By);
	FString ShownValue(const std::string& Id) const;
	bool WindowWaits() const;
	void TryWindow();
	void EndTrial(bool bKeep);

	TSharedRef<SWidget> MakeTabs();
	TSharedRef<SWidget> MakePresets();
	TSharedRef<SWidget> MakeList();
	TSharedRef<SWidget> MakeSide();
	TSharedRef<SWidget> MakeTrial();
	void AddLine(SScrollBox& List, const FString& Name, const std::string& Row, const std::string& Action, const TSharedRef<SWidget>& Control);
	TSharedRef<SWidget> MakeControl(const pestset::Row& Row);
	TSharedRef<SWidget> MakeStepper(const std::string& Id, int32 Choices);
	TSharedRef<SWidget> MakeSegments(const pestset::Row& Row);
	TSharedRef<SWidget> MakeSlider(const pestset::Row& Row);
	TSharedRef<SWidget> MakeKey(const pestset::Action& Action);

	TWeakObjectPtr<APlayerController> Player;
	TWeakObjectPtr<UGameViewportClient> Viewport;
	TWeakObjectPtr<UPestSettings> Settings;
	TSharedPtr<SBox> TabBox, ListBox;
	TSharedPtr<SScrollBox> Scroll;
	TArray<FLine> Lines;
	int32 Tab = 0;
	int32 Selected = 0;
	/** The action that waits for a key. */
	std::string Listening;
	/** The answer to the last key. */
	FString Message;
	FString WishMode, WishSize, OldMode, OldSize;
	/** Seconds left to keep a new window, below 0 when nothing is on trial. */
	float Trial = -1.f;
};
