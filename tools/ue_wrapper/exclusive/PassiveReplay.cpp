// Staged only into the standalone Shipping diagnostic. Never starts live IPC.
#include "SFCLiveSource.h"
#include "passive_instances.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace {
namespace sx=sfc_passive;
namespace si=sx::instances;

void CopyNativeMatrix(const std::array<double,16>& From,SFCSource::Matrix& To) {
    for (int32 R=0;R<4;++R)
        for (int32 C=0;C<4;++C) To[R][C]=From[R*4+C];
}

// Exercise the actual UE snapshot and native affine rules. Do not pass an
// observation-only snapshot to Synchronize or fabricate an owner anchor.
bool ConvertObservation(const sx::Frame& From,FSFCSourceSnapshot& To,const si::Packet* Subset=nullptr) {
    sfc_source_view::Pose View{};
    if (!sx::decode_camera(From,View)) return false;
    CopyNativeMatrix(View.view,To.Camera.View);
    CopyNativeMatrix(View.projection,To.Camera.Projection);
    if (!SFCSource::ValidAffine(To.Camera.View)) return false;
    for (int32 I=0;I<4;++I) To.Camera.Viewport[I]=View.viewport[I];
    To.Frame=From.key.frame;
    To.Sequence=From.key.sequence;
    To.Offered=From.key.offered;
    To.SourceCount=Subset?Subset->count:From.count;
    To.FrameHash=Subset?Subset->checksum:From.checksum;
    To.Instances.Reset(To.SourceCount);
    for (uint32 I=0;I<To.SourceCount;++I) {
        const auto* Draw=Subset?&Subset->positions[I]:nullptr;
        const auto& O=From.owners[Draw?Draw->slot:I];
        const auto& Matrix=Draw?Draw->matrix:O.matrix;
        sfc_source_view::Row Words{};
        FMemory::Memcpy(Words.data()+8,Matrix.data(),sizeof(Matrix));
        std::array<double,16> Model{};
        if (!sfc_source_view::matrix(Words,8,Model)) return false;
        auto& Inst=To.Instances.AddDefaulted_GetRef();
        Inst.Owner=O.id;
        Inst.Revision=O.revision;
        Inst.SourceRow=Draw?Draw->ordinal:I;
        Inst.Sequence=To.Sequence;
        CopyNativeMatrix(Model,Inst.Pose);
        Inst.PoseQualified=SFCSource::ValidAffine(Inst.Pose);
        if (!Inst.PoseQualified) return false;
    }
    return true;
}

uint64 MatrixHash(const SFCSource::Matrix& M) {
    static_assert(sizeof(M)==16*sizeof(double));
    return sfc_source_view::hash(M.data(),sizeof(M));
}

// An explicit switch inside the isolated replay, with a separate revision
// catalog. The v1 input format and its duplicate-owner checks stay unchanged.
bool RunPrimarySubset(const TArray<uint8>& Input,FString& Output) {
    constexpr int32 RecordBytes=sizeof(si::Request)+sizeof(si::Packet);
    si::Catalog Catalog{};
    int32 Offset=sizeof(Catalog);
    if (Input.Num()<=Offset || (Input.Num()-Offset)%RecordBytes) return false;
    FMemory::Memcpy(Catalog.data(),Input.GetData(),sizeof(Catalog));
    auto Reader=MakeUnique<si::Reader>();
    int32 Index=0;
    while (Offset<Input.Num()) {
        si::Request Request{};
        FMemory::Memcpy(&Request,Input.GetData()+Offset,sizeof(Request));
        const auto State=Reader->read(Request,Input.GetData()+Offset+sizeof(Request),sizeof(si::Packet),Catalog);
        Offset+=RecordBytes;
        Output+=FString::Printf(TEXT("%d %s"),++Index,ANSI_TO_TCHAR(sx::label(State)));
        if (const auto* P=Reader->current()) {
            FSFCSourceSnapshot Scene{};
            if (!ConvertObservation(P->definitions,Scene,P) || Scene.Anchor || Scene.AnchorRevision ||
                uint32(Scene.Instances.Num())!=P->count) return false;
            Output+=FString::Printf(TEXT(" %u %llu %u %llu %llu %llu"),
                Scene.Frame,Scene.Sequence,Scene.SourceCount,MatrixHash(Scene.Camera.View),
                MatrixHash(Scene.Camera.Projection),sfc_source_view::hash(
                    Scene.Camera.Viewport.data(),sizeof(Scene.Camera.Viewport)));
            for (const auto& Inst:Scene.Instances)
                Output+=FString::Printf(TEXT(" %u/%u/%u/%llu"),Inst.Owner,Inst.Revision,
                    uint32(Inst.SourceRow),MatrixHash(Inst.Pose));
        }
        Output+=TEXT("\n");
    }
    return true;
}
}

bool RunPassiveReplay() {
    const FString Base=FPlatformProcess::BaseDir();
    const FString Path=FPaths::Combine(Base,TEXT("exclusive-input.bin"));
    const int64 Length=IFileManager::Get().FileSize(*Path);
    TArray<uint8> Input;
    if (Length<=0 || Length>16*1024*1024 || !FFileHelper::LoadFileToArray(Input,*Path) ||
        Input.Num()!=Length) return false;
    FString Output;
    if (FParse::Param(FCommandLine::Get(),TEXT("SFCExclusiveInstances"))) {
        return RunPrimarySubset(Input,Output) &&
            FFileHelper::SaveStringToFile(Output,*FPaths::Combine(Base,TEXT("exclusive-report.txt")),
                FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
    TUniquePtr<sx::Reader> Reader=MakeUnique<sx::Reader>();
    int32 Offset=0;
    int32 Index=0;
    while (Offset<Input.Num()) {
        constexpr int32 Prefix=sizeof(sx::Key)+2*sizeof(uint32);
        if (++Index>512 || Input.Num()-Offset<Prefix) return false;
        sx::Key Expected{};
        uint32 Revision=0,Size=0;
        FMemory::Memcpy(&Expected,Input.GetData()+Offset,sizeof(Expected));
        FMemory::Memcpy(&Revision,Input.GetData()+Offset+sizeof(Expected),4);
        FMemory::Memcpy(&Size,Input.GetData()+Offset+sizeof(Expected)+4,4);
        Offset+=Prefix;
        if (Size>sizeof(sx::Frame) || Size>uint32(Input.Num()-Offset)) return false;
        const auto State=Reader->read(Expected,Input.GetData()+Offset,Size,
            [Revision](uint32 Slot){return Slot==1?Revision:0u;});
        Offset+=Size;
        Output+=FString::Printf(TEXT("%d %s"),Index,ANSI_TO_TCHAR(sx::label(State)));
        if (const auto* F=Reader->current()) {
            FSFCSourceSnapshot Scene{};
            if (!ConvertObservation(*F,Scene) || Scene.Anchor || Scene.AnchorRevision) return false;
            Output+=FString::Printf(TEXT(" %u %llu %u %llu %llu %llu"),
                Scene.Frame,Scene.Sequence,Scene.SourceCount,MatrixHash(Scene.Camera.View),
                MatrixHash(Scene.Camera.Projection),sfc_source_view::hash(
                    Scene.Camera.Viewport.data(),sizeof(Scene.Camera.Viewport)));
            for (const auto& Inst:Scene.Instances)
                Output+=FString::Printf(TEXT(" %u/%u/%llu"),Inst.Owner,Inst.Revision,MatrixHash(Inst.Pose));
        }
        Output+=TEXT("\n");
    }
    return FFileHelper::SaveStringToFile(Output,*FPaths::Combine(Base,TEXT("exclusive-report.txt")),
        FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
