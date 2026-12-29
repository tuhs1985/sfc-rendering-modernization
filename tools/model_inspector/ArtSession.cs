using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

public partial class Inspector
{
    // Only the child explicitly started by the local stdio adapter enters here.
    async Task ArtSession()
    {
        HeaderLabel.Text="//  MCP INSPECTOR";
        Title+="   /   Art agent connected";
        using var input=new StreamReader(Console.OpenStandardInput(),Encoding.UTF8);
        using var output=new StreamWriter(Console.OpenStandardOutput(),new UTF8Encoding(false)){AutoFlush=true};
        try
        {
            while(await input.ReadLineAsync() is string line)
            {
                object reply;
                try
                {
                    using var doc=JsonDocument.Parse(line);
                    var msg=doc.RootElement;
                    var name=msg.GetProperty("name").GetString()!;
                    var args=msg.GetProperty("args");
                    if(busy || rendering || CanvasArea.IsMouseCaptured)
                        throw new InvalidOperationException("Inspector busy. Retry once the current edit finishes.");
                    reply=await ArtCommand(name,args);
                }
                catch(Exception ex){reply=new {error=ex.Message};}
                await output.WriteLineAsync(JsonSerializer.Serialize(reply));
            }
        }
        catch(IOException){ /* Host disconnected. */ }
        finally {if(IsVisible)Close();}
    }

    object ArtState()=>new {
        model=hull==null?null:Path.GetFileName(hull.Data.model),pack=packPath==null?null:Path.GetFileName(Path.GetDirectoryName(packPath)),
        stamps=cards.Select(c=>new {c.id,tiers=c.levels.Length,c.width}),
        atlas=AtlasState(),
        selected=Stamps.SelectedItem as string,tier=(int)Tier.Value,scale=Scale.Value,turns,mirror,
        anchor=anchor==null?null:new[]{anchor.point.X,anchor.point.Y,anchor.point.Z},
        focus=new[]{focus.X,focus.Y,focus.Z},yaw=yaw*180/Math.PI,pitch=pitch*180/Math.PI,distance,
        quality_scale=scaleChoice,quality_sampling=filterChoice,quality_preset=QualityPreset.SelectedItem,
        quality_interior_aa=requestedInterior,snapshot_effective_interior_aa=snapshotInterior,effective_interior_aa=live!=null?effectiveInterior:snapshotInterior,
        quality_aa=requestedAA,snapshot_effective_aa=snapshotEffectiveAA,effective_aa=live!=null?effectiveAA:snapshotEffectiveAA,profile=ProfileLabel.Text,lights=Rig.Value,original=Original.IsChecked==true,
        live=live!=null,gpu=live!=null && useGpu,shownGeneration,viewport=new[]{Viewport.ActualWidth,Viewport.ActualHeight}
    };

    async Task<object> ArtCommand(string name,JsonElement a)
    {
        if(name=="get_state")return ArtState();
        if(name=="load_model")
        {
            if(!await ShowModel(a.GetProperty("path").GetString()!))throw new IOException(Status.Text);
            return ArtState();
        }
        if(hull==null)throw new InvalidOperationException("Load a model first.");
        async Task ReadPack(string file,int rotation,bool reflected)
        {
            var prior=cards;
            await LoadArt(file,rotation,reflected);
            if(prior==cards)throw new IOException(Status.Text);
        }
        switch(name)
        {
            case "load_atlas":
                await LoadAtlas(a.TryGetProperty("layout",out var layout)?layout.GetInt32()-1:0);
                break;
            case "atlas_control":
                await ControlAtlas(a);
                break;
            case "load_material_pack":
                await ReadPack(a.GetProperty("path").GetString()!,0,false);
                break;
            case "place_damage":
                if(atlas!=null)throw new InvalidOperationException("Return to manual mode first.");
                if(cards.Length==0 || packPath==null)throw new InvalidOperationException("Load artwork first.");
                int index=a.TryGetProperty("stamp",out var stamp)?Array.FindIndex(cards,c=>c.id==stamp.GetString()):Stamps.SelectedIndex;
                if(index<0)throw new ArgumentException("Unknown stamp. Check get_state.");
                int tier=a.TryGetProperty("tier",out var level)?level.GetInt32():(int)Tier.Value;
                if(tier>cards[index].levels.Length)throw new ArgumentException("Unavailable tier.");
                int rotation=a.TryGetProperty("turns",out var angle)?angle.GetInt32():turns;
                bool reflected=a.TryGetProperty("mirror",out var flip)?flip.GetBoolean():mirror;
                var previous=anchor;
                if(a.TryGetProperty("x",out var x)){
                    UpdateLayout();
                    if(!Pick(new Point(x.GetDouble()*Viewport.ActualWidth,a.GetProperty("y").GetDouble()*Viewport.ActualHeight)))
                        throw new ArgumentException("No hull under that point.");
                }
                if(tier>0 && anchor==null)throw new ArgumentException("Choose a point on the ship.");
                var id=cards[index].id;
                if(rotation!=turns || reflected!=mirror){
                    try {await ReadPack(packPath,rotation,reflected);}
                    catch {anchor=previous;throw;}
                }
                index=Array.FindIndex(cards,c=>c.id==id);
                if(index<0 || tier>cards[index].levels.Length)throw new ArgumentException("Artwork changed. Reload pack.");
                Stamps.SelectedIndex=index;
                Tier.Value=tier;
                if(a.TryGetProperty("scale",out var scale))Scale.Value=scale.GetDouble();
                Original.IsChecked=false;
                Draw();
                break;
            case "orbit_camera":
                if(a.TryGetProperty("reset",out var reset) && reset.GetBoolean())Frame(this,new RoutedEventArgs());
                if(a.TryGetProperty("yaw",out var az))yaw=az.GetDouble()*Math.PI/180;
                if(a.TryGetProperty("pitch",out var el))pitch=el.GetDouble()*Math.PI/180;
                if(a.TryGetProperty("zoom",out var zoom))distance=radius*3.25*Math.Max(1,CanvasArea.ActualWidth/Math.Max(1,CanvasArea.ActualHeight)*.7)/zoom.GetDouble();
                PlaceCamera();
                break;
            case "pan_camera":
                UpdateLayout();
                if(CanvasArea.ActualWidth<=0 || CanvasArea.ActualHeight<=0)
                    throw new InvalidOperationException("Viewport unavailable.");
                PanBy(new Vector(a.GetProperty("dx").GetDouble()*CanvasArea.ActualWidth,
                                 a.GetProperty("dy").GetDouble()*CanvasArea.ActualHeight));
                PlaceCamera();
                break;
            case "set_ship_quality":
                SelectQuality(a.GetProperty("quality_scale").GetString(),a.GetProperty("quality_sampling").GetString());
                break;
            case "set_interior_aa":
                var internalMode=Array.IndexOf(InteriorNames,a.GetProperty("mode").GetString());
                if(internalMode<0)throw new ArgumentException("Invalid interior AA mode.");
                InteriorAA.SelectedIndex=internalMode;
                break;
            case "set_ship_aa":
                var aa=a.GetProperty("mode").GetString();
                if(aa!="Off" && aa!="Triangle coverage")throw new ArgumentException("Invalid ship AA mode.");
                ShipAA.SelectedIndex=aa=="Triangle coverage"?1:0;
                break;
            case "set_lighting":
                Rig.Value=a.GetProperty("degrees").GetDouble();
                break;
            case "set_live":
                bool start=a.GetProperty("enabled").GetBoolean();
                if(start!=(live!=null))LiveButton.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Button.ClickEvent));
                var end=DateTime.UtcNow.AddSeconds(100);
                while(start?live!=null && LiveImage.Source==null:live!=null){
                    if(DateTime.UtcNow>end)throw new TimeoutException("Live preview timed out.");
                    await Task.Delay(50);
                }
                if(start!=(live!=null))throw new IOException(Status.Text);
                break;
            case "capture_render":
                if(atlas!=null && a.GetProperty("backend").GetString()!="ue")
                    throw new InvalidOperationException("Prepared atlas requires UE capture.");
                var state=ArtState();
                if(a.GetProperty("backend").GetString()=="ue"){
                    rendering=true;
                    try {var rendered=await SnapshotUE();return new {state=ArtState(),png=rendered};}
                    finally {rendering=false;}
                }
                if(live!=null)throw new InvalidOperationException("Stop live UE first for a fast-view capture.");
                UpdateLayout();
                double factor=Math.Min(1,Math.Min(1920/CanvasArea.ActualWidth,1080/CanvasArea.ActualHeight));
                var bmp=new RenderTargetBitmap((int)(CanvasArea.ActualWidth*factor),(int)(CanvasArea.ActualHeight*factor),
                    96*factor,96*factor,PixelFormats.Pbgra32);
                bmp.Render(CanvasArea);
                var png=new PngBitmapEncoder();
                png.Frames.Add(BitmapFrame.Create(bmp));
                using(var stream=new MemoryStream()){
                    png.Save(stream);
                    return new {state,png=stream.ToArray()};
                }
            default:throw new ArgumentException("Unsupported inspector operation.");
        }
        return ArtState();
    }
}
