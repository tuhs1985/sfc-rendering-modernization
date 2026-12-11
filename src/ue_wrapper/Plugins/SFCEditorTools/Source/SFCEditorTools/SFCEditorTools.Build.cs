using UnrealBuildTool;
public class SFCEditorTools : ModuleRules {
    public SFCEditorTools(ReadOnlyTargetRules Target) : base(Target) {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "UnrealEd", "ToolsetRegistry", "SFCBridgeRuntime", "Json", "Slate", "SlateCore", "InputCore"
        });
        PrivateIncludePaths.Add(System.IO.Path.GetFullPath(System.IO.Path.Combine(ModuleDirectory,"../../../../../rendering/ue")));
        PrivateIncludePaths.Add(System.IO.Path.GetFullPath(System.IO.Path.Combine(ModuleDirectory,"../../../../../transport")));
    }
}
