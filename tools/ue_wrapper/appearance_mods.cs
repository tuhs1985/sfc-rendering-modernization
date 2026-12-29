// The UI previews declared targets. The shared worker verifies file and source hashes.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Windows.Forms;

internal sealed partial class AppearanceForm
{
    readonly CheckedListBox modsList=new CheckedListBox {AccessibleName="Mod priority, last checked mod wins",
        Height=145,Dock=DockStyle.Top,HorizontalScrollbar=true,IntegralHeight=false};
    readonly FlowLayoutPanel modActions=new FlowLayoutPanel {Dock=DockStyle.Top,AutoSize=true};
    readonly TextBox conflicts=new TextBox {AccessibleName="Declared overrides",ReadOnly=true,Multiline=true,Dock=DockStyle.Top,
        ScrollBars=ScrollBars.Vertical,Height=90};
    readonly Dictionary<string,string[]> modTargets=new Dictionary<string,string[]>();
    string[] activeOrder=new string[0];
    bool loadingMods;
    static bool ModID(string id)
    {
        return Regex.IsMatch(id,@"\A[a-z0-9][a-z0-9._-]{0,63}\z") && !id.EndsWith(".") &&
            !Regex.IsMatch(id,@"^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)");
    }
    string[] WantedMods() {return modsList.CheckedItems.Cast<string>().ToArray();}
    void ModControls(TableLayoutPanel page)
    {
        page.Controls.Add(Heading("Material mods"));
        page.Controls.Add(Caption("Check a name or press Space. For matching files the last valid mod wins. Choose Build enhancements to apply changes."));
        page.Controls.Add(Caption("Folder   ·   "+Path.Combine(Wrapper,"mods")));
        page.Controls.Add(modsList);
        AddButton(modActions,"Move up",delegate {MoveMod(-1);});
        AddButton(modActions,"Move down",delegate {MoveMod(1);});
        AddButton(modActions,"Refresh",delegate {ReloadMods(WantedMods());});
        AddButton(modActions,"No mods",delegate {
            loadingMods=true;
            for(int i=0;i<modsList.Items.Count;i++)modsList.SetItemChecked(i,false);
            loadingMods=false;
            ReviewMods();
        });
        AddButton(modActions,"Review build",delegate {player.SelectedIndex=1;});
        page.Controls.Add(modActions);
        page.Controls.Add(modSummary);
        page.Controls.Add(conflicts);
        modsList.ItemCheck+=delegate {if(!loadingMods && IsHandleCreated)BeginInvoke((Action)ReviewMods);};
    }
    static bool Redirected(string path)
    {
        return (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0;
    }
    string[] DeclaredTargets(string folder)
    {
        string path=Path.Combine(folder,"mod.json");
        try {
            if(Redirected(folder) || Redirected(path) || new FileInfo(path).Length>1024*1024)return null;
            var doc=model.Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(path));
            if((string)doc["schema"]!="sfc.ue.material-mod.v1" || String.IsNullOrEmpty((string)doc["version"])
                || ((string)doc["version"]).Length>128)return null;
            var items=(System.Collections.IList)doc["overrides"];
            var targets=new HashSet<string>();
            foreach(Dictionary<string,object> item in items){
                string kind=(string)item["kind"];
                string name=((string)item["target"]).Replace('\\','/').ToLowerInvariant();
                if((kind!="image" && kind!="roughness") || !name.StartsWith("assets/models/",StringComparison.Ordinal)
                    || name.Any(Char.IsControl) || !targets.Add(kind+"   "+name))return null;
            }
            return targets.OrderBy(x=>x).ToArray();
        } catch(Exception) {return null;}
    }
    void ReloadMods(string[] selected)
    {
        var folder=Path.Combine(Wrapper,"mods");
        modTargets.Clear();
        string error="";
        try {
            if(Directory.Exists(folder)){
                if(Redirected(folder))throw new InvalidDataException("The mods folder is redirected.");
                foreach(string path in Directory.EnumerateDirectories(folder)){
                    string id=Path.GetFileName(path).ToLowerInvariant();
                    if(ModID(id))modTargets[id]=DeclaredTargets(path);
                }
            }
        } catch(IOException e) {error=e.Message;}
        catch(UnauthorizedAccessException e) {error=e.Message;}
        catch(InvalidDataException e) {error=e.Message;}
        loadingMods=true;
        modsList.BeginUpdate();
        try {
            modsList.Items.Clear();
            foreach(string id in selected.Concat(modTargets.Keys.OrderBy(x=>x)).Distinct())
                modsList.Items.Add(id,selected.Contains(id));
        } finally {modsList.EndUpdate();loadingMods=false;}
        ReviewMods();
        if(error.Length!=0)modSummary.Text+="   "+error;
    }
    void MoveMod(int delta)
    {
        int i=modsList.SelectedIndex, j=i+delta;
        if(i<0 || j<0 || j>=modsList.Items.Count)return;
        var name=modsList.Items[i];
        bool enabled=modsList.GetItemChecked(i);
        loadingMods=true;
        modsList.Items.RemoveAt(i);
        modsList.Items.Insert(j,name);
        modsList.SetItemChecked(j,enabled);
        modsList.SelectedIndex=j;
        loadingMods=false;
        ReviewMods();
    }
    void ReviewMods()
    {
        var pending=WantedMods();
        var winners=new Dictionary<string,string>();
        var notes=new List<string>();
        foreach(string id in modsList.Items){
            string[] targets;
            if(!modTargets.TryGetValue(id,out targets) || targets==null){
                notes.Add(id+"   Missing or unreadable mod.json. Check the files before building.");
                continue;
            }
            if(!pending.Contains(id))continue;
            foreach(var target in targets){
                string previous;
                if(winners.TryGetValue(target,out previous))notes.Add(target+"   "+id+" overrides "+previous);
                winners[target]=id;
            }
        }
        modSummary.Text=modsList.Items.Count==0?"No mods found. Each mod needs its own folder with mod.json.":
            pending.Length+" selected   ·   "+winners.Count+" declared files   ·   "+
            (activeOrder.SequenceEqual(pending)?"Current selection":"Build required");
        conflicts.Text=notes.Count==0?"No declared conflicts. Building verifies the files against your installation.":String.Join("\r\n",notes);
        BuildHint();
    }
}
