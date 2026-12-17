using UnrealBuildTool;

public class AtlasProof : ModuleRules
{
    public AtlasProof(ReadOnlyTargetRules Target) : base(Target)
    {
        bEnableExceptions = true;
        PrivateDependencyModuleNames.Add("D3D12RHI");
        PublicSystemLibraries.AddRange(new[] {"d3d11.lib", "d3d12.lib", "dxgi.lib", "d3dcompiler.lib"});
        PrivateIncludePaths.Add(System.IO.Path.GetFullPath(System.IO.Path.Combine(ModuleDirectory,"../../../../../../src/rendering/ue")));
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "RenderCore", "RHI" });
    }
}
