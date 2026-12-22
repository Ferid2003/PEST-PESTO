// The body of one enemy. Goes on BP_EnemyBase. On the server it walks, leaps, charges and strikes as the
// squad brain orders. On every machine it plays the clips, keeps the feet on the ground and turns the head.
#pragma once

#include "Combat/PestEnemyAnim.h"
#include "Combat/TacticsTypes.h"
#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "Engine/NetSerialization.h"
#include "PestEnemyBody.generated.h"

class ACharacter;
class UMaterialInstanceDynamic;
class UPestEnemyLook;
class USkeletalMeshComponent;

/** What the body is doing, sent to every client so the wind-up is visible to all. */
USTRUCT()
struct FPestEnemyAction
{
	GENERATED_BODY()

	/** pest::Act. */
	UPROPERTY() uint8 Act = 0;
	/** Goes up with each action, so the same attack twice in a row still counts as new. */
	UPROPERTY() uint8 Serial = 0;
	UPROPERTY() float Rate = 1.f;
	/** Server clock when it began. */
	UPROPERTY() double Start = 0;
	UPROPERTY() FVector_NetQuantize From = FVector::ZeroVector;
	UPROPERTY() FVector_NetQuantize To = FVector::ZeroVector;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FPestEnemyStrike, AActor*, Player, float, Damage);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(FPestEnemyShoot, FVector, From, FVector, Velocity, float, Damage, float, Radius);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FPestEnemySummon, int32, Count);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FPestEnemyCue, FName, Cue);

UCLASS(ClassGroup = (Pest), meta = (BlueprintSpawnableComponent))
class PESTPESTO_API UPestEnemyBody : public UActorComponent
{
	GENERATED_BODY()

public:
	UPestEnemyBody();

	/** One per kind, in the order of Kind: Gnawling, Sporemaw, Husk, Brood Tyrant. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Pest|Enemies")
	TArray<TObjectPtr<UPestEnemyLook>> Looks;

	/** Server: a hit landed. Part is the damage as a share of full health. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Enemies")
	void NotifyHit(float Part, AActor* Shooter, FVector HitLocation);

	/** Server: health ran out. Stops the body and plays the death on every machine. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Pest|Enemies")
	void NotifyDied();

	/** Seconds from death until the corpse has sunk away. Destroy the actor after this. */
	UFUNCTION(BlueprintPure, Category = "Pest|Enemies")
	float GetCorpseTime() const;

	/** False when this kind has no rigged look yet. The Blueprint then keeps its static model. */
	UFUNCTION(BlueprintPure, Category = "Pest|Enemies")
	bool HasRig() const { return Look != nullptr; }

	/** Server: a player was hit. The Blueprint applies the damage. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Enemies") FPestEnemyStrike OnStrike;
	/** Server: fire one projectile. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Enemies") FPestEnemyShoot OnShoot;
	/** Server: call in minions. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Enemies") FPestEnemySummon OnSummon;
	/** Every machine, for sound and dust: Step, Windup.<Act>, Act.<Act>, Land, Death. */
	UPROPERTY(BlueprintAssignable, Category = "Pest|Enemies") FPestEnemyCue OnCue;

	// For UPestTacticsSubsystem.
	pest::AgentIn Report() const;
	void Obey(const pest::AgentOut& Order, ACharacter* Target);
	bool IsFighting() const { return !bDead && bReady; }
	FVector GetFeet() const;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* Function) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& Out) const override;

private:
	UPROPERTY(Transient) TObjectPtr<ACharacter> Owner;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Skin;
	UPROPERTY(Transient) TObjectPtr<UPestEnemyLook> Look;
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;

	UPROPERTY(Replicated) FPestEnemyAction Action;
	UPROPERTY(Replicated) TObjectPtr<ACharacter> Focus;
	UPROPERTY(Replicated) bool bDead = false;

	UFUNCTION(NetMulticast, Unreliable) void MulticastFlinch(FVector_NetQuantize At, uint8 Strength);

	pest::Kind Kind = pest::Kind::Gnawling;
	bool bReady = false;

	// Server: carrying out the order.
	pest::AgentOut Order;
	double ActTime = 0;
	bool bActive = false;            // past the wind-up
	bool bFinished = false;          // past the strike
	bool bOnLedge = false;
	float Blocked = 0.f;
	FVector LedgeFrom = FVector::ZeroVector, LedgeWall = FVector::ZeroVector;
	TArray<TWeakObjectPtr<ACharacter>> Struck;

	void ServerTick(float DeltaTime);
	void Walk(float DeltaTime);
	void Begin(const pest::AgentOut& NewOrder);
	void End();
	void OnActive(const pest::ActData& Data);
	void Strike(const pest::ActData& Data);
	void Fire(const pest::ActData& Data);
	void MoveAlongLedge(double Progress);
	void PassThroughOthers(bool bPass);
	void FaceTowards(const FVector& Point, float DeltaTime, float Haste);

	// Every machine: what it looks like.
	FName LocoClip;
	double LocoPhase = 0, IdleTime = 0;
	uint8 SeenSerial = 0, CuedPhase = 0;
	bool bSeenDeath = false, bWasFalling = false;
	double DeathTime = 0, LandTime = -10, BornTime = 0;
	FVector SmoothVel = FVector::ZeroVector, SmoothAcc = FVector::ZeroVector;
	float LastYaw = 0.f, YawRate = 0.f, Flash = 0.f, Glow = 1.f;
	FVector2D Flinch = FVector2D::ZeroVector, FlinchVel = FVector2D::ZeroVector;
	float SkinYaw = 0.f;
	TArray<float> LegForward;        // how far ahead of the middle each foot stands
	FVector MuzzleInBone = FVector::ZeroVector;

	void SetUpSkin();
	void VisualTick(float DeltaTime);
	void PickClip(float DeltaTime, FPestAnimFrame& Frame, const pest::ActData& Data, double Time);
	void Play(FPestAnimFrame& Frame, FName Name, double Time, bool bLoop, float Fade) const;
	void PlantFeet(float DeltaTime, FPestAnimFrame& Frame, bool bPlant) const;
	void AimHead(float DeltaTime, FPestAnimFrame& Frame, float Amount) const;
	void Cue(const FString& Name) const { OnCue.Broadcast(FName(*Name)); }
	double ServerNow() const;
	double Since(double Start) const;
};
