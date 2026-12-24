#include "Restaurant/PestChefComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Effects/PestEffects.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "Player/PestPlayerBodyComponent.h"
#include "Restaurant/PestGuest.h"
#include "Restaurant/PestRestaurant.h"
#include "Restaurant/PestRestaurantHud.h"
#include "Settings/PestSettings.h"

static TAutoConsoleVariable<bool> CVarPestEasyHands(TEXT("pest.EasyHands"), false, TEXT("Comfort: more time for chopping, stirring, pouring and plating."));

/** Same distance as the interaction trace of the farm. */
static constexpr float PestChefReach = 350.f;

/** The hints name the keys the game listens to ("Hold E", "W S"). Shows the player's own keys instead. */
static void PestShowOwnKeys(pr::HudView& Screen)
{
	for (std::pair<std::string, std::string>& Hint : Screen.keys)
	{
		TArray<FString> Words;
		FString(UTF8_TO_TCHAR(Hint.first.c_str())).ParseIntoArray(Words, TEXT(" "));
		for (FString& Word : Words)
			if (Word.Len() == 1 && FChar::IsUpper(Word[0])) { Word = UPestSettingsLibrary::GetKeyText(FKey(*Word)); }
		Hint.first = TCHAR_TO_UTF8(*FString::Join(Words, TEXT(" ")));
	}
}

/** Made on first use, because the engine's own key list has to exist before it. */
static const TArray<TPair<pr::Key, FKey>>& PestChefKeys()
{
	static const TArray<TPair<pr::Key, FKey>> Keys = {
		{ pr::Key::Use, EKeys::E }, { pr::Key::Second, EKeys::R }, { pr::Key::Third, EKeys::F }, { pr::Key::Click, EKeys::LeftMouseButton },
		{ pr::Key::Up, EKeys::W }, { pr::Key::Up, EKeys::Up }, { pr::Key::Down, EKeys::S }, { pr::Key::Down, EKeys::Down },
		{ pr::Key::Left, EKeys::A }, { pr::Key::Left, EKeys::Left }, { pr::Key::Right, EKeys::D }, { pr::Key::Right, EKeys::Right },
		{ pr::Key::WheelUp, EKeys::MouseScrollUp }, { pr::Key::WheelDown, EKeys::MouseScrollDown },
		{ pr::Key::Enter, EKeys::Enter }, { pr::Key::Erase, EKeys::BackSpace }, { pr::Key::Back, EKeys::RightMouseButton }, { pr::Key::Back, EKeys::Escape },
		{ pr::Key::Num0, EKeys::Zero }, { pr::Key::Num1, EKeys::One }, { pr::Key::Num2, EKeys::Two }, { pr::Key::Num3, EKeys::Three }, { pr::Key::Num4, EKeys::Four },
		{ pr::Key::Num5, EKeys::Five }, { pr::Key::Num6, EKeys::Six }, { pr::Key::Num7, EKeys::Seven }, { pr::Key::Num8, EKeys::Eight }, { pr::Key::Num9, EKeys::Nine },
		{ pr::Key::Num0, EKeys::NumPadZero }, { pr::Key::Num1, EKeys::NumPadOne }, { pr::Key::Num2, EKeys::NumPadTwo }, { pr::Key::Num3, EKeys::NumPadThree }, { pr::Key::Num4, EKeys::NumPadFour },
		{ pr::Key::Num5, EKeys::NumPadFive }, { pr::Key::Num6, EKeys::NumPadSix }, { pr::Key::Num7, EKeys::NumPadSeven }, { pr::Key::Num8, EKeys::NumPadEight }, { pr::Key::Num9, EKeys::NumPadNine } 
	};
	return Keys;
}

/** Finds the pans, guests and plates on this player's screen, in the 1920 x 1080 space the layout uses. */
class FPestEyes : public pr::Eyes
{
public:
	FPestEyes(const APlayerController& InPlayer, const APestRestaurant& InRoom) : Player(InPlayer), Room(InRoom)
	{
		int32 Width = 0, Height = 0;
		Player.GetViewportSize(Width, Height);
		Size = FVector2D(FMath::Max(Width, 1), FMath::Max(Height, 1));
		Scale = FMath::Min(Size.X / 1920.0, Size.Y / 1080.0);
		FRotator Ignored;
		Player.GetPlayerViewPoint(From, Ignored);
	}

	virtual bool Pan(int Station, int Slot, bool bUrgent, float& X, float& Y) const override
	{
		const APestSpot* Spot = Room.StationSpot(Station);
		return Spot && Find(Spot->PlaceAt(Slot).GetLocation() + FVector(0.f, 0.f, 38.f), bUrgent ? 1800.f : 500.f, X, Y);
	}

	virtual bool Guests(int Party, float& X, float& Y, float& Near) const override
	{
		FVector Sum = FVector::ZeroVector;
		int32 Heads = 0;
		for (TActorIterator<APestGuest> It(Room.GetWorld()); It; ++It) { if (It->Party == Party) { Sum += It->GetHead(); ++Heads; } }
		if (Heads == 0) { return false; }
		const FVector Middle = Sum / Heads + FVector(0.f, 0.f, 25.f);
		// Full size at the table, a hint from across the room.
		const float Away = static_cast<float>(FVector::Dist(From, Middle));
		Near = FMath::GetMappedRangeValueClamped(FVector2f(450.f, 1000.f), FVector2f(1.f, .35f), Away);
		return Find(Middle, 2200.f, X, Y);
	}

	virtual bool PassPlate(int Slot, float& X, float& Y) const override
	{
		const TArray<APestSpot*>& Pass = Room.SpotsOf(EPestSpotKind::Pass);
		return !Pass.IsEmpty() && Find(Pass[0]->PlaceAt(Slot).GetLocation() + FVector(0.f, 0.f, 24.f), 420.f, X, Y);
	}

	virtual bool Mate(int Number, float& X, float& Y) const override
	{
		const APawn* Pawn = Room.PawnOf(Number);
		return Pawn && Find(Pawn->GetActorLocation() + FVector(0.f, 0.f, 112.f), 1200.f, X, Y);
	}

private:
	bool Find(const FVector& Point, float Far, float& X, float& Y) const
	{
		FVector2D At;
		if (FVector::DistSquared(From, Point) > FMath::Square(Far) || !Player.ProjectWorldLocationToScreen(Point, At, true)) { return false; }
		if (At.X < 0.0 || At.Y < 0.0 || At.X > Size.X || At.Y > Size.Y) { return false; }
		X = static_cast<float>((At.X - Size.X * .5) / Scale + 960.0);
		Y = static_cast<float>((At.Y - Size.Y * .5) / Scale + 540.0);
		return true;
	}

	const APlayerController& Player;
	const APestRestaurant& Room;
	FVector2D Size;
	FVector From;
	double Scale = 1.0;
};

UPestChefComponent::UPestChefComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	SetIsReplicatedByDefault(true);
}

void UPestChefComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	Stop();
	if (Hud) { Hud->Close(); Hud.Reset(); }
	Super::EndPlay(Reason);
}

void UPestChefComponent::Stop()
{
	SetGrip(EGrip::None);
	Chef.Reset();
	bShow = false;
}

void UPestChefComponent::TickComponent(float Seconds, ELevelTick Type, FActorComponentTickFunction* Function)
{
	Super::TickComponent(Seconds, Type, Function);
	APlayerController* Player = Cast<APlayerController>(GetOwner());
	if (!Player || !Player->IsLocalController()) { return; }
	if (!RoomPtr.IsValid()) { Stop(); RoomPtr = APestRestaurant::Get(this); }
	const APestRestaurant* Room = RoomPtr.Get();
	const APawn* Pawn = Player->GetPawn();
	if (!Room || !Room->IsReady() || !Pawn) { if (Chef) { Stop(); } return; }
	if (!Chef) { Chef = MakeUnique<pr::Chef>(Room->Defs(), Room->GetHost()); }
	if (!Hud) { Hud = SPestRestaurantHud::Open(Player, this); }

	Chef->player = Room->NumberOf(Player->PlayerState);
	Chef->bEasyHands = CVarPestEasyHands.GetValueOnGameThread();
	const bool bNear = Room->DistanceTo(Pawn->GetActorLocation()) < 1200.f;
	// The backpack, the upgrade board or a pause menu is open.
	const bool bElsewhere = Player->bShowMouseCursor;
	if ((bElsewhere || !bNear) && Chef->IsBusy()) { Chef->Leave(); }

	const pr::Focus At = bNear && !bElsewhere && !Chef->IsBusy() ? FindFocus(*Player, *Room) : pr::Focus();
	Chef->Update(Room->Seen(), At, bNear && !bElsewhere ? ReadKeys(*Player) : pr::ChefInput(), Seconds);

	for (const pr::Command& Entry : Chef->Take())
	{
		FPestChefCommand Command;
		Command.Act = static_cast<uint8>(Entry.act);
		Command.A = Entry.a;
		Command.B = Entry.b;
		Command.Value = Entry.value;
		Command.Placement = Entry.plate.placement;
		Command.Salt = static_cast<uint8>(FMath::Clamp(Entry.plate.salt, 0, 9));
		Command.Garnish = static_cast<uint8>(FMath::Clamp(Entry.plate.garnish, 0, 9));
		Command.Extras = (Entry.plate.bOil ? 1 : 0) | (Entry.plate.bCheese ? 2 : 0) | (Entry.plate.bWiped ? 4 : 0);
		ServerAct(Command);
	}
	const FName Work(UTF8_TO_TCHAR(Chef->WorkAction().c_str()));
	if (Work != SentWork) { SentWork = Work; ServerWork(Work); }

	bShow = (bNear || Room->Seen().bOpen) && !bElsewhere;
	if (bShow)
	{
		const FPestEyes Eyes(*Player, *Room);
		Chef->Compose(Room->Seen(), At, Eyes, Screen);
		PestShowOwnKeys(Screen);
	}
	SetGrip(Chef->IsBusy() ? EGrip::Everything : At.kind != pr::FocusKind::None && !Screen.keys.empty() ? EGrip::Prompt : EGrip::None);
}

// ---------------------------------------------------------------- looking

/** Where the ray passes a standing person, or below 0. */
static float PestHitPerson(const FVector& From, const FVector& Way, const AActor& Person, float Reach)
{
	const FVector Feet = Person.GetActorLocation() - FVector(0.f, 0.f, 80.f);
	FVector OnRay, OnBody;
	FMath::SegmentDistToSegmentSafe(From, From + Way * Reach, Feet, Feet + FVector(0.f, 0.f, 165.f), OnRay, OnBody);
	return FVector::DistSquared(OnRay, OnBody) < FMath::Square(38.f) ? static_cast<float>(FVector::Dist(From, OnRay)) : -1.f;
}

pr::Focus UPestChefComponent::FindFocus(const APlayerController& Player, const APestRestaurant& Room) const
{
	FVector From;
	FRotator Turn;
	Player.GetPlayerViewPoint(From, Turn);
	const FVector Way = Turn.Vector();
	const APawn* Pawn = Player.GetPawn();
	// In third person the camera stands behind the player.
	const float Reach = PestChefReach * UPestEffects::StatMult(this, TEXT("Player.Reach"), Pawn) + static_cast<float>(FVector::Dist(From, Pawn->GetPawnViewLocation()));

	pr::Focus Best;
	float BestAway = Reach;
	for (const APestSpot* Spot : Room.AllSpots())
	{
		if (Spot->Kind == EPestSpotKind::Entrance || Spot->Kind == EPestSpotKind::Queue) { continue; }
		const float Away = Spot->Hit(From, Way, Reach);
		if (Away < 0.f || Away >= BestAway) { continue; }
		pr::Focus Found;
		Found.index = Spot->Index;
		switch (Spot->Kind)
		{
		case EPestSpotKind::Table:
			// Tables that aren't bought yet are only furniture.
			if (Spot->Index >= static_cast<int32>(Room.Seen().tables.size()) || !Room.Seen().tables[Spot->Index].bUnlocked) { continue; }
			Found.kind = pr::FocusKind::Table;
			break;
		case EPestSpotKind::Pass: Found.kind = pr::FocusKind::Pass; Found.slot = Spot->NearestPlace(From, Way); break;
		case EPestSpotKind::MenuBoard: Found.kind = pr::FocusKind::MenuBoard; break;
		case EPestSpotKind::Pantry: Found.kind = pr::FocusKind::Pantry; break;
		case EPestSpotKind::Sign: Found.kind = pr::FocusKind::Sign; break;
		default: Found.kind = pr::FocusKind::Station; Found.slot = Spot->NearestPlace(From, Way); break;
		}
		Best = Found;
		BestAway = Away;
	}

	for (TActorIterator<APestGuest> It(GetWorld()); It; ++It)
	{
		const float Away = PestHitPerson(From, Way, **It, Reach);
		if (Away < 0.f || Away >= BestAway) { continue; }
		Best.kind = pr::FocusKind::Party;
		Best.index = It->Party;
		Best.slot = 0;
		BestAway = Away;
	}

	if (!Room.Seen().Hands(Chef->player).empty())
	{
		const float Throw = UPestEffects::HasFlag(this, TEXT("Dining.PlateThrow"), Pawn) ? 1200.f : 300.f;
		// A teammate wins from the wall behind them, but not from the table in front of them.
		for (int32 Number = 0; Number < 16; ++Number)
		{
			const APawn* Mate = Number != Chef->player ? Room.PawnOf(Number) : nullptr;
			if (!Mate || FVector::Dist(Mate->GetActorLocation(), Pawn->GetActorLocation()) > Throw) { continue; }
			const float Away = PestHitPerson(From, Way, *Mate, Reach + Throw);
			if (Away < 0.f || (Best.kind != pr::FocusKind::None && Away >= BestAway)) { continue; }
			Best.kind = pr::FocusKind::Mate;
			Best.index = Number;
			Best.slot = 0;
			BestAway = Away;
		}
	}
	if (Best.kind == pr::FocusKind::None) { return Best; }

	// Not through a wall. The things themselves may be a little in front of their spot.
	FHitResult Wall;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(PestChefFocus), false, Pawn);
	if (GetWorld()->LineTraceSingleByChannel(Wall, From, From + Way * BestAway, ECC_Visibility, Query) && Wall.Distance < BestAway - 70.f) { return pr::Focus(); }
	return Best;
}

// ---------------------------------------------------------------- keys

pr::ChefInput UPestChefComponent::ReadKeys(const APlayerController& Player) const
{
	pr::ChefInput Input;
	for (const TPair<pr::Key, FKey>& Entry : PestChefKeys()) { if (Player.WasInputKeyJustPressed(Entry.Value)) { Input.pressed.push_back(Entry.Key); } }
	Input.bUseHeld = Player.IsInputKeyDown(EKeys::E);
	Input.bClickHeld = Player.IsInputKeyDown(EKeys::LeftMouseButton);
	Player.GetInputMouseDelta(Input.mouseX, Input.mouseY);
	return Input;
}

/** The game polls its keys itself. These contexts only keep the same keys from doing something else at the same time. */
void UPestChefComponent::SetGrip(EGrip NewGrip)
{
	if (NewGrip == Grip) { return; }
	APlayerController* Player = Cast<APlayerController>(GetOwner());
	UEnhancedInputLocalPlayerSubsystem* Input = Player ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(Player->GetLocalPlayer()) : nullptr;
	const EGrip Old = Grip;
	Grip = NewGrip;
	if (!Player) { return; }

	if (!PromptKeys)
	{
		const auto Make = [this](std::initializer_list<FKey> Keys)
		{
			UInputMappingContext* Context = NewObject<UInputMappingContext>(this);
			for (const FKey& Key : Keys)
			{
				UInputAction* Nothing = NewObject<UInputAction>(Context);
				Nothing->ValueType = EInputActionValueType::Boolean;
				Nothing->bConsumeInput = true;
				Nothing->bConsumesActionAndAxisMappings = true;
				Context->MapKey(Nothing, Key);
			}
			return Context;
		};
		PromptKeys = Make({ EKeys::E, EKeys::R, EKeys::F, EKeys::LeftMouseButton, EKeys::MouseScrollUp, EKeys::MouseScrollDown });
		AllKeys = Make({ EKeys::E, EKeys::R, EKeys::F, EKeys::LeftMouseButton, EKeys::RightMouseButton, EKeys::MouseScrollUp, EKeys::MouseScrollDown,
			EKeys::W, EKeys::A, EKeys::S, EKeys::D, EKeys::SpaceBar, EKeys::Q, EKeys::V, EKeys::Tab, EKeys::I, EKeys::K,
			EKeys::Z, EKeys::X, EKeys::C, EKeys::G, EKeys::T, EKeys::Y, EKeys::H, EKeys::N, EKeys::LeftShift, EKeys::LeftControl,
			EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero });
	}
	if (Input)
	{
		FModifyContextOptions Options;
		// The key that opened a panel is still down and must not fire again when the panel closes.
		Options.bIgnoreAllPressedKeysUntilRelease = true;
		if (Old == EGrip::Prompt) { Input->RemoveMappingContext(PromptKeys, Options); }
		if (Old == EGrip::Everything) { Input->RemoveMappingContext(AllKeys, Options); }
		if (NewGrip == EGrip::Prompt) { Input->AddMappingContext(PromptKeys, 100, Options); }
		if (NewGrip == EGrip::Everything) { Input->AddMappingContext(AllKeys, 101, Options); }
	}
	if (Old == EGrip::Everything) { Player->SetIgnoreMoveInput(false); Player->SetIgnoreLookInput(false); }
	if (NewGrip == EGrip::Everything) { Player->SetIgnoreMoveInput(true); Player->SetIgnoreLookInput(true); }
}

// ---------------------------------------------------------------- network

void UPestChefComponent::ServerAct_Implementation(const FPestChefCommand& Command)
{
	APestRestaurant* Room = APestRestaurant::Get(this);
	if (!Room || Command.Act > static_cast<uint8>(pr::Act::Deposit)) { return; }
	pr::Command Entry;
	Entry.act = static_cast<pr::Act>(Command.Act);
	Entry.a = Command.A;
	Entry.b = Command.B;
	Entry.value = Command.Value;
	Entry.plate.placement = Command.Placement;
	Entry.plate.salt = Command.Salt;
	Entry.plate.garnish = Command.Garnish;
	Entry.plate.bOil = (Command.Extras & 1) != 0;
	Entry.plate.bCheese = (Command.Extras & 2) != 0;
	Entry.plate.bWiped = (Command.Extras & 4) != 0;
	FString Why;
	Room->Do(Cast<APlayerController>(GetOwner()), Entry, Why);
	if (!Why.IsEmpty()) { ClientSay(Why); }
}

void UPestChefComponent::ServerWork_Implementation(FName Action)
{
	const APlayerController* Player = Cast<APlayerController>(GetOwner());
	if (UPestPlayerBodyComponent* Body = Player ? UPestPlayerBodyComponent::Of(Player->GetPawn()) : nullptr) { Body->SetWorkAction(Action); }
}

void UPestChefComponent::ClientSay_Implementation(const FString& Line)
{
	if (Chef) { Chef->Say(TCHAR_TO_UTF8(*Line)); }
}
