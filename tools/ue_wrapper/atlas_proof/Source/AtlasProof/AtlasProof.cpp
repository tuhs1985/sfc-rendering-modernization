#include "Modules/ModuleManager.h"
#include "ShaderCore.h"
class FAtlasProofModule : public FDefaultGameModuleImpl
{
    void StartupModule() override
    {
        AddShaderSourceDirectoryMapping(TEXT("/AtlasProof"), FPaths::ProjectDir() / TEXT("Shaders"));
    }
};
IMPLEMENT_PRIMARY_GAME_MODULE(FAtlasProofModule, AtlasProof, "AtlasProof");
