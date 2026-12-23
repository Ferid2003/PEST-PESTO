using UnrealBuildTool;

public class PestPestoEditorTarget : TargetRules
{
	public PestPestoEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("PestPesto");
	}
}
