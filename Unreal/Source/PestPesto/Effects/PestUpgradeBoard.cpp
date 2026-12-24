#include "Effects/PestUpgradeBoard.h"

#include "Effects/PestEffectsState.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateNoResource.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Misc/Paths.h"
#include "Styling/SlateTypes.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSpacer.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

#include <string>

namespace PestBoard
{
static FLinearColor Colour(const TCHAR* Hex, float Alpha = 1.f)
{
	FLinearColor C = FLinearColor::FromSRGBColor(FColor::FromHex(Hex));
	C.A = Alpha;
	return C;
}
// Soft Ink palette
static const FLinearColor Ink = Colour(TEXT("3A2418")), Linen = Colour(TEXT("FFF1D0")), Plaster = Colour(TEXT("F3D6A6")), Green = Colour(TEXT("1F5E58")),
	Red = Colour(TEXT("AA3931")), Terracotta = Colour(TEXT("C0633D")), TerracottaLight = Colour(TEXT("CF7450")), Chestnut = Colour(TEXT("75412B")),
	Brass = Colour(TEXT("E0A556")), Lemon = Colour(TEXT("FBB320")), Faded = Colour(TEXT("8D6F55")), Dots = Colour(TEXT("C9A777")), Muted = Colour(TEXT("D9BC93"));

// Areas of the first four tabs. The fifth is the job levels.
static const char* const Areas[] = {"farm", "kitchen", "dining", "player"};
static const TCHAR* const Titles[] = {TEXT("Farm"), TEXT("Kitchen"), TEXT("Dining room"), TEXT("You"), TEXT("Jobs")};
static constexpr int32 JobTab = 4;

/** Sizes are pixels on a 1920 x 1080 screen. */
static FSlateFontInfo Font(const TCHAR* File, float Pixels)
{
	return FSlateFontInfo(FPaths::ProjectContentDir() / TEXT("Data/Fonts") / File, Pixels * 0.75f);
}
static FSlateFontInfo Title(float Pixels) { return Font(TEXT("YoungSerif-Regular.ttf"), Pixels); }
static FSlateFontInfo Body(float Pixels) { return Font(TEXT("AlegreyaSans-Medium.ttf"), Pixels); }
static FSlateFontInfo Strong(float Pixels) { return Font(TEXT("AlegreyaSans-ExtraBold.ttf"), Pixels); }

// Brushes live as long as the game, because Slate only keeps pointers to them.
struct FLook
{
	FSlateRoundedBoxBrush Board{Green, 18.f, Ink, 3.f}, Paper{Linen, 12.f, Ink, 3.f}, Picked{Plaster, 8.f, Ink, 2.5f}, Clear{FLinearColor::Transparent, 8.f},
		Hover{Colour(TEXT("F3D6A6"), 0.45f), 8.f}, TabOn{Linen, 12.f, Ink, 2.f}, TabHover{Colour(TEXT("FFF1D0"), 0.15f), 12.f}, PipOn{Brass, 7.f, Ink, 2.f}, PipOff{FLinearColor::Transparent, 7.f, Ink, 2.f},
		Buy{Terracotta, 12.f, Ink, 3.f}, BuyHover{TerracottaLight, 12.f, Ink, 3.f}, BuyOff{Muted, 12.f, Ink, 3.f}, Card{Linen, 12.f, Ink, 2.5f}, CardOn{Plaster, 12.f, Ink, 2.5f};
	FSlateColorBrush Shade{Colour(TEXT("3A2418"), 0.38f)};

	static FButtonStyle Button(const FSlateBrush& Normal, const FSlateBrush& Hovered)
	{
		return FButtonStyle().SetNormal(Normal).SetHovered(Hovered).SetPressed(Hovered).SetDisabled(Normal).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 2, 0, 0));
	}
	FButtonStyle Row = Button(Clear, Hover), RowOn = Button(Picked, Picked), TabStyle = Button(Clear, TabHover), TabOnStyle = Button(TabOn, TabOn),
		BuyStyle = Button(Buy, BuyHover), BuyOffStyle = Button(BuyOff, BuyOff), CardStyle = Button(Card, CardOn), CardOnStyle = Button(CardOn, CardOn);

	// The dotted leader sits in a scroll box, whose default shadow would leave a dark mark at the cut.
	FScrollBoxStyle Leader = FScrollBoxStyle().SetTopShadowBrush(FSlateNoResource()).SetBottomShadowBrush(FSlateNoResource())
		.SetLeftShadowBrush(FSlateNoResource()).SetRightShadowBrush(FSlateNoResource());

	static const FLook& Get() { static const FLook Look; return Look; }
};

static FString Str(const PestFx::Str& In) { return UTF8_TO_TCHAR(In.c_str()); }
static FName Name(const PestFx::Str& In) { return FName(UTF8_TO_TCHAR(In.c_str())); }
static FString Number(int32 Value) { return FText::AsNumber(Value).ToString(); }

static TSharedRef<STextBlock> Text(const FString& In, const FSlateFontInfo& Face, const FLinearColor& Tint, bool bWrap = false)
{
	return SNew(STextBlock).Text(FText::FromString(In)).Font(Face).ColorAndOpacity(Tint).AutoWrapText(bWrap);
}
}

using namespace PestBoard;

static TWeakPtr<SPestUpgradeBoard> PestOpenBoard;

void SPestUpgradeBoard::Open(APlayerController* InPlayer)
{
	const ULocalPlayer* Local = InPlayer ? InPlayer->GetLocalPlayer() : nullptr;
	if (!Local || !Local->ViewportClient || PestOpenBoard.IsValid()) return;
	const TSharedRef<SPestUpgradeBoard> Board = SNew(SPestUpgradeBoard, InPlayer);
	PestOpenBoard = Board;
	Board->Viewport = Local->ViewportClient;
	Local->ViewportClient->AddViewportWidgetContent(Board, 50);
	InPlayer->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Board));
	InPlayer->SetShowMouseCursor(true);
}

void SPestUpgradeBoard::Close()
{
	const TSharedRef<SWidget> Keep = AsShared();
	PestOpenBoard.Reset();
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

void SPestUpgradeBoard::CloseAny()
{
	if (const TSharedPtr<SPestUpgradeBoard> Board = PestOpenBoard.Pin()) Board->Close();
}

UPestEffectsSubsystem* SPestUpgradeBoard::Effects() const { return Player.IsValid() ? UPestEffectsSubsystem::Get(Player.Get()) : nullptr; }
APestEffectsOwner* SPestUpgradeBoard::Me() const { const UPestEffectsSubsystem* Fx = Effects(); return Fx ? Fx->FindPlayer(Player.Get()) : nullptr; }

void SPestUpgradeBoard::Construct(const FArguments& InArgs, APlayerController* InPlayer)
{
	Player = InPlayer;
	const FLook& Look = FLook::Get();
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()[SNew(SImage).Image(&Look.Shade)]
		+ SOverlay::Slot()
		[
			SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
			[
				SNew(SBox).WidthOverride(1920).HeightOverride(1080).Padding(FMargin(180, 96))
				[
					SNew(SBorder).BorderImage(&Look.Board).Padding(22)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[SAssignNew(TabBox, SBox).HeightOverride(64)]
						+ SVerticalBox::Slot().FillHeight(1).Padding(0, 18, 0, 0)
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot().AutoWidth()
							[
								SNew(SBorder).BorderImage(&Look.Paper).Padding(FMargin(28, 16))[SAssignNew(ListBox, SBox).WidthOverride(824)]
							]
							+ SHorizontalBox::Slot().FillWidth(1).Padding(18, 0, 0, 0)
							[
								SNew(SBorder).BorderImage(&Look.Paper).Padding(FMargin(40, 36))[SAssignNew(DetailBox, SBox)]
							]
						]
					]
				]
			]
		]
	];
	SetTab(0);
}

void SPestUpgradeBoard::Tick(const FGeometry& Geometry, const double Time, const float Delta)
{
	SCompoundWidget::Tick(Geometry, Time, Delta);
	// A rebuild between press and release would swallow the click.
	if (FSlateApplication::Get().GetPressedMouseButtons().Num() > 0) return;
	const UPestEffectsSubsystem* Fx = Effects();
	if (Fx && (Fx->GetVersion() != SeenVersion || Fx->GetCoins() != SeenCoins)) Rebuild();
}

FReply SPestUpgradeBoard::OnKeyDown(const FGeometry& Geometry, const FKeyEvent& Key)
{
	const FKey K = Key.GetKey();
	if (K == EKeys::K || K == EKeys::Escape) Close();
	else if (K == EKeys::Q || K == EKeys::Left) SetTab((Tab + JobTab) % (JobTab + 1));
	else if (K == EKeys::R || K == EKeys::Right) SetTab((Tab + 1) % (JobTab + 1));
	else if (K == EKeys::W || K == EKeys::Up) Step(-1);
	else if (K == EKeys::S || K == EKeys::Down) Step(1);
	else if ((K == EKeys::E || K == EKeys::Enter) && !Key.IsRepeat() && Tab != JobTab) { if (APestEffectsOwner* Mine = Me()) Mine->ServerBuy(Selected); }
	return FReply::Handled();
}

void SPestUpgradeBoard::SetTab(int32 NewTab)
{
	Tab = NewTab;
	Selected = NAME_None;
	Scroll.Reset();
	Rebuild();
}

void SPestUpgradeBoard::Select(FName Id)
{
	Selected = Id;
	Rebuild();
}

void SPestUpgradeBoard::Step(int32 By)
{
	if (Order.Num() > 0) Select(Order[(Order.Find(Selected) + By + Order.Num()) % Order.Num()]);
	if (Scroll.IsValid() && SelectedRow.IsValid()) Scroll->ScrollDescendantIntoView(SelectedRow, false);
}

TSharedRef<SScrollBox> SPestUpgradeBoard::NewList()
{
	const float Offset = Scroll.IsValid() ? Scroll->GetScrollOffset() : 0.f;
	const TSharedRef<SScrollBox> List = SAssignNew(Scroll, SScrollBox).ScrollBarThickness(FVector2D(8, 8));
	List->SetScrollOffset(Offset);
	return List;
}

void SPestUpgradeBoard::Rebuild()
{
	UPestEffectsSubsystem* Fx = Effects();
	if (!Fx || !Fx->IsReady() || !Me())
	{
		SeenVersion = -1;
		ListBox->SetContent(Text(TEXT("The board isn't ready yet."), Body(26), Ink));
		return;
	}
	SeenVersion = Fx->GetVersion();
	SeenCoins = Fx->GetCoins();
	Order.Reset();
	TabBox->SetContent(MakeTabs());
	ListBox->SetContent(Tab == JobTab ? MakeJobList() : MakeUpgradeList());
	DetailBox->SetContent(Tab == JobTab ? MakeJobDetail() : MakeUpgradeDetail());
}

TSharedRef<SWidget> SPestUpgradeBoard::MakeTabs()
{
	const FLook& Look = FLook::Get();
	const TSharedRef<SHorizontalBox> Row = SNew(SHorizontalBox);
	for (int32 I = 0; I <= JobTab; ++I)
		Row->AddSlot().AutoWidth().Padding(0, 0, 8, 0)
		[
			SNew(SButton).ButtonStyle(I == Tab ? &Look.TabOnStyle : &Look.TabStyle).ContentPadding(FMargin(24, 12)).IsFocusable(false)
			.OnClicked_Lambda([this, I] { SetTab(I); return FReply::Handled(); })
			[Text(Titles[I], Title(27), I == Tab ? Ink : Plaster)]
		];
	Row->AddSlot().FillWidth(1)[SNew(SSpacer)];

	const auto Purse = [&Row](int32 Amount, const TCHAR* Unit)
	{
		Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(30, 0, 0, 0)[Text(Number(Amount), Title(29), Lemon)];
		Row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8, 0, 0, 0)[Text(Unit, Body(26), Linen)];
	};
	const PestFx::Owner& Mine = Me()->Core;
	if (Tab >= 3) { Purse(Mine.Tips, TEXT("Tips")); Purse(Mine.Essence, TEXT("Essence")); }
	else { Purse(Effects()->GetCoins(), TEXT("coins")); Purse(Effects()->GetTeam()->Core.Reputation, TEXT("Reputation")); }
	return Row;
}

TSharedRef<SWidget> SPestUpgradeBoard::MakeRow(FName Id, const FString& Label, int32 Level, int32 Levels, const FString& Right, const FLinearColor& RightColour, bool bLocked)
{
	const FLook& Look = FLook::Get();
	const TSharedRef<SHorizontalBox> Pips = SNew(SHorizontalBox);
	for (int32 I = 0; I < Levels; ++I)
		Pips->AddSlot().AutoWidth().Padding(0, 0, 5, 0)
		[SNew(SBox).WidthOverride(14).HeightOverride(14)[SNew(SImage).Image(I < Level ? &Look.PipOn : &Look.PipOff).ColorAndOpacity(FLinearColor(1, 1, 1, bLocked ? 0.45f : 1.f))]];
	Order.Add(Id);
	const TSharedRef<SWidget> Row = SNew(SBox).HeightOverride(41)
	[
		SNew(SButton).ButtonStyle(Id == Selected ? &Look.RowOn : &Look.Row).ContentPadding(FMargin(12, 0)).VAlign(VAlign_Center).IsFocusable(false)
		.OnClicked_Lambda([this, Id] { Select(Id); return FReply::Handled(); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Text(Label, Body(26), bLocked ? Faded : Ink)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(14, 3, 9, 0)[Pips]
			+ SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)
			[
				// The dotted leader of a printed menu, cut off at the price.
				SNew(SBox).Clipping(EWidgetClipping::ClipToBounds).HeightOverride(26)[SNew(SScrollBox).Style(&FLook::Get().Leader).Orientation(Orient_Horizontal).ScrollBarVisibility(EVisibility::Collapsed).ConsumeMouseWheel(EConsumeMouseWheel::Never)
					+ SScrollBox::Slot()[Text(FString::ChrN(160, TEXT('.')), Body(22), Dots)]]
			]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(14, 0, 0, 0)[Text(Right, Strong(26), RightColour)]
		]
	];
	if (Id == Selected) SelectedRow = Row;
	return Row;
}

TSharedRef<SWidget> SPestUpgradeBoard::MakeUpgradeList()
{
	const UPestEffectsSubsystem* Fx = Effects();
	const PestFx::Owner& Team = Fx->GetTeam()->Core;
	const PestFx::Owner& Mine = Me()->Core;
	const PestFx::Str Area = Areas[Tab];
	const bool bPersonal = Area == "player";
	const int32 AreaNow = bPersonal ? 1 : Fx->Rules().AreaLevel(Area, Team);
	const auto Names = Fx->Catalog().Areas.find(Area);

	if (Selected.IsNone())
		for (const PestFx::Upgrade& U : Fx->Catalog().Upgrades) if (U.Area == Area) { Selected = Name(U.Id); break; }

	const TSharedRef<SScrollBox> List = NewList();
	for (int32 Tier = 1; Tier <= 5; ++Tier)
	{
		bool bHeading = false;
		for (const PestFx::Upgrade& U : Fx->Catalog().Upgrades)
		{
			if (U.Area != Area || U.Tier != Tier) continue;
			if (!bHeading)
			{
				bHeading = true;
				const FString Heading = bPersonal || Names == Fx->Catalog().Areas.end() ? TEXT("Your own upgrades") : Str(Names->second[Tier - 1].Name);
				List->AddSlot().Padding(12, Tier == 1 ? 0 : 12, 0, 5)
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot().AutoWidth()[Text(Heading, Title(30), Red)]
					+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(16, 0, 0, 3)
					[Text(Tier > AreaNow ? FString::Printf(TEXT("Opens at level %d"), Tier) : FString(), Body(24), Chestnut)]
				];
			}
			const int32 Level = (bPersonal ? Mine : Team).Level(U.Id);
			const PestFx::Buy State = Fx->Rules().CanBuy(U.Id, Team, &Mine, Fx->GetCoins());
			const bool bLater = State == PestFx::Buy::ComingLater;
			const bool bLocked = State == PestFx::Buy::AreaLocked || bLater;
			FString Right = State == PestFx::Buy::MaxLevel ? TEXT("Complete") : bLater ? TEXT("Coming later") : bLocked ? FString() : Number(U.Price(Level + 1));
			if (bPersonal && !bLocked && State != PestFx::Buy::MaxLevel) Right += TEXT(" ") + Str(U.Currency);
			const FLinearColor Tint = State == PestFx::Buy::MaxLevel ? Green : bLater ? Faded : State == PestFx::Buy::TooExpensive ? Red : Ink;
			List->AddSlot()[MakeRow(Name(U.Id), Str(U.Name), Level, U.Levels, Right, Tint, bLocked)];
		}
	}
	return List;
}

TSharedRef<SWidget> SPestUpgradeBoard::MakeChoice(const FString& Label, const FString& Desc, bool bChosen, FSimpleDelegate OnChoose, bool bLocked)
{
	const FLook& Look = FLook::Get();
	return SNew(SButton).ButtonStyle(bChosen ? &Look.CardOnStyle : &Look.CardStyle).ContentPadding(FMargin(20, 14)).IsFocusable(false).IsEnabled(!bLocked)
	.OnClicked_Lambda([OnChoose] { OnChoose.ExecuteIfBound(); return FReply::Handled(); })
	[
		SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1)[Text(Label, Title(30), bLocked ? Faded : Ink, true)]
			+ SHorizontalBox::Slot().AutoWidth().Padding(12, 4, 0, 0)
			[Text(bLocked ? TEXT("Locked") : bChosen ? TEXT("Chosen") : TEXT("Choose"), Strong(26), bLocked ? Faded : bChosen ? Green : Terracotta)]
		]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 4, 0, 0)[Text(Desc, Body(26), bLocked ? Faded : Ink, true)]
	];
}

TSharedRef<SWidget> SPestUpgradeBoard::MakeUpgradeDetail()
{
	const FLook& Look = FLook::Get();
	const UPestEffectsSubsystem* Fx = Effects();
	const PestFx::Owner& Team = Fx->GetTeam()->Core;
	const PestFx::Owner& Mine = Me()->Core;
	const PestFx::Upgrade* U = Fx->Catalog().Find(Fx->Spell(Selected));
	if (!U) return SNullWidget::NullWidget;
	const PestFx::Owner& Who = U->Personal() ? Mine : Team;
	const int32 Level = Who.Level(U->Id);
	const PestFx::Buy State = Fx->Rules().CanBuy(U->Id, Team, &Mine, Fx->GetCoins());

	const TSharedRef<SVerticalBox> Page = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Text(Str(U->Name), Title(46), Ink, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 20, 0, 0)[Text(Str(U->Desc), Body(32), Ink, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 20, 0, 0)[Text(Str(U->Look), Body(26), Chestnut, true)]
		+ SVerticalBox::Slot().FillHeight(1)[SNew(SSpacer)];
	const auto Line = [&Page](const FString& In, const FSlateFontInfo& Face, const FLinearColor& Tint)
	{
		Page->AddSlot().AutoHeight().Padding(0, 16, 0, 0)[Text(In, Face, Tint, true)];
	};

	if (State == PestFx::Buy::MaxLevel)
	{
		if (U->Paths.empty()) { Line(TEXT("Complete"), Strong(30), Green); return Page; }
		const auto Picked = Who.Choices.find(U->Id);
		const bool bSwitched = Who.ChangedToday.count(U->Id) > 0;
		Line(bSwitched ? TEXT("You switched today. You can switch again tomorrow.") : TEXT("Choose one. You can switch once a day."), Strong(26), Ink);
		for (int32 I = 0; I < static_cast<int32>(U->Paths.size()); ++I)
			Page->AddSlot().AutoHeight().Padding(0, 14, 0, 0)
			[MakeChoice(Str(U->Paths[I].Name), Str(U->Paths[I].Desc), Picked != Who.Choices.end() && Picked->second == I,
				FSimpleDelegate::CreateSPLambda(this, [this, I] { if (APestEffectsOwner* Owner = Me()) Owner->ServerChoosePath(Selected, static_cast<uint8>(I)); }))];
		return Page;
	}

	if (U->Levels > 1) Line(FString::Printf(TEXT("Level %d of %d."), Level, U->Levels) + (U->SameEachLevel() ? TEXT(" Each level adds the same again.") : TEXT("")), Body(26), Ink);
	if (!U->Paths.empty() && U->Levels > 1) Line(TEXT("The last level lets you choose a path."), Body(26), Ink);
	if (State == PestFx::Buy::ComingLater)
	{
		Line(TEXT("Coming later"), Strong(30), Terracotta);
		Line(TEXT("This one is not for sale yet."), Body(26), Ink);
		return Page;
	}
	if (State == PestFx::Buy::AreaLocked)
	{
		int32 Owned = 0;
		for (const PestFx::Upgrade& Other : Fx->Catalog().Upgrades) if (Other.Area == U->Area && Team.Level(Other.Id) > 0) ++Owned;
		const int32 Now = Fx->Rules().AreaLevel(U->Area, Team);
		Line(FString::Printf(TEXT("Opens when this area reaches level %d."), U->Tier), Strong(26), Ink);
		Line(FString::Printf(TEXT("Next level: %s of %s Reputation, and %d of %d upgrades here."), *Number(Team.Reputation),
			*Number(static_cast<int32>(Fx->Catalog().ReputationGates[Now])), Owned, Fx->Catalog().UpgradesPerLevel * Now), Body(26), Ink);
		return Page;
	}

	const int32 Price = U->Price(Level + 1);
	const FString Unit = U->Currency == "Coins" ? FString(TEXT("coins")) : Str(U->Currency);
	const bool bCan = State == PestFx::Buy::Ok;
	Page->AddSlot().AutoHeight().Padding(0, 20, 0, 0)
	[
		SNew(SButton).ButtonStyle(bCan ? &Look.BuyStyle : &Look.BuyOffStyle).ContentPadding(FMargin(26, 18)).IsFocusable(false)
		.OnClicked_Lambda([this] { if (APestEffectsOwner* Owner = Me()) Owner->ServerBuy(Selected); return FReply::Handled(); })
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1)[Text(U->Levels > 1 ? FString::Printf(TEXT("Buy level %d"), Level + 1) : FString(TEXT("Buy")), Title(32), bCan ? Linen : Ink)]
			+ SHorizontalBox::Slot().AutoWidth()[Text(Number(Price) + TEXT(" ") + Unit, Title(32), bCan ? Linen : Ink)]
		]
	];
	const int32 Have = U->Currency == "Coins" ? Fx->GetCoins() : U->Currency == "Tips" ? Mine.Tips : Mine.Essence;
	Line(bCan ? FString(TEXT("Click, or press E.")) : FString::Printf(TEXT("You need %s more %s."), *Number(Price - Have), *Unit), Body(26), bCan ? Chestnut : Red);
	return Page;
}

// Rows of the job tab are named "Farmer:5".
TSharedRef<SWidget> SPestUpgradeBoard::MakeJobList()
{
	const UPestEffectsSubsystem* Fx = Effects();
	const PestFx::Owner& Mine = Me()->Core;
	const TSharedRef<SScrollBox> List = NewList();
	for (const PestFx::Job& J : Fx->Catalog().Jobs)
	{
		const int32 Level = Fx->Rules().JobLevel(J.Id, Mine);
		List->AddSlot().Padding(12, List->GetChildren()->Num() == 0 ? 0 : 12, 0, 5)
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[Text(Str(J.Id), Title(30), Red)]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(16, 0, 0, 3)[Text(FString::Printf(TEXT("Level %d"), Level), Body(24), Chestnut)]
		];
		for (const auto& Perk : J.Perks)
		{
			const FName Id = Name(J.Id + ":" + std::to_string(Perk.first));
			if (Selected.IsNone()) Selected = Id;
			const auto Picked = Mine.Choices.find(J.Id + ":" + std::to_string(Perk.first));
			const bool bOpen = Level >= Perk.first;
			const bool bPicked = bOpen && Picked != Mine.Choices.end() && Picked->second >= 0 && Picked->second < static_cast<int>(Perk.second.size());
			List->AddSlot()[MakeRow(Id, FString::Printf(TEXT("Level %d perk"), Perk.first), 0, 0,
				bPicked ? Str(Perk.second[Picked->second].Name) : bOpen ? FString(TEXT("Choose now")) : FString(), bPicked ? Ink : Terracotta, !bOpen)];
		}
	}
	return List;
}

TSharedRef<SWidget> SPestUpgradeBoard::MakeJobDetail()
{
	const UPestEffectsSubsystem* Fx = Effects();
	const PestFx::Owner& Mine = Me()->Core;
	FString JobId, At;
	if (!Selected.ToString().Split(TEXT(":"), &JobId, &At)) return SNullWidget::NullWidget;
	const FName JobName(*JobId);
	const int32 AtLevel = FCString::Atoi(*At);
	const PestFx::Job* J = Fx->Catalog().FindJob(Fx->Spell(JobName));
	const auto Perk = J ? J->Perks.find(AtLevel) : std::map<int, std::vector<PestFx::Path>>::const_iterator();
	if (!J || Perk == J->Perks.end()) return SNullWidget::NullWidget;
	const bool bOpen = Fx->Rules().JobLevel(J->Id, Mine) >= AtLevel;
	const auto Picked = Mine.Choices.find(J->Id + ":" + std::to_string(AtLevel));

	const TSharedRef<SVerticalBox> Page = SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()[Text(FString::Printf(TEXT("%s, level %d"), *JobId, AtLevel), Title(46), Ink, true)]
		+ SVerticalBox::Slot().AutoHeight().Padding(0, 20, 0, 6)
		[Text(bOpen ? TEXT("Choose one. You can change it whenever you like.") : TEXT("Keep doing this job to open these perks."), Body(32), Ink, true)];
	for (int32 I = 0; I < static_cast<int32>(Perk->second.size()); ++I)
		Page->AddSlot().AutoHeight().Padding(0, 14, 0, 0)
		[MakeChoice(Str(Perk->second[I].Name), Str(Perk->second[I].Desc), bOpen && Picked != Mine.Choices.end() && Picked->second == I,
			FSimpleDelegate::CreateSPLambda(this, [this, JobName, AtLevel, I]
			{
				if (APestEffectsOwner* Owner = Me()) Owner->ServerChoosePerk(JobName, static_cast<uint8>(AtLevel), static_cast<uint8>(I));
			}), !bOpen)];
	return Page;
}
