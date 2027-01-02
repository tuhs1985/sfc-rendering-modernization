#pragma once
#include "../../src/transport/passive_scene.h"

namespace sfc_passive {
enum class Visibility { Unknown,Visible,Outside,Concealed,Retired };

// Source-thread only. No readback, file I/O, allocation or blocking. Never
// derive identity, visibility or time from registry membership or row zero.
class Source {
    Frame pending{};
    bool open=false;
public:
    void begin(const Key& key,Origin origin,Word width,Word height) {
        const bool interrupted=open;
        pending={};
        pending.magic=Magic;
        pending.version=Version;
        pending.bytes=sizeof(Frame);
        pending.capabilities=CameraAndVisibleSet;
        pending.key=key;
        pending.origin=origin;
        pending.width=width;
        pending.height=height;
        pending.missing=AllMissing;
        if (interrupted) pending.faults|=MixedFrame;
        open=true;
    }
    void camera(const Camera& view) {
        if ((pending.flags&CameraInstalled) && view!=pending.camera)
            pending.faults|=UnstableCamera;
        pending.camera=view;
        pending.flags|=CameraInstalled;
    }
    void pause(bool value) {
        pending.missing&=~Word(PauseState);
        if (value) pending.flags|=Paused;
        else pending.flags&=~Word(Paused);
    }
    void owner(const Owner& row,Visibility state) {
        if (state==Visibility::Retired || state==Visibility::Concealed ||
            state==Visibility::Outside) return;
        if (state!=Visibility::Visible) {pending.faults|=UnknownVisibility;return;}
        if (pending.count>=Capacity) {pending.faults|=Overflow;return;}
        for (Word i=0;i<pending.count;++i) {
            if (row.id==pending.owners[i].id) {pending.faults|=DuplicateOwner;return;}
        }
        pending.owners[pending.count++]=row;
    }
    const Frame& close(const Key& key,Tick tick,bool complete) {
        if (!open || std::memcmp(&key,&pending.key,sizeof(key))) pending.faults|=MixedFrame;
        open=false;
        if (complete) pending.flags|=VisibilityComplete;
        pending.closed=tick;
        pending.deadline=deadline(pending.key);
        pending.flags|=Sealed;
        pending.checksum=checksum(pending);
        return pending; // Copy into owned storage before the next begin.
    }
};
}
