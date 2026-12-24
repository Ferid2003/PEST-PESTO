// A player's side of the restaurant: what they look at, which keys they press, what their screen shows.
// APestRestaurant adds one to every player controller, so no Blueprint needs to know about it.
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Restaurant/PrChef.h"
#include "PestChefComponent.generated.h"

class APestRestaurant;
class APlayerController;
class SPestRestaurantHud;
class UInputMappingContext;

/** pr::Command on its way to the server. */
USTRUCT()
struct FPestChefCommand
{
	GENERATED_BODY()

	UPROPERTY() uint8 Act = 0;
	UPROPERTY() int32 A = -1;
	UPROPERTY() int32 B = -1;
	UPROPERTY() float Value = 0.f;
	UPROPERTY() float Placement = 0.f;
	UPROPERTY() uint8 Salt = 0;
	UPROPERTY() uint8 Garnish = 0;
	/** 1 oil, 2 cheese, 4 wiped. */
	UPROPERTY() uint8 Extras = 0;
};

UCLASS()
class PESTPESTO_API UPestChefComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestChefComponent();

	/** What the screen shows right now. Null while there is nothing to draw. */
	const pr::HudView* GetScreen() const { return bShow ? &Screen : nullptr; }

	/** Hands-on cooking or an order card is open, and has all the keys. */
	bool IsBusy() const { return Grip == EGrip::Everything; }

	virtual void TickComponent(float Seconds, ELevelTick Type, FActorComponentTickFunction* Function) override;

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UFUNCTION(Server, Reliable) void ServerAct(const FPestChefCommand& Command);
	UFUNCTION(Server, Reliable) void ServerWork(FName Action);
	UFUNCTION(Client, Reliable) void ClientSay(const FString& Line);

	/** Which keys the restaurant takes away from walking, tools and the hotbar. */
	enum class EGrip : uint8 { None, Prompt, Everything };

	pr::Focus FindFocus(const APlayerController& Player, const APestRestaurant& Room) const;
	pr::ChefInput ReadKeys(const APlayerController& Player) const;
	void SetGrip(EGrip NewGrip);
	void Stop();

	TWeakObjectPtr<APestRestaurant> RoomPtr;
	TUniquePtr<pr::Chef> Chef;
	pr::HudView Screen;
	TSharedPtr<SPestRestaurantHud> Hud;
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> PromptKeys;
	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> AllKeys;
	EGrip Grip = EGrip::None;
	FName SentWork;
	bool bShow = false;
};
