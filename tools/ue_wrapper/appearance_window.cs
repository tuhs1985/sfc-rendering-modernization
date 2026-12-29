// Metadata-driven live calibration UI. Optional preview reads a selected original BMP; never modifies it.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Security.Principal;
using System.Web.Script.Serialization;
using System.Windows.Forms;

// One range bar; native numeric fields provide exact/accessibility entry.
internal sealed class FeatherRangeBar : Control
{
    internal int Lower=0, Upper=500;
    bool upperActive;
    internal event EventHandler RangeChanged;
    internal FeatherRangeBar()
    {
        SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.Selectable,true);
        TabStop=true;AccessibleRole=AccessibleRole.Slider;
        AccessibleName="Damage feather start and stop";
        AccessibleDescription="Drag either handle. Space selects the other handle; arrow keys adjust it. Exact start and stop are also available in numeric fields.";
    }
    internal void SetRange(int lower,int upper){Lower=Math.Max(0,Math.Min(1000,lower));Upper=Math.Max(Lower,Math.Min(1000,upper));Invalidate();}
    internal void MoveThumb(bool upper,int value)
    {
        int before=upper?Upper:Lower;
        value=Math.Max(0,Math.Min(1000,value));
        if(upper)Upper=Math.Max(Lower,value);else Lower=Math.Min(Upper,value);
        if(before!=(upper?Upper:Lower)){Invalidate();if(RangeChanged!=null)RangeChanged(this,EventArgs.Empty);}
    }
    int X(int value){return 9+(int)Math.Round(Math.Max(1,Width-18)*value/1000.0);}
    int ValueAt(int x){return Math.Max(0,Math.Min(1000,(int)Math.Round((x-9)*1000.0/Math.Max(1,Width-18))));}
    protected override void OnPaint(PaintEventArgs e)
    {
        base.OnPaint(e);int y=Height/2;
        using(var rail=new SolidBrush(SystemColors.ControlDark))e.Graphics.FillRectangle(rail,9,y-2,Math.Max(1,Width-18),4);
        using(var fill=new SolidBrush(Enabled?SystemColors.Highlight:SystemColors.GrayText))e.Graphics.FillRectangle(fill,X(Lower),y-2,Math.Max(1,X(Upper)-X(Lower)),4);
        foreach(bool upper in new[]{false,true})
        {
            int x=X(upper?Upper:Lower),sign=upper?1:-1;
            Point[] points={new Point(x-6,y+sign*12),new Point(x+6,y+sign*12),new Point(x+6,y+sign*5),new Point(x,y-sign),new Point(x-6,y+sign*5)};
            using(var brush=new SolidBrush(Enabled?SystemColors.Highlight:SystemColors.GrayText))e.Graphics.FillPolygon(brush,points);
            using(var pen=new Pen(Focused&&upper==upperActive?SystemColors.ControlText:SystemColors.ControlDark))e.Graphics.DrawPolygon(pen,points);
        }
    }
    protected override void OnMouseDown(MouseEventArgs e)
    {
        base.OnMouseDown(e);if(e.Button!=MouseButtons.Left)return;Focus();
        int low=Math.Abs(e.X-X(Lower)),high=Math.Abs(e.X-X(Upper));
        upperActive=high<low || (high==low&&e.Y>=Height/2);Capture=true;MoveThumb(upperActive,ValueAt(e.X));
    }
    protected override void OnMouseMove(MouseEventArgs e){base.OnMouseMove(e);if(Capture)MoveThumb(upperActive,ValueAt(e.X));}
    protected override void OnMouseUp(MouseEventArgs e){base.OnMouseUp(e);if(e.Button==MouseButtons.Left)Capture=false;}
    protected override bool IsInputKey(Keys k){return new[]{Keys.Left,Keys.Right,Keys.Up,Keys.Down,Keys.Home,Keys.End}.Contains(k&Keys.KeyCode)||base.IsInputKey(k);}
    protected override void OnKeyDown(KeyEventArgs e)
    {
        base.OnKeyDown(e);int current=upperActive?Upper:Lower;
        if(e.KeyCode==Keys.Space){upperActive=!upperActive;Invalidate();}
        else if(e.KeyCode==Keys.Left||e.KeyCode==Keys.Down)MoveThumb(upperActive,current-10);
        else if(e.KeyCode==Keys.Right||e.KeyCode==Keys.Up)MoveThumb(upperActive,current+10);
        else if(e.KeyCode==Keys.Home)MoveThumb(upperActive,0);
        else if(e.KeyCode==Keys.End)MoveThumb(upperActive,1000);
        else return;
        e.Handled=true;e.SuppressKeyPress=true;
    }
    protected override void OnGotFocus(EventArgs e){base.OnGotFocus(e);Invalidate();}
    protected override void OnLostFocus(EventArgs e){base.OnLostFocus(e);Invalidate();}
    protected override void OnResize(EventArgs e){base.OnResize(e);Invalidate();}
}

internal sealed class Field
{
    public string key, section, page, label, type, help;
    public object initial;
    public bool optional;
    public decimal min, max, step;
    public string[] options;
    public Dictionary<string,object> optionLabels;
}

internal sealed class ProfileModel
{
    internal readonly List<Field> Fields = new List<Field>();
    internal string[] PageOrder;
    internal string Notes, Title;
    internal readonly JavaScriptSerializer Json = new JavaScriptSerializer { MaxJsonLength = 65536, RecursionLimit = 16 };
    internal static string ReadBounded(string path)
    {
        if (new FileInfo(path).Length > 65536) throw new InvalidDataException("JSON exceeds 64 KiB.");
        byte[] bytes=File.ReadAllBytes(path);
        if (bytes.Length > 65536) throw new InvalidDataException("JSON exceeds 64 KiB.");
        string text=new UTF8Encoding(false,true).GetString(bytes);
        return text.Length>0 && text[0]=='\uFEFF' ? text.Substring(1) : text;
    }
    internal ProfileModel(string metadata)
    {
        var doc = Json.Deserialize<Dictionary<string, object>>(ReadBounded(metadata));
        if (Convert.ToInt32(doc["schema_version"]) != 1) throw new InvalidDataException("Unsupported metadata version.");
        Title = (string)doc["title"]; Notes = (string)doc["notes"];
        foreach (Dictionary<string, object> raw in (IEnumerable)doc["fields"])
        {
            var f = new Field { key=(string)raw["key"], section=(string)raw["section"], label=(string)raw["label"], type=(string)raw["type"], help=(string)raw["help"], initial=raw["default"], optional=raw.ContainsKey("optional") && (bool)raw["optional"] };
            f.page=raw.ContainsKey("page")?(string)raw["page"]:f.section;
            if (Fields.Any(x => x.key == f.key)) throw new InvalidDataException("Duplicate metadata field.");
            if (f.type == "number") { f.min=Convert.ToDecimal(raw["min"]); f.max=Convert.ToDecimal(raw["max"]); f.step=Convert.ToDecimal(raw["step"]); }
            else if (f.type == "choice") {
                f.options=((IEnumerable)raw["options"]).Cast<string>().ToArray();
                if (raw.ContainsKey("option_labels")) f.optionLabels=(Dictionary<string,object>)raw["option_labels"];
            }
            else if (f.type != "bool") throw new InvalidDataException("Unknown field type: " + f.type);
            Fields.Add(f);
        }
        PageOrder=doc.ContainsKey("pages")?((IEnumerable)doc["pages"]).Cast<string>().ToArray():Fields.Select(f=>f.page).Distinct().ToArray();
        Validate(Defaults());
    }
    internal Dictionary<string, object> Defaults() { return Fields.ToDictionary(f => f.key, f => f.initial); }
    internal void Reset(Dictionary<string, object> values, string section)
    {
        foreach (var f in Fields.Where(f => section == null || f.section == section)) values[f.key]=f.initial;
    }
    internal void Validate(Dictionary<string, object> values)
    {
        if (values.Count != Fields.Count || Fields.Any(f => !values.ContainsKey(f.key))) throw new InvalidDataException("Profile must contain exactly all known fields.");
        foreach (var f in Fields)
        {
            object v=values[f.key];
            if (f.type == "bool") { if (!(v is bool)) throw new InvalidDataException(f.label + " requires true or false."); }
            else if (f.type == "choice") { if (!(v is string) || !f.options.Contains((string)v)) throw new InvalidDataException(f.label + " has an unknown option."); }
            else
            {
                if (!(v is decimal || v is double || v is int || v is long || v is float)) throw new InvalidDataException(f.label + " requires a number.");
                double n=Convert.ToDouble(v, CultureInfo.InvariantCulture);
                if (Double.IsNaN(n) || Double.IsInfinity(n) || n < (double)f.min || n > (double)f.max) throw new InvalidDataException(f.label + " is outside its allowed range.");
            }
        }
        for (int i=0; i<2; i++)
            if ((string)values["light"+i+"_type"] == "Spot" && Convert.ToDouble(values["light"+i+"_inner_cone"]) > Convert.ToDouble(values["light"+i+"_outer_cone"])) throw new InvalidDataException("Light " + (i+1) + ": inner cone must not exceed outer cone.");
        if(Convert.ToDecimal(values["damage_feather_start_percent"])>Convert.ToDecimal(values["damage_feather_percent"])) throw new InvalidDataException("Damage feather start must not exceed stop.");
        if((bool)values["roughness_map_enabled"] && Convert.ToDouble(values["roughness_map_black"])>=Convert.ToDouble(values["roughness_map_white"])) throw new InvalidDataException("Roughness map Black Level must be lower than White Level.");
        if((bool)values["emissive_enabled"] && Convert.ToDouble(values["emissive_black"])>=Convert.ToDouble(values["emissive_white"])) throw new InvalidDataException("Emissive Black Level must be lower than White Level.");
        if((string)values["gi_method"]=="Lumen" && (string)values["lumen_ray_lighting_mode"]!="Hit Lighting") throw new InvalidDataException("Lumen GI requires Ray Lighting Mode: Hit Lighting for runtime ships.");
    }
    internal Dictionary<string, object> Load(string path)
    {
        string text=ReadBounded(path);
        // Serializer otherwise accepts repeated members. Decode names before comparing.
        var names=new HashSet<string>(StringComparer.Ordinal);
        foreach (Match m in Regex.Matches(text, "\"(?:[^\"\\\\]|\\\\.)*\"\\s*:"))
        {
            string token=m.Value.Substring(0,m.Value.LastIndexOf(':')).Trim();
            if (!names.Add(Json.Deserialize<string>(token))) throw new InvalidDataException("Duplicate JSON member.");
        }
        var doc=Json.Deserialize<Dictionary<string, object>>(text);
        if (doc == null || doc.Count != 2 || !doc.ContainsKey("schema_version") || !doc.ContainsKey("values") || !(doc["schema_version"] is int) || (int)doc["schema_version"] != 1) throw new InvalidDataException("Expected profile schema_version 1 and values.");
        var values=doc["values"] as Dictionary<string, object>;
        if (values == null) throw new InvalidDataException("Profile values must be an object.");
        foreach(var f in Fields) if(f.optional && !values.ContainsKey(f.key)) values[f.key]=f.initial;
        Validate(values); return values;
    }
    internal void Save(string path, Dictionary<string, object> values)
    {
        Validate(values);
        string full=Path.GetFullPath(path), temp=Path.Combine(Path.GetDirectoryName(full),Guid.NewGuid().ToString("N")+".tmp");
        Directory.CreateDirectory(Path.GetDirectoryName(full));
        try
        {
            var doc=new Dictionary<string, object> { {"schema_version",1}, {"values",values} };
            byte[] bytes=new UTF8Encoding(false,true).GetBytes(Json.Serialize(doc));
            using (var stream=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)) { stream.Write(bytes,0,bytes.Length); stream.Flush(true); }
            Load(temp);
            if (File.Exists(full)) File.Replace(temp,full,null); else File.Move(temp,full);
        }
        finally { if (File.Exists(temp)) File.Delete(temp); }
    }
#if PLAYER
    internal static ProcessStartInfo InstalledCommand(string folder,string action,bool elevate=false,bool capture=true)
    {
        string python=Path.Combine(folder,"python","python.exe");
        string file=Path.Combine(folder,"code","src","launcher","ue_player.pyc");
        if(!File.Exists(python) || !File.Exists(file))throw new FileNotFoundException("Missing player files. Extract the complete SFCUE folder again.");
        var info=new ProcessStartInfo(python,"-I -B -X utf8 \""+file+"\" "+action){
            WorkingDirectory=folder,UseShellExecute=elevate,CreateNoWindow=true,
            RedirectStandardOutput=capture,RedirectStandardError=capture};
        if(elevate)info.Verb="runas";
        if(capture){info.StandardOutputEncoding=Encoding.UTF8;info.StandardErrorEncoding=Encoding.UTF8;}
        return info;
    }
    internal static ProcessStartInfo LaunchInfo(string root,string profile,bool elevate=false,string liveChannel=null)
    {
        if(liveChannel!=null && !Regex.IsMatch(liveChannel,@"\ALocal\\SFCUEAppearance-[0-9a-f]{32}\z"))
            throw new InvalidDataException("Invalid live channel.");
        string args="play --profile \""+Path.GetFullPath(profile)+"\""+(liveChannel==null?"":" --live \""+liveChannel+"\"");
        return InstalledCommand(root,args,elevate,false);
    }
#else
    internal static ProcessStartInfo LaunchInfo(string root, string profile, bool elevate=false,string liveChannel=null)
    {
        string launcher=Path.Combine(root,"tools","ue_wrapper","start_cohort_replacement_session.cmd");
        if (!File.Exists(launcher)) throw new FileNotFoundException("Cohort replacement launcher is missing.",launcher);
        string absoluteProfile=Path.GetFullPath(profile);
        // CALL performs another expansion pass: reject expansion syntax in filesystem
        // arguments rather than allowing a repository/profile name to become cmd code.
        if ((launcher+absoluteProfile).IndexOfAny(new char[]{'"','\r','\n','%'})>=0) throw new InvalidDataException("Launch paths cannot contain quotes, newlines or percent signs.");
        if(liveChannel!=null && !Regex.IsMatch(liveChannel,@"^Local\\SFCUEAppearance-[0-9a-f]{32}$")) throw new InvalidDataException("Invalid live channel.");
        string extra=liveChannel==null?"":" --appearance-live-channel \""+liveChannel+"\"";
        if(liveChannel!=null)extra+=" --calibration";
        string command="call \""+launcher+"\" --appearance-profile \""+absoluteProfile+"\""+extra;
        var info=new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),"cmd.exe"),"/d /v:off /s /c \""+command+"\"") {UseShellExecute=elevate,WorkingDirectory=root};
        if (elevate) info.Verb="runas";
        else {info.EnvironmentVariables["SFC_UE_APPEARANCE_PROFILE"]=absoluteProfile;if(liveChannel!=null)info.EnvironmentVariables["SFC_UE_APPEARANCE_LIVE"]=liveChannel;}
        return info;
    }
#endif
}

internal sealed class LaunchSnapshot : IDisposable
{
    internal readonly string Path;
    internal LaunchSnapshot(ProfileModel model,string source,string directory)
        : this(model,model.Load(source),directory) {}
    internal LaunchSnapshot(ProfileModel model,Dictionary<string,object> values,string directory)
    {
        Path=System.IO.Path.Combine(System.IO.Path.GetFullPath(directory),"launch-"+Guid.NewGuid().ToString("N")+".json");
        model.Save(Path,values);
    }
    internal void Start(Process process)
    {
        try { if (!process.Start()) throw new InvalidOperationException("Launcher did not start."); }
        catch { Dispose(); throw; }
    }
    public void Dispose() { if (File.Exists(Path)) File.Delete(Path); }
}

internal sealed partial class AppearanceForm : Form
{
    readonly string root, profileDir;
    readonly ProfileModel model;
    readonly Dictionary<string, Control> inputs=new Dictionary<string, Control>();
    readonly Dictionary<string, Panel> rows=new Dictionary<string, Panel>();
    readonly Dictionary<string, TrackBar> sliders=new Dictionary<string, TrackBar>();
    readonly List<Action> refreshSliders=new List<Action>();
    readonly ComboBox profiles=new ComboBox { DropDownStyle=ComboBoxStyle.DropDownList, Width=380 };
    readonly TabControl tabs=new TabControl { Dock=DockStyle.Fill };
    FeatherRangeBar featherRange;
    readonly Dictionary<string,TabPage> sectionPages=new Dictionary<string,TabPage>();
    readonly TextBox status=new TextBox { Dock=DockStyle.Bottom, Height=50, Multiline=true, ReadOnly=true, ScrollBars=ScrollBars.Vertical };
    readonly Button launch=new Button { Text="Launch SFC", AutoSize=true };
    string current;
    bool updating, dirty;
    Process child;
    AppearanceLive live;
    bool liveDirty;
    readonly Timer liveTimer=new Timer {Interval=100};

#if !PLAYER
    const string PackingProfile="surface-packing-proof-20261212.json";
    readonly Button prepareCurved=new Button {Text="Prepare && enable",AutoSize=true};
    readonly Button disableCurved=new Button {Text="Disable",AutoSize=true};
    readonly Label curvedState=new Label {AutoSize=true,Margin=new Padding(0,7,12,0)};
    readonly Label curvedHint=new Label {AutoSize=true,ForeColor=HelpColour};
    Dictionary<string,object> packingValues;
    bool curvedSelected;
#endif
#if !PLAYER
    internal static bool SimulateHighContrast;
    static bool HighContrast {get{return SimulateHighContrast || SystemInformation.HighContrast;}}
#else
    static bool HighContrast {get{return SystemInformation.HighContrast;}}
#endif
    static Color HelpColour {get{return HighContrast?SystemColors.ControlText:Color.DimGray;}}
    bool curvedBusy;

#if PLAYER
    void RefreshCurved(){UpdateCurved();}
    void UpdateCurved(){if(!updating)LibraryAvailability(!curvedBusy && live==null);}
#else
    Control CurvedControls()
    {
        var panel=new TableLayoutPanel {Dock=DockStyle.Top,AutoSize=true,ColumnCount=1,Padding=new Padding(0,4,0,10)};
        var actions=new FlowLayoutPanel {AutoSize=true,WrapContents=false,Dock=DockStyle.Top};
        actions.Controls.Add(curvedState);
        actions.Controls.Add(prepareCurved);
        actions.Controls.Add(disableCurved);
        panel.Controls.Add(actions);
        panel.Controls.Add(curvedHint);
        panel.Resize+=delegate {curvedHint.MaximumSize=new Size(Math.Max(240,panel.ClientSize.Width-16),0);};
        prepareCurved.Click+=delegate {Guard(delegate {RunCurved(true);});};
        disableCurved.Click+=delegate {Guard(delegate {RunCurved(false);});};
        return panel;
    }

    void RefreshCurved()
    {
        curvedSelected=File.Exists(Path.Combine(root,"artifacts","ue-foundation","data","curved-layouts","enabled.json"));
        packingValues=null;
        try {packingValues=model.Load(Path.Combine(profileDir,PackingProfile));}
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        catch (ArgumentException) { }
        catch (InvalidDataException) { }
        catch (InvalidOperationException) { }
        catch (FormatException) { }
        catch (OverflowException) { }
        UpdateCurved();
    }

    void UpdateCurved()
    {
        if(updating || inputs.Count!=model.Fields.Count)return;
        bool idle=!curvedBusy && live==null;
        LibraryAvailability(idle);
        prepareCurved.Enabled=idle && packingValues!=null;
        disableCurved.Enabled=idle && curvedSelected;
        if(curvedBusy)return;
        curvedState.Text="Legacy curved damage   "+(curvedSelected?"On":"Off");
        curvedState.ForeColor=curvedSelected && !HighContrast?Color.DarkGreen:SystemColors.ControlText;
        string hint="FCA and FBCH only. Uses saved "+PackingProfile+" settings. ";
        if(packingValues==null)hint="Missing or invalid "+PackingProfile+". Preparation unavailable.";
        else if(Convert.ToString(((ComboBox)inputs["damage_projection_mode"]).SelectedItem)!="Surface stamps")
            hint+="Select Surface stamps to use prepared layouts.";
        else if(packingValues.Keys.Any(key=>(key.StartsWith("damage_surface_") || key.StartsWith("damage_feather_") ||
                (key.StartsWith("damage_projection_") && key!="damage_projection_mode" && key!="damage_projection_sharpness")) &&
                Convert.ToDecimal(packingValues[key])!=((NumericUpDown)inputs[key]).Value))
            hint+="Current layout settings differ. Ordinary stamps will be used.";
        else hint+="Other models use ordinary stamps. Launching never starts preparation.";
        curvedHint.Text=hint;
    }

    static ProcessStartInfo CurvedCommand(string repo,bool prepare)
    {
        string folder=Path.Combine(repo,"tools","ue_wrapper");
        if(!File.Exists(Path.Combine(folder,"curved_damage.cmd")))
            throw new FileNotFoundException("Curved damage script is missing.");
        return new ProcessStartInfo(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.System),"cmd.exe"),
            @"/d /v:off /c .\curved_damage.cmd "+(prepare?"prepare":"disable")+" 2>&1") {
            WorkingDirectory=folder,UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true};
    }

    void RunCurved(bool prepare)
    {
        if(curvedBusy || child!=null || live!=null)return;
        var info=CurvedCommand(root,prepare);
        curvedBusy=true;
        launch.Enabled=false;
        UpdateCurved();
        curvedState.Text=prepare?"Preparing layouts…":"Disabling…";
        status.Text=prepare?"Preparing curved damage. Your profile will stay unchanged.":"Disabling curved damage…";
        System.Threading.ThreadPool.QueueUserWorkItem(delegate {
            string result="";
            try {
                using(var process=Process.Start(info)) {
                    string line;
                    while((line=process.StandardOutput.ReadLine())!=null) {
                        if(line.Trim().Length==0)continue;
                        result=line;
                        if(line.StartsWith("Preparing ")) {
                            string progress=line;
                            BeginInvoke((Action)delegate {status.Text=progress;});
                        }
                    }
                    process.WaitForExit();
                    if(process.ExitCode!=0)
                        result="Curved damage failed. "+(result.Length==0?"Script exited with code "+process.ExitCode:result);
                }
            } catch(Exception error) { result="Curved damage failed. "+error.Message; }
            BeginInvoke((Action)delegate {
                curvedBusy=false;
                launch.Enabled=true;
                RefreshCurved();
                status.Text=result;
            });
        });
    }

    internal void VerifyCurved(Action<bool,string> check)
    {
        string script=Path.Combine(root,"tools","ue_wrapper","curved_damage.cmd");
        string data=Path.Combine(root,"artifacts","ue-foundation","data","curved-layouts");
        Directory.CreateDirectory(data);
        File.Delete(Path.Combine(data,"enabled.json"));
        Directory.CreateDirectory(profileDir);
        string profile=Path.Combine(profileDir,PackingProfile);
        var values=model.Defaults();
        values["damage_projection_mode"]="Surface stamps";
        model.Save(profile,values);
        string original=File.ReadAllText(profile);
        SetValues(values);
        RefreshCurved();
        check(prepareCurved.Enabled && !disableCurved.Enabled,"curved preparation initially optional");
        ShowInTaskbar=false;Opacity=0;Show();SelectSection("Damage projection");Application.DoEvents();
        string marker=Path.Combine(data,"enabled.json");
        using(var image=new Bitmap(Width,Height)) {
            DrawToBitmap(image,new Rectangle(Point.Empty,Size));
            image.Save(Path.Combine(root,"curved-controls.png"),System.Drawing.Imaging.ImageFormat.Png);
        }
        foreach(string action in new[]{"prepare","disable","failure"})
        {
            File.WriteAllText(script,"@echo off\r\nif not \"%~1\"==\""+(action=="disable"?"disable":"prepare")+"\" exit /b 9\r\n"+
                (action=="failure"?"echo fixture failed\r\nexit /b 7":action=="prepare"?
                "echo enabled>\""+marker+"\"\r\necho fixture prepared":"del \""+marker+"\"\r\necho fixture disabled")+"\r\nexit /b 0\r\n");
            (action=="disable"?disableCurved:prepareCurved).PerformClick();
            check(curvedBusy && !launch.Enabled && !prepareCurved.Enabled && !disableCurved.Enabled,"exclusive offline action "+action);
            var timer=Stopwatch.StartNew();
            while(curvedBusy && timer.ElapsedMilliseconds<10000){Application.DoEvents();System.Threading.Thread.Sleep(10);}
            check(!curvedBusy && launch.Enabled && prepareCurved.Enabled,"launcher recovered "+action+" busy="+curvedBusy+" launch="+launch.Enabled+" prepare="+prepareCurved.Enabled+" status="+status.Text);
            check(status.Text.Contains(action=="prepare"?"fixture prepared":action=="disable"?"fixture disabled":"fixture failed"),"command output "+action);
            check(disableCurved.Enabled==(action=="prepare"),"selection state "+action);
            check(File.ReadAllText(profile)==original && !dirty,"preserve profile "+action);
        }
        player.SelectedIndex=1;Application.DoEvents();
        VerifyLibrary(check,profile);
        SelectSection("Damage projection");
        check(File.ReadAllText(profile)==original && !dirty,"library preserved profile");
        ((NumericUpDown)inputs["damage_projection_tile"]).Value+=1;
        check(curvedHint.Text.Contains("differ"),"layout mismatch warning");
        dirty=false;
    }

#endif
    internal AppearanceForm(string repoRoot, ProfileModel metadata)
    {
        root=repoRoot; model=metadata; profileDir=Path.Combine(Wrapper,"appearance","profiles");
        Text="Tus Staryards  /  SFC UE Launcher"; Font=new Font("Segoe UI",9.5f);
        Rectangle working=Screen.FromPoint(Cursor.Position).WorkingArea;
        MinimumSize=new Size(Math.Min(850,working.Width),Math.Min(560,working.Height));
        StartPosition=FormStartPosition.Manual; Bounds=InitialBounds(working);
        var header=new FlowLayoutPanel { Dock=DockStyle.Top, AutoSize=true, Padding=new Padding(12,10,12,10), BackColor=Bar };
        header.Controls.Add(new Label {Text="TUS STARYARDS",ForeColor=Accent,AutoSize=true,Font=new Font("Agency FB",16,FontStyle.Bold),Margin=new Padding(0,1,24,0)});
        profiles.AccessibleName="Appearance profile";
        profiles.DropDownWidth=490;
        header.Controls.Add(new Label { Text="Profile", ForeColor=Accent, AutoSize=true, Margin=new Padding(0,5,10,0) }); header.Controls.Add(profiles);
        AddButton(header,"Save",delegate { Guard(delegate { Save(false); }); });
        AddButton(header,"Save As…",delegate { Guard(delegate { Save(true); }); });
        foreach(Button button in header.Controls.OfType<Button>()){
            button.FlatStyle=FlatStyle.Flat;button.BackColor=SystemColors.Control;button.ForeColor=SystemColors.ControlText;
            button.FlatAppearance.BorderColor=SystemColors.ControlDark;
        }
        var footer=new Panel { Dock=DockStyle.Bottom, Height=52, Padding=new Padding(10,8,10,8) };
        var resets=new FlowLayoutPanel { Dock=DockStyle.Fill, WrapContents=false };
        AddButton(resets,"Reset section",delegate { Reset(SelectedSection()); });
        AddButton(resets,"Restore all defaults…",delegate {
            if(MessageBox.Show(this,"Reset all editable appearance settings? Save to keep the changes.",
                "Restore defaults",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes) Reset(null);
        });
        launch.Dock=DockStyle.Right; launch.Width=165; launch.AutoSize=false;
        launch.BackColor=HighContrast?SystemColors.Highlight:Color.FromArgb(14,73,104); launch.ForeColor=HighContrast?SystemColors.HighlightText:Color.White; launch.FlatStyle=FlatStyle.Flat;
        footer.Controls.Add(resets);
        launch.Click+=delegate { Guard(Launch); }; footer.Controls.Add(launch);

        foreach (string category in model.PageOrder.Concat(model.Fields.Select(f=>f.page)).Distinct())
        {
            var page=new TabPage(category);tabs.TabPages.Add(page);
            string[] sections=model.Fields.Where(f=>f.page==category).Select(f=>f.section).Distinct().ToArray();
            TabControl children=null;
            if(sections.Length>1){children=new TabControl { Dock=DockStyle.Fill };page.Controls.Add(children);}
            foreach(string section in sections)
            {
                var content=children==null?page:new TabPage(section=="Materials"?"Surface":section=="Profile"?"Start":section);
                if(children!=null)children.TabPages.Add(content);
                content.Tag=section;sectionPages.Add(section,content);
                var scroll=new Panel { Dock=DockStyle.Fill, AutoScroll=true, Padding=new Padding(12) };
                var stack=new TableLayoutPanel { Dock=DockStyle.Top, AutoSize=true, ColumnCount=1, Padding=new Padding(0,0,20,0) };
                stack.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
                if(section=="Quality")stack.Controls.Add(QualityPresets());
                foreach (var f in model.Fields.Where(f=>f.section==section && f.key!="damage_feather_start_percent"))
                {
                    stack.Controls.Add(CreateRow(f));
#if !PLAYER
                    if(f.key=="damage_projection_mode") stack.Controls.Add(CurvedControls());
#endif
                }
                if(section=="Damage roughness")stack.Controls.Add(CreateRoughnessPreview());
                scroll.Controls.Add(stack); content.Controls.Add(scroll);
            }
        }
        PlayerControls(resets);
        status.AccessibleName="Launcher status";status.BorderStyle=BorderStyle.None;status.Height=44;
        Controls.Add(player); Controls.Add(status); Controls.Add(footer); Controls.Add(header);
        profiles.SelectedIndexChanged+=delegate { if (!updating) SelectProfile(); };
        SetValues(model.Defaults()); RefreshProfiles(null); dirty=false;
        status.Text="Launch uses the settings in this window. Only Save and Save As change profiles.\r\nUse Ctrl+1 through Ctrl+4 to switch pages.";
        // Only select an existing local profile, once, before the user starts editing.
        if(!String.IsNullOrEmpty(preparedProfile)) {
            int match=profiles.FindStringExact(preparedProfile);
            if(match>0)profiles.SelectedIndex=match;
        }
        RefreshCurved();UpdatePlay();
        liveTimer.Tick+=delegate {
            if(live==null)return;
            try {if(liveDirty){live.Publish(Values());liveDirty=false;}status.Text=live.Status();}
            catch(Exception error){status.Text="Live adjustment not sent: "+error.Message;liveDirty=false;}
        };
        FormClosed+=delegate {liveTimer.Dispose();};
        FormClosing+=delegate(object sender,FormClosingEventArgs e)
        {
            if(curvedBusy){status.Text="Wait for preparation to finish or cancel the current build before closing.";e.Cancel=true;return;}
            if (child != null) { MessageBox.Show(this,"Close SFC and its launch session before closing this window.",Text); e.Cancel=true; }
            else if (dirty && MessageBox.Show(this,"Discard unsaved appearance changes?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes) e.Cancel=true;
        };
    }
    void AddButton(FlowLayoutPanel parent,string text,EventHandler click) { var b=new Button { Text=text, AutoSize=true }; b.Click+=click; parent.Controls.Add(b); }
    string SelectedSection()
    {
        var page=tabs.SelectedTab;
        if(page.Tag is string)return (string)page.Tag;
        return (string)page.Controls.OfType<TabControl>().Single().SelectedTab.Tag;
    }
    TabPage SelectSection(string section)
    {
        player.SelectedIndex=3;
        var page=sectionPages[section];var parent=(TabControl)page.Parent;
        if(parent==tabs)tabs.SelectedTab=page;
        else {tabs.SelectedTab=(TabPage)parent.Parent;parent.SelectedTab=page;}
        return page;
    }
    internal static Rectangle InitialBounds(Rectangle working)
    {
        int width=Math.Min(1000,working.Width), height=Math.Min(840,working.Height);
        return new Rectangle(working.Left+(working.Width-width)/2,working.Top+(working.Height-height)/2,width,height);
    }
    PictureBox roughSource,roughOutput;
    Label roughPreviewStatus;
    string roughPreviewFile,roughPreviewSignature;
    internal static byte DamageRoughness(Color pixel,double dark,double bright,double red,double green,double blue)
    {
        double hi=Math.Max(pixel.R,Math.Max(pixel.G,pixel.B)),lo=Math.Min(pixel.R,Math.Min(pixel.G,pixel.B));
        double gray=dark+(bright-dark)*hi/255,span=hi-lo,weights=(pixel.R-lo)+(pixel.G-lo)+(pixel.B-lo);
        double colour=weights>0?((pixel.R-lo)*red+(pixel.G-lo)*green+(pixel.B-lo)*blue)/weights:gray;
        double saturation=hi>0?span/hi:0;
        return (byte)(Math.Max(0,Math.Min(1,gray+(colour-gray)*saturation))*255+.5);
    }
    Control CreateRoughnessPreview()
    {
        var panel=new FlowLayoutPanel {Dock=DockStyle.Top,AutoSize=true,FlowDirection=FlowDirection.TopDown,WrapContents=false};
        panel.Controls.Add(new Label {Text="Damage roughness preview — black: polished; white: matte",AutoSize=true});
        var browse=new Button {Text="Choose original damage BMP...",AutoSize=true};panel.Controls.Add(browse);
        var pair=new FlowLayoutPanel {AutoSize=true,WrapContents=false};
        roughSource=new PictureBox {Size=new Size(256,256),SizeMode=PictureBoxSizeMode.Zoom,BackColor=Color.Black,AccessibleName="Original damage texture"};
        roughOutput=new PictureBox {Size=new Size(256,256),SizeMode=PictureBoxSizeMode.Zoom,BackColor=Color.Black,AccessibleName="Generated damage roughness"};
        pair.Controls.AddRange(new Control[]{roughSource,roughOutput});panel.Controls.Add(pair);
        roughPreviewStatus=new Label {Text="Choose a damage texture. Preview only; original files are never changed.",AutoSize=true};panel.Controls.Add(roughPreviewStatus);
        browse.Click+=delegate {using(var dialog=new OpenFileDialog {Filter="Damage BMP|*.bmp",InitialDirectory=Path.GetDirectoryName(roughPreviewFile??root)})
            if(dialog.ShowDialog(this)==DialogResult.OK){roughPreviewFile=dialog.FileName;roughPreviewSignature=null;RefreshRoughnessPreview();}};
        string initial=Path.Combine(GameFolder,"Assets","Textures","heavy damage.bmp");
        if(File.Exists(initial))roughPreviewFile=initial;
        FormClosed+=delegate {if(roughSource.Image!=null)roughSource.Image.Dispose();if(roughOutput.Image!=null)roughOutput.Image.Dispose();};
        return panel;
    }
    void RefreshRoughnessPreview()
    {
        if(roughSource==null||updating||roughPreviewFile==null||!inputs.ContainsKey("damage_roughness_dark"))return;
        string[] keys={"dark","bright","red","green","blue"};
        double[] c=keys.Select(k=>Convert.ToDouble(((NumericUpDown)inputs["damage_roughness_"+k]).Value)).ToArray();
        string signature=roughPreviewFile+String.Join("|",c.Select(v=>v.ToString("R",CultureInfo.InvariantCulture)));
        if(signature==roughPreviewSignature)return;
        try {
            if(new FileInfo(roughPreviewFile).Length>4*1024*1024)throw new InvalidDataException("Preview BMP exceeds 4 MiB.");
            using(var input=new Bitmap(roughPreviewFile)){
                if(input.Width>2048||input.Height>2048)throw new InvalidDataException("Preview dimensions exceed 2048.");
                var output=new Bitmap(input.Width,input.Height);
                for(int y=0;y<input.Height;++y)for(int x=0;x<input.Width;++x){byte v=DamageRoughness(input.GetPixel(x,y),c[0],c[1],c[2],c[3],c[4]);output.SetPixel(x,y,Color.FromArgb(v,v,v));}
                var old=roughSource.Image;roughSource.Image=new Bitmap(input);if(old!=null)old.Dispose();
                old=roughOutput.Image;roughOutput.Image=output;if(old!=null)old.Dispose();
            }
            roughPreviewSignature=signature;roughPreviewStatus.Text=Path.GetFileName(roughPreviewFile)+" — original (left), linear roughness (right). Black outside the damage stays masked in game.";
        }catch(Exception error){roughPreviewStatus.Text="Preview unavailable: "+error.Message;}
    }
    Panel CreateRow(Field f)
    {
        var row=new Panel { Dock=DockStyle.Top, Height=f.type=="number"?83:70, Margin=new Padding(0,0,0,4) };
        row.Controls.Add(new Label { Text=f.key=="damage_feather_percent"?"Damage Feather (%)":f.label, Location=new Point(0,0), AutoSize=true });
        string help=f.help;
        if(f.key=="shading")help="Choose Lit for lighting and material effects, or Reference for the unlit model. Changes apply next launch.";
        if(f.key=="damage_projection_mode")help="Choose Surface stamps to use prepared damage. Build the library on Setup. Changing this mode requires a new launch.";
        if (String.IsNullOrWhiteSpace(help)) help=f.type=="number" ? "Range "+f.min.ToString(CultureInfo.InvariantCulture)+" to "+f.max.ToString(CultureInfo.InvariantCulture)+"; default "+Convert.ToString(f.initial,CultureInfo.InvariantCulture) : "Default: "+Convert.ToString(f.initial,CultureInfo.InvariantCulture);
        var hint=new Label { Name="FieldHelp",Text=help, Location=new Point(0,f.type=="bool"?52:60), AutoSize=false, UseMnemonic=false, ForeColor=HelpColour };
        row.Controls.Add(hint);
        bool layingOut=false;
        Action layoutHint=delegate
        {
            if (layingOut) return;
            layingOut=true;
            try
            {
                int width=Math.Max(1,row.ClientSize.Width-4);
                Size measured=TextRenderer.MeasureText(hint.Text,hint.Font,new Size(width,Int32.MaxValue),TextFormatFlags.WordBreak|TextFormatFlags.NoPadding);
                hint.Size=new Size(width,Math.Max(hint.Font.Height,measured.Height)+4);
                row.Height=hint.Bottom+8;
            }
            finally { layingOut=false; }
        };
        row.SizeChanged+=delegate { layoutHint(); };
        hint.TextChanged+=delegate { layoutHint(); };
        hint.FontChanged+=delegate { layoutHint(); };
        if(f.key=="damage_feather_percent")
        {
            var start=new NumericUpDown {Minimum=0,Maximum=100,Increment=.1m,DecimalPlaces=1,Width=90,Location=new Point(580,25),AccessibleName="Damage Feather Start (%)"};
            var stop=new NumericUpDown {Minimum=f.min,Maximum=f.max,Increment=f.step,DecimalPlaces=1,Width=90,Location=new Point(680,25),AccessibleName="Damage Feather Stop (%)"};
            var startLabel=new Label {Text="Start (%)",AutoSize=true};var stopLabel=new Label {Text="Stop (%)",AutoSize=true};
            featherRange=new FeatherRangeBar {Height=30,Location=new Point(0,24),Width=560};
            row.Controls.AddRange(new Control[]{start,stop,startLabel,stopLabel,featherRange});
            inputs["damage_feather_start_percent"]=start;inputs[f.key]=stop;rows["damage_feather_start_percent"]=row;
            bool sync=false;decimal span=10;
            Action refresh=delegate {
                span=Math.Max(10,Math.Max(start.Value,stop.Value));
                featherRange.SetRange((int)Math.Round(start.Value/span*1000),(int)Math.Round(stop.Value/span*1000));
                hint.Text=help+" Bar: 0 to "+span.ToString(CultureInfo.InvariantCulture)+"%. Space selects a handle; arrows adjust it.";
            };
            refreshSliders.Add(refresh);
            featherRange.RangeChanged+=delegate {
                if(sync||updating)return;sync=true;
                try{start.Value=Math.Round(featherRange.Lower*span/1000,1);stop.Value=Math.Round(featherRange.Upper*span/1000,1);}
                finally{sync=false;}Changed();
            };
            start.ValueChanged+=delegate {
                if(sync)return;if(!updating&&start.Value>stop.Value){sync=true;start.Value=stop.Value;sync=false;}
                refresh();Changed();
            };
            stop.ValueChanged+=delegate {
                if(sync)return;if(!updating&&stop.Value<start.Value){sync=true;stop.Value=start.Value;sync=false;}
                refresh();Changed();
            };
            row.SizeChanged+=delegate {
                stop.Left=row.ClientSize.Width-stop.Width-4;start.Left=stop.Left-start.Width-12;
                startLabel.Location=new Point(start.Left,2);stopLabel.Location=new Point(stop.Left,2);
                featherRange.Width=Math.Max(100,start.Left-12);
            };
        }
        else if (f.type=="number")
        {
            var number=new NumericUpDown { Minimum=f.min, Maximum=f.max, Increment=f.step, DecimalPlaces=Math.Min(6,Math.Max(0,(decimal.GetBits(f.step)[3]>>16)&255)), Width=132, Anchor=AnchorStyles.Top|AnchorStyles.Right, Location=new Point(670,25), ThousandsSeparator=true };
            // Numeric entry retains metadata bounds; sliders cover a useful calibration window.
            var slider=new TrackBar { Minimum=0, Maximum=1000, TickStyle=TickStyle.None, AutoSize=false, Height=28, Location=new Point(0,24), Width=650, Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right, AccessibleName=f.label+" slider" };
            number.AccessibleName=f.label; inputs[f.key]=number; sliders[f.key]=slider; row.Controls.Add(number); row.Controls.Add(slider);
            bool sync=false;
            refreshSliders.Add(delegate
            {
                var span=SliderSpan(f);
                sync=true;
                try { slider.Value=(int)Math.Round(Math.Min(1,Math.Max(0,(number.Value-span.Item1)/(span.Item2-span.Item1)))*1000); }
                finally { sync=false; }
                hint.Text=help;
                if (span.Item1!=f.min || span.Item2!=f.max)
                    hint.Text+="; slider "+span.Item1.ToString(CultureInfo.InvariantCulture)+" to "+span.Item2.ToString(CultureInfo.InvariantCulture)+(number.Value<span.Item1 || number.Value>span.Item2 ? " (numeric value outside slider window)" : "");
            });
            number.ValueChanged+=delegate { if (!sync) Changed(); };
            slider.ValueChanged+=delegate { if (sync) return; var span=SliderSpan(f); sync=true; decimal value=span.Item1+(span.Item2-span.Item1)*slider.Value/1000; number.Value=Math.Min(f.max,Math.Max(f.min,Math.Round(value/f.step)*f.step)); sync=false; Changed(); };
            row.SizeChanged+=delegate { number.Left=row.ClientSize.Width-number.Width-4; slider.Width=Math.Max(100,number.Left-12); };
        }
        else if (f.type=="choice")
        {
            var combo=new ComboBox { DropDownStyle=ComboBoxStyle.DropDownList, Location=new Point(0,24), Width=260, AccessibleName=f.label };
            // Format only the displayed text. SelectedItem stays the profile and live-control value.
            if (f.optionLabels!=null) {
                combo.FormattingEnabled=true;
                combo.Format+=delegate(object sender,ListControlConvertEventArgs e) {
                    object label;
                    if (e.ListItem is string && f.optionLabels.TryGetValue((string)e.ListItem,out label)) e.Value=label;
                };
            }
            combo.Items.AddRange(f.options); combo.SelectedIndexChanged+=delegate { Changed(); }; row.Controls.Add(combo); inputs[f.key]=combo;
        }
        else
        {
            var check=new CheckBox { Location=new Point(0,24), AutoSize=true, Text=f.label, AccessibleName=f.label }; check.CheckedChanged+=delegate { Changed(); }; row.Controls.Add(check); inputs[f.key]=check;
        }
        rows[f.key]=row; layoutHint(); return row;
    }
    Tuple<decimal,decimal> SliderSpan(Field f)
    {
        if(f.key=="damage_feather_percent") return Tuple.Create(0m,10m);
        if(f.key=="damage_transition_seconds") return Tuple.Create(0m,.5m);
        if(f.key=="damage_emissive_strength") return Tuple.Create(0m,10m);
        if(f.key=="weapon_intensity") return Tuple.Create(0m,20m);
        if(f.key=="weapon_source_radius") return Tuple.Create(.001m,10m);
        if(f.key=="weapon_attenuation_radius") return Tuple.Create(.001m,500m);
        if(f.key=="lumen_final_gather_quality") return Tuple.Create(.25m,2m);
        if(f.key=="raytracing_normal_bias") return Tuple.Create(.01m,.1m);
        if(f.key=="raytracing_culling_radius" || f.key=="unbuilt_shadow_radius" || f.key.EndsWith("_shadow_distance")) return Tuple.Create(10000m,1000000m);
        if(f.key=="raytracing_culling_angle") return Tuple.Create(0m,10m);
        if(f.key=="comparison_separation") return Tuple.Create(1m,80m);
        if(f.key=="sky_intensity") return Tuple.Create(0m,5m);
        if(f.key=="emissive_raytraced_multiplier") return Tuple.Create(0m,20m);
        if(f.key=="emissive_strength") return Tuple.Create(0m,10m);
        if(f.key.StartsWith("emissive_tint_")) return Tuple.Create(0m,3m);
        if (f.key.StartsWith("light"))
        {
            string prefix=f.key.Substring(0,7), suffix=f.key.Substring(7);
            if (suffix=="intensity")
            {
                string type=Convert.ToString(((ComboBox)inputs[prefix+"type"]).SelectedItem);
                return Tuple.Create(0m,type=="Directional"?20m:5000m);
            }
            if (suffix=="x" || suffix=="y" || suffix=="z") return Tuple.Create(-500m,500m);
            if (suffix=="attenuation") return Tuple.Create(1m,2000m);
            if (suffix=="source_radius") return Tuple.Create(0m,50m);
            if (suffix=="width" || suffix=="height") return Tuple.Create(0.1m,100m);
        }
        return Tuple.Create(f.min,f.max);
    }
    void Changed() { if (!updating) {dirty=true;if(live!=null)liveDirty=true;} Applicability(); foreach (var refresh in refreshSliders) refresh(); RefreshRoughnessPreview(); }
    Dictionary<string,object> Values()
    {
        var result=new Dictionary<string,object>();
        foreach (var f in model.Fields) result[f.key]=f.type=="number" ? (object)((NumericUpDown)inputs[f.key]).Value : f.type=="bool" ? (object)((CheckBox)inputs[f.key]).Checked : ((ComboBox)inputs[f.key]).SelectedItem;
        return result;
    }
    void SetValues(Dictionary<string,object> values)
    {
        if(live!=null)values=live.Constrain(values);
        updating=true;
        try { foreach (var f in model.Fields) { if (f.type=="number") ((NumericUpDown)inputs[f.key]).Value=Convert.ToDecimal(values[f.key]); else if (f.type=="bool") ((CheckBox)inputs[f.key]).Checked=(bool)values[f.key]; else ((ComboBox)inputs[f.key]).SelectedItem=values[f.key]; } }
        finally { updating=false; }
        Applicability(); foreach (var refresh in refreshSliders) refresh(); RefreshRoughnessPreview();if(live!=null)liveDirty=true;
    }
    ComboBox qualityPreset;
    static readonly string[] ShipScales={"100%","125%","150%","200%"};
    static readonly string[] ShipSampling={"Original","Anisotropic 4x","Anisotropic 8x","Anisotropic 16x"};
    Control QualityPresets()
    {
        var row=new Panel { Height=62,Dock=DockStyle.Top };
        row.Controls.Add(new Label { Text="Ship graphics preset",AutoSize=true });
        qualityPreset=new ComboBox { AccessibleName="Ship graphics preset",DropDownStyle=ComboBoxStyle.DropDownList,Location=new Point(0,24),Width=260 };
        qualityPreset.Items.AddRange(new string[]{"Performance","Balanced","High","Ultra","Custom"});
        qualityPreset.SelectionChangeCommitted+=delegate {
            ApplyShipPreset(qualityPreset.SelectedIndex);
        };
        row.Controls.Add(qualityPreset);
        return row;
    }
    void ApplyShipPreset(int index)
    {
        if(index<0||index>=ShipScales.Length||live!=null)return;
        ((ComboBox)inputs["quality_scale"]).SelectedItem=ShipScales[index];
        ((ComboBox)inputs["quality_sampling"]).SelectedItem=ShipSampling[index];
        Applicability();
    }
    void Applicability()
    {
        if (!inputs.ContainsKey("shading")) return;
        if(qualityPreset!=null && inputs.ContainsKey("quality_sampling")){
            int slot=Array.IndexOf(ShipScales,Convert.ToString(((ComboBox)inputs["quality_scale"]).SelectedItem));
            qualityPreset.SelectedIndex=slot>=0 && ShipSampling[slot]==Convert.ToString(((ComboBox)inputs["quality_sampling"]).SelectedItem)?slot:4;
            qualityPreset.Enabled=live==null;
        }
        bool lit=Convert.ToString(((ComboBox)inputs["shading"]).SelectedItem)=="Lit";
        foreach (var f in model.Fields)
        {
            if (!inputs.ContainsKey(f.key)) continue;
            bool active=f.key=="quality_scale" || f.key=="quality_aa" || f.key=="quality_interior_aa" || f.section=="Profile" || f.section=="Comparison" || lit;
            if(f.key=="raytracing_culling_radius" || f.key=="raytracing_culling_angle")active &= Convert.ToString(((ComboBox)inputs["raytracing_culling"]).SelectedItem)!="0";
            if(f.key=="comparison_separation")active &= ((CheckBox)inputs["comparison_enabled"]).Checked;
            if(f.key.StartsWith("roughness_map_") && f.key!="roughness_map_enabled") active &= ((CheckBox)inputs["roughness_map_enabled"]).Checked;
            if(f.key.StartsWith("sky_") && f.key!="sky_enabled") active &= ((CheckBox)inputs["sky_enabled"]).Checked;
            if(f.key=="lumen_final_gather_quality") active &= Convert.ToString(((ComboBox)inputs["gi_method"]).SelectedItem)=="Lumen";
            if(f.key.StartsWith("emissive_") && f.key!="emissive_enabled") active &= ((CheckBox)inputs["emissive_enabled"]).Checked;
            if(f.key.StartsWith("damage_projection_") && f.key!="damage_projection_mode")
                active &= Convert.ToString(((ComboBox)inputs["damage_projection_mode"]).SelectedItem)!="SFC-derived";
            if(f.key.StartsWith("damage_surface_"))
                active &= Convert.ToString(((ComboBox)inputs["damage_projection_mode"]).SelectedItem)=="Surface stamps";
            if(f.key=="damage_projection_sharpness")
                active &= Convert.ToString(((ComboBox)inputs["damage_projection_mode"]).SelectedItem)=="Triplanar";
            if(f.key.StartsWith("emissive_break_") && f.key!="emissive_break_enabled") active &= ((CheckBox)inputs["emissive_break_enabled"]).Checked;
            if(f.key=="damage_emissive_strength") active &= ((CheckBox)inputs["emissive_enabled"]).Checked;
            if (f.key.StartsWith("light"))
            {
                string prefix=f.key.Substring(0,7), suffix=f.key.Substring(7);
                if (inputs.ContainsKey(prefix+"type"))
                {
                    string type=Convert.ToString(((ComboBox)inputs[prefix+"type"]).SelectedItem);
                    bool enabled=((CheckBox)inputs[prefix+"enabled"]).Checked;
                    active=lit && (suffix=="enabled" || enabled);
                    if(suffix=="raytraced_shadows")active &= ((CheckBox)inputs[prefix+"shadows"]).Checked;
                    if(suffix=="shadow_distance")active &= type=="Directional" && ((CheckBox)inputs[prefix+"shadows"]).Checked && !((CheckBox)inputs[prefix+"raytraced_shadows"]).Checked;
                    if (suffix=="x" || suffix=="y" || suffix=="z" || suffix=="attenuation") active &= type!="Directional";
                    if (suffix=="source_angle") active &= type=="Directional";
                    if (suffix=="source_radius") active &= type=="Point" || type=="Spot";
                    if (suffix=="inner_cone" || suffix=="outer_cone") active &= type=="Spot";
                    if (suffix=="width" || suffix=="height") active &= type=="Rect";
                }
            }
            if(live!=null && live.Locked(f.key))active=false;
            rows[f.key].Enabled=active;
        }
        UpdateCurved();
    }
    void Reset(string section) { var values=Values(); model.Reset(values,section); SetValues(values); dirty=true; status.Text=live!=null?"Live controls reset; fixed launch settings kept. Save to keep tuning.":(section==null?"All defaults restored; save to keep them.":section+" defaults restored; save to keep them."); }
    void RefreshProfiles(string selected)
    {
        updating=true; profiles.Items.Clear(); profiles.Items.Add("<New profile — defaults>");
        if (Directory.Exists(profileDir)) foreach (string path in Directory.GetFiles(profileDir,"*.json").OrderBy(p=>p)) profiles.Items.Add(Path.GetFileName(path));
        profiles.SelectedIndex=selected==null?0:profiles.FindStringExact(Path.GetFileName(selected)); if (profiles.SelectedIndex<0) profiles.SelectedIndex=0; updating=false;
    }
    void SelectProfile()
    {
        if (dirty && MessageBox.Show(this,"Discard unsaved changes and load this profile?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question)!=DialogResult.Yes) { RefreshProfiles(current); return; }
        Guard(delegate
        {
            string path=profiles.SelectedIndex==0?null:Path.Combine(profileDir,(string)profiles.SelectedItem);
            var values=path==null?model.Defaults():model.Load(path); SetValues(values); current=path; dirty=false; status.Text=path==null?"Using defaults.":"Loaded "+Path.GetFileName(path)+".   Ctrl+1 to Ctrl+4 switches pages.";
        });
        RefreshProfiles(current);UpdatePlay();UpdateCurved();
    }
    bool Save(bool saveAs)
    {
        var values=Values(); model.Validate(values);
        string path=current;
        if (saveAs || path==null)
        {
            Directory.CreateDirectory(profileDir);
            using (var dialog=new SaveFileDialog { InitialDirectory=profileDir, Filter="Appearance profile (*.json)|*.json", DefaultExt="json", AddExtension=true, FileName=current==null?"calibration.json":Path.GetFileName(current), OverwritePrompt=true, RestoreDirectory=true })
            {
                if (dialog.ShowDialog(this)!=DialogResult.OK) return false;
                path=Path.GetFullPath(dialog.FileName);
                if (!String.Equals(Path.GetDirectoryName(path),Path.GetFullPath(profileDir),StringComparison.OrdinalIgnoreCase) || !String.Equals(Path.GetExtension(path),".json",StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException("Save profiles as .json files in "+profileDir);
            }
        }
        model.Save(path,values); current=path; dirty=false; RefreshProfiles(current);UpdatePlay();UpdateCurved();status.Text="Saved "+Path.GetFileName(path); return true;
    }
    LaunchSnapshot Snapshot()
    {
        return new LaunchSnapshot(model,Values(),Path.Combine(Wrapper,"appearance","launch-snapshots"));
    }
    void Launch()
    {
        if (child!=null || curvedBusy) return;
        ReadLibrary();
        if (LayoutsPending && MessageBox.Show(this,
            "The requested layout count has not been prepared. Launch with the current library ("+activeLayouts+
            " per model)? Choose No to update the library in Enhancements.",
            "Layout change pending",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes) return;
        model.Validate(Values());
        // Freeze before any process creation or UAC delay. Save/Save As continue to
        // target only the user's selected profile, never this unique working copy.
        var snapshot=Snapshot();
        try
        {
            bool administrator;
            using (var identity=WindowsIdentity.GetCurrent()) administrator=new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator);
            live=new AppearanceLive(model,model.Load(snapshot.Path));live.Publish(Values());
            var info=ProfileModel.LaunchInfo(root,snapshot.Path,!administrator,live.Name);
            child=new Process { StartInfo=info, EnableRaisingEvents=true };
            child.Exited+=delegate(object sender,EventArgs args)
            {
                var ended=(Process)sender; int code=ended.ExitCode;
                BeginInvoke((Action)delegate
                {
                    liveTimer.Stop();if(live!=null){live.Dispose();live=null;}profiles.Enabled=true;Applicability();
                    launch.Enabled=true; child=null;UpdatePlay();
#if PLAYER
                    status.Text=code==0?"SFC closed.":"SFC stopped (code "+code+"). After SFC exits, use Restore game graphics, then Check files on Play.";
#else
                    status.Text="Launch session exited with code "+code+". Console errors remain in the launch window until acknowledged.";
#endif
                    try { snapshot.Dispose(); }
                    catch (Exception error) { status.Text+=" Snapshot cleanup failed: "+error.Message; }
                    finally { ended.Dispose(); }
                });
            };
            launch.Enabled=false;
            snapshot.Start(child);
            profiles.Enabled=false;Applicability();liveDirty=false;liveTimer.Start();
            status.Text="Session starting; live sliders will connect automatically. Save explicitly to keep tuning.";
        }
        catch
        {
            liveTimer.Stop();if(live!=null){live.Dispose();live=null;}profiles.Enabled=true;Applicability();
            if (child!=null) child.Dispose(); child=null; launch.Enabled=true;
            snapshot.Dispose(); throw;
        }
    }
    void Guard(Action action) { try { action(); } catch(Exception error) { status.Text="Error: "+error.Message; MessageBox.Show(this,error.Message,"Appearance configuration error",MessageBoxButtons.OK,MessageBoxIcon.Error); } }
#if !PLAYER
    internal void VerifyControls(Action<bool,string> check)
    {
        check(inputs.Count==model.Fields.Count,"every metadata field has a native control");
        var originalQuality=Values();
        var outerAA=(ComboBox)inputs["quality_aa"];
        check(outerAA.AccessibleName=="8\u00D7 Geometry AA","geometry AA label");
        check(inputs["quality_interior_aa"].AccessibleName=="SMAA","SMAA label");
        check(inputs["quality_scale"].AccessibleName=="Render Scale","render scale label");
        check(inputs["quality_sampling"].AccessibleName=="Texture Filtering","texture filtering label");
        outerAA.SelectedItem="Off";
        check(outerAA.Text=="Off" && (string)Values()["quality_aa"]=="Off","outer edge AA off");
        outerAA.SelectedItem="Triangle coverage";
        check(outerAA.Text=="On" && outerAA.GetItemText(outerAA.SelectedItem)=="On","outer edge AA display for existing profiles");
        ((ComboBox)inputs["quality_interior_aa"]).SelectedItem="Adaptive";
        for(int i=0;i<4;i++){
            ApplyShipPreset(i);
            var selected=Values();
            check(qualityPreset.SelectedIndex==i && (string)selected["quality_scale"]==ShipScales[i] && (string)selected["quality_sampling"]==ShipSampling[i],"quality preset");
            check((string)selected["quality_aa"]=="Triangle coverage","preserve independent AA");
            check((string)selected["quality_interior_aa"]=="Adaptive","preserve interior AA");
            check(originalQuality.All(pair=>pair.Key.StartsWith("quality_")||object.Equals(pair.Value,selected[pair.Key])),"preserve calibration");
        }
        ((ComboBox)inputs["quality_sampling"]).SelectedItem="Trilinear";
        check(qualityPreset.SelectedIndex==4,"derive custom quality");
        SetValues(originalQuality);
        featherRange.MoveThumb(false,200);featherRange.MoveThumb(true,700);
        check(Convert.ToDecimal(inputs["damage_feather_start_percent"] is NumericUpDown?((NumericUpDown)inputs["damage_feather_start_percent"]).Value:0)==2m && ((NumericUpDown)inputs["damage_feather_percent"]).Value==7m,"two handles bind start2 stop7");
        featherRange.MoveThumb(false,900);check(featherRange.Lower==featherRange.Upper,"start cannot cross stop");
        featherRange.MoveThumb(true,0);check(featherRange.Upper==featherRange.Lower,"stop cannot cross start");
        SetValues(model.Defaults());

        check(sliders["exposure"].Value==500,"zero default positioned at middle of signed slider");
        check(sliders["light0_intensity"].Value==150,"3 lux has useful directional slider position");
        ((NumericUpDown)inputs["light0_intensity"]).Value=800000;
        ((ComboBox)inputs["light0_type"]).SelectedItem="Point";
        check(((NumericUpDown)inputs["light0_intensity"]).Value==800000 && sliders["light0_intensity"].Value==1000,"high numeric intensity survives type and slider refresh");
        ((NumericUpDown)inputs["light0_intensity"]).Value=2500;
        check(sliders["light0_intensity"].Value==500,"local intensity slider spans 0 to 5000");
        ((ComboBox)inputs["light0_type"]).SelectedItem="Directional";
        check(((NumericUpDown)inputs["light0_intensity"]).Value==2500 && sliders["light0_intensity"].Value==1000,"directional switch preserves out-of-slider numeric value");
        ((NumericUpDown)inputs["light0_x"]).Value=900000;
        SetValues(Values());
        check(((NumericUpDown)inputs["light0_x"]).Value==900000,"profile refresh preserves out-of-slider position");
        SetValues(model.Defaults());
        ((ComboBox)inputs["shading"]).SelectedItem="Reference";
        check(!rows["filter"].Enabled && !rows["roughness"].Enabled && !rows["exposure"].Enabled && !rows["light0_enabled"].Enabled,"Reference disables all ignored controls");
        ((ComboBox)inputs["shading"]).SelectedItem="Lit";
        ((ComboBox)inputs["light0_type"]).SelectedItem="Spot";
        check(rows["light0_inner_cone"].Enabled && !rows["light0_width"].Enabled && !rows["light0_source_angle"].Enabled,"Spot applicability");
        ((ComboBox)inputs["light0_type"]).SelectedItem="Rect";
        check(rows["light0_width"].Enabled && !rows["light0_inner_cone"].Enabled && !rows["light0_source_radius"].Enabled,"Rect applicability");
        ((CheckBox)inputs["light0_enabled"]).Checked=false;
        check(!rows["light0_width"].Enabled && rows["light0_enabled"].Enabled,"disabled light retains enable control");
        SetValues(model.Defaults()); dirty=false;
    }
    internal void CaptureTabs(string path)
    {
        Show(); Application.DoEvents();
        for(int i=0;i<3;i++){
            player.SelectedIndex=i;Application.DoEvents();
            using(var image=new Bitmap(Width,Height)){DrawToBitmap(image,new Rectangle(Point.Empty,Size));image.Save(Path.ChangeExtension(path,player.SelectedTab.Text+".png"),System.Drawing.Imaging.ImageFormat.Png);}
        }
        int index=0;
        foreach (string section in model.Fields.Select(f=>f.section).Distinct())
        {
            SelectSection(section); Application.DoEvents();
            string output=index==0?path:Path.Combine(Path.GetDirectoryName(path),Path.GetFileNameWithoutExtension(path)+"-"+index+".png");
            using (var image=new Bitmap(Width,Height)) { DrawToBitmap(image,new Rectangle(Point.Empty,Size)); image.Save(output,System.Drawing.Imaging.ImageFormat.Png); }
            if(section=="Damage roughness"){
                var scroller=sectionPages[section].Controls.OfType<Panel>().First();scroller.AutoScrollPosition=new Point(0,Int32.MaxValue);Application.DoEvents();
                using(var image=new Bitmap(Width,Height)){DrawToBitmap(image,new Rectangle(Point.Empty,Size));image.Save(Path.Combine(Path.GetDirectoryName(path),Path.GetFileNameWithoutExtension(path)+"-preview.png"),System.Drawing.Imaging.ImageFormat.Png);}
            }
            index++;
        }
        Close();
    }
    internal void VerifyLiveControls(Action<bool,string> check)
    {
        check(tabs.TabPages.Count==7,"seven top-level tuning categories");
        SelectSection("Key light");check(SelectedSection()=="Key light","nested selection keeps reset scope");
        check(DamageRoughness(Color.Black,.9,.35,.95,.85,.8)==230 && DamageRoughness(Color.White,.9,.35,.95,.85,.8)==89,"damage roughness neutral endpoints");
        check(DamageRoughness(Color.FromArgb(255,100,0),.9,.35,.95,.85,.8)>220,"embers default matte");
        for(int r=0;r<256;r+=17)for(int g=0;g<256;g+=17)for(int b=0;b<256;b+=17)
            check(DamageRoughness(Color.FromArgb(r,g,b),.4,.4,.4,.4,.4)==102,"damage colour constant parity");
        SelectSection("Damage");check(SelectedSection()=="Damage","single-section selection keeps reset scope");
        var scoped=model.Defaults();scoped["emissive_strength"]=7m;scoped["damage_emissive_strength"]=4m;
        SetValues(scoped);SelectSection("Damage");Reset(SelectedSection());
        check(Convert.ToDecimal(Values()["damage_emissive_strength"])==1m && Convert.ToDecimal(Values()["emissive_strength"])==7m,"damage reset preserves normal ship illumination");
        var projection=model.Defaults();SetValues(projection);Applicability();
        check(rows["damage_projection_mode"].Enabled && !rows["damage_projection_tile"].Enabled,"baseline disables optional mapping knobs");
        ((ComboBox)inputs["damage_projection_mode"]).SelectedItem="Hard-axis";Applicability();
        check(rows["damage_projection_tile"].Enabled && !rows["damage_projection_sharpness"].Enabled,"hard axis has size but no blend");
        ((ComboBox)inputs["damage_projection_mode"]).SelectedItem="Triplanar";Applicability();
        check(rows["damage_projection_sharpness"].Enabled,"triplanar enables blend");
        ((ComboBox)inputs["damage_projection_mode"]).SelectedItem="Volumetric";Applicability();
        check(Convert.ToString(Values()["damage_projection_mode"])=="Volumetric" && rows["damage_projection_tile"].Enabled && !rows["damage_projection_sharpness"].Enabled,"volume uses rest size without plane blending");
        var surface=model.Defaults();surface["damage_projection_mode"]="Surface stamps";
        SetValues(surface);live=new AppearanceLive(model,surface);Applicability();
        check(!prepareCurved.Enabled && !disableCurved.Enabled,"offline actions locked during play");
        check(!rows["damage_projection_tile"].Enabled && !rows["damage_projection_rotation_z"].Enabled && rows["damage_emissive_strength"].Enabled,"surface locks prepared layout but keeps shading live");
        var initial=model.Defaults();SetValues(initial);live=new AppearanceLive(model,initial);
        Applicability();
        check(!rows["damage_projection_mode"].Enabled,"projection mode is fixed during session");
        check(!qualityPreset.Enabled && !rows["quality_scale"].Enabled && !rows["quality_sampling"].Enabled && rows["quality_aa"].Enabled && rows["quality_interior_aa"].Enabled,"AA is live while scale and sampling are locked");
        check(!rows["shading"].Enabled && !rows["roughness_map_enabled"].Enabled,"launch-only rows disabled while live");
        check(!rows["damage_feather_percent"].Enabled && !rows["damage_feather_start_percent"].Enabled,"both feather endpoints are launch-only");
        check(rows["damage_transition_seconds"].Enabled && rows["damage_emissive_strength"].Enabled,"damage duration and emission are live controls");
        foreach(string key in new[]{"dark","bright","red","green","blue"})check(!rows["damage_roughness_"+key].Enabled,"damage roughness locked for active run");
        check(rows["roughness"].Enabled && rows["exposure"].Enabled,"scalar roughness and image controls live without generated map");
        check(rows["emissive_strength"].Enabled && rows["emissive_desaturation"].Enabled,"independent illumination controls are live");
        ((CheckBox)inputs["emissive_break_enabled"]).Checked=false;Applicability();
        check(!rows["emissive_break_peak"].Enabled,"breakup tuning is opt-in");
        ((CheckBox)inputs["emissive_break_enabled"]).Checked=true;Applicability();
        check(rows["emissive_break_peak"].Enabled && rows["emissive_break_duration"].Enabled && rows["emissive_break_rate"].Enabled,"breakup tuning live");
        ((CheckBox)inputs["emissive_break_enabled"]).Checked=false;Applicability();
        check(!rows["lumen_final_gather_quality"].Enabled,"gather quality inactive with GI None");
        ((ComboBox)inputs["gi_method"]).SelectedItem="Lumen";Applicability();
        check(rows["lumen_final_gather_quality"].Enabled,"gather quality live with Lumen GI");
        ((NumericUpDown)inputs["lumen_final_gather_quality"]).Value=2;
        check(sliders["lumen_final_gather_quality"].Value==1000,"native gather slider 0.25 to 2");
        ((NumericUpDown)inputs["lumen_final_gather_quality"]).Value=1;
        ((ComboBox)inputs["gi_method"]).SelectedItem="None";Applicability();

        ((CheckBox)inputs["emissive_enabled"]).Checked=false;
        check(!rows["emissive_strength"].Enabled && rows["base_multiplier"].Enabled,"disabled illumination leaves diffuse controls live");
        ((CheckBox)inputs["emissive_enabled"]).Checked=true;
        check(rows["light0_raytraced_shadows"].Enabled,"RT shadows adjustable live when Cast Shadows on");
        check(rows["light0_shadow_distance"].Enabled,"raster shadow coverage adjustable for Directional");
        ((CheckBox)inputs["light0_raytraced_shadows"]).Checked=true;
        check(!rows["light0_shadow_distance"].Enabled,"raster coverage inactive for ray shadows");
        ((CheckBox)inputs["light0_raytraced_shadows"]).Checked=false;
        ((ComboBox)inputs["raytracing_culling"]).SelectedItem="0";Applicability();
        check(rows["raytracing_culling"].Enabled && !rows["raytracing_culling_radius"].Enabled && !rows["raytracing_culling_angle"].Enabled,"disabled culling leaves mode live and thresholds inactive");
        check(rows["unbuilt_shadow_radius"].Enabled,"directional fade remains independent of instance culling");
        check(((NumericUpDown)inputs["unbuilt_shadow_radius"]).Value==383702752m,"converted shadow fade radius retained beyond slider");
        ((ComboBox)inputs["raytracing_culling"]).SelectedItem="3";Applicability();
        check(rows["raytracing_culling_radius"].Enabled && rows["raytracing_culling_angle"].Enabled,"culling thresholds adjustable live");
        check(((NumericUpDown)inputs["raytracing_culling_radius"]).Value==57555412m,"mapped radius retained beyond practical slider");
        sliders["raytracing_normal_bias"].Value=500;
        check(((NumericUpDown)inputs["raytracing_normal_bias"]).Value==.055m,"normal bias practical slider range");
        ((NumericUpDown)inputs["raytracing_normal_bias"]).Value=.5m;
        check(((NumericUpDown)inputs["raytracing_normal_bias"]).Value==.5m,"normal bias numeric value outside slider is retained");
        ((CheckBox)inputs["light0_shadows"]).Checked=false;
        check(!rows["light0_raytraced_shadows"].Enabled,"RT shadows disabled when Cast Shadows off");
        ((CheckBox)inputs["light0_shadows"]).Checked=true;
        check(rows["comparison_enabled"].Enabled && !rows["comparison_separation"].Enabled,"comparison toggles live and separation starts inactive");
        ((CheckBox)inputs["comparison_enabled"]).Checked=true;Applicability();
        check(rows["comparison_separation"].Enabled,"comparison separation is live when enabled");
        sliders["comparison_separation"].Value=500;
        check(((NumericUpDown)inputs["comparison_separation"]).Value>=39m && ((NumericUpDown)inputs["comparison_separation"]).Value<=42m,"comparison slider midpoint uses practical range");
        ((NumericUpDown)inputs["comparison_separation"]).Value=900m;
        check(((NumericUpDown)inputs["comparison_separation"]).Value==900m,"comparison numeric entry preserves extended range");
        liveDirty=false;((NumericUpDown)inputs["exposure"]).Value=1;check(liveDirty,"editing queues automatic live publication");
        live.Dispose();live=null;
        initial["roughness_map_enabled"]=true;initial["roughness"]=0.7m;SetValues(initial);live=new AppearanceLive(model,initial);Applicability();
        check(!rows["roughness"].Enabled && rows["specular"].Enabled,"baked map base locked while independent specular stays live");
        Reset(null);check((bool)Values()["roughness_map_enabled"] && Convert.ToDecimal(Values()["roughness"])==0.7m,"reset preserves launch-only map inputs");
        live.Dispose();live=null;SetValues(model.Defaults());dirty=false;
    }
    internal void VerifyLayout(Action<bool,string> check)
    {
        Size original=Size;
        check(new Rectangle(0,0,1280,680).Contains(InitialBounds(new Rectangle(0,0,1280,680))),"initial form fits simulated 720p working area");
        var longHint=rows["shading"].Controls.OfType<Label>().Single(l=>l.Name=="FieldHelp");
        string originalHelp=longHint.Text;
        longHint.Text=String.Join(" ",Enumerable.Repeat(originalHelp,8));
        ShowInTaskbar=false; Opacity=0; Show(); Application.DoEvents();
        foreach (var size in new Size[]{new Size(1000,840),new Size(1000,650)})
        {
            Size=size; PerformLayout(); Application.DoEvents();
            foreach (string section in model.Fields.Select(f=>f.section).Distinct())
            {
                var tab=SelectSection(section);tab.Size=((TabControl)tab.Parent).DisplayRectangle.Size;tab.PerformLayout();Application.DoEvents();
                var scroll=(Panel)tab.Controls[0]; scroll.PerformLayout();
                var stack=(TableLayoutPanel)scroll.Controls[0]; stack.PerformLayout();
                foreach (var f in model.Fields.Where(f=>f.section==section))
                {
                    Panel row=rows[f.key]; row.PerformLayout();
                    check(row.ClientSize.Width<=scroll.ClientSize.Width,"row fits scroll viewport "+f.key+" at "+size.Height);
                    var hint=row.Controls.OfType<Label>().Single(l=>l.Name=="FieldHelp");
                    var needed=TextRenderer.MeasureText(hint.Text,hint.Font,new Size(Math.Max(1,row.ClientSize.Width-4),Int32.MaxValue),TextFormatFlags.WordBreak|TextFormatFlags.NoPadding);
                    check(needed.Height<=hint.Height,"full help text fits vertically "+f.key+" at "+size.Height);
                    check(row.ClientRectangle.Contains(hint.Bounds),"wrapped help fits "+f.key+" at "+size.Height);
                    if (f.type=="number") check(row.ClientRectangle.Contains(inputs[f.key].Bounds),"numeric entry fits "+f.key+" at "+size.Height);
                }
            }
            Rectangle button=launch.Bounds;
            for (Control parent=launch.Parent; parent!=this; parent=parent.Parent) button.Offset(parent.Location);
            check(ClientRectangle.Contains(button),"Launch button remains inside client at "+size.Height);
        }
        Size=original;
        longHint.Text=originalHelp;
        Hide();
    }
#endif
}

internal static class Program
{
#if !PLAYER
    static int checks;
    static void Check(bool condition,string message) { checks++; if (!condition) throw new Exception("FAIL: "+message); }
    static void Reject(Action action,string message) { bool rejected=false; try { action(); } catch { rejected=true; } Check(rejected,message); }
    static void SelfTest(ProfileModel model,string root)
    {
        string folder=Path.Combine(root,"artifacts","ue-foundation","appearance-window","self-test"); Directory.CreateDirectory(folder);
        string path=Path.Combine(folder,"roundtrip.json"); var values=model.Defaults(); model.Validate(values);
        model.Save(path,values); var loaded=model.Load(path);
        var legacy=new Dictionary<string,object>(values); foreach(var f in model.Fields.Where(f=>f.optional))legacy.Remove(f.key);
        string legacyPath=Path.Combine(folder,"legacy-profile.json");
        File.WriteAllText(legacyPath,model.Json.Serialize(new Dictionary<string,object>{{"schema_version",1},{"values",legacy}}),new UTF8Encoding(false));
        string legacyBytes=File.ReadAllText(legacyPath);var upgraded=model.Load(legacyPath);
        Check(upgraded.Count==model.Fields.Count && !(bool)upgraded["sky_enabled"] && File.ReadAllText(legacyPath)==legacyBytes,"legacy profile fills disabled sky without rewriting file");
        Check((string)upgraded["gi_method"]=="None" && (string)upgraded["reflection_method"]=="None","legacy GI/reflections remain disabled");
        var incompatible=new Dictionary<string,object>(values);incompatible["gi_method"]="Lumen";incompatible["lumen_ray_lighting_mode"]="Hit Lighting for Reflections";
        Reject(()=>model.Validate(incompatible),"GI rejects reflection-only ray lighting");
        incompatible["lumen_ray_lighting_mode"]="Hit Lighting";model.Validate(incompatible);
        using(var liveTest=new AppearanceLive(model,values))
        using(var opened=System.IO.MemoryMappedFiles.MemoryMappedFile.OpenExisting(liveTest.Name))
        using(var view=opened.CreateViewAccessor()){
            var change=new Dictionary<string,object>(values);change["exposure"]=2;change["shading"]="Reference";change["roughness_map_enabled"]=true;
            liveTest.Publish(change);int revision=view.ReadInt32(32),offset=256+(revision%2)*AppearanceLive.Slot;
            byte[] bytes=new byte[view.ReadInt32(offset+4)];view.ReadArray(offset+32,bytes,0,bytes.Length);
            var doc=model.Json.Deserialize<Dictionary<string,object>>(Encoding.UTF8.GetString(bytes));var received=(Dictionary<string,object>)doc["values"];
            Check(view.ReadInt32(0)==0x31414c55 && view.ReadInt32(8)==AppearanceLive.Bytes,"live section header");
            Check(view.ReadInt32(offset)==revision*2 && view.ReadUInt32(offset+8)==AppearanceLive.Hash(bytes),"live stable publication and checksum");
            Check(Convert.ToDouble(received["exposure"])==2 && (string)received["shading"]=="Lit" && !(bool)received["roughness_map_enabled"],"live fields update while launch-only fields stay frozen");
            int before=liveTest.Revision;liveTest.Publish(change);Check(liveTest.Revision==before,"unchanged live settings do not republish");
            for(int mode=0;mode<6;mode++){
                change["quality_aa"]=(mode&1)==1?"Triangle coverage":"Off";
                change["quality_interior_aa"]=new[]{"Off","Adaptive","Bends only"}[mode>>1];
                liveTest.Publish(change);
                Check(view.ReadInt32(52)==(0x41410000|mode)&&liveTest.Revision==before,"live AA pair without UE republish");
                view.Write(40,1);view.Write(36,before);view.Write(56,0x41410000|mode);
                Check(liveTest.Status().StartsWith("Live settings applied"),"AA acknowledgement");
            }
            string liveRoot=System.IO.Path.Combine(folder,"live command fixture");Directory.CreateDirectory(System.IO.Path.Combine(liveRoot,"tools","ue_wrapper"));
            File.WriteAllText(System.IO.Path.Combine(liveRoot,"tools","ue_wrapper","start_cohort_replacement_session.cmd"),"@echo off\r\nif /i \"%~3\"==\"--appearance-live-channel\" set \"SFC_UE_APPEARANCE_LIVE=%~4\"\r\necho %SFC_UE_APPEARANCE_LIVE%\r\n");
            var liveInfo=ProfileModel.LaunchInfo(liveRoot,path,false,liveTest.Name);liveInfo.EnvironmentVariables.Remove("SFC_UE_APPEARANCE_LIVE");liveInfo.RedirectStandardOutput=true;liveInfo.CreateNoWindow=true;
            using(var proc=Process.Start(liveInfo)){string output=proc.StandardOutput.ReadToEnd();proc.WaitForExit();Check(proc.ExitCode==0 && output.Trim()==liveTest.Name,"live channel survives actual cmd argument boundary without environment shortcut");}
            Check(liveInfo.Arguments.Contains("--calibration"),"live settings launches untimed calibration");
            var elevatedInfo=ProfileModel.LaunchInfo(liveRoot,path,true,liveTest.Name);Check(elevatedInfo.UseShellExecute && elevatedInfo.Verb=="runas" && elevatedInfo.Arguments.Contains(liveTest.Name),"UAC launch carries live channel explicitly");
            Check(File.ReadAllText(legacyPath)==legacyBytes,"live publication does not overwrite profile");
        }
        Check(!(bool)upgraded["roughness_map_enabled"],"legacy roughness map remains disabled");
        Check(loaded.Count==model.Fields.Count && model.Fields.All(f=>f.type=="number" ? Convert.ToDecimal(values[f.key])==Convert.ToDecimal(loaded[f.key]) : Object.Equals(values[f.key],loaded[f.key])),"all metadata values roundtrip");
        values["quality_aa"]="Triangle coverage";
        values["quality_interior_aa"]="Bends only";
        values["roughness"]=0.25m; model.Save(path,values); Check(Convert.ToDecimal(model.Load(path)["roughness"])==0.25m,"atomic replacement roundtrip");
        Check((string)model.Load(path)["quality_aa"]=="Triangle coverage","explicit AA save");
        using (var snapshot=new LaunchSnapshot(model,path,Path.Combine(folder,"launch-snapshots")))
        {
            string frozen=File.ReadAllText(snapshot.Path); values["roughness"]=0.75m; values["quality_aa"]="Off"; values["quality_interior_aa"]="Off"; model.Save(path,values);
            Check((string)model.Load(snapshot.Path)["quality_aa"]=="Triangle coverage" && (string)model.Load(path)["quality_aa"]=="Off","frozen AA selection");
            Check((string)model.Load(snapshot.Path)["quality_interior_aa"]=="Bends only" && (string)model.Load(path)["quality_interior_aa"]=="Off","frozen interior selection");
            Check(File.ReadAllText(snapshot.Path)==frozen && Convert.ToDecimal(model.Load(snapshot.Path)["roughness"])==0.25m,"launch snapshot unaffected by editing original profile");
        }
        using (var failed=new LaunchSnapshot(model,path,Path.Combine(folder,"launch-snapshots")))
        {
            using (var process=new Process { StartInfo=new ProcessStartInfo(Path.Combine(folder,"missing-launcher.exe")) { UseShellExecute=false, CreateNoWindow=true } }) Reject(delegate { failed.Start(process); },"failed process launch is reported");
            Check(!File.Exists(failed.Path) && File.Exists(path) && Convert.ToDecimal(model.Load(path)["roughness"])==0.75m,"failed launch deletes only owned snapshot and retains user profile");
        }
        values=model.Defaults(); model.Save(path,values);
        values["roughness"]="0.5"; Reject(delegate { model.Validate(values); },"numeric string rejected"); values=model.Defaults();
        values["light0_enabled"]=1; Reject(delegate { model.Validate(values); },"strict bool"); values=model.Defaults();
        values["roughness"]=Double.NaN; Reject(delegate { model.Validate(values); },"NaN"); values=model.Defaults();
        values["roughness"]=2; Reject(delegate { model.Validate(values); },"range"); values=model.Defaults();
        values["filter"]="Unknown"; Reject(delegate { model.Validate(values); },"enum"); values=model.Defaults();
        values["light0_type"]="Spot"; values["light0_inner_cone"]=80; Reject(delegate { model.Validate(values); },"relational cones"); values=model.Defaults();
        values["light0_inner_cone"]=80; model.Validate(values); Check(true,"dormant non-Spot cone values preserved"); values=model.Defaults();
        values.Remove("gamma"); Reject(delegate { model.Validate(values); },"missing field"); values=model.Defaults();
        values["roughness_map_enabled"]=true;values["roughness_map_black"]=0.8m;values["roughness_map_white"]=0.2m;
        Reject(delegate { model.Validate(values); },"roughness map levels ordered when enabled");values["roughness_map_enabled"]=false;model.Validate(values);Check(true,"disabled map levels preserved");values=model.Defaults();
        values["unknown"]=1; Reject(delegate { model.Validate(values); },"extra field"); values=model.Defaults();
        values["roughness"]=0.25m; values["exposure"]=2; model.Reset(values,"Materials"); Check(Convert.ToDecimal(values["roughness"])==0.6m && Convert.ToInt32(values["exposure"])==2,"tab reset scoped"); model.Reset(values,null); Check(Convert.ToInt32(values["exposure"])==0,"all defaults reset");
        string bad=Path.Combine(folder,"invalid.json"); File.WriteAllText(bad,"{\"schema_version\":1,\"schema_version\":1,\"values\":{}}",new UTF8Encoding(false)); Reject(delegate { model.Load(bad); },"duplicate keys");
        File.WriteAllBytes(bad,new byte[]{255,254,255}); Reject(delegate { model.Load(bad); },"invalid UTF8");
        File.WriteAllText(bad,"{}",Encoding.Unicode); Reject(delegate { model.Load(bad); },"UTF16 BOM rejected");
        string valid=File.ReadAllText(path);
        File.WriteAllText(bad,valid.PadRight(65537,' '),new UTF8Encoding(false)); Reject(delegate { model.Load(bad); },"64 KiB bounded profile");
        // Real cmd boundary, reserved fixture root only. Never route to SFC in self-test.
        // Leave room for the 64-character mod fixture under the publisher's isolated root.
        string fixture=Path.Combine(folder,"SFC & UE"); string scripts=Path.Combine(fixture,"tools","ue_wrapper"); Directory.CreateDirectory(scripts);
        File.WriteAllText(Path.Combine(scripts,"start_cohort_replacement_session.cmd"),"@echo off\r\necho \"%SFC_UE_APPEARANCE_PROFILE%\"\r\necho \"%~1\"\r\necho \"%~2\"\r\nexit /b 7\r\n");
        using(var form=new AppearanceForm(fixture,model)) { form.VerifyCurved(Check); form.Close(); }
        foreach(float factor in new[]{1.0f,1.25f,1.5f,2.0f})
            using(var form=new AppearanceForm(fixture,model)) { form.VerifyScale(Check,factor); form.Close(); }
        try {
            AppearanceForm.SimulateHighContrast=true;
            using(var form=new AppearanceForm(fixture,model)) { form.VerifyScale(Check,1.25f); form.Close(); }
        } finally {AppearanceForm.SimulateHighContrast=false;}
        string launchProfile=Path.Combine(folder,"profile with spaces & punctuation.json");
        var info=ProfileModel.LaunchInfo(fixture,launchProfile,false); info.RedirectStandardOutput=true; info.RedirectStandardError=true; info.CreateNoWindow=true;
        using (var process=Process.Start(info))
        {
            string output=process.StandardOutput.ReadToEnd(); process.WaitForExit();
            string[] lines=output.Trim().Split(new string[]{"\r\n","\n"},StringSplitOptions.None);
            Check(process.ExitCode==7 && lines.Length==3 && lines[0]=="\""+launchProfile+"\"" && lines[1]=="\"--appearance-profile\"" && lines[2]=="\""+launchProfile+"\"","real cmd route preserves spaced ampersand profile argument and child env");
        }
        var elevated=ProfileModel.LaunchInfo(fixture,launchProfile,true);
        Check(elevated.UseShellExecute && elevated.Verb=="runas" && elevated.Arguments.Contains("--appearance-profile \""+launchProfile+"\""),"elevated route requests runas and explicit profile argument without invoking UAC");
        Reject(delegate { ProfileModel.LaunchInfo(fixture,Path.Combine(folder,"%PATH%.json"),false); },"CALL expansion syntax rejected");
        Check(Environment.GetEnvironmentVariable("SFC_UE_APPEARANCE_PROFILE")!=launchProfile,"parent environment unchanged");
        using (var form=new AppearanceForm(root,model)) { form.VerifyControls(Check);form.VerifyLiveControls(Check); form.VerifyLayout(Check); }
        File.WriteAllText(Path.Combine(folder,"result.txt"),"PASS "+checks+" checks; fields="+model.Fields.Count+"; "+DateTime.UtcNow.ToString("o")+Environment.NewLine);
        string failure=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"self-test-failure.txt"); if (File.Exists(failure)) File.Delete(failure);
    }
#endif
    [STAThread] static int Main(string[] args)
    {
        // The .NET Framework compiler defaults to legacy MAX_PATH semantics.
        AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling",false);
        AppContext.SetSwitch("Switch.System.IO.BlockLongPaths",false);
#if PLAYER
        try {
            string folder=Path.GetFullPath(AppDomain.CurrentDomain.BaseDirectory).TrimEnd(Path.DirectorySeparatorChar);
            if(Path.GetFileName(folder)!="SFCUE")throw new InvalidDataException("Keep the launcher inside the SFCUE folder.");
            if(args.Length==1 && (args[0]=="--check" || args[0]=="--restore")){
                using(var proc=Process.Start(ProfileModel.InstalledCommand(folder,args[0].Substring(2),false,false))){
                    proc.WaitForExit();return proc.ExitCode;
                }
            }
            if(args.Length!=0)return 2;
            var data=new ProfileModel(Path.Combine(folder,"code","src","rendering","ue","appearance-controls.json"));
            Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
            using(var app=new AppearanceForm(folder,data))Application.Run(app);
            return 0;
        } catch(Exception error) {
            if(args.Length==0)MessageBox.Show(error.Message,"SFC UE Launcher",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
#else
        bool self=args.Contains("--self-test");
        try
        {
            string root=null,screenshot=null;
            for (int i=0;i<args.Length;i++) { if (args[i]=="--root" && i+1<args.Length) root=Path.GetFullPath(args[++i]); else if (args[i]=="--screenshot" && i+1<args.Length) screenshot=Path.GetFullPath(args[++i]); else if (args[i]!="--self-test") throw new ArgumentException("Usage: [--root <repository>] [--self-test] [--screenshot <png>]"); }
            if (root==null) root=Path.GetFullPath(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"..","..",".."));
            var model=new ProfileModel(Path.Combine(root,"src","rendering","ue","appearance-controls.json"));
            if (self) { SelfTest(model,root); return 0; }
            Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
            using (var form=new AppearanceForm(root,model))
            {
                if (screenshot!=null) form.CaptureTabs(screenshot);
                else Application.Run(form);
            }
            return 0;
        }
        catch(Exception error)
        {
            if (!self) MessageBox.Show(error.ToString(),"SFC UE Appearance",MessageBoxButtons.OK,MessageBoxIcon.Error);
            else { string log=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"self-test-failure.txt"); File.WriteAllText(log,error.ToString()); }
            return 1;
        }
#endif
    }
}
