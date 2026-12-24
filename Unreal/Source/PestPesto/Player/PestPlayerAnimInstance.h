// Plays the player's clips without an Animation Blueprint: walking by speed, feet that follow the direction of movement,
// arms for carrying and working on top, gestures on top of those. All of it from what is replicated anyway.
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "PestPlayerAnimInstance.generated.h"

class ACharacter;
class UAnimSequence;
class UPestPlayerBodyComponent;

/** One clip laid over the pose below it. */
struct FPestAnimLayer
{
	const UAnimSequence* Clip = nullptr;
	double Time = 0.0;
	float Weight = 0.f;
	/** How much of Weight reaches the hips and legs. 1 = whole body, 0 = arms and chest only. */
	float Legs = 1.f;
};

/** Everything the worker thread needs for one pose. */
struct FPestAnimPose
{
	TArray<FPestAnimLayer, TInlineAllocator<12>> Layers;
	float HipYaw = 0.f;         // degrees the hips turn away from the view, while the chest stays
	float LookPitch = 0.f;
	float Lean = 0.f;
	bool bFirstPerson = false;
	FVector Eyes = FVector::ZeroVector;      // where the camera is, in mesh space
};

USTRUCT()
struct FPestPlayerAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FPestPlayerAnimProxy() = default;
	explicit FPestPlayerAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual bool Evaluate(FPoseContext& Output) override;

	/** Written on the game thread before the worker thread reads it. */
	FPestAnimPose Pose;

private:
	void Bend(FPoseContext& Output) const;
};

UCLASS(Transient, NotBlueprintable)
class PESTPESTO_API UPestPlayerAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeInitializeAnimation() override;
	virtual void NativeUpdateAnimation(float Dt) override;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FPestPlayerAnimProxy(this); }

private:
	/** A clip that fades in and out over the walk. */
	struct FTrack
	{
		FName Name;
		TWeakObjectPtr<const UAnimSequence> Clip;
		double Time = 0.0;
		float Weight = 0.f, Rate = 1.f;
		bool bLoop = true, bLeaving = false;
	};
	/** Fades from whatever plays now to a clip, or to nothing. */
	static void Switch(TArray<FTrack>& Tracks, FName Name, const UAnimSequence* Clip, float Rate, bool bLoop);
	void Run(TArray<FTrack>& Tracks, float Dt, float FadeIn, float FadeOut, float Legs);
	void Walk(const ACharacter& Character, const UPestPlayerBodyComponent& Body, float Dt);

	void BuildPose(float Dt);

	FPestAnimPose Next;
	TWeakObjectPtr<UPestPlayerBodyComponent> BodyPtr;
	TArray<FTrack> Hands, Gestures;
	double Phase = 0.0, IdleTime = 0.0, AirTime = 0.0, StepTime = 0.0;
	float Moving = 0.f, Running = 0.f, Backward = 0.f, InAir = 0.f, Stepping = 0.f;
	float BodyYaw = 0.f, HipYaw = 0.f, LastYaw = 0.f, Lean = 0.f, Pitch = 0.f, FallTime = 0.f;
	uint8 SeenGesture = 0;
	bool bStarted = false, bTurning = false;
};
