using UnrealBuildTool;

public class AtlasProofEditorTarget : TargetRules
{
    public AtlasProofEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("AtlasProof");
    }
}
