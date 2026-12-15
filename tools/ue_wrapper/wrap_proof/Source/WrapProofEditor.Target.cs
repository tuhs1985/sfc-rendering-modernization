using UnrealBuildTool;

public class WrapProofEditorTarget : TargetRules
{
    public WrapProofEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("WrapProof");
    }
}
