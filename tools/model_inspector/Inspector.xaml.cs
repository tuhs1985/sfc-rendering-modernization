using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Media.Media3D;
using Microsoft.Win32;

public partial class Inspector : Window
{
    readonly PerspectiveCamera camera=new(){FieldOfView=42};
    readonly DirectionalLight key=new(Colors.White,new Vector3D(0,-1,-1));
    readonly Model3DGroup scene=new();
    readonly Dictionary<(int,int),(string file,ImageBrush brush)> edits=new();
    Hull? hull;
    double yaw,pitch,distance,radius;
    Point3D focus;
    Point last;
    bool pan,busy;
    readonly Stopwatch startup=Stopwatch.StartNew();

    [STAThread]
    static int Main(string[] args)
    {
        var app=new Application();
        var window=new Inspector();
        window.Loaded+=async (_,_)=>{
            if(args.Length==1 && args[0]=="--art-session")await window.ArtSession();
            else if(args.Length==3 && args[0]=="--bench-live")await window.Bench(args[1],args[2]);
            else if(args.Length==3 && args[0]=="--check-live")await window.CheckLive(args[1],args[2]);
            else if(args.Length>=2 && args[0] is "--check" or "--check-ue")await window.Check(args[1],args.Length>2?args[2]:null,args[0]=="--check-ue");
            else if(args.Length>0 && await window.ShowModel(args[0]) && args.Length>1)await window.LoadArt(args[1],0,false);
        };
        return app.Run(window);
    }

    public Inspector()
    {
        InitializeComponent();
        SyncInspection();
        Closed+=(_,_)=>live?.StandardInput.Close();
        SetDefaultProfile();
        Viewport.Camera=camera;
        Viewport.Children.Add(new ModelVisual3D{Content=scene});
        Lighting(this,new RoutedEventArgs());
        CanvasArea.SizeChanged+=(_,_)=>{if(hull!=null)PlaceCamera();};
    }

    async Task<bool> ShowModel(string path)
    {
        if(busy)return false;
        busy=true;
        OpenButton.IsEnabled=Panel.IsEnabled=false;
        Status.Text="Reading "+Path.GetFileName(path)+"…";
        try
        {
            var next=await Hull.Load(path);
            ManualMode();
            liveRevision++;
            hull=next;
            InspectHull();
            anchor=null;
            edits.Clear();tints.Clear();
            Original.IsChecked=Solo.IsChecked=false;
            Materials.Items.Clear();
            var p=next.Data;
            NameLabel.Text=Path.GetFileName(p.model);
            Counts.Text=$"{p.polygons.Length:N0} triangles    /    {p.materials.Length} materials    /    LOD 1 of {p.levels}";
            for(int i=0;i<p.materials.Length;i++)
            {
                var s=p.materials[i];
                bool issue=new[]{s.diffuse,s.illumination}.Any(m=>m!=null && (m.path==null || !next.Images.ContainsKey(m.path)));
                Materials.Items.Add($"{i+1:00}    {s.diffuse?.name ?? "Untextured"}    ·    "+(s.faces==0?"unused":$"{s.faces} faces")+(issue?"   !":""));
            }
            Materials.SelectedIndex=Array.FindIndex(p.materials,s=>s.faces>0);
            ResetButton.Visibility=Visibility.Visible;
            Hint.Visibility=Visibility.Collapsed;
            Frame(this,new RoutedEventArgs());
            if(cards.Length>0){Draw();PickCentre();}
            Draw();
            return true;
        }
        catch(Exception e){Status.Text="Could not open model. "+e.Message;return false;}
        finally{busy=false;OpenButton.IsEnabled=true;Panel.IsEnabled=hull!=null;}
    }

    void Lighting(object sender,RoutedEventArgs e)
    {
        if(Light==null)return;
        if(Studio){
            double az=(135+(view.sky_contrast>0?Rig.Value+view.studio_angle:0))*Math.PI/180;
            // WPF approximates the sky gradient with its first diffuse lobe.
            double el=Math.Asin(.6);
            key.Direction=new Vector3D(Math.Cos(el)*Math.Cos(az),-Math.Sin(el),-Math.Cos(el)*Math.Sin(az));
            byte intensity=(byte)Math.Min(255,Math.Sqrt(view.sky_strength)*(48+74*view.sky_contrast));
            key.Color=Color.FromRgb(intensity,intensity,intensity);
            return;
        }
        key.Color=Colors.White;
        double a=(IsClay ? Rig.Value-40 : Light.Value)*Math.PI/180;
        key.Direction=new Vector3D(Math.Sin(a),-.8,-Math.Cos(a));
    }

    void ViewChanged(object sender,RoutedEventArgs e){if(!busy)Draw();}

    void Draw()
    {
        if(hull==null || Materials.SelectedIndex<0)return;
        int current=Materials.SelectedIndex;
        scene.Children.Clear();
        visibleMeshes.Clear();
        byte fill=(byte)Math.Min(255,Math.Sqrt(view.sky_strength)*(118-46*view.sky_contrast));
        scene.Children.Add(new AmbientLight(Studio?Color.FromRgb(fill,fill,fill):Color.FromRgb(94,94,105)));
        scene.Children.Add(key);
        int missing=0;
        for(int i=0;i<hull.Groups.Length;i++)
        {
            var slot=hull.Data.materials[i];
            Brush? Channel(Map? map,int k,TextBlock label)
            {
                ImageBrush? brush=null;
                string description="None";
                if(Original.IsChecked!=true && edits.TryGetValue((i,k),out var edit))
                {
                    brush=edit.brush;description="• "+Path.GetFileName(edit.file);
                }
                else if(map!=null)
                {
                    if(map.path!=null)hull.Images.TryGetValue(map.path,out brush);
                    description=brush!=null?Path.GetFileName(map.path!):map.name+" · "+(map.path==null?map.status:"unreadable");
                    if(brush==null && slot.faces>0)missing++;
                }
                if(i==current){label.Text=description;label.ToolTip=description;}
                return brush;
            }
            var diffuse=Channel(slot.diffuse,0,Diffuse);
            var glow=Channel(slot.illumination,1,Glow);
            if(slot.faces==0 || (Solo.IsChecked==true && current!=i))continue;
            if(view.mode!="textured"){DrawInspection(i);continue;}
            visibleMeshes.Add(hull.Groups[i],i);
            var group=new MaterialGroup();
            var d=diffuse??Brushes.SlateGray;
            if(Mode.SelectedIndex is 0 or 3)
                group.Children.Add(new DiffuseMaterial(Mode.SelectedIndex==3?Brushes.LightGray:d));
            else group.Children.Add(new DiffuseMaterial(Brushes.Black));
            if(Mode.SelectedIndex==1)group.Children.Add(new EmissiveMaterial(d));
            if(Mode.SelectedIndex is 0 or 2 && glow!=null)
            {
                Brush light=Mode.SelectedIndex==0 && Tint.IsChecked==true && diffuse is ImageBrush paint && glow is ImageBrush map
                    ? Tinted(paint,map) : glow;
                group.Children.Add(new EmissiveMaterial(light));
            }
            scene.Children.Add(new GeometryModel3D(hull.Groups[i],group){BackMaterial=group});
        }
        ProjectStamp();
        Status.Text=$"{(Original.IsChecked==true?"Originals":edits.Count+" overrides")}    /    {missing} unresolved active maps    /    {hull.Data.model}";
    }

    void Frame(object sender,RoutedEventArgs e)
    {
        if(hull==null)return;
        var b=hull.Bounds;
        focus=new Point3D(b.X+b.SizeX/2,b.Y+b.SizeY/2,b.Z+b.SizeZ/2);
        radius=new Vector3D(b.SizeX,b.SizeY,b.SizeZ).Length/2;
        yaw=.46;pitch=.54;
        distance=radius*3.25*Math.Max(1,CanvasArea.ActualWidth/Math.Max(1,CanvasArea.ActualHeight)*.7);
        PlaceCamera();
    }

    void PlaceCamera()
    {
        var dir=new Vector3D(Math.Sin(yaw)*Math.Cos(pitch),Math.Sin(pitch),Math.Cos(yaw)*Math.Cos(pitch));
        camera.Position=focus+dir*distance;
        camera.LookDirection=-dir;
        camera.UpDirection=new Vector3D(-Math.Sin(yaw)*Math.Sin(pitch),Math.Cos(pitch),-Math.Cos(yaw)*Math.Sin(pitch));
        camera.NearPlaneDistance=radius*.001;
        camera.FarPlaneDistance=radius*100;
    }

    void StartDrag(object sender,MouseButtonEventArgs e)
    {
        if(hull==null)return;
        if(atlas==null && cards.Length>0 && e.ChangedButton==MouseButton.Left && Keyboard.Modifiers.HasFlag(ModifierKeys.Shift))
        {
            Pick(e.GetPosition(Viewport));
            return;
        }
        last=e.GetPosition(CanvasArea);pan=e.ChangedButton!=MouseButton.Left;
        CanvasArea.CaptureMouse();
    }
    void PanBy(Vector delta)
    {
        if(CanvasArea.ActualWidth<=0 || CanvasArea.ActualHeight<=0)return;
        var right=Vector3D.CrossProduct(camera.LookDirection,camera.UpDirection);right.Normalize();
        var up=Vector3D.CrossProduct(right,camera.LookDirection);
        focus+=(-right*delta.X+up*delta.Y)*distance*.768/CanvasArea.ActualWidth;
    }
    void Drag(object sender,MouseEventArgs e)
    {
        if(!CanvasArea.IsMouseCaptured)return;
        var p=e.GetPosition(CanvasArea);var delta=p-last;last=p;
        if(pan)PanBy(delta);
        else {yaw-=delta.X*.008;pitch+=delta.Y*.008;}
        PlaceCamera();
    }
    void StopDrag(object sender,MouseButtonEventArgs e)=>CanvasArea.ReleaseMouseCapture();
    void Zoom(object sender,MouseWheelEventArgs e)
    {
        if(hull==null)return;
        distance=Math.Clamp(distance*Math.Pow(.88,e.Delta/120.0),radius*.025,radius*60);
        PlaceCamera();
    }

    async void Open(object sender,RoutedEventArgs e)
    {
        var picker=new OpenFileDialog{Filter="Starfleet Command model|*.mod"};
        if(picker.ShowDialog(this)==true)await ShowModel(picker.FileName);
    }
    async void OnDrop(object sender,DragEventArgs e)
    {
        if(e.Data.GetData(DataFormats.FileDrop) is not string[] files || files.Length!=1 || busy)return;
        if(Path.GetExtension(files[0]).Equals(".json",StringComparison.OrdinalIgnoreCase))
        {
            if(hull==null){Status.Text="Open a model first.";return;}
            await LoadArt(files[0],0,false);
        }
        else await ShowModel(files[0]);
    }
    void SetMap(int channel,string path)
    {
        tints.Clear();
        edits[(Materials.SelectedIndex,channel)]=(path,Hull.Texture(path));
        liveRevision++;
        Original.IsChecked=false;Draw();
    }
    void Replace(object sender,RoutedEventArgs e)
    {
        var picker=new OpenFileDialog{Filter="Textures|*.bmp;*.png;*.jpg;*.jpeg;*.tif;*.tiff"};
        if(picker.ShowDialog(this)!=true)return;
        try{SetMap(int.Parse((string)((Button)sender).Tag),picker.FileName);}
        catch(Exception ex){Status.Text="Could not read texture. "+ex.Message;}
    }
    void Restore(object sender,RoutedEventArgs e){edits.Clear();tints.Clear();ClearArt(sender,e);}
    async void Reload(object sender,RoutedEventArgs e)
    {
        if(busy || hull==null)return;
        try
        {
            if(atlas!=null){await LoadAtlas();return;}
            if(ArtPanel.IsVisible && packPath!=null){await LoadArt(packPath,turns,mirror);return;}
            var replacements=edits.ToDictionary(x=>x.Key,x=>(x.Value.file,Hull.Texture(x.Value.file)));
            var originals=hull.Images.Keys.ToDictionary(x=>x,Hull.Texture,StringComparer.OrdinalIgnoreCase);
            liveRevision++;
            foreach(var pair in replacements)edits[pair.Key]=pair.Value;
            tints.Clear();hull=hull with {Images=originals};Draw();
        }
        catch(Exception ex){Status.Text="Reload failed. Previous textures retained. "+ex.Message;}
    }
    void Keys(object sender,KeyEventArgs e)
    {
        if(busy || hull==null)return;
        if(ClayColour.IsKeyboardFocused){
            if(e.Key==Key.Enter){ChangeInspection(sender,e);e.Handled=true;}
            return;
        }
        if(e.Key==Key.F)Frame(sender,e);
        else if(e.Key==Key.F5)Reload(sender,e);
        else if(e.Key==Key.Space){Original.IsChecked=Original.IsChecked!=true;Draw();}
        else return;
        e.Handled=true;
    }
}
