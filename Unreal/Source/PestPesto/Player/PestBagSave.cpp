#include "Player/PestBagSave.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Guid.h"
#include "PestPesto.h"
#include "Player/PestInventoryComponent.h"

static const TCHAR* const PestBagSlot = TEXT("PestPestoBags");
static const TCHAR* const PestIdSlot = TEXT("PestPestoPlayer");

UPestBagSubsystem* UPestBagSubsystem::Get(const UObject* World)
{
	const UWorld* W = GEngine ? GEngine->GetWorldFromContextObject(World, EGetWorldErrorMode::ReturnNull) : nullptr;
	return W && W->GetGameInstance() ? W->GetGameInstance()->GetSubsystem<UPestBagSubsystem>() : nullptr;
}

UPestBagSave& UPestBagSubsystem::Data()
{
	if (!Save) Save = Cast<UPestBagSave>(UGameplayStatics::LoadGameFromSlot(PestBagSlot, 0));
	if (!Save) Save = CastChecked<UPestBagSave>(UGameplayStatics::CreateSaveGameObject(UPestBagSave::StaticClass()));
	return *Save;
}

void UPestBagSubsystem::Write()
{
	if (!UGameplayStatics::SaveGameToSlot(&Data(), PestBagSlot, 0)) UE_LOG(LogPest, Error, TEXT("The bags could not be saved."));
}

void UPestBagSubsystem::SaveBags(const UObject* World)
{
	UPestBagSubsystem* Bags = Get(World);
	if (!Bags || Bags->GetWorld()->GetNetMode() == NM_Client) return;
	for (const TWeakObjectPtr<UPestInventoryComponent>& Bag : Bags->InUse) if (Bag.IsValid()) Bag->StoreBag();
	Bags->Write();
}

FString UPestBagSubsystem::MyId() const
{
	UPestPlayerIdSave* Me = Cast<UPestPlayerIdSave>(UGameplayStatics::LoadGameFromSlot(PestIdSlot, 0));
	if (!Me || Me->Id.IsEmpty())
	{
		Me = CastChecked<UPestPlayerIdSave>(UGameplayStatics::CreateSaveGameObject(UPestPlayerIdSave::StaticClass()));
		Me->Id = FGuid::NewGuid().ToString();
		UGameplayStatics::SaveGameToSlot(Me, PestIdSlot, 0);
	}
	// test players in the editor share one computer, and so one file
	const FWorldContext* Context = GetGameInstance()->GetWorldContext();
	return Context && Context->PIEInstance > 0 ? FString::Printf(TEXT("%s-%d"), *Me->Id, Context->PIEInstance) : Me->Id;
}

FString UPestBagSubsystem::KeyFor(const APlayerController& Player, const FString& Told)
{
	if (const APlayerState* State = Player.PlayerState)
	{
		const FUniqueNetIdRepl& Account = State->GetUniqueId();
		if (Account.IsValid() && Account.GetType() != FName(TEXT("NULL"))) return Account.ToString();
	}
	const UPlayer* Seat = Player.Player;
	if (const FString* Key = Known.Find(Seat)) return *Key;
	FString Key = Player.IsLocalController() ? MyId() : Told;
	if (Key.IsEmpty()) return Key;

	for (auto It = Known.CreateIterator(); It; ++It) if (!It->Key.IsValid()) It.RemoveCurrent();
	// The host is really here, so someone with the same name plays on the same computer. Anyone else is a lost connection coming back.
	const FString Mine = MyId();
	const auto IsHost = [&](const FString& Name)
	{
		if (Name == Mine && !Player.IsLocalController()) return true;      // also when the host has no bag yet
		for (const auto& K : Known) if (K.Value == Name && K.Key->IsA<ULocalPlayer>()) return true;
		return false;
	};
	const FString Plain = Key;
	for (int32 I = 2; IsHost(Key); ++I) Key = FString::Printf(TEXT("%s-same%d"), *Plain, I);
	for (auto It = Known.CreateIterator(); It; ++It) if (It->Value == Key) It.RemoveCurrent();
	return Known.Add(Seat, Key);
}

const FPestBag* UPestBagSubsystem::Claim(const FString& Key, UPestInventoryComponent& Bag)
{
	InUse.RemoveAll([](const TWeakObjectPtr<UPestInventoryComponent>& B) { return !B.IsValid(); });
	const TArray<TWeakObjectPtr<UPestInventoryComponent>> Now = InUse;
	for (const TWeakObjectPtr<UPestInventoryComponent>& Other : Now)
		if (Other.Get() != &Bag && Other->GetBagKey() == Key) { Other->LetGoOfBag(); InUse.Remove(Other); }
	InUse.AddUnique(&Bag);
	return Data().Bags.Find(Key);
}

void UPestBagSubsystem::Put(const FString& Key, FPestBag&& Bag)
{
	Data().Bags.Add(Key, MoveTemp(Bag));
}
