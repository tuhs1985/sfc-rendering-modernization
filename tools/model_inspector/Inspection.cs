using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Media.Media3D;

public partial class Inspector
{
    record Inspection(string mode="textured",string shading="imported",string clay_colour="#B8B8B8",
                      string preset="matte",double roughness=.95,bool show_damage=false,
                      bool ambient_occlusion=false,bool contact_shadows=false,
                      string lighting="studio",bool spotlight=false,bool ground_shadow=false,
                      double studio_angle=0,
                      double sky_strength=1.6,double sky_contrast=0,double shadow_depth=.8,
                      double softness=12,
                      double spot_angle=45,
                      double spot_elevation=55,
                      double spot_strength=3);
    readonly bool effects=System.IO.File.Exists(System.IO.Path.Combine(
        Environment.GetEnvironmentVariable("SFC_INSPECT_ROOT")??"", "artifacts","inspector","u","clay-sky-v3"));
    record Entry(int id,string label,string colour);
    static readonly string[] modes={"textured","clay","clay_wireframe","normals","material_id","break_pieces"};
    readonly Dictionary<MeshGeometry3D,int> visibleMeshes=new();
    // One derived mesh per slot. Bound the cache even during continuous colour edits.
    record Surface(string mode,string shading,string tint,MeshGeometry3D mesh,Brush? map);
    readonly Dictionary<int,Surface> surfaces=new();
    Inspection view=new();
    int inspectionRevision;
    bool syncing;
    int[][] pieces=Array.Empty<int[]>();
    int[] ids=Array.Empty<int>();
    bool IsClay=>view.mode is "clay" or "clay_wireframe";
    bool Studio=>IsClay && view.lighting=="studio";
    bool ShowDamage=>view.mode=="textured" || IsClay && view.show_damage;

    void InspectHull()
    {
        surfaces.Clear();
        var p=hull!.Data;
        ids=p.piece_ids.Distinct().Order().ToArray();
        // Mirror the per-slot projection in Hull.Build, keeping source triangle order.
        var lists=p.materials.Select(_=>new List<int>()).ToArray();
        for(int i=0;i<p.piece_ids.Length;i++)lists[p.polygons[i][0]].Add(p.piece_ids[i]);
        pieces=lists.Select(x=>x.ToArray()).ToArray();
        if(ids.Length<2 && view.mode=="break_pieces")view=view with {mode="textured"};
        inspectionRevision++;
        SyncInspection();
    }

    static string Palette(int id)
    {
        // Odd multiplier permutes the 21-bit RGB cube, covering all 16-bit source IDs.
        int bits=unchecked(id*1296111+0x1E1A27);
        int Channel(int shift)=>48+((bits>>shift)&127)*3/2;
        return $"#{Channel(14):X2}{Channel(7):X2}{Channel(0):X2}";
    }
    static Color Colour(string hex)=>(Color)ColorConverter.ConvertFromString(hex);
    Entry[] Entries()=>view.mode switch {
        "break_pieces"=>ids.Select(i=>new Entry(i,$"Piece {i}",Palette(i))).ToArray(),
        "material_id"=>hull!.Data.materials.Select((m,i)=>new Entry(i,$"{i+1:00}   {m.diffuse?.name??"Untextured"}",Palette(i)))
            .Where(e=>hull.Data.materials[e.id].faces>0).ToArray(),
        _=>Array.Empty<Entry>()
    };

    object InspectionState()
    {
        var available=modes.Where(m=>m!="break_pieces" || ids.Length>1).ToArray();
        return new {view.mode,view.shading,view.clay_colour,view.roughness,view.show_damage,
            damage_visible=ShowDamage,light_degrees=(int)Rig.Value,
            view.ambient_occlusion,view.contact_shadows,view.lighting,view.spotlight,view.ground_shadow,
            active=new {studio=Studio,spotlight=Studio && view.spotlight,ground_shadow=Studio && view.ground_shadow,
                ambient_occlusion=IsClay && !Studio && view.ambient_occlusion,
                contact_shadows=IsClay && (!Studio || view.spotlight) && view.contact_shadows},
            specular=view.preset=="matte"?.1:.32,metallic=0,
            view.studio_angle,view.preset,view.sky_strength,view.sky_contrast,view.shadow_depth,view.softness,view.spot_angle,view.spot_elevation,view.spot_strength,
            revision=inspectionRevision,legend=Entries(),capabilities=new {
                fast=new {modes=available,studio="diffuse approximation",roughness="specular approximation",spotlight=false,ground_shadow=false,ambient_occlusion=false,contact_shadows=false},
                ue=new {modes=available,lumen_studio=effects,roughness="material",spotlight=effects,ground_shadow=effects,ambient_occlusion=effects,contact_shadows=effects}
            }};
    }

    void ApplyInspection(JsonElement a)
    {
        var next=view;
        if(a.TryGetProperty("preset",out var preset)){
            string finish=preset.GetString()!;
            if(finish is not ("matte" or "satin"))throw new ArgumentException("Unknown clay preset.");
            next=next with {preset=finish,roughness=finish=="matte"?.95:.65};
        }
        int light=(int)Rig.Value;
        foreach(var p in a.EnumerateObject()){
            var v=p.Value;
            switch(p.Name){
                case "preset":break;
                case "mode":next=next with {mode=v.GetString()!};break;
                case "shading":next=next with {shading=v.GetString()!};break;
                case "clay_colour":next=next with {clay_colour=v.GetString()!.ToUpperInvariant()};break;
                case "roughness":next=next with {roughness=v.GetDouble()};break;
                case "show_damage":next=next with {show_damage=v.GetBoolean()};break;
                case "lighting":next=next with {lighting=v.GetString()!};break;
                case "spotlight":next=next with {spotlight=v.GetBoolean()};break;
                case "ground_shadow":next=next with {ground_shadow=v.GetBoolean()};break;
                case "studio_angle":next=next with {studio_angle=v.GetDouble()};break;
                case "sky_contrast":next=next with {sky_contrast=v.GetDouble()};break;
                case "shadow_depth":next=next with {shadow_depth=v.GetDouble()};break;
                case "sky_strength":next=next with {sky_strength=v.GetDouble()};break;
                case "softness":next=next with {softness=v.GetDouble()};break;
                case "spot_angle":next=next with {spot_angle=v.GetDouble()};break;
                case "spot_elevation":next=next with {spot_elevation=v.GetDouble()};break;
                case "spot_strength":next=next with {spot_strength=v.GetDouble()};break;
                case "light_degrees":light=v.GetInt32();break;
                case "ambient_occlusion":next=next with {ambient_occlusion=v.GetBoolean()};break;
                case "contact_shadows":next=next with {contact_shadows=v.GetBoolean()};break;
                default:throw new ArgumentException("Unknown inspection control.");
            }
        }
        if(!modes.Contains(next.mode) || next.shading is not ("faceted" or "imported") ||
           !Regex.IsMatch(next.clay_colour,@"\A#[0-9A-F]{6}\z") ||
           !(next.roughness>=0 && next.roughness<=1) || light is <-180 or >180)
            throw new ArgumentException("Check inspection settings. Use #RRGGBB for clay colour.");
        if(next.lighting is not ("studio" or "profile") ||
           !(next.studio_angle>=-180 && next.studio_angle<=180) ||
           !(next.sky_contrast>=0 && next.sky_contrast<=1) ||
           !(next.shadow_depth>=0 && next.shadow_depth<=1) ||
           !(next.sky_strength>=0 && next.sky_strength<=5) ||
           !(next.softness>=0 && next.softness<=20) ||
           !(next.spot_angle>=-180 && next.spot_angle<=180) ||
           !(next.spot_elevation>=5 && next.spot_elevation<=85) ||
           !(next.spot_strength>=0 && next.spot_strength<=10))
            throw new ArgumentException("Invalid studio lighting settings.");
        if((a.TryGetProperty("spotlight",out _) || a.TryGetProperty("ground_shadow",out _)) &&
            (!effects || next.mode is not ("clay" or "clay_wireframe") || next.lighting!="studio"))
            throw new ArgumentException("Spotlight and ground require UE studio clay.");
        bool ueControl=a.TryGetProperty("ambient_occlusion",out _) || a.TryGetProperty("contact_shadows",out _);
        if(ueControl && (!effects || next.mode is not ("clay" or "clay_wireframe")))
            throw new ArgumentException("Use Clay with the matching UE effects build.");
        if(next.lighting=="studio" && a.TryGetProperty("ambient_occlusion",out _) && next.ambient_occlusion)
            throw new ArgumentException("Lumen provides sky occlusion. Select profile for separate AO.");
        if(next.lighting=="studio" && a.TryGetProperty("contact_shadows",out _) && next.contact_shadows && !next.spotlight)
            throw new ArgumentException("Enable the studio spotlight for contact shadows.");
        if(next.mode=="break_pieces" && ids.Length<2)
            throw new ArgumentException("No separate break pieces. Open a MOD with multiple piece IDs.");
        if(view!=next || Rig.Value!=light)inspectionRevision++;
        view=next;
        SyncInspection(light);
        Lighting(this,new RoutedEventArgs());
        Draw();
    }

    void SyncInspection(int? light=null)
    {
        syncing=true;
        try{
            if(light!=null)Rig.Value=light.Value;
            InspectionMode.SelectedIndex=Array.IndexOf(modes,view.mode);
            Faceted.IsChecked=view.shading=="faceted";
            ClayColour.Text=view.clay_colour;
            Finish.SelectedIndex=view.preset=="matte"?0:1;
            Rough.Value=view.roughness;
            ClayDamage.IsChecked=view.show_damage;
            StudioToggle.IsChecked=view.lighting=="studio";
            StudioOptions.Visibility=Studio?Visibility.Visible:Visibility.Collapsed;
            Spotlight.IsChecked=view.spotlight;
            Receiver.IsChecked=view.ground_shadow;
            Spotlight.IsEnabled=Receiver.IsEnabled=effects;
            SpotOptions.Visibility=view.spotlight?Visibility.Visible:Visibility.Collapsed;
            Studio_studio_angle.Value=view.studio_angle;
            Studio_sky_strength.Value=view.sky_strength;
            Studio_sky_contrast.Value=view.sky_contrast;
            Studio_shadow_depth.Value=view.shadow_depth;
            Studio_studio_angle.IsEnabled=view.sky_contrast>0 || view.spotlight;
            Studio_softness.Value=view.softness;
            Studio_spot_angle.Value=view.spot_angle;
            Studio_spot_elevation.Value=view.spot_elevation;
            Studio_spot_strength.Value=view.spot_strength;
            Occlusion.IsEnabled=effects && !Studio;
            Contact.IsEnabled=effects && (!Studio || view.spotlight);
            Occlusion.IsChecked=!Studio && view.ambient_occlusion;
            Contact.IsChecked=(!Studio || view.spotlight) && view.contact_shadows;
            Faceted.Visibility=IsClay || view.mode=="normals"?Visibility.Visible:Visibility.Collapsed;
            ClayOptions.Visibility=IsClay?Visibility.Visible:Visibility.Collapsed;
            TextureOptions.Visibility=view.mode=="textured"?Visibility.Visible:Visibility.Collapsed;
            Legend.Children.Clear();
            foreach(var entry in Entries())
                Legend.Children.Add(new TextBlock{Text="■   "+entry.label,Foreground=new SolidColorBrush(Colour(entry.colour)),TextTrimming=TextTrimming.CharacterEllipsis});
            if(view.mode=="normals")Legend.Children.Add(new TextBlock{Text="Model XYZ → RGB   /   Magenta = invalid",Foreground=Brushes.White});
        } finally {syncing=false;}
    }

    void ChangeInspection(object sender,RoutedEventArgs e)
    {
        if(syncing || hull==null || InspectionMode.SelectedIndex<0)return;
        if(sender==ClayColour && ClayColour.Text==view.clay_colour)return;
        try{
            if(sender==Finish){
                ApplyInspection(JsonSerializer.SerializeToElement(new {preset=Finish.SelectedIndex==0?"matte":"satin"}));
                return;
            }
            if(sender==StudioToggle){
                ApplyInspection(JsonSerializer.SerializeToElement(new {lighting=StudioToggle.IsChecked==true?"studio":"profile"}));
                return;
            }
            if(sender==Spotlight || sender==Receiver){
                ApplyInspection(JsonSerializer.SerializeToElement(new {spotlight=Spotlight.IsChecked==true,ground_shadow=Receiver.IsChecked==true}));
                return;
            }
            if(sender is Slider slider && slider.Tag is string control){
                ApplyInspection(JsonSerializer.SerializeToElement(new Dictionary<string,double>{{control,slider.Value}}));
                return;
            }
            if(sender==Occlusion || sender==Contact){
                ApplyInspection(sender==Occlusion
                    ?JsonSerializer.SerializeToElement(new {ambient_occlusion=Occlusion.IsChecked==true})
                    :JsonSerializer.SerializeToElement(new {contact_shadows=Contact.IsChecked==true}));
                return;
            }
            ApplyInspection(JsonSerializer.SerializeToElement(new {
                mode=modes[InspectionMode.SelectedIndex],shading=Faceted.IsChecked==true?"faceted":"imported",
                clay_colour=ClayColour.Text,roughness=Rough.Value,show_damage=ClayDamage.IsChecked==true
            }));
        }catch(ArgumentException ex){SyncInspection();Status.Text=ex.Message;}
    }

    static Vector3D Unit(Vector3D n)=>n.Length>1e-10 && double.IsFinite(n.Length)?n/n.Length:new Vector3D();
    static Color NormalColour(Vector3D n)
    {
        static byte Component(double v)=>(byte)Math.Round(127.5*(1+Math.Clamp(v,-1,1)));
        return n.LengthSquared==0?Colors.Magenta:Color.FromRgb(Component(n.X),Component(n.Y),Component(n.Z));
    }
    static ImageBrush ImageMap(int size,byte[] pixels)
    {
        var bitmap=BitmapSource.Create(size,size,96,96,PixelFormats.Bgra32,null,pixels,size*4);
        var brush=new ImageBrush(bitmap){ViewportUnits=BrushMappingMode.Absolute,Viewport=new Rect(0,0,1,1)};
        brush.Freeze();
        return brush;
    }

    // Each triangle owns a padded tile. Depth testing is the same as for the hull.
    Brush DiagnosticMap(MeshGeometry3D mesh,int slot)
    {
        if(view.mode=="material_id")return new SolidColorBrush(Colour(Palette(slot)));
        bool wire=view.mode=="clay_wireframe";
        int tile=wire?128:8;
        var colours=view.mode=="break_pieces"?ids.ToDictionary(i=>i,i=>Colour(Palette(i))):null;
        int size=wire?tile:tile*(int)Math.Ceiling(Math.Sqrt(mesh.Positions.Count/3));
        var pixels=new byte[checked(size*size*4)];
        var clay=Colour(view.clay_colour);
        for(int j=0;j<mesh.Positions.Count;j+=3){
            int x=wire?0:j/3%(size/tile)*tile,y=wire?0:j/3/(size/tile)*tile;
            Point UV(int u,int v)=>new((x+u+.5)/size,(y+v+.5)/size);
            mesh.TextureCoordinates[j]=UV(1,1);
            mesh.TextureCoordinates[j+1]=UV(tile-2,1);
            mesh.TextureCoordinates[j+2]=UV(1,tile-2);
            if(wire && j!=0)continue;
            var colour=colours==null?clay:colours[pieces[slot][j/3]];
            var a=NormalColour(mesh.Normals[j]);
            var b=NormalColour(mesh.Normals[j+1]);
            var c=NormalColour(mesh.Normals[j+2]);
            for(int row=0;row<tile;row++)
            for(int col=0;col<tile;col++){
                var value=colour;
                if(wire && (row<=3 || col<=3 || row+col>=tile-4))value=Color.FromRgb(22,35,45);
                if(view.mode=="normals"){
                    double u=(col-1.0)/(tile-3),v=(row-1.0)/(tile-3);
                    byte Mix(byte l,byte m,byte r)=>(byte)Math.Clamp(Math.Round(l+(m-l)*u+(r-l)*v),0,255);
                    value=Color.FromRgb(Mix(a.R,b.R,c.R),Mix(a.G,b.G,c.G),Mix(a.B,b.B,c.B));
                }
                int offset=((row+y)*size+x+col)*4;
                pixels[offset]=value.B;pixels[offset+1]=value.G;pixels[offset+2]=value.R;pixels[offset+3]=255;
            }
        }
        return ImageMap(size,pixels);
    }

    Surface SurfaceFor(int slot)
    {
        var tint=view.mode=="clay_wireframe"?view.clay_colour:"";
        if(surfaces.TryGetValue(slot,out var cached) && cached.mode==view.mode &&
           cached.shading==view.shading && cached.tint==tint)return cached;
        var mesh=hull!.Groups[slot].Clone();
        var p=mesh.Positions;
        for(int i=0;i<p.Count;i+=3){
            var face=Unit(Vector3D.CrossProduct(p[i+1]-p[i],p[i+2]-p[i]));
            for(int k=i;k<i+3;k++){
                var n=view.shading=="faceted"?face:Unit(mesh.Normals[k]);
                mesh.Normals[k]=n;
            }
        }
        var map=view.mode=="clay"?null:DiagnosticMap(mesh,slot);
        mesh.Freeze();
        return surfaces[slot]=new Surface(view.mode,view.shading,tint,mesh,map);
    }

    void DrawInspection(int slot)
    {
        var surface=SurfaceFor(slot);
        var mesh=surface.mesh;
        var group=new MaterialGroup();
        Brush brush=surface.map??new SolidColorBrush(Colour(view.clay_colour));
        if(IsClay){
            group.Children.Add(new DiffuseMaterial(brush));
            double gloss=(1-view.roughness)*(view.preset=="matte"?.3:1);
            byte spec=(byte)(120*gloss);
            group.Children.Add(new SpecularMaterial(new SolidColorBrush(Color.FromRgb(spec,spec,spec)),4+120*gloss*gloss));
        }else{
            group.Children.Add(new DiffuseMaterial(Brushes.Black));
            group.Children.Add(new EmissiveMaterial(brush));
        }
        visibleMeshes.Add(mesh,slot);
        scene.Children.Add(new GeometryModel3D(mesh,group){BackMaterial=group});
    }
}
