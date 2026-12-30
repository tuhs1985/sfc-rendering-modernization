#pragma once
// Receiver-worker front end only. No additional game pool or renderer scheduler.
#include "ue_game_output_contract.h"
#include "ue_spatial.h"
#include "../../../tools/d3d9_proof/game_output_writer.h"
namespace sfc_ue_game {
class Writer {
    GameOutputWriter output;
    Activation activation{};
    bool bound=false,allowReplay=false;
    const bool comparisonAllowed=[](){wchar_t v[2]{};return GetEnvironmentVariableW(L"SFC_UE_COMPARISON",v,2)==1&&v[0]==L'1';}();
    const bool cohortMode=native_cohort::requested();
    native_cohort::Manifest members{};
    sfc_ue_export::OwnerTable owners{};
    multi_scene::Frame sourceFrame{};
    sfc_source_view::Frame frame{};
    sfc_ue_export::Handle game;
    sfc_ue_output::Normalizer::Targets targets[2];
    uint32_t targetGeneration=0,activationSlot=0;
    output_target::Notice admittedTarget{},allocatedTarget{};
public:
    QualificationFailure failure{};
    uint64_t published=0,discarded=0,busy=0;
    explicit Writer(bool replay):allowReplay(replay){
        output.nativePixels=true;
        output.start();check(output.enabled,"UE game pool requires explicit game-output mode");
        check(output.source.prepare()&&output.source.requested,"UE game pool source session missing");
        check(!replacement::requested()||(cohortMode?cohort_replacement_allowed:replacement_allowed)(native_gate::requested(),native_gate::additive(),
            native_cohort::requested(),replay),"UE replacement requires a live qualified native gate");
    }
    bool admit(const sfc_ue_export::Packet& p,output_wire::Packet& packetOut,game_output::Metadata& meta){
        failure={};
        if((p.flags&sfc_ue_export::Comparison)&&(!comparisonAllowed||!cohortMode||allowReplay))return false;
        auto* base=reinterpret_cast<BYTE*>(output.source.mailbox)-sfc_calibration::Offset;
        auto* scene=reinterpret_cast<multi_scene::Store*>(base+multi_scene::Offset);
        const auto* live=reinterpret_cast<live_owner::Store*>(base+live_owner::Offset);
        const auto pid=scene->header.pid;
        if(!pid||!multi_scene::valid(scene->header,output.source.session,pid)||!live_owner::header_valid(live->header,output.source.session)||live->header.pid!=pid)return false;
        if(!multi_scene::read(*scene,DWORD(p.identity.frame),p.identity.sequence,sourceFrame))return false;
        {
            const uint64_t chosen=uint64_t(InterlockedCompareExchange64(const_cast<volatile LONG64*>(&live->header.selected),0,0));
            const DWORD owner=DWORD(chosen),revision=DWORD(chosen>>32);
            if(!owner||!revision||revision>multi_scene::Assets)return false;
            multi_scene::Asset asset{};
            if(!multi_scene::read(scene->assets[revision-1],asset)||asset.owner!=owner||asset.revision!=revision)return false;
            Activation candidate{};std::memcpy(candidate.session.data(),output.source.session,16);
            candidate.game=pid;candidate.owner=owner;candidate.revision=revision;candidate.model=asset.model;candidate.source=asset.source;
            std::memcpy(candidate.asset.data(),asset.content,32);candidate.generation=activation_tag(owner,revision);
            output_target::Notice target{};
            if(!output_target::read(*reinterpret_cast<output_target::Store*>(base+output_target::Offset),target))return false;
            std::memcpy(&frame,&sourceFrame,sizeof(frame));
            uint32_t anchorSlot=0;
            if(cohortMode){
                using Status=sfc_source_view::Status;
                Status sample=Status::Ready;
                if(!qualifies_cohort(p,candidate,frame,target,
                    [&](uint32_t revision,multi_scene::Asset& item){return multi_scene::read(scene->assets[revision-1],item);},
                    [&](uint32_t slot,sfc_source_view::Row& item){
                        sample=sfc_source_view::owner_state(base,sfc_source_view::MappingBytes,slot,item);
                        return sample==Status::Ready;
                    },members,allowReplay,&failure,&anchorSlot)){
                    if(sample==Status::Empty)failure.reason="owner_empty";
                    if(sample==Status::Retry)failure.reason="owner_changing";
                    ++discarded;return false;
                }
                owners={};owners.count=frame.count;
                for(uint32_t n=0;n<frame.count;++n)if(sfc_ue_export::member(p.members,n))owners.ids[n]=frame.rows[n][1];
            }else if(!qualifies(p,candidate,frame,target,allowReplay,false,&failure,&anchorSlot)){++discarded;return false;}
            if(bound&&pid!=activation.game)return false;
            if(bound&&(candidate.owner!=activation.owner||candidate.revision!=activation.revision||candidate.asset!=activation.asset)){
                if(!cohortMode&&candidate.owner!=activation.owner){
                    sfc_source_view::Row old{};
                    if(sfc_source_view::owner_state(base,sfc_source_view::MappingBytes,activationSlot,old)!=sfc_source_view::Status::Ready||
                       (old[1]==activation.owner&&old[4]!=2))return false;
                }
                BYTE content[32]{};std::memcpy(content,candidate.asset.data(),32);
                if(!output.try_rebind(content)){++busy;return false;}
            }
            activation=candidate;activationSlot=anchorSlot;admittedTarget=target;
        }
        if(pid!=activation.game)return false;
        if(!bound){
            game.value=OpenProcess(SYNCHRONIZE,FALSE,pid);check(game.value!=nullptr,"UE output source process");
            BYTE asset[32]{};std::memcpy(asset,activation.asset.data(),32);output.bind(asset,0);bound=true;
        }
        if(WaitForSingleObject(game.value,0)!=WAIT_TIMEOUT)return false;
        packetOut=packet(p);meta=metadata(p);return true;
    }
    int reserve(ID3D11Device* device,const output_wire::Packet& p,const game_output::Metadata& meta,sfc_ue_output::Normalizer& normalizer){
        if(output.prepared&&!same_native_target(admittedTarget,allocatedTarget)){++busy;return -1;}
        const bool allocate=!output.prepared;
        output.prepare(device,p,sfc_spatial::percent());
        if(allocate)allocatedTarget=admittedTarget;
        if(cohortMode){check(output.cohortStore!=nullptr,"UE cohort proof store");native_cohort::write(output.cohortStore->upstream,members);}
        const int slot=output.reserve(p,meta);if(slot<0){++busy;return -1;}
        const auto generation=output.pool->reserved[1];
        if(generation!=targetGeneration){for(auto& item:targets)item={};targetGeneration=generation;}
        if(!targets[slot].views[0]){
            ID3D11Texture2D* images[3]{};for(unsigned n=0;n<3;++n)images[n]=output.textures[slot][n].Get();
            targets[slot]=normalizer.bind_targets(images);
        }
        return slot;
    }
    const sfc_ue_export::OwnerTable* owner_table()const{return cohortMode?&owners:nullptr;}
    const sfc_ue_output::Normalizer::Targets& target(unsigned slot)const{return targets[slot];}
    ID3D11Texture2D* image(unsigned slot,unsigned plane)const{return output.textures[slot][plane].Get();}
    void publish(int slot,output_wire::Packet p,const game_output::Metadata& meta){
        p.published_qpc=sfc_ue_export::now();output.publish(slot,p,meta);++published;
    }
    bool retire(bool rawExportsOnly=false){
        if(!output.pool)return true;
        if(rawExportsOnly&&!output.pool->header.stopped&&!output.pool->header.error){
            const auto* base=reinterpret_cast<const BYTE*>(output.source.mailbox)-sfc_calibration::Offset;
            output_target::Notice current{};
            if(!output_target::read(*reinterpret_cast<const output_target::Store*>(base+output_target::Offset),current)||
               !output_target::valid(current,activation.session.data(),activation.game))return false;
            // Normalization has completed; native read leases own this unchanged
            // full-target pool independently from the retired raw UE imports.
            if(same_native_target(current,allocatedTarget))return true;
        }
        if(!output.retire())return false;
        for(auto& item:targets)item={};targetGeneration=0;allocatedTarget={};return true;
    }
};
}
