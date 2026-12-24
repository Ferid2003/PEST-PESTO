// The game's window. Every key and mouse move passes here first, so this is the one place that turns the
// player's own keys into the ones the game listens to. Blueprints, Enhanced Input and C++ need no change.
#pragma once

#include "CoreMinimal.h"
#include "Engine/GameViewportClient.h"
#include "PestGameViewport.generated.h"

class APlayerController;

UCLASS()
class PESTPESTO_API UPestGameViewport : public UGameViewportClient
{
	GENERATED_BODY()

public:
	virtual bool InputKey(const FInputKeyEventArgs& In) override;
	virtual bool InputAxis(const FInputKeyEventArgs& In) override;
	virtual void LostFocus(FViewport* InViewport) override;
	virtual void Tick(float Seconds) override;
	virtual void PostRender(UCanvas* Canvas) override;

	/** Frames per second over the last half second. */
	static float GetFrameRate();

private:
	APlayerController* Player() const;
	/** The game's name for a key that was just pressed. None when it does nothing. */
	FKey GameKeyFor(const FKey& Pressed, const APlayerController& PC) const;

	/** Pressed keys and what the game was told, so that letting go always matches. */
	TMap<FKey, FKey> Held;
	TWeakObjectPtr<UWorld> SeenWorld;
	TWeakObjectPtr<UObject> SeenPawn;
	int32 SeenVersion = 0;
	float SinceApply = 0.f;
	bool bBackground = false;
	bool bStarted = false;
};
