#include "Player/PestPlayerHud.h"

#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/Texture2D.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Misc/Paths.h"
#include "Player/PestInventoryComponent.h"
#include "Player/PestPlayerBodyComponent.h"
#include "Player/PestPlayerMoveComponent.h"
#include "Settings/PestSettings.h"
#include "Styling/SlateTypes.h"
#include "Styling/StyleDefaults.h"
#include "UObject/UnrealType.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SUniformGridPanel.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace PestSlots
{
static FLinearColor Colour(const TCHAR* Hex, float Alpha = 1.f)
{
	FLinearColor C = FLinearColor::FromSRGBColor(FColor::FromHex(Hex));
	C.A = Alpha;
	return C;
}
// Soft Ink palette, the same as the upgrade board
static const FLinearColor Ink = Colour(TEXT("3A2418")), Linen = Colour(TEXT("FFF1D0")), Plaster = Colour(TEXT("F3D6A6")), Green = Colour(TEXT("1F5E58")),
	Brass = Colour(TEXT("E0A556")), Lemon = Colour(TEXT("FBB320")), Faded = Colour(TEXT("8D6F55"));

/** Sizes are pixels on a 1920 x 1080 screen. */
static FSlateFontInfo Font(const TCHAR* File, float Pixels) { return FSlateFontInfo(FPaths::ProjectContentDir() / TEXT("Data/Fonts") / File, Pixels * 0.75f); }
static FSlateFontInfo Title(float Pixels) { return Font(TEXT("YoungSerif-Regular.ttf"), Pixels); }
static FSlateFontInfo Plain(float Pixels) { return Font(TEXT("AlegreyaSans-Medium.ttf"), Pixels); }
static FSlateFontInfo Strong(float Pixels) { return Font(TEXT("AlegreyaSans-ExtraBold.ttf"), Pixels); }

struct FLook
{
	FSlateRoundedBoxBrush Slot{Colour(TEXT("FFF1D0"), 0.90f), 12.f, Ink, 2.5f}, SlotHover{Plaster, 12.f, Ink, 2.5f}, Picked{Linen, 12.f, Lemon, 5.f},
		Quick{Colour(TEXT("F3D6A6"), 0.94f), 34.f, Ink, 2.5f}, QuickHover{Linen, 34.f, Ink, 2.5f}, Paper{Linen, 16.f, Ink, 3.f}, Tray{Green, 16.f, Ink, 3.f},
		Pip{Lemon, 5.f, Ink, 1.5f}, PipOff{Colour(TEXT("FFF1D0"), 0.25f), 5.f, Ink, 1.5f}, Key{Ink, 7.f}, Fill{Colour(TEXT("1F5E58"), 0.55f), 10.f}, Prompt{Colour(TEXT("3A2418"), 0.82f), 14.f};
	static FButtonStyle Button(const FSlateBrush& Normal, const FSlateBrush& Hovered)
	{
		return FButtonStyle().SetNormal(Normal).SetHovered(Hovered).SetPressed(Hovered).SetDisabled(Normal).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0));
	}
	FButtonStyle SlotStyle = Button(Slot, SlotHover), QuickStyle = Button(Quick, QuickHover);

	static const FLook& Get() { static const FLook Look; return Look; }
};

static TSharedRef<STextBlock> Text(const TAttribute<FText>& In, const FSlateFontInfo& Face, const FLinearColor& Tint)
{
	return SNew(STextBlock).Text(In).Font(Face).ColorAndOpacity(Tint);
}
static TSharedRef<SWidget> KeyCap(const FString& Key)
{
	return SNew(SBorder).BorderImage(&FLook::Get().Key).Padding(FMargin(7, 0, 7, 1))[Text(FText::FromString(Key), Strong(16), Linen)];
}
/** The player's own key for one the game listens to. */
static FString KeyFor(const FKey& GameKey) { return UPestSettingsLibrary::GetKeyText(GameKey); }
static FString QuickKey(int32 Slot)
{
	const FKey Keys[] = {EKeys::Z, EKeys::X, EKeys::C, EKeys::G, EKeys::T, EKeys::Y};
	return KeyFor(Keys[FMath::Clamp(Slot, 0, 5)]);
}
static constexpr int32 Columns = 9;
}

using namespace PestSlots;

TSharedPtr<SPestPlayerHud> SPestPlayerHud::Open(APlayerController* InPlayer, UPestPlayerBodyComponent* InBody)
{
	const ULocalPlayer* Local = InPlayer ? InPlayer->GetLocalPlayer() : nullptr;
	if (!Local || !Local->ViewportClient) return nullptr;
	const TSharedRef<SPestPlayerHud> Hud = SNew(SPestPlayerHud, InPlayer, InBody);
	Hud->Viewport = Local->ViewportClient;
	Local->ViewportClient->AddViewportWidgetContent(Hud, 5);
	return Hud;
}

void SPestPlayerHud::Close()
{
	if (UGameViewportClient* View = Viewport.Get()) View->RemoveViewportWidgetContent(AsShared());
	Viewport.Reset();
}

void SPestPlayerHud::Construct(const FArguments&, APlayerController* InPlayer, UPestPlayerBodyComponent* InBody)
{
	Player = InPlayer;
	Body = InBody;
	SetVisibility(EVisibility::SelfHitTestInvisible);
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit).VAlign(VAlign_Bottom).HAlign(HAlign_Center).Visibility(EVisibility::SelfHitTestInvisible)
		[
			SNew(SBox).WidthOverride(1920).HeightOverride(1080).Visibility(EVisibility::SelfHitTestInvisible)
			[
				SNew(SOverlay).Visibility(EVisibility::SelfHitTestInvisible)
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 138)[SAssignNew(BackpackBox, SBox)]
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 132)[MakePrompt()]
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0, 0, 0, 26)[SAssignNew(BarBox, SBox)]
				+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top)[MakeCursor()]
			]
		]
	];
}

// ---------------------------------------------------------------- what is in the slots

UPestInventoryComponent* SPestPlayerHud::Bag() const { return Body.IsValid() ? UPestInventoryComponent::Of(Body->GetOwner()) : nullptr; }

static int32 PestAt(const TArray<int32>& From, int32 Index, int32 Else) { return From.IsValidIndex(Index) ? From[Index] : Else; }

int32 SPestPlayerHud::CountIn(int32 Slot) const
{
	const UPestInventoryComponent* B = Bag();
	if (!B) return 0;
	return Slot >= UPestInventoryComponent::QuickBase ? PestAt(B->QuickCount, Slot - UPestInventoryComponent::QuickBase, 0) : PestAt(B->SlotCount, Slot, 0);
}

int32 SPestPlayerHud::ItemIn(int32 Slot) const
{
	const UPestInventoryComponent* B = Bag();
	if (!B || CountIn(Slot) <= 0) return -1;
	return Slot >= UPestInventoryComponent::QuickBase ? PestAt(B->QuickItem, Slot - UPestInventoryComponent::QuickBase, -1) : PestAt(B->SlotItem, Slot, -1);
}

int32 SPestPlayerHud::GradeIn(int32 Slot) const
{
	const UPestInventoryComponent* B = Bag();
	return B && Slot < UPestInventoryComponent::QuickBase && CountIn(Slot) > 0 ? PestAt(B->SlotGrade, Slot, 0) : 0;
}

bool SPestPlayerHud::Matches(int32 Slot) const
{
	bool bMatch = true;
	if (UPestInventoryComponent* B = Bag(); B && bOpen && ItemIn(Slot) >= 0) B->SlotMatchesTab(Slot, bMatch);
	return bMatch;
}

const FSlateBrush* SPestPlayerHud::IconOf(int32 Item) const
{
	const UPestInventoryComponent* B = Bag();
	if (!B || !B->ItemIcons.IsValidIndex(Item) || !B->ItemIcons[Item]) return FStyleDefaults::GetNoBrush();
	TSharedPtr<FSlateBrush>& Brush = Icons.FindOrAdd(Item);
	if (!Brush)
	{
		Brush = MakeShared<FSlateBrush>();
		Brush->SetResourceObject(B->ItemIcons[Item]);
		Brush->ImageSize = FVector2f(64, 64);
	}
	return Brush.Get();
}

bool SPestPlayerHud::CanClick() const { return bOpen; }

bool SPestPlayerHud::WantsBackpack() const
{
	// BP_Farmer opens and closes the inventory. Its last tab is the shop, which the old HUD draws.
	const APawn* Pawn = Player.IsValid() ? Player->GetPawn() : nullptr;
	const FBoolProperty* Flag = Pawn ? FindFProperty<FBoolProperty>(Pawn->GetClass(), TEXT("InventoryOpen")) : nullptr;
	const UPestInventoryComponent* B = Bag();
	if (!Flag || !B || !Flag->GetPropertyValue_InContainer(Pawn)) return false;
	const TArray<FName>& Tabs = B->GetTabs();
	return !Tabs.IsValidIndex(B->ActiveTab) || Tabs[B->ActiveTab] != FName("Shop");
}

// ---------------------------------------------------------------- widgets

TSharedRef<SWidget> SPestPlayerHud::MakeSlot(int32 Slot, float Size, const FString& Key)
{
	const FLook& Look = FLook::Get();
	const bool bQuick = Slot >= UPestInventoryComponent::QuickBase;
	const auto Has = [](bool bShow) { return bShow ? EVisibility::HitTestInvisible : EVisibility::Collapsed; };
	const auto Pips = [this, Slot, Has](int32 From) { return TAttribute<EVisibility>::CreateLambda([this, Slot, Has, From] { return Has(GradeIn(Slot) >= From); }); };
	const auto Pip = [&Look] { return SNew(SBox).WidthOverride(11).HeightOverride(11)[SNew(SImage).Image(&Look.Pip)]; };

	// buttons only take the left button, so right clicks end up at the border around them
	const auto RightClick = [this, Slot](const FGeometry&, const FPointerEvent& Event)
	{
		UPestInventoryComponent* B = Bag();
		if (!B || Event.GetEffectingButton() != EKeys::RightMouseButton) return FReply::Unhandled();
		B->RequestClick(Slot, true);
		return FReply::Handled();
	};

	return SNew(SBox).WidthOverride(Size).HeightOverride(Size)
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SBorder).BorderImage(FStyleDefaults::GetNoBrush()).Padding(0).OnMouseButtonDown_Lambda(RightClick).OnMouseDoubleClick_Lambda(RightClick)
			.Visibility_Lambda([this] { return CanClick() ? EVisibility::Visible : EVisibility::HitTestInvisible; })
			[
				SNew(SButton).ButtonStyle(bQuick ? &Look.QuickStyle : &Look.SlotStyle).IsFocusable(false)
				.Visibility_Lambda([this] { return CanClick() ? EVisibility::Visible : EVisibility::HitTestInvisible; })
				.ToolTipText_Lambda([this, Slot]
				{
					const UPestInventoryComponent* B = Bag();
					const int32 Item = ItemIn(Slot);
					if (!B || !B->ItemNames.IsValidIndex(Item)) return FText::GetEmpty();
					static const TCHAR* const Grades[] = {TEXT(""), TEXT("Fine "), TEXT("Superb ")};
					return FText::FromString(Grades[FMath::Clamp(GradeIn(Slot), 0, 2)] + B->ItemNames[Item]);
				})
				.OnClicked_Lambda([this, Slot]
				{
					if (UPestInventoryComponent* B = Bag()) B->RequestClick(Slot);
					return FReply::Handled();
				})
			]
		]
		// the hotbar slot in hand
		+ SOverlay::Slot()[SNew(SImage).Image(&Look.Picked).Visibility_Lambda([this, Slot, bQuick, Has] { return Has(!bQuick && Bag() && Bag()->SelectedSlot == Slot); })]
		// a consumable fills up while it is used
		+ SOverlay::Slot().VAlign(VAlign_Bottom).Padding(5)
		[
			SNew(SBox).HeightOverride_Lambda([this, Size] { return FOptionalSize(Body.IsValid() ? (Size - 10.f) * Body->GetUseProgress() : 0.f); })
			.Visibility_Lambda([this, Slot, bQuick, Has] { return Has(bQuick && Body.IsValid() && Body->GetUseSlot() == Slot - UPestInventoryComponent::QuickBase); })
			[SNew(SImage).Image(&Look.Fill)]
		]
		+ SOverlay::Slot().Padding(Size * 0.13f)
		[
			SNew(SImage).Visibility(EVisibility::HitTestInvisible).Image_Lambda([this, Slot] { return IconOf(ItemIn(Slot)); })
			.ColorAndOpacity_Lambda([this, Slot] { return FSlateColor(FLinearColor(1, 1, 1, Matches(Slot) ? 1.f : 0.22f)); })
		]
		// round slots have no corner to write in, so their number gets its own dark tag
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(bQuick ? FMargin(0, 0, -2, -4) : FMargin(0, 0, 7, 1))
		[
			SNew(SBorder).BorderImage(bQuick ? &Look.Key : FStyleDefaults::GetNoBrush()).Padding(bQuick ? FMargin(7, 0, 7, 1) : FMargin(0))
			.Visibility_Lambda([this, Slot, Has] { return Has(CountIn(Slot) > 1); })
			[
				SNew(STextBlock).Font(Strong(bQuick ? 18 : 21)).ColorAndOpacity(bQuick ? Linen : Ink)
				.ShadowColorAndOpacity(bQuick ? FLinearColor::Transparent : Linen).ShadowOffset(FVector2D(1.5, 1.5))
				.Text_Lambda([this, Slot] { return FText::AsNumber(CountIn(Slot)); })
			]
		]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0, 7, 7, 0)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[SNew(SBox).Visibility(Pips(2))[Pip()]]
			+ SHorizontalBox::Slot().AutoWidth().Padding(2, 0, 0, 0)[SNew(SBox).Visibility(Pips(1))[Pip()]]
		]
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(-3, -5, 0, 0)
		[
			SNew(SBox).Visibility(Key.IsEmpty() ? EVisibility::Collapsed : EVisibility::HitTestInvisible)[KeyCap(Key)]
		]
	];
}

TSharedRef<SWidget> SPestPlayerHud::MakeQuick(float Size)
{
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	const int32 Num = Bag() ? Bag()->GetNumQuickSlots() : 0;
	for (int32 I = 0; I < Num; ++I)
		Row->AddSlot().AutoWidth().Padding(I ? 8.f : 0.f, 0, 0, 0)[MakeSlot(UPestInventoryComponent::QuickBase + I, Size, QuickKey(I))];
	return Row;
}

TSharedRef<SWidget> SPestPlayerHud::MakeBar()
{
	const TSharedRef<SHorizontalBox> Hotbar = SNew(SHorizontalBox);
	const int32 Num = Bag() ? Bag()->HotbarSize : 0;
	for (int32 I = 0; I < Num; ++I) Hotbar->AddSlot().AutoWidth().Padding(I ? 8.f : 0.f, 0, 0, 0)[MakeSlot(I, 72.f, FString::FromInt(I + 1))];

	// dashes ready, only with the upgrade
	const TSharedRef<SHorizontalBox> Dash = SNew(SHorizontalBox);
	Dash->AddSlot().AutoWidth()[KeyCap(KeyFor(EKeys::LeftControl))];
	Dash->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8, 0, 0, 0)
	[
		SNew(STextBlock).Font(Strong(20)).ColorAndOpacity(Linen).ShadowColorAndOpacity(Ink).ShadowOffset(FVector2D(1.5, 1.5)).Text_Lambda([this]
		{
			const UPestPlayerMoveComponent* Move = Body.IsValid() ? UPestPlayerMoveComponent::Of(Body->GetOwner()) : nullptr;
			const int32 Ready = Move ? Move->GetDashes() : 0;
			return Ready > 1 ? FText::Format(NSLOCTEXT("Pest", "DashMany", "Dash x{0}"), Ready) : Ready == 1 ? NSLOCTEXT("Pest", "DashOne", "Dash")
				: FText::Format(NSLOCTEXT("Pest", "DashWait", "Dash {0}"), FText::AsPercent(Move ? Move->GetDashRecharge() : 0.f));
		})
	];
	Dash->SetVisibility(TAttribute<EVisibility>::CreateLambda([this]
	{
		const UPestPlayerMoveComponent* Move = Body.IsValid() ? UPestPlayerMoveComponent::Of(Body->GetOwner()) : nullptr;
		return Move && (Move->GetDashes() > 0 || Move->GetDashRecharge() < 1.f) ? EVisibility::HitTestInvisible : EVisibility::Hidden;
	}));

	return SNew(SHorizontalBox)
		// the same width on both sides keeps the hotbar in the middle of the screen
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(460).HAlign(HAlign_Right).Padding(FMargin(0, 0, 30, 0))[Dash]]
		+ SHorizontalBox::Slot().AutoWidth()[Hotbar]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).WidthOverride(460).HAlign(HAlign_Left).Padding(FMargin(30, 0, 0, 0))[MakeQuick(68.f)]];
}

TSharedRef<SWidget> SPestPlayerHud::MakeBackpack()
{
	const FLook& Look = FLook::Get();
	UPestInventoryComponent* B = Bag();
	if (!B) return SNullWidget::NullWidget;

	const TSharedRef<SUniformGridPanel> Grid = SNew(SUniformGridPanel).SlotPadding(FMargin(4));
	for (int32 I = B->HotbarSize; I < B->NumSlots; ++I) Grid->AddSlot((I - B->HotbarSize) % Columns, (I - B->HotbarSize) / Columns)[MakeSlot(I, 72.f, FString())];

	const TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox);
	for (int32 I = 0; I < B->GetTabs().Num(); ++I)
	{
		Tabs->AddSlot().AutoWidth().Padding(I ? 6.f : 0.f, 0, 0, 0)
		[
			SNew(SButton).ButtonStyle(&Look.SlotStyle).IsFocusable(false).ContentPadding(FMargin(16, 4, 16, 6))
			.OnClicked_Lambda([this, I] { if (UPestInventoryComponent* Mine = Bag()) Mine->ActiveTab = I; return FReply::Handled(); })
			[
				SNew(STextBlock).Text(FText::FromString(FName::NameToDisplayString(B->GetTabs()[I].ToString(), false)))
				.Font_Lambda([this, I] { return Bag() && Bag()->ActiveTab == I ? Strong(20) : Plain(20); })
				.ColorAndOpacity_Lambda([this, I] { return FSlateColor(Bag() && Bag()->ActiveTab == I ? Green : Faded); })
			]
		];
	}

	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot().AutoWidth()
		[
			SNew(SBorder).BorderImage(&Look.Paper).Padding(FMargin(26, 18, 26, 22))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(4, 0, 0, 10)[Text(NSLOCTEXT("Pest", "Backpack", "Backpack"), Title(34), Ink)]
				+ SVerticalBox::Slot().AutoHeight().Padding(4, 0, 0, 12)[Tabs]
				+ SVerticalBox::Slot().AutoHeight()[Grid]
				+ SVerticalBox::Slot().AutoHeight().Padding(4, 12, 0, 0)
				[
					Text(FText::Format(NSLOCTEXT("Pest", "BackpackHelp", "Right-click takes half a stack, or puts down one. {0} drops what you hold."), FText::FromString(KeyFor(EKeys::N))), Plain(19), Faded)
				]
			]
		]
		+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(18, 0, 0, 0)
		[
			SNew(SBorder).BorderImage(&Look.Tray).Padding(FMargin(26, 18, 26, 24))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 2)[Text(NSLOCTEXT("Pest", "Consumables", "Consumables"), Title(28), Linen)]
				+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 18)
				[
					SNew(SBox).WidthOverride(330)
					[
						SNew(STextBlock).AutoWrapText(true).Font(Plain(19)).ColorAndOpacity(Plaster)
						.Text(NSLOCTEXT("Pest", "ConsumablesHelp", "Food, drinks and tonics. Press the key on a slot to use one. Sprinting or jumping stops you without wasting it."))
					]
				]
				+ SVerticalBox::Slot().AutoHeight()[MakeQuick(72.f)]
			]
		];
}

/** The stack on the mouse. */
TSharedRef<SWidget> SPestPlayerHud::MakeCursor()
{
	const TSharedRef<SOverlay> Stack = SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SImage).Image_Lambda([this] { return IconOf(Bag() && Bag()->CursorCount > 0 ? Bag()->CursorItem : -1); })]
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom)
		[
			SNew(STextBlock).Font(Strong(21)).ColorAndOpacity(Linen).ShadowColorAndOpacity(Ink).ShadowOffset(FVector2D(1.5, 1.5))
			.Text_Lambda([this] { return Bag() && Bag()->CursorCount > 1 ? FText::AsNumber(Bag()->CursorCount) : FText::GetEmpty(); })
		];
	const TSharedRef<SBox> Box = SNew(SBox).WidthOverride(60).HeightOverride(60)
		.Visibility_Lambda([this] { return bOpen && Bag() && Bag()->CursorCount > 0 ? EVisibility::HitTestInvisible : EVisibility::Hidden; })[Stack];
	Box->SetRenderTransform(TAttribute<TOptional<FSlateRenderTransform>>::CreateLambda([this]() -> TOptional<FSlateRenderTransform>
	{
		// the box sits at the corner of the 1920 x 1080 page
		const FGeometry Page = GetTickSpaceGeometry();
		const FVector2D Size(Page.GetLocalSize());
		const double Scale = FMath::Min(Size.X / 1920.0, Size.Y / 1080.0);
		if (Scale <= 0.0) return TOptional<FSlateRenderTransform>();
		const FVector2D Corner((Size.X - 1920.0 * Scale) * 0.5, Size.Y - 1080.0 * Scale);
		const FVector2D Mouse(Page.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos()));
		return FSlateRenderTransform(FVector2f((Mouse - Corner) / Scale - FVector2D(30, 30)));
	}));
	return Box;
}

TSharedRef<SWidget> SPestPlayerHud::MakePrompt()
{
	return SNew(SBorder).BorderImage(&FLook::Get().Prompt).Padding(FMargin(18, 8, 20, 10))
		.Visibility_Lambda([this] { return bHighFive && !bOpen ? EVisibility::HitTestInvisible : EVisibility::Collapsed; })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[SNew(SBorder).BorderImage(&FLook::Get().Slot).Padding(FMargin(10, 0, 10, 2))[Text(TAttribute<FText>::CreateLambda([] { return FText::FromString(KeyFor(EKeys::E)); }), Strong(22), Ink)]]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(10, 0, 0, 0)[Text(NSLOCTEXT("Pest", "HighFive", "High five!"), Strong(24), Linen)]
		];
}

void SPestPlayerHud::Tick(const FGeometry& Geometry, const double Time, const float Delta)
{
	SCompoundWidget::Tick(Geometry, Time, Delta);
	UPestInventoryComponent* B = Bag();
	if (!B) return;
	const bool bWanted = WantsBackpack();
	const int32 Quick = B->GetNumQuickSlots();
	const int32 Settings = UPestSettings::Get() ? UPestSettings::Get()->GetVersion() : 0;
	const bool bLayout = SeenSlots != B->NumSlots || SeenQuick != Quick || SeenTabs != B->GetTabs().Num() || SeenSettings != Settings;
	if (bLayout)
	{
		BarBox->SetContent(MakeBar());
		BarBox->SetRenderTransformPivot(FVector2D(0.5, 1.0));
		BarBox->SetRenderTransform(FSlateRenderTransform(UPestSettingsLibrary::GetHudScale()));
	}
	SeenSettings = Settings;
	if (bLayout || bWanted != bOpen)
	{
		if (bOpen && !bWanted && B->CursorCount > 0) B->RequestReturnCursor();
		bOpen = bWanted;
		BackpackBox->SetContent(bOpen ? MakeBackpack() : SNullWidget::NullWidget);
	}
	SeenSlots = B->NumSlots;
	SeenQuick = Quick;
	SeenTabs = B->GetTabs().Num();
	if (Time >= NextLook)
	{
		NextLook = Time + 0.15;
		bHighFive = Body.IsValid() && Body->FindHighFive() != nullptr;
	}
}
