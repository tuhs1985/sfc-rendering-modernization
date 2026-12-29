// Prepared v2 selection stays separate from the live v1 switch and appearance profiles.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows.Forms;

internal sealed partial class AppearanceForm
{
    readonly ComboBox artworkChoice=new ComboBox {DropDownStyle=ComboBoxStyle.DropDownList,Width=200};
    readonly ComboBox libraryScope=new ComboBox {DropDownStyle=ComboBoxStyle.DropDownList,Width=185};
    readonly NumericUpDown layoutsPerShip=new NumericUpDown {Minimum=1,Maximum=4,Value=1,Width=52};
    readonly Button choosePack=new Button {Text="Browse pack…",AutoSize=true};
    readonly Button prepareLibrary=new Button {Text="Build enhancements",AutoSize=true};
    readonly Button estimateLibrary=new Button {Text="Estimate size",AutoSize=true};
    readonly Button rollbackLibrary=new Button {Text="Restore previous",AutoSize=true,Enabled=false};
    readonly Button disableLibrary=new Button {Text="Disable",AutoSize=true};
    bool canRestore;
    readonly Button cancelLibrary=new Button {Text="Cancel",AutoSize=true,Enabled=false};
    readonly Label libraryState=new Label {AutoSize=true,MaximumSize=new Size(620,0)};
    string packFile,cancelFile,preparedProfile;
    int releaseIndex=-1, customIndex=-1;
    string ReleasePack {get{return Path.Combine(root,"art","damage","Progressive-01","pack.json");}}
    string LibraryFolder {get{return Path.Combine(Wrapper,"data","curved-layouts","v2-library");}}

    Control LibraryControls()
    {
        var panel=new TableLayoutPanel {Dock=DockStyle.Top,AutoSize=true,ColumnCount=1,Padding=new Padding(0,4,0,10)};
        panel.Controls.Add(new Label {Text="Prepare ships, textures, damage and breakup before play. You can also play without building.",
            AutoSize=true,MaximumSize=new Size(600,0),ForeColor=HelpColour});
        artworkChoice.Items.Add("Original SFC");
        if(File.Exists(ReleasePack))releaseIndex=artworkChoice.Items.Add("Progressive 01 (12 stamps)");
        artworkChoice.SelectedIndex=0;
        libraryScope.Items.AddRange(new object[]{"FCA + Lyran PF","Entire roster (slow)"});
        libraryScope.SelectedIndex=0;
        var choices=new FlowLayoutPanel {AutoSize=true,Dock=DockStyle.Top};
        choices.Controls.AddRange(new Control[]{new Label {Text="Artwork",AutoSize=true,Margin=new Padding(3,6,4,0)},artworkChoice,choosePack,
            new Label {Text="Ships",AutoSize=true,Margin=new Padding(12,6,4,0)},libraryScope});
        artworkChoice.AccessibleName="Damage artwork"; libraryScope.AccessibleName="Ships to prepare";
        layoutsPerShip.AccessibleName="Layouts per ship model";
        var actions=new FlowLayoutPanel {AutoSize=true,Dock=DockStyle.Top};
        actions.Controls.AddRange(new Control[]{prepareLibrary,estimateLibrary,cancelLibrary,rollbackLibrary,disableLibrary});
        panel.Controls.Add(choices);
        var variants=new FlowLayoutPanel {AutoSize=true,Dock=DockStyle.Top};
        variants.Controls.AddRange(new Control[]{new Label {Text="Requested layouts per ship model",AutoSize=true,Margin=new Padding(3,5,4,0)},layoutsPerShip,
            new Label {Text="More layouts take longer to prepare and use more disk space.",AutoSize=true,Margin=new Padding(6,5,0,0)}});
        panel.Controls.Add(variants);
        panel.Controls.Add(actions);
        panel.Controls.Add(libraryState);
        choosePack.Click+=delegate {
            using(var dlg=new OpenFileDialog {Filter="Damage pack (pack.json)|pack.json|JSON manifest|*.json",RestoreDirectory=true}) {
                if(dlg.ShowDialog(this)!=DialogResult.OK)return;
                packFile=dlg.FileName;
                if(customIndex>=0)artworkChoice.Items.RemoveAt(customIndex);
                customIndex=artworkChoice.Items.Add(Path.GetFileName(Path.GetDirectoryName(packFile))+" / "+Path.GetFileName(packFile));
                artworkChoice.SelectedIndex=customIndex;
            }
        };
        prepareLibrary.Click+=delegate {Guard(delegate {RunLibrary("prepare");});};
        estimateLibrary.Click+=delegate {Guard(delegate {RunLibrary("estimate");});};
        rollbackLibrary.Click+=delegate {Guard(delegate {RunLibrary("rollback");});};
        disableLibrary.Click+=delegate {Guard(delegate {RunLibrary("disable");});};
        cancelLibrary.Click+=delegate {Guard(delegate {
            if(cancelFile==null)return;
            using(File.Open(cancelFile,FileMode.CreateNew,FileAccess.Write)){}
            cancelLibrary.Enabled=false;
            status.Text="Cancelling after the current step…";
        });};
        ReadLibrary(true);
        layoutsPerShip.ValueChanged+=delegate {ReadLibrary();};
        return panel;
    }

    int activeLayouts;
    bool LayoutsPending {get{return activeLayouts>0 && layoutsPerShip.Value!=activeLayouts;}}

    void ReadLibrary(bool startup=false)
    {
        string path=Path.Combine(LibraryFolder,"selected.json");
        activeLayouts=0; canRestore=false;activeOrder=new string[0];
        libraryState.Text="No enhancements selected. Ships will be prepared as needed.";
        if(!File.Exists(path))return;
        try {
            if(new FileInfo(path).Length>65536)throw new InvalidDataException();
            var doc=model.Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(path));
            if((string)doc["schema"]!="sfc.ue.damage-selection.v2")throw new InvalidDataException();
            var index=(Dictionary<string,object>)doc["index"];
            int count=doc.ContainsKey("variants")?(int)doc["variants"]:1;
            if(count<1 || count>4)throw new InvalidDataException();
            if(startup) {
                if(releaseIndex>=0 && (string)doc["name"]=="Progressive-01")artworkChoice.SelectedIndex=releaseIndex;
                if(doc.ContainsKey("scope") && (string)doc["scope"]=="roster")libraryScope.SelectedIndex=1;
                layoutsPerShip.Value=count;
                preparedProfile=(string)doc["profile"];
            }
            activeLayouts=count;
            libraryState.UseMnemonic=false;
            var extra=doc.ContainsKey("enhancements")?doc["enhancements"] as Dictionary<string,object>:null;
            canRestore=extra!=null && extra.ContainsKey("previous") && extra["previous"]!=null;
            if(extra!=null && extra.ContainsKey("mods")){
                var order=((System.Collections.IList)extra["mods"]).Cast<string>().ToArray();
                if(order.Length>64 || order.Distinct().Count()!=order.Length || order.Any(id=>!ModID(id)))throw new InvalidDataException();
                activeOrder=order;
            }
            string scope=extra==null?"Damage only":extra["resources"]+" prepared resources";
            libraryState.Text=String.Format("{0}  ·  {1}  ·  {2} layout{3} per ship model  ·  {4} entries",
                scope,doc["name"],count,count==1?"":"s",index["count"]);
            if(LayoutsPending)libraryState.Text+="\r\nPending: "+layoutsPerShip.Value+" per model. Build enhancements to apply.";
        } catch(Exception) {libraryState.Text="Unreadable selection. Disable it or prepare again.";}
    }

    void LibraryAvailability(bool idle)
    {
        modsList.Enabled=modActions.Enabled=idle;
        artworkChoice.Enabled=choosePack.Enabled=libraryScope.Enabled=layoutsPerShip.Enabled=estimateLibrary.Enabled=idle;
        prepareLibrary.Enabled=idle && current!=null && File.Exists(current);
        rollbackLibrary.Enabled=idle && canRestore;
        disableLibrary.Enabled=idle && File.Exists(Path.Combine(LibraryFolder,"selected.json"));
    }

    ProcessStartInfo LibraryCommand(string action)
    {
#if PLAYER
        string args=action;
#else
        string python=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
            @".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe");
        string file=Path.Combine(root,"tools","ue_wrapper","prepare_enhancements.py");
        if(!File.Exists(file) || !File.Exists(python))throw new FileNotFoundException("Library preparation tools are missing.");
        string args="-B \""+file+"\" "+action;
#endif
        if(action=="prepare" || action=="estimate") {
            if(action=="prepare" && current==null)throw new InvalidOperationException("Select a saved profile before building enhancements.");
            if(current!=null)args+=" --profile \""+current+"\"";
            var order=WantedMods();
            if(order.Length>64 || order.Any(id=>!ModID(id)))throw new InvalidOperationException("Choose up to 64 valid material mods.");
            foreach(var id in order)args+=" --mod "+id;
            args+=" --scope "+(libraryScope.SelectedIndex==1?"roster":"pair");
            args+=" --variants "+(int)layoutsPerShip.Value;
            if(artworkChoice.SelectedIndex>0)args+=" --pack \""+(artworkChoice.SelectedIndex==releaseIndex?ReleasePack:packFile)+"\"";
        }
#if PLAYER
        return ProfileModel.InstalledCommand(root,args);
#else
        var info=new ProcessStartInfo(python,args) {WorkingDirectory=root,UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardOutput=true,RedirectStandardError=true,StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
        info.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
        info.EnvironmentVariables["PYTHONUNBUFFERED"]="1";
        return info;
#endif
    }

#if !PLAYER
    // Called only by VerifyCurved in its disposable workspace.
    void VerifyLibrary(Action<bool,string> check,string profile)
    {
        var main=Controls.OfType<TabControl>().Single();
        check(main.TabPages.Cast<TabPage>().Select(p=>p.Text).SequenceEqual(new[]{"Play","Enhancements","Mods","Advanced"}),"player navigation");
        check(launch.Text=="Launch SFC","launch without overwriting the selected profile");
        string script=Path.Combine(root,"tools","ue_wrapper","prepare_enhancements.py");
        string marker=Path.Combine(LibraryFolder,"selected.json");
        Directory.CreateDirectory(LibraryFolder);
        File.Delete(marker);
        current=profile;UpdateCurved();
        packFile=Path.Combine(root,"pack with spaces","pack.json");
        customIndex=artworkChoice.Items.Add("Test pack");
        artworkChoice.SelectedIndex=customIndex;
        layoutsPerShip.Value=2;
        string stub=@"import json,sys,time
from pathlib import Path
folder=Path(__file__).resolve().parents[2]/'artifacts/ue-foundation/data/curved-layouts/v2-library'
marker=folder/'selected.json'
if sys.argv[1]=='estimate':
    print(json.dumps(dict(state='estimate',models=2,estimate_bytes=100*1024*1024,free_bytes=200*1024*1024)))
    sys.exit()
if sys.argv[1]=='rollback':
    doc=json.loads(marker.read_bytes())
    doc['name']='Restored'
    doc.pop('enhancements')
    marker.write_text(json.dumps(doc))
    print(json.dumps(dict(state='restored')))
    sys.exit()
if sys.argv[1]=='disable':
    marker.unlink()
    print(json.dumps(dict(state='disabled')))
    sys.exit()
assert sys.argv[sys.argv.index('--variants')+1]=='2'
assert Path(sys.argv[sys.argv.index('--profile')+1]).is_file()
assert Path(sys.argv[sys.argv.index('--pack')+1]).parent.name=='pack with spaces'
stop=folder/('cancel-'+'a'*32)
stop.unlink(missing_ok=True)
print(json.dumps(dict(state='start',cancel=str(stop))),flush=True)
print(json.dumps(dict(state='model-ready',path='assets/models/fca/fca.mod',model='built',breakup='reused',model_built=12,model_reused=4,phase='Models',phase_completed=1,phase_remaining=1,completed=1,total=2,built=12,reused=4)),flush=True)
print(json.dumps(dict(state='cards',path='assets/models/fca/fca.mod',variant=0,result='reused',completed=1,total=4,phase='Artwork',phase_completed=1,phase_remaining=3)),flush=True)
if 'roster' in sys.argv:
    for i in range(150):
        if stop.exists():
            stop.unlink()
            print(json.dumps(dict(state='cancelled',reason='Cancelled',phase='Artwork',phase_completed=1,phase_remaining=3,reused=4,built=12,remaining=0,completed=2)))
            sys.exit(2)
        time.sleep(.05)
    sys.exit(1)
doc=dict(state='selected',schema='sfc.ue.damage-selection.v2',name='Proof',variants=2,profile='proof.json',index=dict(count=2),custom=2,unsupported=0,stamps=3)
doc.update(built=12,reused=4,bytes=1024,warnings=1,remaining=0,enhancements=dict(previous='a'*64,resources=16,mods=[]))
marker.write_text(json.dumps(doc))
print(json.dumps(doc))
";
        File.WriteAllText(script,stub);
        foreach(string step in new[]{"prepare","cancel","estimate","rollback","disable"}) {
            libraryScope.SelectedIndex=step=="cancel"?1:0;
            (step=="disable"?disableLibrary:step=="estimate"?estimateLibrary:step=="rollback"?rollbackLibrary:prepareLibrary).PerformClick();
            check(curvedBusy && !launch.Enabled && !prepareCurved.Enabled,"library exclusive "+step);
            var timer=Stopwatch.StartNew();
            while(curvedBusy && timer.ElapsedMilliseconds<12000) {
                Application.DoEvents();
                if(step=="cancel" && cancelLibrary.Enabled)cancelLibrary.PerformClick();
                System.Threading.Thread.Sleep(10);
            }
            check(!curvedBusy && launch.Enabled && prepareLibrary.Enabled,"library unlocked "+step);
            check(disableLibrary.Enabled==(step!="disable"),"library active "+step+" "+status.Text);
            if(step=="cancel")check(status.Text.Contains("Cancelled") && status.Text.Contains("3 remaining") && status.Text.Contains("4 reused"),"library cancel");
            if(step=="estimate")check(status.Text.Contains("100 MiB"),"estimate shows approximate disk use");
            if(step=="rollback")check(libraryState.Text.Contains("Restored") && !rollbackLibrary.Enabled,"restored prior selection");
            if(step=="prepare") {
                var results=(TextBox)Controls.Find("BuildResults",true).Single();
                check(results.Text.Contains("fca.mod") && results.Text.Contains("breakup reused") && results.Text.Contains("Artwork 1"),"per-asset results");
                check(status.Text.Contains("12 built") && status.Text.Contains("4 reused") && rollbackLibrary.Enabled,"real preparation totals");
                check(libraryState.Text.Contains("2 layouts per ship model") && !LayoutsPending && status.Text.Contains("3 custom"),"library display");
                layoutsPerShip.Value=3;
                check(LayoutsPending && libraryState.Text.Contains("Pending: 3"),"pending count");
                layoutsPerShip.Value=2;
                check(!LayoutsPending,"restored count");
            }
        }
        current=null;UpdateCurved();
        VerifyPlayer(check,profile,marker);
    }

#endif
    static string SizeText(object value)
    {
        double mib=Convert.ToDouble(value)/1048576;
        return mib>=1024?(mib/1024).ToString("0.0")+" GiB":mib.ToString("0.#")+" MiB";
    }

    void RunLibrary(string action)
    {
        if(curvedBusy || child!=null || live!=null)return;
        bool prepare=action=="prepare";
        if(prepare && dirty && MessageBox.Show(this,"Use the saved profile and leave unsaved edits untouched?",
            Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)return;
        var command=LibraryCommand(action);
        results.Clear();results.Visible=false;phaseProgress.Visible=false;phaseText.Text="";
        curvedBusy=true;
        launch.Enabled=false;
        UpdateCurved();
        status.Text=action=="check"?"Checking game and add-on files…":action=="restore"?"Checking for an interrupted session…":prepare?"Preparing enhancements…":action=="estimate"?"Checking disk space…":
            action=="rollback"?"Verifying the previous build…":"Disabling enhancements…";
        System.Threading.ThreadPool.QueueUserWorkItem(delegate {
            var json=new JavaScriptSerializer();
            string result="No selection confirmation.",reason="",errors="";
            bool changed=false;
            try {
                using(var process=new Process {StartInfo=command}) {
                    process.ErrorDataReceived+=delegate(object sender,DataReceivedEventArgs e){if(e.Data!=null)errors=e.Data;};
                    process.Start();
                    process.BeginErrorReadLine();
                    string line;
                    while((line=process.StandardOutput.ReadLine())!=null) {
                        var row=json.Deserialize<Dictionary<string,object>>(line);
                        string state=(string)row["state"];
                        BeginInvoke((Action)delegate {ShowProgress(row);});
                        if(state=="selected" || state=="restored" || state=="disabled")changed=true;
                        if(state=="start") {
                            string stop=(string)row["cancel"];
                            if(String.Equals(Path.GetDirectoryName(stop),LibraryFolder,StringComparison.OrdinalIgnoreCase)
                                && System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(stop),"^cancel-[0-9a-f]{32}$"))
                                BeginInvoke((Action)delegate {if(cancelFile==null){cancelFile=stop;cancelLibrary.Enabled=true;}});
                        }
                        if(state=="unsupported" || state=="warning" || state=="breakup-fallback")reason=row.ContainsKey("reason")?" "+row["reason"]:" Breakup uses original files.";
                        if(state=="estimate"){
                            string estimate=row["models"]+" models. Estimated full build "+SizeText(row["estimate_bytes"])+". Free space "+SizeText(row["free_bytes"])+".";
                            result=estimate;
                            BeginInvoke((Action)delegate {status.Text=estimate;});
                        }
                        if(state=="ready")result="Game and add-on checks passed. Ready to launch.";
                        else if(state=="restored" && action=="restore")result=row["session"]==null?"No interrupted session found.":"Game graphics restored.";
                        else if(state=="selected")result="Ready. "+row["built"]+" built, "+row["reused"]+" reused, "+SizeText(row["bytes"])+". "+
                            row["stamps"]+" custom stamps. "+row["warnings"]+" warnings. "+row["unsupported"]+" unsupported layouts."+reason;
                        else if(state=="restored")result="Previous build restored. Profile unchanged.";
                        else if(state=="disabled")result="Enhancements disabled. Prepared files and profiles are still available.";
                        else if(state=="failed" || state=="cancelled")result="Selection unchanged. "+row["reason"]+
                            " "+ProgressText(row)+" "+Totals(row);
                        else if(state=="verifying" || state=="damage") {
                            string phase=state=="verifying"?"Checking prepared files…":"Preparing damage layouts…";
                            BeginInvoke((Action)delegate {if(cancelLibrary.Enabled)status.Text=phase;});
                        }
                        else if(row.ContainsKey("path")) {
                            string message=(row.ContainsKey("completed") && row.ContainsKey("total")?row["completed"]+" / "+row["total"]+"   ":"")+
                                (state=="model-ready"?row["built"]+" built, "+row["reused"]+" reused":state)+"   "+row["path"]+(state=="unsupported"?reason:"");
                            BeginInvoke((Action)delegate {if(cancelLibrary.Enabled)status.Text=message;});
                        }
                    }
                    process.WaitForExit();
                    if(process.ExitCode!=0 && errors.Length>0)result+=" "+errors;
                }
            } catch(Exception error) {result="Library preparation failed. "+error.Message;}
            BeginInvoke((Action)delegate {
                cancelLibrary.Enabled=false;
                cancelFile=null;
                curvedBusy=false;
                launch.Enabled=true;
                ReadLibrary();
                if(changed)ReloadMods(activeOrder);
                UpdatePlay();UpdateCurved();
                if(action=="check" || action=="restore")readiness.Text=result;
                status.Text=result;
            });
        });
    }
}
