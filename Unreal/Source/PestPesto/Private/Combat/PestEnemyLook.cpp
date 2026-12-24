#include "Combat/PestEnemyLook.h"

#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"

UAnimSequence* UPestEnemyLook::Clip(FName Name) const
{
	const TObjectPtr<UAnimSequence>* Found = Clips.Find(Name);
	return Found ? Found->Get() : nullptr;
}

float UPestEnemyLook::ClipSpeed(FName Name) const
{
	const float* Found = ClipSpeeds.Find(Name);
	return Found ? *Found : 0.f;
}
