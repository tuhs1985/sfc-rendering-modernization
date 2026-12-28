using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Media.Media3D;
using Microsoft.Win32;

public partial class Inspector
{
    record Card(string id,double? width,Dictionary<string,byte[]>[] levels);
    record Anchor(Point3D point,Vector3D normal,Vector3D right,int slot,int triangle);
    Card[] cards=[];
    Anchor? anchor;
    string? packPath;
    int turns;
    bool mirror;

    readonly string[] channels=["combined","color","alpha","illumination","roughness","normal","height"];
    readonly Dictionary<(ImageBrush,ImageBrush),ImageBrush> tints=new();

    // Original grey illumination maps supply intensity. Use the matching paint at the same UV.
    ImageBrush Tinted(ImageBrush paint,ImageBrush light)
    {
        if(tints.TryGetValue((paint,light),out var result))return result;
        var a=new FormatConvertedBitmap((BitmapSource)paint.ImageSource,PixelFormats.Bgra32,null,0);
        var b=new FormatConvertedBitmap((BitmapSource)light.ImageSource,PixelFormats.Bgra32,null,0);
        int w=b.PixelWidth,h=b.PixelHeight;
        var p=new byte[checked(a.PixelWidth*a.PixelHeight*4)];
        var q=new byte[checked(w*h*4)];
        a.CopyPixels(p,a.PixelWidth*4,0);
        b.CopyPixels(q,w*4,0);
        for(int y=0;y<h;y++)
        for(int x=0;x<w;x++)
        {
            int i=(y*w+x)*4;
            int j=((int)((y+.5)*a.PixelHeight/h)*a.PixelWidth+(int)((x+.5)*a.PixelWidth/w))*4;
            for(int c=0;c<3;c++)q[i+c]=(byte)((q[i+c]*p[j+c]+127)/255);
        }
        result=new ImageBrush{TileMode=light.TileMode,ViewportUnits=light.ViewportUnits,Viewport=light.Viewport};
        result.ImageSource=BitmapSource.Create(w,h,96,96,PixelFormats.Bgra32,null,q,w*4);
        result.Freeze();
        return tints[(paint,light)]=result;
    }

    void SwitchPage(object sender,RoutedEventArgs e)
    {
        bool art=sender==ArtTab;
        HullPanel.Visibility=art?Visibility.Collapsed:Visibility.Visible;
        ArtPanel.Visibility=art?Visibility.Visible:Visibility.Collapsed;
        ArtTab.Background=art?Brushes.PowderBlue:Brushes.CadetBlue;
        HullTab.Background=art?Brushes.CadetBlue:Brushes.PowderBlue;
    }

    async void OpenArt(object sender,RoutedEventArgs e)
    {
        var picker=new OpenFileDialog{Filter="Artwork manifest |*.json"};
        if(picker.ShowDialog(this)==true)await LoadArt(picker.FileName,0,false);
    }
    async void Turn(object sender,RoutedEventArgs e)
    {
        if(packPath!=null)await LoadArt(packPath,(turns+1)%4,mirror);
    }
    async void Flip(object sender,RoutedEventArgs e)
    {
        if(packPath!=null)await LoadArt(packPath,turns,!mirror);
    }

    async Task LoadArt(string path,int rotation,bool reflected)
    {
        if(busy || hull==null)return;
        busy=true;
        Panel.IsEnabled=OpenButton.IsEnabled=false;
        Status.Text="Reading artwork…";
        try
        {
            var raw=await Hull.Read("artwork.py",Path.GetFullPath(path),rotation.ToString(),reflected?"1":"0");
            var next=await Task.Run(()=>JsonSerializer.Deserialize<Card[]>(raw)!);
            var selected=Stamps.SelectedItem as string;
            var channel=ArtMode.SelectedItem;
            bool fresh=packPath!=path || cards.Length==0 || cards[0].levels.Length!=next[0].levels.Length;
            if(atlas!=null)ManualMode();
            liveRevision++;
            cards=next;
            packPath=path;turns=rotation;mirror=reflected;
            PackLabel.Text=$"{Path.GetFileName(Path.GetDirectoryName(path))}   /   {turns*90}°"+(mirror?"   /   mirrored":"");
            Stamps.ItemsSource=cards.Select(c=>c.id).ToArray();
            Stamps.SelectedIndex=Math.Max(0,Array.FindIndex(cards,c=>c.id==selected));
            ArtMode.ItemsSource=channels;
            ArtMode.SelectedIndex=Math.Max(0,Array.IndexOf(channels,channel as string));
            bool single=cards[0].levels.Length==1;
            ProgressLabels.Visibility=single?Visibility.Collapsed:Visibility.Visible;
            StaticLabel.Visibility=single?Visibility.Visible:Visibility.Collapsed;
            Tier.Maximum=cards[0].levels.Length;
            if(fresh){Tier.Value=Tier.Maximum;Scale.Value=1;}
            ArtControls.IsEnabled=true;
            SwitchPage(ArtTab,new RoutedEventArgs());
            Original.IsChecked=false;
            if(anchor==null)PickCentre();
            Draw();
        }
        catch(Exception ex){Status.Text="Previous view retained. "+ex.Message;}
        finally{busy=false;Panel.IsEnabled=OpenButton.IsEnabled=true;}
    }

    void ClearArt(object sender,RoutedEventArgs e)
    {
        cards=[];packPath=null;anchor=null;
        Tile.Source=null;ArtInfo.Text="";
        ArtControls.IsEnabled=false;
        Stamps.ItemsSource=null;
        PackLabel.Text="Drop pack.json or a static index.json here.";
        Original.IsChecked=false;
        Draw();
    }
    void ArtChanged(object sender,RoutedEventArgs e)
    {
        if(!busy && cards.Length>0){Original.IsChecked=false;Draw();}
    }

    void PickCentre()
    {
        UpdateLayout();
        // Choose a visible patch with room around it. The bounds centre often hits a strut.
        double best=-1;
        Anchor? choice=null;
        var view=camera.LookDirection;view.Normalize();
        for(int y=-3;y<=3;y++)
        for(int x=-6;x<=6;x++)
        {
            var centre=new Point(Viewport.ActualWidth*.5+x*Viewport.ActualHeight*.05,
                                 Viewport.ActualHeight*(.5+y*.05));
            if(!Pick(centre))continue;
            var candidate=anchor!;
            double score=-Vector3D.DotProduct(candidate.normal,view)-.012*(x*x+y*y);
            for(int k=0;k<8;k++)
            {
                double angle=k*Math.PI/4;
                if(Pick(centre+new Vector(Math.Cos(angle),Math.Sin(angle))*Viewport.ActualHeight*.06)
                   && (candidate.point-anchor!.point).Length<radius*.35)
                    score+=.5*Math.Max(0,Vector3D.DotProduct(candidate.normal,anchor.normal));
            }
            if(score>best){best=score;choice=candidate;}
        }
        anchor=choice;
    }

    bool Pick(Point where)
    {
        RayMeshGeometry3DHitTestResult? hit=null;
        VisualTreeHelper.HitTest(Viewport,null,r=>{
            if(r is RayMeshGeometry3DHitTestResult h && visibleMeshes.ContainsKey(h.MeshHit))
            {hit=h;return HitTestResultBehavior.Stop;}
            return HitTestResultBehavior.Continue;
        },new PointHitTestParameters(where));
        if(hit==null)return false;
        var p=hit.MeshHit.Positions;
        var n=Vector3D.CrossProduct(p[hit.VertexIndex2]-p[hit.VertexIndex1],p[hit.VertexIndex3]-p[hit.VertexIndex1]);
        if(n.LengthSquared<1e-18)return false;
        n.Normalize();
        if(Vector3D.DotProduct(n,camera.LookDirection)>0)n=-n;
        var right=Vector3D.CrossProduct(camera.LookDirection,camera.UpDirection);
        right-=Vector3D.DotProduct(right,n)*n;
        if(right.LengthSquared<1e-16)return false;
        right.Normalize();
        anchor=new(hit.PointHit,n,right,visibleMeshes[hit.MeshHit],hit.VertexIndex1/3);
        if(!busy){Original.IsChecked=false;Draw();}
        return true;
    }

    void ProjectStamp()
    {
        if(cards.Length==0 || Stamps.SelectedIndex<0 || ArtMode.SelectedIndex<0)return;
        var card=cards[Stamps.SelectedIndex];
        int tier=(int)Tier.Value;
        string channel=channels[ArtMode.SelectedIndex];
        Tile.Source=null;
        if(tier==0){ArtInfo.Text="Repaired hull";return;}
        var maps=card.levels[tier-1];
        if(!maps.TryGetValue(channel,out var bytes))
        {ArtInfo.Text=channel+" unavailable for this tier.";return;}
        using var stream=new MemoryStream(bytes);
        var bmp=BitmapFrame.Create(stream,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
        Tile.Source=bmp;
        var missing=channels.Where(k=>!maps.ContainsKey(k)).ToArray();
        ArtInfo.Text=$"{bmp.PixelWidth} × {bmp.PixelHeight}   /   {(card.width??10)*Scale.Value:0.##} m   /   {Scale.Value:0.##}×"+(card.width==null?"   (preview size)":"")+
            (missing.Length==0?"":"   /   Missing "+string.Join(", ",missing));
        if(anchor==null){ArtInfo.Text+="   /   Shift-click hull to place.";return;}
        if(!ShowDamage || Original.IsChecked==true)return;
        var mesh=Patch(anchor,bmp.PixelWidth,bmp.PixelHeight);
        if(mesh.Positions.Count==0)return;
        var texture=new ImageBrush(bmp){ViewportUnits=BrushMappingMode.Absolute,Viewport=new Rect(0,0,1,1),
            TileMode=TileMode.None,Stretch=Stretch.Fill};
        // WPF emission alone adds light without darkening the underlying hull.
        // First write the silhouette with the same alpha, then add the RGB once.
        var mat=new MaterialGroup();
        if(channel=="color")mat.Children.Add(new DiffuseMaterial(texture));
        else
        {
            mat.Children.Add(new DiffuseMaterial(texture){Color=Colors.Black});
            mat.Children.Add(new EmissiveMaterial(texture));
        }
        scene.Children.Add(new GeometryModel3D(mesh,mat){BackMaterial=mat});
    }

    void ResetScale(object sender,RoutedEventArgs e)=>Scale.Value=1;

    // Same FCA calibration as src/rendering/ue/ue_scene_units.h. Width is measured before rotation.
    internal static (double width,double height) StampSize(double metres,int w,int h,int turns)
    {
        double unitsPerPixel=metres*15.897722721099854/305.0/(turns%2==0?w:h);
        return (w*unitsPerPixel,h*unitsPerPixel);
    }

    // A local planar inspection patch, anchored in hull space across material and UV boundaries.
    MeshGeometry3D Patch(Anchor a,int w,int h)
    {
        var output=new MeshGeometry3D();
        var up=Vector3D.CrossProduct(a.normal,a.right);
        var (width,height)=StampSize((cards[Stamps.SelectedIndex].width??10)*Scale.Value,w,h,turns);
        double size=Math.Max(width,height);
        for(int slot=0;slot<hull!.Groups.Length;slot++)
        {
            if(Solo.IsChecked==true && slot!=Materials.SelectedIndex)continue;
            var p=hull.Groups[slot].Positions;
            for(int i=0;i<p.Count;i+=3)
            {
                var n=Vector3D.CrossProduct(p[i+1]-p[i],p[i+2]-p[i]);
                if(n.LengthSquared<1e-18)continue;
                n.Normalize();
                if(Vector3D.DotProduct(n,a.normal)<.25)continue;
                var poly=new List<Point3D>(3){p[i],p[i+1],p[i+2]};
                foreach(var axis in new[]{a.normal,-a.normal,a.right,-a.right,up,-up})
                {
                    double limit=axis==a.normal||axis==-a.normal?size*.15:
                                 axis==a.right||axis==-a.right?width*.5:height*.5;
                    if(poly.Count==0)break;
                    var next=new List<Point3D>();
                    var last=poly[^1];
                    double d=Vector3D.DotProduct(last-a.point,axis)-limit;
                    foreach(var v in poly)
                    {
                        double f=Vector3D.DotProduct(v-a.point,axis)-limit;
                        if((d>0)!=(f>0))next.Add(last+(v-last)*(d/(d-f)));
                        if(f<=0)next.Add(v);
                        last=v;d=f;
                    }
                    poly=next;
                }
                if(poly.Count<3)continue;
                int first=output.Positions.Count;
                foreach(var v in poly)
                {
                    output.Positions.Add(v+a.normal*radius*.0002);
                    output.Normals.Add(n);
                    output.TextureCoordinates.Add(new Point(.5+Vector3D.DotProduct(v-a.point,a.right)/width,
                                                            .5-Vector3D.DotProduct(v-a.point,up)/height));
                }
                for(int j=2;j<poly.Count;j++)
                {
                    output.TriangleIndices.Add(first);output.TriangleIndices.Add(first+j-1);output.TriangleIndices.Add(first+j);
                }
            }
        }
        return output;
    }
}
