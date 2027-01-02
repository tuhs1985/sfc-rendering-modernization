#pragma once
// Called only by the private OP observer with M1's saved register frame.
// Keep renderer status, stage request and the effective device slot separate.
#include "contact_names.h"
thread_local unsigned g_contact_slot=2,g_contact_binding=0;

void __cdecl ContactBefore(DWORD index,const unsigned* saved){
    if(!g_running||index<15||index-15>=_countof(ContactNames))return;
    BreakHookError savedError;
    const auto site=ContactNames[index-15];
    const auto* args=reinterpret_cast<const unsigned*>(saved[3]+4);
    if(site<=sfc_contact::FullPoint){
        // Immediately before OP pushes topology and Device3. At this point
        // the real FVF, data, lengths and flags are already on the stack.
        g_contact.startDraw(site,args,site==sfc_contact::LineSelf?saved[0]:saved[7]);
    }else if(site==sfc_contact::BindTexture||site==sfc_contact::BindNull){
        g_contact_slot=args[1];g_contact_binding=args[2];
    }else if(site==sfc_contact::Ink555+64||site==sfc_contact::Ink565+64){
        g_contact.glyph(site-64,args+1);
    }else if(site==sfc_contact::SpriteEmpty||site==sfc_contact::DrawUI||
             site==sfc_contact::PostScene||site==sfc_contact::PreScene){
        g_contact.event(site,0);
    }
}

void __cdecl ContactAfter(DWORD index,const unsigned* saved){
    if(!g_running||index<15||index-15>=_countof(ContactNames))return;
    BreakHookError savedError;
    const auto site=ContactNames[index-15];
    const auto result=saved[7];
    if(site<=sfc_contact::FullPoint)g_contact.result(site,result);
    else if(site==sfc_contact::AppFirst||site==sfc_contact::AppLast||site==sfc_contact::DisplayGate)
        g_contact.event(site,(saved[8]&0x40u)?0u:1u,saved[1]);
    else if(site==sfc_contact::BindTexture||site==sfc_contact::BindNull)
        g_contact.event(site,result,g_contact_slot,g_contact_binding);
    else if(site!=sfc_contact::PostScene&&site!=sfc_contact::PreScene)g_contact.event(site,result);
}
