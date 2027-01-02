#pragma once
// Private effects observer only. A local primary can admit a
// bounded HUD sample even though an earlier visual spoiled the scene proof.
// No list, role, raw address or new owner leaves this function.
#include "source_link.h"

namespace sfc_contact {
template<class Event,class Read>
bool local_primary(const sfc_observe::Detail& d,const sfc_observe::Scope& scope,
                   DWORD faults,DWORD scene,DWORD ordinal,DWORD manager,const Event& e,
                   DWORD model,Read& read) {
    using namespace sfc_observe;
    if(faults || !scope.submitted || scope.owner!=d.owner || !scope.owner ||
       !ordinal || d.scene!=scene || d.ordinal!=ordinal || d.kind!=Main ||
       scope.alternateCount || scope.alternateList ||
       scope.issues!=(UnknownModel|RejectedVisual))return false;
    // All current dispatch checks (including the manager, model header,
    // list count, address, origin and revision) still apply. Never clear the
    // original scope or share the auxiliary result with a later overlay.
    sfc_source::op::Links isolated;
    isolated.observe(d,e.ecx,manager,0,e,model,ModelSample{},read);
    const auto now=isolated.take();
    return now && now.kind==sfc_source::op::Primary && now.role.id==d.owner &&
           now.role.revision==d.revision && now.role.end>now.role.first;
}
} // namespace sfc_contact
