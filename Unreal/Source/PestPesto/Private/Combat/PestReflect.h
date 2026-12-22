// Reads variables of Blueprint classes that C++ doesn't know, such as the player's Health.
#pragma once

#include "CoreMinimal.h"
#include "UObject/UnrealType.h"

namespace PestReflect
{
	inline double Number(const UObject* From, FName Name, double Otherwise)
	{
		const FNumericProperty* P = From ? CastField<FNumericProperty>(From->GetClass()->FindPropertyByName(Name)) : nullptr;
		if (!P) return Otherwise;
		const void* At = P->ContainerPtrToValuePtr<void>(From);
		return P->IsFloatingPoint() ? P->GetFloatingPointPropertyValue(At) : double(P->GetSignedIntPropertyValue(At));
	}

	inline bool Bool(const UObject* From, FName Name)
	{
		const FBoolProperty* P = From ? CastField<FBoolProperty>(From->GetClass()->FindPropertyByName(Name)) : nullptr;
		return P && P->GetPropertyValue_InContainer(From);
	}
}
