// Reads variables and calls functions of Blueprint classes that C++ doesn't know, such as the player's Health.
#pragma once

#include "CoreMinimal.h"
#include "PestPesto.h"
#include "UObject/Class.h"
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

	/** Args is a plain struct laid out like the function's parameters. A missing function is fine: that Blueprint doesn't care. */
	template <class T>
	void Call(UObject* On, FName Name, T Args)
	{
		UFunction* F = On ? On->FindFunction(Name) : nullptr;
		if (!F) return;
		if (F->ParmsSize != sizeof(T)) { UE_LOG(LogPest, Error, TEXT("%s.%s has other parameters than the C++ code expects"), *On->GetName(), *Name.ToString()); return; }
		On->ProcessEvent(F, &Args);
	}
}
