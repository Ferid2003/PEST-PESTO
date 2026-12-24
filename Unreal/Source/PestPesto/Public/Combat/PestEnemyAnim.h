// Plays an enemy's clips without an Animation Blueprint: crossfades, feet on uneven ground,
// a head that follows the player, a body that leans and flinches. UPestEnemyBody decides what to play.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "PestEnemyAnim.generated.h"

class UAnimSequence;

/** One clip in the crossfade. Later layers cover earlier ones as their weight grows. */
struct FPestEnemyAnimLayer
{
	const UAnimSequence* Clip = nullptr;
	FName Name;
	double Time = 0;
	float Weight = 0.f;
	float FadeTime = 0.15f;
	bool bLoop = false;
};

struct FPestAnimLeg
{
	FName Upper, Lower, Foot;
	/** Centimetres to raise or lower the foot to meet the ground under it. */
	float Lift = 0.f;
};

/** Everything the animation threads need for one frame. Copied, so they never touch game objects. */
struct FPestAnimFrame
{
	TArray<FPestEnemyAnimLayer, TInlineAllocator<6>> Layers;
	TArray<FPestAnimLeg, TInlineAllocator<4>> Legs;
	TArray<FName, TInlineAllocator<6>> LookBones;
	FName Pelvis;
	/** Body directions in the mesh's own space. */
	FVector Forward = FVector::ForwardVector;
	FVector Right = FVector::RightVector;
	/** Degrees the head turns to the right and up. */
	float LookYaw = 0.f, LookPitch = 0.f;
	/** Degrees the whole body tips forward and to the right. */
	float LeanPitch = 0.f, LeanRoll = 0.f;
	/** Centimetres the body sinks so the lowest foot still reaches. */
	float Drop = 0.f;
	/** Degrees of flinch: up and to the right. */
	FVector2D Flinch = FVector2D::ZeroVector;
};

USTRUCT()
struct FPestEnemyAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FPestEnemyAnimProxy() = default;
	explicit FPestEnemyAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	FPestAnimFrame Frame;
};

UCLASS(Transient)
class PESTPESTO_API UPestEnemyAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** Written by UPestEnemyBody on the game thread. */
	FPestAnimFrame Frame;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FPestEnemyAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override { delete Proxy; }
};
