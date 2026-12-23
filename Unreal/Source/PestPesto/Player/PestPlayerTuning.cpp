#include "Player/PestPlayerTuning.h"

#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PestPesto.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

static void PestReadPlayerTuning(FPestPlayerTuning& T)
{
	const FString File = FPaths::ProjectContentDir() / TEXT("Data/player.json");
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *File) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		UE_LOG(LogPest, Error, TEXT("Can't read %s, so the player uses built-in numbers."), *File);
		return;
	}
	auto Read = [&Root](const TCHAR* Section, const TCHAR* Key, auto& Out)
	{
		const TSharedPtr<FJsonObject>* Block = nullptr;
		double Value = 0.0;
		if (Root->TryGetObjectField(Section, Block) && (*Block)->TryGetNumberField(Key, Value)) Out = static_cast<std::decay_t<decltype(Out)>>(Value);
	};
	Read(TEXT("Move"), TEXT("SprintFactor"), T.SprintFactor);
	Read(TEXT("Move"), TEXT("CarryFactor"), T.CarryFactor);
	Read(TEXT("Move"), TEXT("WorkFactor"), T.WorkFactor);
	Read(TEXT("Move"), TEXT("UseFactor"), T.UseFactor);
	Read(TEXT("Move"), TEXT("DashSpeed"), T.DashSpeed);
	Read(TEXT("Move"), TEXT("DashLift"), T.DashLift);
	Read(TEXT("Move"), TEXT("DashCooldown"), T.DashCooldown);
	Read(TEXT("Move"), TEXT("HangSeconds"), T.HangSeconds);
	Read(TEXT("Move"), TEXT("HangGravity"), T.HangGravity);
	Read(TEXT("Move"), TEXT("WallJumpReach"), T.WallJumpReach);
	Read(TEXT("Move"), TEXT("WallJumpPush"), T.WallJumpPush);
	Read(TEXT("Move"), TEXT("WallJumpUp"), T.WallJumpUp);
	Read(TEXT("Slots"), TEXT("Quick"), T.QuickSlots);
	Read(TEXT("Slots"), TEXT("QuickMax"), T.QuickSlotsMax);
	Read(TEXT("Slots"), TEXT("UseSeconds"), T.UseSeconds);
	Read(TEXT("Slots"), TEXT("ThrowReach"), T.ThrowReach);
	Read(TEXT("Slots"), TEXT("PlaceReach"), T.PlaceReach);
	Read(TEXT("HighFive"), TEXT("Reach"), T.HighFiveReach);
	Read(TEXT("HighFive"), TEXT("ClapAt"), T.HighFiveClapAt);
	Read(TEXT("HighFive"), TEXT("Cooldown"), T.HighFiveCooldown);

	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (!Root->TryGetArrayField(TEXT("Colours"), List)) return;
	for (const TSharedPtr<FJsonValue>& Value : *List)
	{
		const TSharedPtr<FJsonObject>* Colour = nullptr;
		if (!Value->TryGetObject(Colour)) continue;
		FPestPlayerColour& C = T.Colours.AddDefaulted_GetRef();
		C.Name = FName((*Colour)->GetStringField(TEXT("Name")));
		C.Apron = FLinearColor(FColor::FromHex((*Colour)->GetStringField(TEXT("Apron"))));
		C.Scarf = FLinearColor(FColor::FromHex((*Colour)->GetStringField(TEXT("Scarf"))));
	}
}

const FPestPlayerTuning& FPestPlayerTuning::Get()
{
	static const FPestPlayerTuning Tuning = []
	{
		FPestPlayerTuning T;
		PestReadPlayerTuning(T);
		if (T.Colours.IsEmpty()) T.Colours.AddDefaulted();
		return T;
	}();
	return Tuning;
}
