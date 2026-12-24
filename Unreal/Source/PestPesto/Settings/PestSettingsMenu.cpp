#include "Settings/PestSettingsMenu.h"

#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Effects/PestSlateLook.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "RHIGlobals.h"
#include "Settings/PestGameViewport.h"
#include "Settings/PestSettings.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

using namespace PestBoard;

namespace PestSettingsLook
{
static constexpr float ControlWidth = 400.f;

// Brushes live as long as the game, because Slate only keeps pointers to them.
struct FLook
{
	FSlateRoundedBoxBrush Board{Green, 18.f, Ink, 3.f}, Paper{Linen, 12.f, Ink, 3.f}, Clear{FLinearColor::Transparent, 8.f}, Picked{Plaster, 8.f},
		TabOn{Linen, 12.f, Ink, 2.f}, TabHover{Colour(TEXT("FFF1D0"), 0.15f), 12.f}, Card{Linen, 10.f, Ink, 2.5f}, CardHover{Plaster, 10.f, Ink, 2.5f}, CardOn{Green, 10.f, Ink, 2.5f},
		Small{Linen, 8.f, Ink, 2.f}, SmallHover{Plaster, 8.f, Ink, 2.f}, SmallOn{Green, 8.f, Ink, 2.f}, Buy{Terracotta, 10.f, Ink, 3.f}, BuyHover{TerracottaLight, 10.f, Ink, 3.f},
		PipOn{Green, 4.f}, PipOff{Dots, 4.f}, Track{Dots, 5.f}, Fill{Green, 5.f},
		Thumb{Linen, 13.f, Ink, 2.5f, FVector2f(26.f, 26.f)}, ThumbHover{Plaster, 13.f, Ink, 2.5f, FVector2f(26.f, 26.f)}, ThumbOff{Linen, 13.f, Dots, 2.5f, FVector2f(26.f, 26.f)};
	FSlateColorBrush Shade{Colour(TEXT("3A2418"), 0.38f)};

	static FButtonStyle Button(const FSlateBrush& Normal, const FSlateBrush& Hovered)
	{
		return FButtonStyle().SetNormal(Normal).SetHovered(Hovered).SetPressed(Hovered).SetDisabled(Normal).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 2, 0, 0));
	}
	FButtonStyle TabStyle = Button(Clear, TabHover), TabOnStyle = Button(TabOn, TabOn), CardStyle = Button(Card, CardHover), SmallStyle = Button(Small, SmallHover), BuyStyle = Button(Buy, BuyHover),
		// The brush of these comes from the border around them, because it changes while the button stays.
		BareStyle = Button(Clear, Clear);
	FSliderStyle Slider = FSliderStyle().SetNormalBarImage(FSlateNoResource()).SetHoveredBarImage(FSlateNoResource()).SetDisabledBarImage(FSlateNoResource())
		.SetNormalThumbImage(Thumb).SetHoveredThumbImage(ThumbHover).SetDisabledThumbImage(ThumbOff).SetBarThickness(1.f);

	static const FLook& Get() { static const FLook Look; return Look; }
};

static FString Of(const std::string& In) { return UTF8_TO_TCHAR(In.c_str()); }
static FKey KeyNamed(const std::string& In) { return FKey(FName(UTF8_TO_TCHAR(In.c_str()))); }

static TSharedRef<STextBlock> Live(TFunction<FString()> Words, const FSlateFontInfo& Face, TFunction<FLinearColor()> Tint, bool bWrap = false)
{
	return SNew(STextBlock).Font(Face).AutoWrapText(bWrap)
		.Text_Lambda([Words] { return FText::FromString(Words()); }).ColorAndOpacity_Lambda([Tint] { return FSlateColor(Tint()); });
}
}

using PestSettingsLook::ControlWidth;
using PestSettingsLook::KeyNamed;
using PestSettingsLook::Live;
using PestSettingsLook::Of;

static TWeakPtr<SPestSettingsMenu> PestOpenSettings;

void SPestSettingsMenu::Open(APlayerController* InPlayer)
{
	const ULocalPlayer* Local = InPlayer ? InPlayer->GetLocalPlayer() : nullptr;
	const UPestSettings* Mine = UPestSettings::Get();
	if (!Local || !Local->ViewportClient || !Mine || Mine->Values().tabs.empty() || PestOpenSettings.IsValid()) return;
	const TSharedRef<SPestSettingsMenu> Menu = SNew(SPestSettingsMenu, InPlayer);
	PestOpenSettings = Menu;
	Menu->Viewport = Local->ViewportClient;
	Local->ViewportClient->AddViewportWidgetContent(Menu, 60);
	InPlayer->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Menu));
	InPlayer->SetShowMouseCursor(true);
}

void SPestSettingsMenu::Close()
{
	const TSharedRef<SWidget> Keep = AsShared();
	PestOpenSettings.Reset();
	if (Trial >= 0.f) EndTrial(false);
	if (UPestSettings* Mine = Settings.Get()) Mine->Save();
	if (UGameViewportClient* View = Viewport.Get())
	{
		View->RemoveViewportWidgetContent(Keep);
		// The window outlives the level. When travelling the player is already gone, so give the input back here.
		View->SetIgnoreInput(false);
		View->SetMouseLockMode(EMouseLockMode::LockOnCapture);
		View->SetMouseCaptureMode(EMouseCaptureMode::CapturePermanently);
	}
	if (APlayerController* PC = Player.Get())
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
}

void SPestSettingsMenu::CloseAny()
{
	if (const TSharedPtr<SPestSettingsMenu> Menu = PestOpenSettings.Pin()) Menu->Close();
}

// ---------------------------------------------------------------- values

const pestset::Row* SPestSettingsMenu::RowOf(const std::string& Id) const { return Settings.IsValid() ? Settings->Values().Find(Id) : nullptr; }
const pestset::Tab& SPestSettingsMenu::Page() const { return Settings->Values().tabs[static_cast<size_t>(Tab)]; }

bool SPestSettingsMenu::IsReady(const std::string& Id) const
{
	const pestset::Row* Row = RowOf(Id);
	if (!Row || !Settings->IsAvailable(*Row, Player.IsValid() ? Player->GetWorld() : nullptr)) return false;
	// A borderless window always has the size of the screen.
	return Id != "Resolution" || WishMode != TEXT("Borderless");
}

FString SPestSettingsMenu::ShownValue(const std::string& Id) const
{
	const pestset::Row* Row = RowOf(Id);
	if (!Row) return FString();
	if (Id == "Resolution") return WishMode == TEXT("Borderless") || WishSize.IsEmpty() ? UPestSettings::DesktopSize() : WishSize;
	if (Id == "WindowMode") { for (const pestset::Choice& C : Row->choices) if (Of(C.id) == WishMode) return Of(C.name); }
	return Of(Row->Shown());
}

void SPestSettingsMenu::StepRow(const std::string& Id, int32 By)
{
	const pestset::Row* Row = RowOf(Id);
	if (!Row || !IsReady(Id)) return;
	if (Id == "WindowMode")
	{
		int32 At = 0;
		for (size_t I = 0; I < Row->choices.size(); ++I) if (Of(Row->choices[I].id) == WishMode) At = static_cast<int32>(I);
		WishMode = Of(Row->choices[static_cast<size_t>(FMath::Clamp(At + By, 0, static_cast<int32>(Row->choices.size()) - 1))].id);
		// A window as large as the screen would hide its own title bar.
		WishSize = WishMode == TEXT("Windowed") ? UPestSettings::WindowSizes(false).Last() : FString();
	}
	else if (Id == "Resolution")
	{
		const TArray<FString> Sizes = UPestSettings::WindowSizes(WishMode == TEXT("Fullscreen"));
		const int32 At = Sizes.Find(ShownValue(Id));
		WishSize = Sizes[At == INDEX_NONE ? Sizes.Num() - 1 : FMath::Clamp(At + By, 0, Sizes.Num() - 1)];
	}
	else Settings->Step(*Row, By);
}

// ---------------------------------------------------------------- a new window, on trial

bool SPestSettingsMenu::WindowWaits() const
{
	const pestset::Row* Mode = RowOf("WindowMode");
	const pestset::Row* Size = RowOf("Resolution");
	return Mode && Size && (WishMode != Of(Mode->value) || (WishMode != TEXT("Borderless") && WishSize != Of(Size->value)));
}

void SPestSettingsMenu::TryWindow()
{
	OldMode = Of(RowOf("WindowMode")->value);
	OldSize = Of(RowOf("Resolution")->value);
	Settings->ApplyWindow(WishMode, WishSize);
	Trial = 15.f;
}

void SPestSettingsMenu::EndTrial(bool bKeep)
{
	Trial = -1.f;
	if (!Settings.IsValid()) return;
	if (!bKeep)
	{
		Settings->ApplyWindow(OldMode, OldSize);
		WishMode = OldMode;
		WishSize = OldSize;
	}
	Settings->KeepWindow();
}

void SPestSettingsMenu::Tick(const FGeometry& Geometry, const double Time, const float Delta)
{
	SCompoundWidget::Tick(Geometry, Time, Delta);
	if (Trial >= 0.f && (Trial -= Delta) < 0.f) EndTrial(false);
}

// ---------------------------------------------------------------- keys

void SPestSettingsMenu::Listen(const std::string& Action)
{
	Listening = Action;
	Message.Reset();
}

void SPestSettingsMenu::Heard(const FKey& Key)
{
	const std::string Id = Listening;
	Listening.clear();
	if (Key == EKeys::Escape) return;
	const pestset::Action* Mine = Settings->Values().FindAction(Id);
	if (!Mine) return;
	const pestset::Settings Before = Settings->Values();
	const FString KeyName = UPestSettings::NameOf(Key);
	switch (Settings->SetKey(Of(Id), Key))
	{
	case pestset::Bind::Fixed: Message = FString::Printf(TEXT("%s always does the same thing. Choose another key."), *KeyName); return;
	case pestset::Bind::Needed: Message = FString::Printf(TEXT("%s can't change places with this key. Choose a free key."), *KeyName); return;
	case pestset::Bind::Ok: break;
	}
	for (size_t I = 0; I < Before.actions.size(); ++I)
	{
		const pestset::Action& Now = Settings->Values().actions[I];
		if (Now.id != Id && Now.key != Before.actions[I].key) Message += FString::Printf(TEXT("%s now uses %s. "), *Of(Now.name), *UPestSettings::NameOf(KeyNamed(Now.key)));
	}
	Settings->Save();
}

FReply SPestSettingsMenu::OnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Key)
{
	if (Listening.empty()) return FReply::Unhandled();
	if (!Key.IsRepeat()) Heard(Key.GetKey());
	return FReply::Handled();
}

FReply SPestSettingsMenu::OnPreviewMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Listening.empty()) return FReply::Unhandled();
	Heard(Event.GetEffectingButton());
	return FReply::Handled();
}

/** Clicks beside the buttons must not take the keyboard away from the menu. */
FReply SPestSettingsMenu::OnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event) { return FReply::Handled().SetUserFocus(AsShared()); }

FReply SPestSettingsMenu::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Key)
{
	const FKey K = Key.GetKey();
	// Holding one of these must not confirm or close what the first press opened.
	if (Key.IsRepeat() && (K == EKeys::Enter || K == EKeys::Escape || K == EKeys::F10)) return FReply::Handled();
	if (Trial >= 0.f)
	{
		if (K == EKeys::Enter) EndTrial(true);
		else if (K == EKeys::Escape) EndTrial(false);
	}
	else if (K == EKeys::Escape || K == EKeys::F10) Close();
	else if (K == EKeys::Q) SetTab(Tab - 1);
	else if (K == EKeys::E) SetTab(Tab + 1);
	else if (K == EKeys::W || K == EKeys::Up) Move(-1);
	else if (K == EKeys::S || K == EKeys::Down) Move(1);
	else if (K == EKeys::A || K == EKeys::Left) Change(-1);
	else if (K == EKeys::D || K == EKeys::Right) Change(1);
	else if (K == EKeys::Enter)
	{
		if (Lines.IsValidIndex(Selected) && !Lines[Selected].Action.empty()) Listen(Lines[Selected].Action);
		else if (Page().id == "Display" && WindowWaits()) TryWindow();
	}
	return FReply::Handled();
}

void SPestSettingsMenu::Move(int32 By)
{
	if (Lines.IsEmpty()) return;
	Selected = (Selected + By + Lines.Num()) % Lines.Num();
	Message.Reset();
	Scroll->ScrollDescendantIntoView(Lines[Selected].Widget, false);
}

void SPestSettingsMenu::Change(int32 By)
{
	if (Lines.IsValidIndex(Selected) && !Lines[Selected].Row.empty()) StepRow(Lines[Selected].Row, By);
}

void SPestSettingsMenu::SetTab(int32 NewTab)
{
	const int32 Num = static_cast<int32>(Settings->Values().tabs.size());
	Tab = (NewTab + Num) % Num;
	Selected = 0;
	Listening.clear();
	Message.Reset();
	Settings->Save();
	Rebuild();
}

// ---------------------------------------------------------------- widgets

void SPestSettingsMenu::Construct(const FArguments& InArgs, APlayerController* InPlayer)
{
	Player = InPlayer;
	Settings = UPestSettings::Get();
	WishMode = Of(RowOf("WindowMode") ? RowOf("WindowMode")->value : std::string());
	WishSize = Of(RowOf("Resolution") ? RowOf("Resolution")->value : std::string());
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SImage).Image(&Look.Shade)]
		+ SOverlay::Slot()
		[
			SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
			[
				SNew(SBox).WidthOverride(1920).HeightOverride(1080).Padding(FMargin(150, 60))
				[
					SNew(SBorder).BorderImage(&Look.Board).Padding(22)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[SAssignNew(TabBox, SBox).HeightOverride(60)]
						+ SVerticalBox::Slot().FillHeight(1).Padding(0, 16, 0, 0)
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().FillWidth(1)[SNew(SBorder).BorderImage(&Look.Paper).Padding(FMargin(26, 20, 18, 20))[SAssignNew(ListBox, SBox)]]
							+ SHorizontalBox::Slot().AutoWidth().Padding(18, 0, 0, 0)
							[SNew(SBorder).BorderImage(&Look.Paper).Padding(FMargin(32, 28))[SNew(SBox).WidthOverride(400)[MakeSide()]]]
						]
					]
				]
			]
		]
		+ SOverlay::Slot()[MakeTrial()]
	];
	Rebuild();
}

void SPestSettingsMenu::Rebuild()
{
	TabBox->SetContent(MakeTabs());
	ListBox->SetContent(MakeList());
}

TSharedRef<SWidget> SPestSettingsMenu::MakeTabs()
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	const std::vector<pestset::Tab>& Tabs = Settings->Values().tabs;
	for (int32 I = 0; I < static_cast<int32>(Tabs.size()); ++I)
		Row->AddSlot().AutoWidth().Padding(0, 0, 8, 0)
		[
			SNew(SButton).ButtonStyle(I == Tab ? &Look.TabOnStyle : &Look.TabStyle).ContentPadding(FMargin(24, 10)).IsFocusable(false)
			.OnClicked_Lambda([this, I] { SetTab(I); return FReply::Handled(); })
			[Text(Of(Tabs[static_cast<size_t>(I)].name), Title(27), I == Tab ? Ink : Plaster)]
		];
	Row->AddSlot().FillWidth(1)[SNew(SSpacer)];
	Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0, 0, 10, 0)[Text(TEXT("Settings"), Title(29), Lemon)];
	return Row;
}

TSharedRef<SWidget> SPestSettingsMenu::MakePresets()
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (const pestset::Preset& P : Settings->Values().presets)
	{
		const std::string Id = P.id;
		const auto IsOn = [this, Id] { return Settings.IsValid() && Settings->Values().Current() == Id; };
		Row->AddSlot().FillWidth(1).Padding(0, 0, 10, 0)
		[
			SNew(SOverlay)
			+ SOverlay::Slot()
			[
				SNew(SButton).ButtonStyle(&Look.CardStyle).IsFocusable(false)
				.OnClicked_Lambda([this, Id] { Settings->UsePreset(Of(Id)); return FReply::Handled(); })
			]
			+ SOverlay::Slot()[SNew(SImage).Image(&Look.CardOn).Visibility_Lambda([IsOn] { return IsOn() ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })]
			+ SOverlay::Slot().Padding(16, 9, 12, 12)
			[
				SNew(SVerticalBox).Visibility(EVisibility::HitTestInvisible)
				+ SVerticalBox::Slot().AutoHeight()[Live([Name = Of(P.name)] { return Name; }, Title(26), [IsOn] { return IsOn() ? Linen : Ink; })]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 0)[Live([Hint = Of(P.hint)] { return Hint; }, Body(20), [IsOn] { return IsOn() ? Plaster : Chestnut; }, true)]
			]
		];
	}
	return Row;
}

void SPestSettingsMenu::AddLine(SScrollBox& List, const FString& Name, const std::string& Row, const std::string& Action, const TSharedRef<SWidget>& Control)
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const int32 I = Lines.Num();
	const auto CanUse = [this, Row] { return Row.empty() || IsReady(Row); };
	const TSharedRef<SWidget> Widget = SNew(SBox).HeightOverride(52)
	[
		SNew(SBorder).BorderImage_Lambda([this, I, &Look] { return Selected == I ? static_cast<const FSlateBrush*>(&Look.Picked) : &Look.Clear; }).Padding(FMargin(14, 0, 10, 0)).VAlign(VAlign_Center)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[Live([Name] { return Name; }, Body(26), [CanUse] { return CanUse() ? Ink : Faded; })]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(ControlWidth).HeightOverride(40).IsEnabled_Lambda(CanUse)[Control]]
		]
	];
	// the line under the mouse is the one the panel on the right explains
	Widget->SetOnMouseMove(FPointerEventHandler::CreateSPLambda(this, [this, I](const FGeometry&, const FPointerEvent& Event)
	{
		// Scrolling with the keyboard moves lines under a resting mouse. Only a real move counts.
		if (Listening.empty() && Selected != I && !Event.GetCursorDelta().IsNearlyZero()) { Selected = I; Message.Reset(); }
		return FReply::Unhandled();
	}));
	Lines.Add({Row, Action, Widget});
	List.AddSlot().Padding(0, 0, 12, 2)[Widget];
}

TSharedRef<SWidget> SPestSettingsMenu::MakeList()
{
	Lines.Reset();
	const TSharedRef<SScrollBox> List = SAssignNew(Scroll, SScrollBox).ScrollBarThickness(FVector2D(8, 8));
	const UWorld* World = Player.IsValid() ? Player->GetWorld() : nullptr;
	for (const pestset::Row& Row : Page().rows) if (Settings->IsShown(Row, World)) AddLine(*List, Of(Row.name), Row.id, std::string(), MakeControl(Row));

	const bool bKeys = Page().id == "Controls";
	if (bKeys)
	{
		const pestset::Settings& Values = Settings->Values();
		for (size_t G = 0; G < Values.groups.size(); ++G)
		{
			List->AddSlot().Padding(14, 18, 0, 4)[Text(Of(Values.groups[G]), Title(28), Red)];
			for (const pestset::Action& Action : Values.actions) if (Action.group == static_cast<int>(G)) AddLine(*List, Of(Action.name), std::string(), Action.id, MakeKey(Action));
		}
		List->AddSlot().Padding(14, 16, 14, 8)[Text(TEXT("These stay the same: 1 to 9 and the mouse wheel for the hotbar, left click to use things, Escape and F10 for this menu."), Body(23), Chestnut, true)];
	}
	const TSharedRef<SVerticalBox> Box = SNew(SVerticalBox);
	if (Page().id == "Graphics") Box->AddSlot().AutoHeight().Padding(0, 0, 0, 14)[SNew(SBox).HeightOverride(104)[MakePresets()]];
	Box->AddSlot().FillHeight(1)[List];
	return Box;
}

TSharedRef<SWidget> SPestSettingsMenu::MakeControl(const pestset::Row& Row)
{
	if (Row.kind == pestset::Kind::Slider) return MakeSlider(Row);
	if (Row.kind == pestset::Kind::Choice && Row.choices.size() == 2) return MakeSegments(Row);
	return MakeStepper(Row.id, static_cast<int32>(Row.choices.size()));
}

/** An arrow on each side of the value, and a dot for every choice. */
TSharedRef<SWidget> SPestSettingsMenu::MakeStepper(const std::string& Id, int32 Choices)
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const auto Arrow = [this, Id, &Look](const TCHAR* Sign, int32 By)
	{
		return SNew(SBox).WidthOverride(44)
		[
			SNew(SButton).ButtonStyle(&Look.SmallStyle).HAlign(HAlign_Center).VAlign(VAlign_Center).ContentPadding(FMargin(0, 0, 0, 5)).IsFocusable(false)
			.OnClicked_Lambda([this, Id, By] { StepRow(Id, By); return FReply::Handled(); })
			[Text(Sign, Strong(30), Ink)]
		];
	};
	const TSharedRef<SHorizontalBox> Pips = SNew(SHorizontalBox);
	for (int32 I = 0; I < Choices; ++I)
		Pips->AddSlot().AutoWidth().Padding(3, 0)
		[
			SNew(SBox).WidthOverride(8).HeightOverride(8)
			[
				SNew(SImage).Image_Lambda([this, Id, I, &Look]
				{
					const pestset::Row* Row = RowOf(Id);
					const bool bHere = Row && (Id == "WindowMode" ? Of(Row->choices[static_cast<size_t>(I)].id) == WishMode : Row->Index() == I);
					return static_cast<const FSlateBrush*>(bHere ? &Look.PipOn : &Look.PipOff);
				})
			]
		];
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(TEXT("\u2039"), -1)]
		+ SHorizontalBox::Slot().FillWidth(1)
		[
			SNew(SOverlay)
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(Choices > 0 ? VAlign_Top : VAlign_Center)[Live([this, Id] { return ShownValue(Id); }, Strong(25), [this, Id] { return IsReady(Id) ? Ink : Faded; })]
			+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom)[Pips]
		]
		+ SHorizontalBox::Slot().AutoWidth()[Arrow(TEXT("\u203A"), 1)];
}

/** Two choices side by side. */
TSharedRef<SWidget> SPestSettingsMenu::MakeSegments(const pestset::Row& Row)
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const TSharedRef<SHorizontalBox> Box = SNew(SHorizontalBox);
	for (const pestset::Choice& C : Row.choices)
	{
		const std::string Id = Row.id, Value = C.id;
		const auto IsOn = [this, Id, Value] { const pestset::Row* Now = RowOf(Id); return Now && Now->value == Value; };
		Box->AddSlot().FillWidth(1).Padding(Box->NumSlots() ? 8.f : 0.f, 0, 0, 0)
		[
			SNew(SBorder).BorderImage_Lambda([IsOn, &Look] { return static_cast<const FSlateBrush*>(IsOn() ? &Look.SmallOn : &Look.Small); }).Padding(0)
			[
				SNew(SButton).ButtonStyle(&Look.BareStyle).HAlign(HAlign_Center).VAlign(VAlign_Center).ContentPadding(0).IsFocusable(false)
				.OnClicked_Lambda([this, Id, Value] { if (const pestset::Row* Now = RowOf(Id)) Settings->Set(*Now, Of(Value)); return FReply::Handled(); })
				[Live([Name = Of(C.name)] { return Name; }, Strong(24), [IsOn] { return IsOn() ? Linen : Ink; })]
			]
		];
	}
	return Box;
}

TSharedRef<SWidget> SPestSettingsMenu::MakeSlider(const pestset::Row& Row)
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const std::string Id = Row.id;
	const float Low = Row.min, High = Row.max;
	const auto Part = [this, Id, Low, High] { const pestset::Row* Now = RowOf(Id); return Now ? FMath::Clamp((Now->Number() - Low) / (High - Low), 0.f, 1.f) : 0.f; };
	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
		[
			SNew(SOverlay)
			+ SOverlay::Slot().VAlign(VAlign_Center).Padding(4, 0)[SNew(SBox).HeightOverride(10)[SNew(SImage).Image(&Look.Track)]]
			+ SOverlay::Slot().VAlign(VAlign_Center).Padding(4, 0)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(TAttribute<float>::CreateLambda([Part] { return FMath::Max(Part(), 0.001f); }))[SNew(SBox).HeightOverride(10)[SNew(SImage).Image(&Look.Fill)]]
				+ SHorizontalBox::Slot().FillWidth(TAttribute<float>::CreateLambda([Part] { return FMath::Max(1.f - Part(), 0.001f); }))[SNew(SSpacer)]
			]
			+ SOverlay::Slot().VAlign(VAlign_Center)
			[
				SNew(SBox).HeightOverride(34)
				[
					SNew(SSlider).Style(&Look.Slider).IndentHandle(false).IsFocusable(false).MinValue(Low).MaxValue(High)
					.Value_Lambda([this, Id, Low] { const pestset::Row* Now = RowOf(Id); return Now ? Now->Number() : Low; })
					.OnValueChanged_Lambda([this, Id](float Value) { if (const pestset::Row* Now = RowOf(Id)) Settings->Set(*Now, FString::SanitizeFloat(Value)); })
				]
			]
		]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
		[SNew(SBox).WidthOverride(108).HAlign(HAlign_Right)[Live([this, Id] { return ShownValue(Id); }, Strong(25), [this, Id] { return IsReady(Id) ? Ink : Faded; })]];
}

TSharedRef<SWidget> SPestSettingsMenu::MakeKey(const pestset::Action& Action)
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const std::string Id = Action.id;
	const auto Waits = [this, Id] { return Listening == Id; };
	return SNew(SBox).HAlign(HAlign_Right)
	[
		SNew(SBox).WidthOverride(230)
		[
			SNew(SBorder).BorderImage_Lambda([Waits, &Look] { return static_cast<const FSlateBrush*>(Waits() ? &Look.SmallOn : &Look.Small); }).Padding(0)
			[
				SNew(SButton).ButtonStyle(&Look.BareStyle).HAlign(HAlign_Center).VAlign(VAlign_Center).ContentPadding(0).IsFocusable(false)
				.OnClicked_Lambda([this, Id] { Listen(Id); return FReply::Handled(); })
				[
					Live([this, Id, Waits]
					{
						const pestset::Action* Now = Settings.IsValid() ? Settings->Values().FindAction(Id) : nullptr;
						return Waits() ? FString(TEXT("Press a key")) : Now ? UPestSettings::NameOf(KeyNamed(Now->key)) : FString();
					}, Strong(24), [Waits] { return Waits() ? Linen : Ink; })
				]
			]
		]
	];
}

/** Explains the picked line, and shows what the change did to the speed. */
TSharedRef<SWidget> SPestSettingsMenu::MakeSide()
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const auto Picked = [this]() -> const FLine* { return Lines.IsValidIndex(Selected) ? &Lines[Selected] : nullptr; };
	const auto Name = [this, Picked]
	{
		const FLine* Line = Picked();
		if (!Line) return FString();
		if (const pestset::Row* Row = RowOf(Line->Row)) return Of(Row->name);
		const pestset::Action* Action = Settings.IsValid() ? Settings->Values().FindAction(Line->Action) : nullptr;
		return Action ? Of(Action->name) : FString();
	};
	const auto Hint = [this, Picked]
	{
		const FLine* Line = Picked();
		if (!Line) return FString();
		if (!Listening.empty()) return FString(TEXT("Press the key or mouse button you want. Escape keeps the old one."));
		const pestset::Row* Row = RowOf(Line->Row);
		if (!Row) return FString(TEXT("Click the key or press Enter, then press a new one. If something else uses it, the two change places."));
		FString Words = Of(Row->hint);
		if (!IsReady(Line->Row))
			Words += Row->use == "SoundClass" ? TEXT("\n\nNot connected to the sounds yet.") : Line->Row == "Resolution" && !GIsEditor ? TEXT("\n\nBorderless always uses your screen's own size.") : TEXT("\n\nThis works in the finished game, not inside the Unreal editor.");
		return Words;
	};
	const auto Button = [&Look](const TCHAR* Label, bool bStrong, FOnClicked OnClick)
	{
		return SNew(SButton).ButtonStyle(bStrong ? &Look.BuyStyle : &Look.SmallStyle).ContentPadding(FMargin(20, 10)).HAlign(HAlign_Center).IsFocusable(false).OnClicked(OnClick)
			[Text(Label, Title(26), bStrong ? Linen : Ink)];
	};
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Live(Name, Title(34), [] { return Ink; }, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 14, 0, 0)[Live(Hint, Body(26), [] { return Ink; }, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 0)[Live([this] { return Message; }, Strong(25), [] { return Red; }, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 16, 0, 0)
		[
			SNew(SBox).Visibility_Lambda([this] { return Page().id == "Display" && WindowWaits() ? EVisibility::Visible : EVisibility::Collapsed; })
			[Button(TEXT("Use this window"), true, FOnClicked::CreateSPLambda(this, [this] { TryWindow(); return FReply::Handled(); }))]
		]
		+ SVerticalBox::Slot().FillHeight(1)[SNew(SSpacer)]
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)[Live([] { return FString::FromInt(FMath::RoundToInt(UPestGameViewport::GetFrameRate())); }, Title(46), [] { return Green; })]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(10, 0, 0, 8)[Text(TEXT("frames per second now"), Body(24), Chestnut)]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 2, 0, 0)[Text(GRHIAdapterName, Body(21), Chestnut, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 20, 0, 0)
		[Button(TEXT("Reset this page"), false, FOnClicked::CreateSPLambda(this, [this]
		{
			Settings->ResetTab(Of(Page().id));
			// The window isn't changed without a question.
			if (const pestset::Row* Mode = RowOf("WindowMode"); Mode && Page().id == "Display") { WishMode = Of(Mode->normal); WishSize = Of(RowOf("Resolution")->normal); }
			Message.Reset();
			return FReply::Handled();
		}))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 12, 0, 0)[Button(TEXT("Back to the game"), true, FOnClicked::CreateSPLambda(this, [this] { Close(); return FReply::Handled(); }))]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 14, 0, 0)[Live([this]
		{
			const FString Keys = TEXT("W S choose   A D change   Q E pages");
			return Page().id == "Controls" ? Keys + TEXT("   Enter new key") : Page().id == "Display" && WindowWaits() ? Keys + TEXT("   Enter use window") : Keys;
		}, Body(21), [] { return Chestnut; }, true)];
}

TSharedRef<SWidget> SPestSettingsMenu::MakeTrial()
{
	const PestSettingsLook::FLook& Look = PestSettingsLook::FLook::Get();
	const auto Button = [this, &Look](const TCHAR* Label, bool bKeep)
	{
		return SNew(SButton).ButtonStyle(bKeep ? &Look.BuyStyle : &Look.SmallStyle).ContentPadding(FMargin(26, 12)).HAlign(HAlign_Center).IsFocusable(false)
			.OnClicked_Lambda([this, bKeep] { EndTrial(bKeep); return FReply::Handled(); })[Text(Label, Title(28), bKeep ? Linen : Ink)];
	};
	return SNew(SOverlay).Visibility_Lambda([this] { return Trial >= 0.f ? EVisibility::Visible : EVisibility::Collapsed; })
		+ SOverlay::Slot()[SNew(SImage).Image(&Look.Shade)]
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
		[
			SNew(SBorder).BorderImage(&Look.Paper).Padding(FMargin(48, 36))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[Text(TEXT("Keep this window?"), Title(40), Ink)]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0, 12, 0, 26)
				[Live([this] { return FString::Printf(TEXT("It goes back by itself in %d seconds."), FMath::CeilToInt(FMath::Max(Trial, 0.f))); }, Body(27), [] { return Ink; })]
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 14, 0)[Button(TEXT("Keep it"), true)]
					+ SHorizontalBox::Slot().AutoWidth()[Button(TEXT("Go back"), false)]
				]
			]
		];
}
