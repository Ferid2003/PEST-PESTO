using UnrealBuildTool;

public class PestPestoTarget : TargetRules
{
	public PestPestoTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PestPesto");
	}
}
