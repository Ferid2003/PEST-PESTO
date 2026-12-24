#include "Effects/PestGiftNote.h"

#include "Brushes/SlateRoundedBoxBrush.h"
#include "Effects/PestSlateLook.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"

using namespace PestBoard;

static constexpr float PestNoteSeconds = 8.f;
static constexpr float PestNoteFade = 0.3f;

// One list per game window, because two players can share a process in the editor.
static TArray<TWeakPtr<SPestGiftNote>> PestNoteLists;

// The rarity ladder of the Tycoon design. Brushes live as long as the game, because Slate only keeps pointers to them.
struct FPestRarityLook
{
	const char* Rarity;
	FLinearColor Tint;
	FSlateRoundedBoxBrush Paper;
	FPestRarityLook(const char* InRarity, const TCHAR* Hex) : Rarity(InRarity), Tint(Colour(Hex)), Paper(Linen, 12.f, Tint, 5.f) {}

	static const FPestRarityLook& Of(const PestFx::Str& Rarity)
	{
		static const FPestRarityLook All[] = {
			{"Common", TEXT("8D6F55")}, {"Uncommon", TEXT("518476")}, {"Rare", TEXT("3B7FB8")}, {"Epic", TEXT("7E4FA8")}, {"Legendary", TEXT("FBB320")}, {"Mythic", TEXT("AA3931")}};
		for (const FPestRarityLook& Look : All) if (Rarity == Look.Rarity) return Look;
		return All[0];
	}
};

void SPestGiftNote::Construct(const FArguments& InArgs)
{
	SetVisibility(EVisibility::HitTestInvisible);
	ChildSlot
	[
		SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
		[
			SNew(SBox).WidthOverride(1920).HeightOverride(1080).HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(FMargin(0, 260, 40, 0))
			[
				SNew(SBox).WidthOverride(440)[SAssignNew(List, SVerticalBox)]
			]
		]
	];
}

void SPestGiftNote::Show(APlayerController* Player, const PestFx::Catalog& Catalog, const FString& From, const PestFx::Str& Item, int32 Essence, bool bWaits)
{
	const ULocalPlayer* Local = Player ? Player->GetLocalPlayer() : nullptr;
	UGameViewportClient* View = Local ? Local->ViewportClient.Get() : nullptr;
	const auto Found = Catalog.Consumables.find(Item);
	const bool bItem = Found != Catalog.Consumables.end();
	if (!View || (!bItem && Essence <= 0)) return;

	TSharedPtr<SPestGiftNote> Lists;
	for (const TWeakPtr<SPestGiftNote>& Known : PestNoteLists)
	{
		const TSharedPtr<SPestGiftNote> Open = Known.Pin();
		if (Open && Open->Viewport == View) Lists = Open;
	}
	if (!Lists)
	{
		Lists = SNew(SPestGiftNote);
		Lists->Viewport = View;
		PestNoteLists.Add(Lists);
		View->AddViewportWidgetContent(Lists.ToSharedRef(), 40);
	}

	const FPestRarityLook& Look = FPestRarityLook::Of(bItem ? Found->second.Rarity : PestFx::Str("Common"));
	const TSharedRef<SVerticalBox> Lines = SNew(SVerticalBox);
	const auto Line = [&Lines](const TSharedRef<SWidget>& In) { Lines->AddSlot().AutoHeight().Padding(0, 0, 0, 2)[In]; };
	Line(Text(From, Strong(19), Faded, true));
	if (bItem)
	{
		Line(Text(Str(Found->second.Name), Title(30), Ink, true));
		// The word says the rarity too, so nobody has to tell the colours apart.
		Line(Text(Str(Found->second.Rarity), Strong(19), Look.Tint));
		Line(Text(Str(Found->second.Desc), Body(21), Ink, true));
		Line(Text(bWaits ? TEXT("It goes into your backpack at home.") : TEXT("It is in your backpack."), Body(19), Faded, true));
	}
	else Line(Text(FString::Printf(TEXT("%d Essence"), Essence), Title(30), Ink));

	const TSharedRef<SWidget> Note = SNew(SBorder).BorderImage(&Look.Paper).Padding(FMargin(22, 16))[Lines];
	Note->SetRenderOpacity(0.f);
	Lists->List->AddSlot().AutoHeight().Padding(0, 0, 0, 14)[Note];
	Lists->Notes.Add({Note, 0.f});
}

void SPestGiftNote::CloseAll()
{
	for (const TWeakPtr<SPestGiftNote>& Known : PestNoteLists)
	{
		const TSharedPtr<SPestGiftNote> Open = Known.Pin();
		UGameViewportClient* View = Open ? Open->Viewport.Get() : nullptr;
		if (View) View->RemoveViewportWidgetContent(Open.ToSharedRef());
	}
	PestNoteLists.Reset();
}

void SPestGiftNote::Tick(const FGeometry& Geometry, const double Time, const float Delta)
{
	SCompoundWidget::Tick(Geometry, Time, Delta);
	for (int32 I = Notes.Num() - 1; I >= 0; --I)
	{
		FNote& Note = Notes[I];
		Note.Age += Delta;
		Note.Widget->SetRenderOpacity(FMath::Clamp(FMath::Min(Note.Age, PestNoteSeconds - Note.Age) / PestNoteFade, 0.f, 1.f));
		if (Note.Age < PestNoteSeconds) continue;
		List->RemoveSlot(Note.Widget.ToSharedRef());
		Notes.RemoveAt(I);
	}
}
