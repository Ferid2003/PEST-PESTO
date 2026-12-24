// One guest: walks where the restaurant sends them, sits down, orders, eats and leaves.
// The rules know groups, not people, so APestRestaurant spawns one of these for everyone in a group. Moves on the server.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "GameFramework/Character.h"
#include "Player/PestPlayerAnimInstance.h"
#include "PestGuest.generated.h"

class UPestPlayerLook;

UENUM()
enum class EPestGuestMood : uint8 { Calm, Asking, Eating, Happy, Angry };

UCLASS()
class PESTPESTO_API APestGuest : public ACharacter
{
	GENERATED_BODY()

public:
	APestGuest();

	/** Group in the rules, and seat at the table. */
	UPROPERTY(Replicated) int32 Party = -1;
	UPROPERTY(Replicated) uint8 Seat = 0;

	/** Server, right after spawning. */
	void Setup(int32 InParty, int32 InSeat, UPestPlayerLook* InLook, uint8 InTint, bool bInGolden);
	/** Server: walk through these points, one after the other. Gets up first when seated. */
	void Walk(TArray<FVector> Points, float WaitSeconds = 0.f);
	/** Server: sit down here once the walk is over. */
	void SitWhenThere(const FTransform& Chair);
	/** Server: look this way once the walk is over. */
	void FaceWhenThere(const FRotator& Direction);
	void SetMood(EPestGuestMood NewMood);

	/** Server: the walk is over and, if asked for, the guest sits. */
	bool IsThere() const { return Route.IsEmpty() && !bWantsChair; }
	bool IsSeated() const { return bSeated; }
	EPestGuestMood GetMood() const { return Mood; }
	UPestPlayerLook* GetLook() const { return Look; }
	FVector GetHead() const;

	virtual void Tick(float Seconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION() void OnRep_Look();
	UFUNCTION() void OnRep_Ghost();
	/** Nothing stops a ghost. Used to get on and off a chair, and to pass whatever blocks the way. */
	void SetGhost(bool bOn);
	void Follow(float Seconds);
	void SitDown(float Seconds);
	/** Adds the corners of the navigation path, when the level has one. */
	void PlanLeg();

	UPROPERTY(ReplicatedUsing = OnRep_Look) TObjectPtr<UPestPlayerLook> Look;
	UPROPERTY(ReplicatedUsing = OnRep_Look) uint8 Tint = 0;
	UPROPERTY(ReplicatedUsing = OnRep_Look) bool bGolden = false;
	UPROPERTY(Replicated) EPestGuestMood Mood = EPestGuestMood::Calm;
	UPROPERTY(Replicated) bool bSeated = false;
	UPROPERTY(ReplicatedUsing = OnRep_Ghost) bool bGhost = false;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> HeadMesh;

	TArray<FVector> Route;
	/** Corners of the way to Route[0]. */
	TArray<FVector> Leg;
	FTransform Seating;
	FRotator Facing = FRotator::ZeroRotator;
	FVector LastSpot = FVector::ZeroVector;
	float Wait = 0.f, Stuck = 0.f;
	bool bWantsChair = false, bWantsFacing = false, bPlanned = false;
};

/** Idle, walk, sit, eat and wave, faded into each other. Uses the players' clips. */
UCLASS(Transient, NotBlueprintable)
class PESTPESTO_API UPestGuestAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeUpdateAnimation(float Seconds) override;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FPestPlayerAnimProxy(this); }

private:
	struct FTrack
	{
		FName Name;
		TWeakObjectPtr<const UAnimSequence> Clip;
		double Time = 0.0;
		float Weight = 0.f, Legs = 1.f;
		bool bLoop = true;
	};
	/** Fades to a clip and keeps the ones below until it covers them. */
	static void Play(TArray<FTrack>& Tracks, FName Name, const UAnimSequence* Clip, bool bLoop, float Legs, double From = 0.0);
	static void Run(TArray<FTrack>& Tracks, float Seconds, float Rate, FPestAnimPose& Out);

	TArray<FTrack> Body, Arms;
	float GestureWait = 1.f;
	bool bWasSeated = false;
};
