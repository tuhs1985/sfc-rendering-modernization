// Prepared v2 selection stays separate from the live v1 switch and appearance profiles.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows.Forms;

internal sealed partial class AppearanceForm
{
    readonly ComboBox artworkChoice=new ComboBox {DropDownStyle=ComboBoxStyle.DropDownList,Width=200};
    readonly ComboBox libraryScope=new ComboBox {DropDownStyle=ComboBoxStyle.DropDownList,Width=185};
    readonly NumericUpDown layoutsPerShip=new NumericUpDown {Minimum=1,Maximum=4,Value=1,Width=52};
    readonly Button choosePack=new Button {Text="Browse pack…",AutoSize=true};
    readonly Button prepareLibrary=new Button {Text="Build && enable damage",AutoSize=true};
    readonly Button disableLibrary=new Button {Text="Disable library",AutoSize=true};
    readonly Button cancelLibrary=new Button {Text="Cancel",AutoSize=true,Enabled=false};
    readonly Label libraryState=new Label {AutoSize=true,MaximumSize=new Size(620,0)};
    string packFile,cancelFile,preparedProfile;
    int releaseIndex=-1, customIndex=-1;
    string ReleasePack {get{return Path.Combine(root,"art","damage","Progressive-01","pack.json");}}
    string LibraryFolder {get{return Path.Combine(root,"artifacts","ue-foundation","data","curved-layouts","v2-library");}}

    Control LibraryControls()
    {
        var panel=new TableLayoutPanel {Dock=DockStyle.Top,AutoSize=true,ColumnCount=1,Padding=new Padding(0,4,0,10)};
        panel.Controls.Add(new Label {Text="Damage library   •   Optional. Choose artwork and ships, then build using your saved profile.",
            AutoSize=true,MaximumSize=new Size(600,0),ForeColor=Color.DimGray});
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
        actions.Controls.AddRange(new Control[]{prepareLibrary,disableLibrary,cancelLibrary});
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
        prepareLibrary.Click+=delegate {Guard(delegate {RunLibrary(true);});};
        disableLibrary.Click+=delegate {Guard(delegate {RunLibrary(false);});};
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
        activeLayouts=0;
        libraryState.Text="No library active. Choose Surface stamps under Damage mapping to use prepared layouts.";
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
            libraryState.Text=String.Format("Active: {0} · {1} layout{2} per ship model · {3} total entries · {4} custom · {5} unsupported",
                doc["name"],count,count==1?"":"s",index["count"],doc["custom"],doc["unsupported"]);
            if(LayoutsPending)libraryState.Text+="\r\nPending: "+layoutsPerShip.Value+" per model. Rebuild the damage library to apply.";
        } catch(Exception) {libraryState.Text="Unreadable selection. Disable it or prepare again.";}
    }

    void LibraryAvailability(bool idle)
    {
        artworkChoice.Enabled=choosePack.Enabled=libraryScope.Enabled=layoutsPerShip.Enabled=prepareLibrary.Enabled=idle;
        disableLibrary.Enabled=idle && File.Exists(Path.Combine(LibraryFolder,"selected.json"));
    }

    ProcessStartInfo LibraryCommand(bool prepare)
    {
        string python=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
            @".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe");
        string file=Path.Combine(root,"tools","ue_wrapper","damage_selection.py");
        if(!File.Exists(file) || !File.Exists(python))throw new FileNotFoundException("Library preparation tools are missing.");
        string args="-B \""+file+"\" "+(prepare?"prepare":"disable");
        if(prepare) {
            if(current==null)throw new InvalidOperationException("Select a saved profile before preparing the library.");
            args+=" --profile \""+current+"\" --scope "+(libraryScope.SelectedIndex==1?"roster":"pair");
            args+=" --variants "+(int)layoutsPerShip.Value;
            if(artworkChoice.SelectedIndex>0)args+=" --pack \""+(artworkChoice.SelectedIndex==releaseIndex?ReleasePack:packFile)+"\"";
        }
        var info=new ProcessStartInfo(python,args) {WorkingDirectory=root,UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardOutput=true,RedirectStandardError=true,StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
        info.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
        info.EnvironmentVariables["PYTHONUNBUFFERED"]="1";
        return info;
    }

    // Called only by VerifyCurved in its disposable workspace.
    void VerifyLibrary(Action<bool,string> check,string profile)
    {
        string script=Path.Combine(root,"tools","ue_wrapper","damage_selection.py");
        string marker=Path.Combine(LibraryFolder,"selected.json");
        Directory.CreateDirectory(LibraryFolder);
        File.Delete(marker);
        current=profile;
        packFile=Path.Combine(root,"pack with spaces","pack.json");
        customIndex=artworkChoice.Items.Add("Test pack");
        artworkChoice.SelectedIndex=customIndex;
        layoutsPerShip.Value=2;
        string stub=@"import json,sys,time
from pathlib import Path
folder=Path(__file__).resolve().parents[2]/'artifacts/ue-foundation/data/curved-layouts/v2-library'
marker=folder/'selected.json'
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
if 'roster' in sys.argv:
    for i in range(150):
        if stop.exists():
            stop.unlink()
            print(json.dumps(dict(state='cancelled',reason='Cancelled')))
            sys.exit(2)
        time.sleep(.05)
    sys.exit(1)
doc=dict(state='selected',schema='sfc.ue.damage-selection.v2',name='Proof',variants=2,profile='proof.json',index=dict(count=2),custom=2,unsupported=0,stamps=3)
marker.write_text(json.dumps(doc))
print(json.dumps(doc))
";
        File.WriteAllText(script,stub);
        foreach(string step in new[]{"prepare","cancel","disable"}) {
            libraryScope.SelectedIndex=step=="cancel"?1:0;
            (step=="disable"?disableLibrary:prepareLibrary).PerformClick();
            check(curvedBusy && !launch.Enabled && !prepareCurved.Enabled,"library exclusive "+step);
            var timer=Stopwatch.StartNew();
            while(curvedBusy && timer.ElapsedMilliseconds<12000) {
                Application.DoEvents();
                if(step=="cancel" && cancelLibrary.Enabled)cancelLibrary.PerformClick();
                System.Threading.Thread.Sleep(10);
            }
            check(!curvedBusy && launch.Enabled && prepareLibrary.Enabled,"library unlocked "+step);
            check(disableLibrary.Enabled==(step!="disable"),"library active "+step+" "+status.Text);
            if(step=="cancel")check(status.Text.Contains("Cancelled"),"library cancel");
            if(step=="prepare") {
                check(libraryState.Text.Contains("2 layouts per ship model") && !LayoutsPending && status.Text.Contains("3 custom"),"library display");
                layoutsPerShip.Value=3;
                check(LayoutsPending && libraryState.Text.Contains("Pending: 3"),"pending count");
                layoutsPerShip.Value=2;
                check(!LayoutsPending,"restored count");
            }
        }
        current=null;
    }

    void RunLibrary(bool prepare)
    {
        if(curvedBusy || child!=null || live!=null)return;
        if(prepare && dirty && MessageBox.Show(this,"Use the saved profile and leave unsaved edits untouched?",
            Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes)return;
        var command=LibraryCommand(prepare);
        curvedBusy=true;
        launch.Enabled=false;
        UpdateCurved();
        status.Text=prepare?"Preparing damage library…":"Disabling damage library…";
        System.Threading.ThreadPool.QueueUserWorkItem(delegate {
            var json=new JavaScriptSerializer();
            string result="No selection confirmation.",reason="",errors="";
            try {
                using(var process=new Process {StartInfo=command}) {
                    process.ErrorDataReceived+=delegate(object sender,DataReceivedEventArgs e){if(e.Data!=null)errors=e.Data;};
                    process.Start();
                    process.BeginErrorReadLine();
                    string line;
                    while((line=process.StandardOutput.ReadLine())!=null) {
                        var row=json.Deserialize<Dictionary<string,object>>(line);
                        string state=(string)row["state"];
                        if(state=="start") {
                            string stop=(string)row["cancel"];
                            if(String.Equals(Path.GetDirectoryName(stop),LibraryFolder,StringComparison.OrdinalIgnoreCase)
                                && System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(stop),"^cancel-[0-9a-f]{32}$"))
                                BeginInvoke((Action)delegate {if(cancelFile==null){cancelFile=stop;cancelLibrary.Enabled=true;}});
                        }
                        if(state=="unsupported")reason=" "+row["path"]+": "+row["reason"];
                        if(state=="selected")result="Library ready. "+row["stamps"]+" custom stamps. "+row["unsupported"]+" unsupported."+reason;
                        else if(state=="disabled")result="Library disabled. Saved profiles and gameplay unchanged.";
                        else if(state=="failed" || state=="cancelled")result="Selection unchanged. "+row["reason"];
                        else if(row.ContainsKey("path")) {
                            string message=(row.ContainsKey("completed")?row["completed"]+" / "+row["total"]+"   ":"")+
                                state+"   "+row["path"]+(state=="unsupported"?reason:"");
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
                UpdateCurved();
                status.Text=result;
            });
        });
    }
}
