// Navigation and build review. Only Save / Save As may write a named profile.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Windows.Forms;

internal sealed partial class AppearanceForm
{
    readonly TabControl player=new TabControl {Dock=DockStyle.Fill,AccessibleName="Launcher pages",Padding=new Point(18,6)};
    readonly Label readiness=Caption(""), gameLocation=Caption(""), activeSelection=Caption(""), activeProfile=Caption(""), activeMods=Caption("");
    readonly Label phaseText=Caption(""), modSummary=Caption(""), buildHint=Caption("");
    readonly ProgressBar phaseProgress=new ProgressBar {Dock=DockStyle.Top,Height=10,Visible=false,AccessibleName="Current phase"};
    readonly TextBox results=new TextBox {Name="BuildResults",Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,
        Dock=DockStyle.Top,Height=130,AccessibleName="Preparation results",Visible=false};
    static Label Caption(string text)
    {
        return new Label {Text=text,AutoSize=true,UseMnemonic=false,MaximumSize=new Size(680,0),Margin=new Padding(4,4,4,6)};
    }
    Label Heading(string text)
    {
        var label=Caption(text);
        label.Font=new Font(Font.FontFamily,Font.Size+4,FontStyle.Bold);label.ForeColor=Ink;
        label.Margin=new Padding(3,6,3,8);
        return label;
    }
    TableLayoutPanel PlayerPage(string name)
    {
        var page=new TabPage(name) {UseVisualStyleBackColor=true};
        var scroll=new Panel {Dock=DockStyle.Fill,AutoScroll=true,Padding=new Padding(18,10,18,16)};
        var stack=new TableLayoutPanel {Dock=DockStyle.Top,ColumnCount=1,AutoSize=true};
        stack.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        scroll.Controls.Add(stack);
        page.Controls.Add(scroll);
        player.TabPages.Add(page);
        return stack;
    }
    static Color Ink {get{return HighContrast?SystemColors.ControlText:Color.FromArgb(9,67,84);}}
    static Color Bar {get{return HighContrast?SystemColors.Control:Color.FromArgb(5,28,42);}}
    static Color Accent {get{return HighContrast?SystemColors.ControlText:Color.FromArgb(138,209,222);}}
    void SessionRow(TableLayoutPanel table,string label,Label value,string action,int page)
    {
        int row=table.RowCount++;
        table.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        var title=Caption(label);
        title.Font=new Font(Font,FontStyle.Bold);title.ForeColor=Ink;
        value.Dock=DockStyle.Fill;
        value.TextAlign=ContentAlignment.MiddleLeft;
        title.Anchor=AnchorStyles.Left;
        value.Margin=title.Margin=new Padding(10,12,10,12);
        var button=new Button {Text=action,AutoSize=true,Width=123,Anchor=AnchorStyles.Right,Margin=new Padding(10,8,10,8)};
        button.Click+=delegate {player.SelectedIndex=page;};
        table.Controls.Add(title,0,row);table.Controls.Add(value,1,row);table.Controls.Add(button,2,row);
    }
    void PlayerControls(FlowLayoutPanel resets)
    {
        var play=PlayerPage("Play");
        play.Controls.Add(Heading("Starfleet Command   /   Orion Pirates"));
        play.Controls.Add(readiness);
        gameLocation.ForeColor=HelpColour;
        play.Controls.Add(gameLocation);
#if PLAYER
        var checks=new FlowLayoutPanel {Dock=DockStyle.Top,AutoSize=true};
        AddButton(checks,"Check files",delegate {Guard(delegate {RunLibrary("check");});});
        AddButton(checks,"Restore game graphics",delegate {Guard(delegate {RunLibrary("restore");});});
        play.Controls.Add(checks);
        Shown+=delegate {Guard(delegate {RunLibrary("check");});};
#endif
        var details=new TableLayoutPanel {Dock=DockStyle.Top,AutoSize=true,ColumnCount=3,
            Margin=new Padding(2,18,4,18),BackColor=SystemColors.Window,ForeColor=SystemColors.WindowText};
        details.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        details.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        details.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        SessionRow(details,"Profile",activeProfile,"Adjust",3);
        SessionRow(details,"Enhancements",activeSelection,"Manage",1);
        SessionRow(details,"Material mods",activeMods,"Choose mods",2);
        play.Controls.Add(details);
        play.Controls.Add(Heading("While you play"));
        play.Controls.Add(Caption("No time limit. Recording is off. Keep this window open to tune lighting, materials and image settings in Advanced."));
        play.Controls.Add(Caption("Launch uses the current controls. Save only when you want to keep your changes."));
        var build=PlayerPage("Enhancements");
        build.Controls.Add(Heading("Prepare your ships"));
        build.Controls.Add(buildHint);
        build.Controls.Add(LibraryControls());
        build.Controls.Add(phaseText);build.Controls.Add(phaseProgress);build.Controls.Add(results);
        var mods=PlayerPage("Mods");
        ModControls(mods);
        var advanced=new TabPage("Advanced");
        advanced.Controls.Add(tabs);
        player.TabPages.Add(advanced);
        resets.Visible=false;
        player.SelectedIndexChanged+=delegate {
            resets.Visible=player.SelectedIndex==3;
            if(player.SelectedIndex==0)UpdatePlay();
            if(player.SelectedIndex==1)BuildHint();
        };
        player.SelectedIndex=0;
        ReloadMods(activeOrder);
        UpdatePlay();
    }
    protected override bool ProcessCmdKey(ref Message msg,Keys keyData)
    {
        if((keyData&Keys.Modifiers)==Keys.Control && (keyData&Keys.KeyCode)>=Keys.D1 && (keyData&Keys.KeyCode)<=Keys.D4) {
            player.SelectedIndex=(int)(keyData&Keys.KeyCode)-(int)Keys.D1;
            player.Focus();
            return true;
        }
        return base.ProcessCmdKey(ref msg,keyData);
    }
#if PLAYER
    string Wrapper {get{return root;}}
    string GameFolder {get{return Path.GetDirectoryName(root);}}
#else
    string Wrapper {get{return Path.Combine(root,"artifacts","ue-foundation");}}
    string GameFolder {get{return Path.GetFullPath(Path.Combine(root,"..","SFC-Remix-Return-Test"));}}
#endif
    void BuildHint()
    {
        buildHint.Text=current==null || !File.Exists(current)?"Choose a saved profile or use Save As before building. You can estimate space now.":
            "Build uses "+Path.GetFileName(current)+(dirty?" as saved. Unsaved changes stay in this window.":".")+
            "   "+(WantedMods().Length==0?"No material mods selected.":"Mods in order: "+String.Join(" → ",WantedMods())+".");
    }
    void UpdatePlay()
    {
        string game=GameFolder;
#if !PLAYER
        var missing=new List<string>();
        if(!File.Exists(Path.Combine(game,"StarFleetOP.exe")))missing.Add("StarFleetOP.exe in the game copy");
        if(!File.Exists(Path.Combine(Wrapper,"Shipping","package","Windows","SFCUEWrapper.exe")))missing.Add("the UE renderer");
        if(!File.Exists(Path.Combine(root,"tools","ue_wrapper","start_cohort_replacement_session.cmd")))missing.Add("the session launcher");
        readiness.Text=missing.Count==0?"Game and renderer found. Launch checks the selected files and graphics setup.":
            "Missing "+String.Join(" and ",missing)+". Restore the missing files before launch.";
#endif
        gameLocation.Text=game;
        activeProfile.Text=(current==null?"Defaults":Path.GetFileName(current))+(dirty?"   (unsaved changes)":"");
        activeSelection.Text=libraryState.Text;
        activeMods.Text=(activeOrder.Length==0?"None":String.Join(" → ",activeOrder))+
            (activeOrder.SequenceEqual(WantedMods())?"":"\r\nThere are pending mod changes. Build enhancements to apply them.");
        BuildHint();
    }
    static string ProgressText(Dictionary<string,object> row)
    {
        if(!row.ContainsKey("phase_remaining"))return "";
        return row["phase"]+"   "+row["phase_completed"]+" completed, "+row["phase_remaining"]+" remaining.";
    }
    static string Totals(Dictionary<string,object> row)
    {
        if(!row.ContainsKey("built"))return "";
        var text=row["built"]+" built, "+row["reused"]+" reused.";
        if(row.ContainsKey("layouts_built"))text+="   Layouts "+row["layouts_built"]+" built, "+row["layouts_reused"]+" reused."+
            "   Artwork "+row["art_built"]+" built, "+row["art_reused"]+" reused.";
        return text;
    }
    void ShowProgress(Dictionary<string,object> row)
    {
        string state=(string)row["state"];
        if(row.ContainsKey("phase_remaining")){
            int completed=Convert.ToInt32(row["phase_completed"]),remaining=Convert.ToInt32(row["phase_remaining"]);
            phaseText.Text=ProgressText(row);
            phaseProgress.Maximum=Math.Max(1,completed+remaining);
            phaseProgress.Value=completed;phaseProgress.Visible=true;
        }
        string path=row.ContainsKey("path")?(string)row["path"]+"   ":"";
        string detail=null;
        if(state=="model-ready")detail=row["model_built"]+" built, "+row["model_reused"]+" reused.   Model "+row["model"]+", breakup "+row["breakup"];
        else if(state=="breakup-fallback")detail="Breakup uses original files."+(row.ContainsKey("reason")?" "+row["reason"]:"");
        else if(state=="cards")detail="Artwork "+(Convert.ToInt32(row["variant"])+1)+"   "+row["result"];
        else if(state=="unsupported" || state=="warning" || state=="failed")detail=Convert.ToString(row["reason"]);
        else if(state=="selected" || state=="cancelled")detail=Totals(row);
        else if(state=="estimate")detail=row["models"]+" models. Estimated full build "+SizeText(row["estimate_bytes"])+". Free space "+SizeText(row["free_bytes"])+".";
        if(!String.IsNullOrEmpty(detail)){
            results.Visible=true;
            results.AppendText(path+detail+Environment.NewLine);
        }
    }

#if !PLAYER
    internal void VerifyScale(Action<bool,string> check,float factor)
    {
        ShowInTaskbar=false;Opacity=0;
        Show();Application.DoEvents();
        if(SimulateHighContrast){
            check(launch.ForeColor==SystemColors.HighlightText && launch.BackColor==SystemColors.Highlight,"high contrast launch button");
            check(profiles.Parent.BackColor==SystemColors.Control &&
                profiles.Parent.Controls.OfType<Label>().All(label=>label.ForeColor==SystemColors.ControlText),"high contrast profile bar");
            check(HelpColour==SystemColors.ControlText && Ink==SystemColors.ControlText,"high contrast text");
        }
        Scale(new SizeF(factor,factor));
        Size=new Size((int)(850*factor),(int)(560*factor));
        PerformLayout();Application.DoEvents();
        var msg=Message.Create(Handle,0,IntPtr.Zero,IntPtr.Zero);
        for(int i=0;i<4;i++){
            ProcessCmdKey(ref msg,Keys.Control|(Keys)((int)Keys.D1+i));
            Application.DoEvents();
            check(player.SelectedIndex==i && player.Focused,"page focus at "+factor+" / "+i);
            check(launch.Visible && ClientRectangle.Contains(RectangleToClient(launch.RectangleToScreen(launch.ClientRectangle))),"launch fits "+factor);
            check(profiles.Parent.ClientRectangle.Contains(profiles.Bounds),"profile fits "+factor);
        }
        foreach(string section in sectionPages.Keys){
            SelectSection(section);Application.DoEvents();
            var scroll=(Panel)sectionPages[section].Controls[0];
            foreach(var f in model.Fields.Where(f=>f.section==section)){
                var row=rows[f.key];
                var control=inputs[f.key];
                check(row.ClientSize.Width<=scroll.ClientSize.Width && control.Right<=row.ClientSize.Width && control.Left>=0,
                    "control fits "+f.key+" at "+factor+" right "+control.Right+" row "+row.ClientSize.Width+" viewport "+scroll.ClientSize.Width);
                check(!control.Enabled || control.CanSelect,"can focus "+f.key+" at "+factor);
            }
        }
        Hide();
    }

    // Invoked only for the disposable root created by --self-test.
    void VerifyPlayer(Action<bool,string> check,string profile,string marker)
    {
        string saved=File.ReadAllText(profile);
        var m=Message.Create(Handle,0,IntPtr.Zero,IntPtr.Zero);
        for(int i=0;i<4;i++){
            check(ProcessCmdKey(ref m,Keys.Control|(Keys)((int)Keys.D1+i)) && player.SelectedIndex==i,"keyboard page "+i);
            Application.DoEvents();
        }
        check(readiness.Text.Contains("Missing") && activeSelection.Text.Contains("No enhancements"),"new install reports missing inputs");
        check(!prepareLibrary.Enabled && estimateLibrary.Enabled,"first run explains profile before preparation");
        current=profile;UpdateCurved();
        var values=model.Load(profile);
        values["roughness"]=0.47m;
        SetValues(values);dirty=true;
        using(var snapshot=Snapshot())
            check(Convert.ToDecimal(model.Load(snapshot.Path)["roughness"])==0.47m && File.ReadAllText(profile)==saved,"launch captures unsaved edits");
        var ids=new[]{"spray","paint",new string('x',64)};
        foreach(string id in ids){
            var folder=Directory.CreateDirectory(Path.Combine(Wrapper,"mods",id)).FullName;
            File.WriteAllText(Path.Combine(folder,"mod.json"),id==ids[2]?"{}":
                model.Json.Serialize(new {schema="sfc.ue.material-mod.v1",version="1",overrides=new[]{new {kind="image",target="assets/models/fca/rim.bmp"}}}));
        }
        player.SelectedIndex=2;
        ReloadMods(new[]{"paint","spray"});
        Application.DoEvents();
        check(conflicts.Text.Contains("spray overrides paint") && conflicts.Text.Contains("unreadable"),"declared mod conflicts and invalid input");
        modsList.SelectedIndex=1;
        modActions.Controls.OfType<Button>().Single(b=>b.Text=="Move up").PerformClick();
        check(conflicts.Text.Contains("paint overrides spray")
            && LibraryCommand("prepare").Arguments.Contains(" --mod spray --mod paint "),"changed precedence reaches worker");
        modActions.Controls.OfType<Button>().Single(b=>b.Text=="Refresh").PerformClick();
        check(WantedMods().SequenceEqual(new[]{"spray","paint"}),"refresh keeps pending order");
        modActions.Controls.OfType<Button>().Single(b=>b.Text=="No mods").PerformClick();
        check(!LibraryCommand("prepare").Arguments.Contains("--mod"),"no mods can be selected");
        File.WriteAllText(marker,"{}");ReadLibrary();UpdateCurved();
        check(libraryState.Text.Contains("Unreadable") && disableLibrary.Enabled,"bad selection has a recovery action");
        File.Delete(marker);ReadLibrary();
        player.SelectedIndex=0;
        check(dirty && Convert.ToDecimal(Values()["roughness"])==0.47m && File.ReadAllText(profile)==saved,"all pages preserve unsaved edits and saved profile");
        var attr=File.GetAttributes(profile);
        try {
            File.SetAttributes(profile,attr|FileAttributes.ReadOnly);
            bool denied=false;
            try {model.Save(profile,values);}catch(UnauthorizedAccessException){denied=true;}catch(IOException){denied=true;}
            check(denied && File.ReadAllText(profile)==saved && Directory.GetFiles(profileDir,"*.tmp").Length==0,"read-only profile cannot be overwritten");
        } finally {File.SetAttributes(profile,attr);}
        SetValues(model.Load(profile));current=null;dirty=false;
    }
#endif
}
