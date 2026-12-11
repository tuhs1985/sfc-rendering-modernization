using UnrealBuildTool;
using System.IO;
public class SFCBridgeDiagnostics : ModuleRules {
    public SFCBridgeDiagnostics(ReadOnlyTargetRules Target) : base(Target) {
        PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","Json","RenderCore","RHI","Renderer"});
        // Diagnostic-only, pinned5.8.4 readback; never include these in the adapter.
        PrivateIncludePaths.Add(Path.Combine(EngineDirectory,"Source/Runtime/Renderer/Private"));
        PrivateIncludePaths.Add(Path.Combine(EngineDirectory,"Source/Runtime/Renderer/Internal"));
        PrivateIncludePaths.Add(Path.Combine(EngineDirectory,"Shaders/Private"));
    }
}
