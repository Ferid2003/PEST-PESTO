#include "Restaurant/PestRestaurantHud.h"

#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Restaurant/PestChefComponent.h"

/** Everything is laid out on 1920 x 1080 and scaled to the middle of the real screen. */
class FPestSlatePen : public pr::Painter
{
public:
	FPestSlatePen(const FGeometry& InGeometry, FSlateWindowElementList& InOut, int32 InLayer, TArray<TUniquePtr<FSlateRoundedBoxBrush>>& InBrushes)
		: Geometry(InGeometry), Out(InOut), Brushes(InBrushes), Layer(InLayer), Measure(FSlateApplication::Get().GetRenderer()->GetFontMeasureService())
	{
		const FVector2f Size = FVector2f(Geometry.GetLocalSize());
		Scale = FMath::Min(Size.X / 1920.f, Size.Y / 1080.f);
		Corner = (Size - FVector2f(1920.f, 1080.f) * Scale) * .5f;
	}

	virtual void Box(float X, float Y, float W, float H, float Radius, pr::Color Fill, pr::Color Edge, float EdgeWidth) override
	{
		if (W <= 0.f || H <= 0.f) { return; }
		if (!Brushes.IsValidIndex(Used)) { Brushes.Add(MakeUnique<FSlateRoundedBoxBrush>(FLinearColor::White, 0.f)); }
		FSlateRoundedBoxBrush& Brush = *Brushes[Used++];
		const float Round = FMath::Min3(Radius, W * .5f, H * .5f);
		Brush.TintColor = FLinearColor::White;
		Brush.OutlineSettings.CornerRadii = FVector4(Round, Round, Round, Round);
		Brush.OutlineSettings.RoundingType = ESlateBrushRoundingType::FixedRadius;
		Brush.OutlineSettings.Color = Paint(Edge);
		Brush.OutlineSettings.Width = EdgeWidth;
		FSlateDrawElement::MakeBox(Out, Layer++, Place(X, Y, W, H), &Brush, ESlateDrawEffect::None, Paint(Fill));
	}

	virtual void Line(const std::vector<pr::Point>& Points, pr::Color Stroke, float Width) override
	{
		if (Points.size() < 2) { return; }
		TArray<FVector2f> Path;
		Path.Reserve(static_cast<int32>(Points.size()));
		for (const pr::Point& Entry : Points) { Path.Add(FVector2f(Entry.x, Entry.y)); }
		// Slate does not scale the width of a line with its geometry.
		FSlateDrawElement::MakeLines(Out, Layer++, Place(0.f, 0.f, 1920.f, 1080.f), MoveTemp(Path), ESlateDrawEffect::None, Paint(Stroke), true, FMath::Max(1.f, Width * Scale * Geometry.Scale));
	}

	virtual void Text(float X, float Y, const std::string& Content, float Size, pr::Face Style, pr::Color Fill, pr::Align Side, float Width) override
	{
		if (Content.empty()) { return; }
		const FString Words = UTF8_TO_TCHAR(Content.c_str());
		FSlateFontInfo Font = FontOf(Style, Size);
		FVector2f Extent = FVector2f(Measure->Measure(Words, Font));
		// The same line as in the preview: letters stand 95% of their size below Y.
		const float Foot = Y + Size * .95f;
		if (Width > 0.f && Extent.X > Width)
		{
			Font = FontOf(Style, Size * Width / Extent.X);
			Extent = FVector2f(Measure->Measure(Words, Font));
		}
		const float Rise = static_cast<float>(Measure->GetMaxCharacterHeight(Font)) + static_cast<float>(Measure->GetBaseline(Font));
		const float Left = Side == pr::Align::Left ? X : Side == pr::Align::Center ? X - Extent.X * .5f : X - Extent.X;
		FSlateDrawElement::MakeText(Out, Layer++, Place(Left, Foot - Rise, Extent.X + 2.f, Extent.Y), Words, Font, ESlateDrawEffect::None, Paint(Fill));
	}

	int32 Top() const { return Layer; }

private:
	static FLinearColor Paint(pr::Color In)
	{
		const auto Byte = [](float Value) { return static_cast<uint8>(FMath::RoundToInt(FMath::Clamp(Value, 0.f, 1.f) * 255.f)); };
		FLinearColor Mixed = FLinearColor::FromSRGBColor(FColor(Byte(In.r), Byte(In.g), Byte(In.b)));
		Mixed.A = In.a;
		return Mixed;
	}

	/** Pixels on a 1080 high screen. Slate counts in points. */
	static FSlateFontInfo FontOf(pr::Face Style, float Pixels)
	{
		static const FString Folder = FPaths::ProjectContentDir() / TEXT("Data/Fonts");
		static const FString Files[] = { Folder / TEXT("YoungSerif-Regular.ttf"), Folder / TEXT("AlegreyaSans-Medium.ttf"), Folder / TEXT("AlegreyaSans-ExtraBold.ttf") };
		return FSlateFontInfo(Files[static_cast<int32>(Style)], Pixels * .75f);
	}

	FPaintGeometry Place(float X, float Y, float W, float H) const
	{
		return Geometry.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(Scale, Corner + FVector2f(X, Y) * Scale));
	}

	const FGeometry& Geometry;
	FSlateWindowElementList& Out;
	TArray<TUniquePtr<FSlateRoundedBoxBrush>>& Brushes;
	int32 Layer;
	TSharedRef<FSlateFontMeasure> Measure;
	float Scale = 1.f;
	FVector2f Corner = FVector2f::ZeroVector;
	int32 Used = 0;
};

void SPestRestaurantHud::Construct(const FArguments& InArgs, UPestChefComponent* InChef)
{
	Chef = InChef;
	SetVisibility(EVisibility::HitTestInvisible);
	// Clocks and gauges move all the time.
	ForceVolatile(true);
}

TSharedPtr<SPestRestaurantHud> SPestRestaurantHud::Open(APlayerController* Player, UPestChefComponent* InChef)
{
	const ULocalPlayer* Local = Player ? Player->GetLocalPlayer() : nullptr;
	if (!Local || !Local->ViewportClient) { return nullptr; }
	const TSharedRef<SPestRestaurantHud> Screen = SNew(SPestRestaurantHud, InChef);
	Screen->Viewport = Local->ViewportClient;
	Local->ViewportClient->AddViewportWidgetContent(Screen, 5);
	return Screen;
}

void SPestRestaurantHud::Close()
{
	if (UGameViewportClient* View = Viewport.Get()) { View->RemoveViewportWidgetContent(AsShared()); }
}

int32 SPestRestaurantHud::OnPaint(const FPaintArgs& Args, const FGeometry& Geometry, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bEnabled) const
{
	const pr::HudView* Screen = Chef.IsValid() ? Chef->GetScreen() : nullptr;
	if (!Screen) { return Layer; }
	FPestSlatePen Pen(Geometry, Out, Layer, Brushes);
	pr::DrawHud(Pen, *Screen);
	return Pen.Top();
}
