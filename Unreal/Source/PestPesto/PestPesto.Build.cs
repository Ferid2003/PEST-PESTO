using System.IO;
using UnrealBuildTool;

public class PestPesto : ModuleRules
{
	public PestPesto(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		bUseUnity = false;   // several people add files here, so each file compiles on its own

		// One folder per system: include as "Effects/PestEffects.h", "Restaurant/X.h", "Combat/Y.h".
		PublicIncludePaths.Add(ModuleDirectory);
		PublicIncludePaths.Add(Path.Combine(ModuleDirectory, "Public"));

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "NetCore", "PhysicsCore",
			"AIModule", "NavigationSystem", "Slate", "SlateCore", "UMG", "Json", "JsonUtilities", "CoreOnline", "RHI"
		});
	}
}
