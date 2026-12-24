// Colours, fonts and small text helpers of our Slate screens: the upgrade board and the notes about gifts.
#pragma once

#include "CoreMinimal.h"
#include "Effects/EffectsCore.h"
#include "Fonts/SlateFontInfo.h"
#include "Misc/Paths.h"
#include "Widgets/Text/STextBlock.h"

namespace PestBoard
{
inline FLinearColor Colour(const TCHAR* Hex, float Alpha = 1.f)
{
	FLinearColor C = FLinearColor::FromSRGBColor(FColor::FromHex(Hex));
	C.A = Alpha;
	return C;
}
// Soft Ink palette
inline const FLinearColor Ink = Colour(TEXT("3A2418")), Linen = Colour(TEXT("FFF1D0")), Plaster = Colour(TEXT("F3D6A6")), Green = Colour(TEXT("1F5E58")),
	Red = Colour(TEXT("AA3931")), Terracotta = Colour(TEXT("C0633D")), TerracottaLight = Colour(TEXT("CF7450")), Chestnut = Colour(TEXT("75412B")),
	Brass = Colour(TEXT("E0A556")), Lemon = Colour(TEXT("FBB320")), Faded = Colour(TEXT("8D6F55")), Dots = Colour(TEXT("C9A777")), Muted = Colour(TEXT("D9BC93"));

/** Sizes are pixels on a 1920 x 1080 screen. */
inline FSlateFontInfo Font(const TCHAR* File, float Pixels)
{
	return FSlateFontInfo(FPaths::ProjectContentDir() / TEXT("Data/Fonts") / File, Pixels * 0.75f);
}
inline FSlateFontInfo Title(float Pixels) { return Font(TEXT("YoungSerif-Regular.ttf"), Pixels); }
inline FSlateFontInfo Body(float Pixels) { return Font(TEXT("AlegreyaSans-Medium.ttf"), Pixels); }
inline FSlateFontInfo Strong(float Pixels) { return Font(TEXT("AlegreyaSans-ExtraBold.ttf"), Pixels); }

inline FString Str(const PestFx::Str& In) { return UTF8_TO_TCHAR(In.c_str()); }
inline TSharedRef<STextBlock> Text(const FString& In, const FSlateFontInfo& Face, const FLinearColor& Tint, bool bWrap = false)
{
	return SNew(STextBlock).Text(FText::FromString(In)).Font(Face).ColorAndOpacity(Tint).AutoWrapText(bWrap);
}
}
