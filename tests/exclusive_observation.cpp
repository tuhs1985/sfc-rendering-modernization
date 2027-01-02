// Synthetic manager and outer scene events. Write only to a private test channel.
#include "exclusive_manager.h"

int main() {
    try {
        ob::Trace t;
        require(t.open(),"expected private mapping");
        ob::Trace duplicate;
        require(!duplicate.open(),"mapping reused");
        Fake read;
        read.view(0,1720);
        const auto tid=GetCurrentThreadId();
        for (DWORD n=1;n<=11;n++) {
            read.depth=0;
            t.start(Fake::Manager,tid,0x4012f8,n,read);
            read.depth=1;
            if (n==4) continue; // missing close, never turn it into an empty frame
            read.view(float(n),n>=3?1920.f:1720.f);
            if (n!=8) t.set_view(Fake::Manager,tid,Fake::Input,read);
            if (n==1 || n==5) {
                t.visit(tid,1,ob::Visited);
                t.visit(tid,1,ob::Model);
                t.polygon(Fake::Manager,tid,1,true,read);
                if (n==1) t.polygon(Fake::Manager,tid,2,true,read);
            }
            if (n==2) t.visit(tid,2,ob::Visited); // absent draw cannot prove concealment
            if (n==3) t.polygon(Fake::Manager,tid,0,false,read);
            if (n==6) read.depth=2;
            if (n==7) read.torn=1;
            if (n==9) t.visit(tid+1,9,ob::Model);
            if (n==10) for (DWORD id=1;id<=ob::Owners+1;++id) t.visit(tid,id,ob::Visited);
            if (n==11) read.view(17,1920);
            t.finish(Fake::Manager,tid,0x401313,read);
            read.torn=0;
        }
        require(t.entries()==10,"unexpected record count");
        std::puts("PASS passive x86 scene samples");
        return 0;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"%s\n",e.what());
        return 1;
    }
}
