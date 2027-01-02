"""Local indices for existing OP BeginPrimitive callbacks. Never serialize an address.

Atlas candidate-leads.tsv, +10C rows in site order, 2 Jan 2027.
SHA-256 024c63ab9c3e6e671aafd3b3221543159c03da99ecd0352c09d1caa81e707f26.
A unit label describes a source file. It cannot establish a visual role.
"""
from operation_trace import demand

# One-based table index plus 100. The original four roles retain their old labels.
# (call instruction, source unit, individually reviewed by the atlas).
SITES=(
    (0x00411267,"tEntity_Astral_Sun",False),
    (0x00411E05,"fn_00411A67",False),
    (0x00426600,"fn_00426000",False),
    (0x004987C8,"fn_00498000",False),
    (0x00498981,"fn_00498000",False),
    (0x00498E70,"fn_00498000",True),
    (0x004996FA,"tHydranRedicle",False),
    (0x00499DC1,"tHydranRedicle",False),
    (0x0049A504,"tHydranOutlinedRedicle",False),
    (0x0049B051,"tISCOutlinedRedicle",False),
    (0x0049D2D3,"fn_0049D000",False),
    (0x0049DCC4,"tMirakRedicle",False),
    (0x0049E324,"tMirakOutlinedRedicle",False),
    (0x0049EC8F,"tOrionRedicle",False),
    (0x0049F171,"tOrionOutlinedRedicle",False),
    (0x004B02BF,"fn_004B0000",False),
    (0x004B076F,"fn_004B0000",False),
    (0x004BAD69,"fn_004BA000",True),
    (0x004BC477,"fn_004BC000",True),
    (0x004EC7E5,"tFx_ADDBlast_004EC752",False),
    (0x004ECB63,"tFx_ADDBlast_004EC752",False),
    (0x004ED13A,"tFx_Base",False),
    (0x004ED2CD,"tFx_Base",False),
    (0x004EDA72,"fn_004ED97D",False),
    (0x004EEB3B,"tFx_DisruptorMuzzleFlash",False),
    (0x004EFCFA,"tFx_Drone",False),
    (0x004EFF34,"tFx_Drone",False),
    (0x004F10C7,"tFx_ESG",False),
    (0x004F20DF,"tFx_ESGImpact",False),
    (0x004F264D,"tFx_ESGLance",False),
    (0x004F2B10,"tFx_Explosion",False),
    (0x004F2F26,"tFx_Explosion_Debris",False),
    (0x004F33A3,"fn_004F3000",False),
    (0x004F3D6A,"tFx_Fissure",False),
    (0x004F4F16,"tFx_HeavyDisruptor",False),
    (0x004F56C7,"tFx_HeavyPhaser",False),
    (0x004F6546,"tFx_HeavyPhoton",False),
    (0x004F7BF1,"tFx_HellboreBlast",False),
    (0x004F85E3,"fn_004F851F",False),
    (0x004F8A69,"fn_004F851F",False),
    (0x004F8EEF,"fn_004F851F",False),
    (0x004F9375,"fn_004F9000",False),
    (0x004F97FB,"fn_004F9000",False),
    (0x004F9C81,"fn_004F9000",False),
    (0x004FA107,"fn_004FA000",False),
    (0x004FC889,"tFx_IonStorm",False),
    (0x004FCDEF,"tFx_Mauler",False),
    (0x004FDA1C,"tFx_MaulerMuzzleFlash",False),
    (0x004FE60D,"tFx_MineBlast",False),
    (0x004FEE28,"tFx_NatExplosion",False),
    (0x004FFC2C,"tFx_Organian",False),
    (0x004FFFF0,"tFx_Phaser",False),
    (0x00500D93,"tFx_Photon",False),
    (0x00501EC5,"tFx_Plasma",False),
    (0x0050216F,"tFx_Plasma",False),
    (0x0050301D,"tFx_PPDWave",False),
    (0x00503924,"tFx_PPDPulse",False),
    (0x00503B8E,"tFx_PPDPulse",False),
    (0x0050527E,"tFx_Pulsar",False),
    (0x00507CAA,"tFx_Transporter",False),
    (0x005082BC,"tFx_TRBeam",False),
    (0x00508C94,"tNebula_GlobalExt",False),
    (0x005092D4,"fn_00509000",False),
    (0x00509C7C,"fn_0050975F",False),
    (0x0050A067,"fn_00509ED1",False),
    (0x0053679F,"tETrait_DoomsdayMouth",False),
    (0x005377F0,"tETrait_PlasmaVent",False),
)
ORIGINAL={103:10,117:9,118:12,126:11}
LABELS={ORIGINAL.get(i,i):(unit,reviewed) for i,(_,unit,reviewed) in enumerate(SITES,101)}


def verify(pe,image):
    demand(len(SITES)==len(LABELS)==67 and len({row[0] for row in SITES})==67 and
           tuple(sorted(SITES))==SITES,'Unexpected direct primitive map')
    for va,_,_ in SITES:
        rva=va-0x400000
        offsets=[s['raw_offset']+rva-s['rva'] for s in pe['sections']
                 if 0<=rva-s['rva']<=s['raw_size']-6]
        demand(len(offsets)==1 and image[offsets[0]:offsets[0]+6]==bytes.fromhex('ff900c010000'),
               'Unexpected primitive call in the pinned client')


def header():
    rows='\n'.join(f'    case 0x{va+6:08x}u:return {ORIGINAL.get(i,i)};'
                   for i,(va,_,_) in enumerate(SITES,101))
    return ('#pragma once\ninline U direct_origin(U location){\n    switch(location){\n'+
            rows+'\n    default:return 0;\n    }\n}\n')
