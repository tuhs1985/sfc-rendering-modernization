using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.MemoryMappedFiles;
using System.Linq;
using System.Text;
using System.Threading;

internal sealed class AppearanceLive : IDisposable
{
    internal const int Limit=65536, Header=256, Slot=Limit+32, Bytes=Header+2*Slot;
    internal readonly string Name;
    readonly ProfileModel model;
    readonly Dictionary<string,object> initial;
    readonly MemoryMappedFile map;
    readonly MemoryMappedViewAccessor view;
    int revision;
    string last;
    internal AppearanceLive(ProfileModel metadata,Dictionary<string,object> values)
    {
        model=metadata;initial=new Dictionary<string,object>(values);
        string token=Guid.NewGuid().ToString("N");Name="Local\\SFCUEAppearance-"+token;
        map=MemoryMappedFile.CreateNew(Name,Bytes,MemoryMappedFileAccess.ReadWrite);
        view=map.CreateViewAccessor(0,Bytes,MemoryMappedFileAccess.ReadWrite);
        view.Write(0,0x31414c55);view.Write(4,1);view.Write(8,Bytes);view.Write(12,Process.GetCurrentProcess().Id);
        for(int i=0;i<4;i++)view.Write(16+i*4,Convert.ToUInt32(token.Substring(i*8,8),16));
    }
    internal bool Locked(string key){return key.StartsWith("damage_surface_")||key=="shading"||(Convert.ToString(initial["damage_projection_mode"])=="Surface stamps" && key.StartsWith("damage_projection_"))||key=="damage_projection_mode"||key.StartsWith("damage_feather_")||key.StartsWith("damage_roughness_")||key.StartsWith("roughness_map_")||(key=="roughness"&&(bool)initial["roughness_map_enabled"]);}
    internal Dictionary<string,object> Constrain(Dictionary<string,object> values)
    {
        var result=new Dictionary<string,object>(values);
        foreach(string key in initial.Keys)if(Locked(key))result[key]=initial[key];
        return result;
    }
    internal static uint Hash(byte[] bytes){unchecked {uint h=2166136261;foreach(byte b in bytes)h=(h^b)*16777619;return h;}}
    internal void Publish(Dictionary<string,object> values)
    {
        var accepted=Constrain(values);model.Validate(accepted);
        string text=model.Json.Serialize(new Dictionary<string,object>{{"schema_version",1},{"values",accepted}});
        if(text==last)return;
        byte[] data=Encoding.UTF8.GetBytes(text);if(data.Length>Limit||revision>=0x3ffffffe)throw new InvalidDataException("Live appearance update limit.");
        int next=revision+1,offset=Header+(next%2)*Slot;
        view.Write(offset,next*2+1);Thread.MemoryBarrier();
        view.Write(offset+4,data.Length);view.Write(offset+8,Hash(data));view.WriteArray(offset+32,data,0,data.Length);
        Thread.MemoryBarrier();view.Write(offset,next*2);Thread.MemoryBarrier();view.Write(32,next);
        revision=next;last=text;
    }
    internal string Status(){
        int state=view.ReadInt32(40),ack=view.ReadInt32(36);
        if(state==2)return "Live update rejected; previous appearance retained.";
        if(state==3)return "Live connection closed; last appearance retained.";
        if(state==1&&ack>=revision)return "Live settings applied. Save to keep them; map generation and Shading require relaunch.";
        return state==1?"Applying live adjustment…":"Waiting for the UE renderer; settings are ready.";
    }
    internal int Revision {get{return revision;}}
    public void Dispose(){view.Write(48,1);Thread.MemoryBarrier();view.Dispose();map.Dispose();}
}
