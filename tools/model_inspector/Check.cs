using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

public partial class Inspector
{
    byte[] Snapshot(string? file=null)
    {
        UpdateLayout();
        int w=(int)CanvasArea.ActualWidth,h=(int)CanvasArea.ActualHeight;
        var image=new RenderTargetBitmap(w,h,96,96,PixelFormats.Pbgra32);
        image.Render(CanvasArea);
        if(file!=null)
        {
            var encoder=new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(image));
            using var stream=File.Create(file);
            encoder.Save(stream);
        }
        var pixels=new byte[w*h*4];
        image.CopyPixels(pixels,w*4,0);
        return pixels;
    }

    async Task Check(string path,string? pack,bool ue)
    {
        var folder=Path.Combine(Environment.GetEnvironmentVariable("SFC_INSPECT_ROOT")!,"artifacts","inspector","checks");
        Directory.CreateDirectory(folder);
        string log=Path.Combine(folder,Path.GetFileNameWithoutExtension(path)+".txt");
        try
        {
            if(!await ShowModel(path))throw new Exception(Status.Text);
            var original=Snapshot(Path.ChangeExtension(log,"png"));
            var window=new RenderTargetBitmap((int)ActualWidth,(int)ActualHeight,96,96,PixelFormats.Pbgra32);
            window.Render((System.Windows.Controls.DockPanel)Content);
            var shot=new PngBitmapEncoder();
            shot.Frames.Add(BitmapFrame.Create(window));
            using(var output=File.Create(log+".window.png"))shot.Save(output);
            File.WriteAllText(log,$"First render {startup.ElapsedMilliseconds} ms. {Status.Text}");
            int index=Array.FindIndex(hull!.Data.materials,m=>m.faces==hull.Data.materials.Max(x=>x.faces));
            Materials.SelectedIndex=index;
            Solo.IsChecked=true;Draw();
            var baseline=Snapshot();
            var cameraBefore=camera.Position;
            using var scratch=new TempImage(folder);
            scratch.Write(Colors.Red);
            SetMap(0,scratch.Path);
            var changed=Snapshot();
            if(changed.SequenceEqual(baseline))throw new Exception("Override invisible");
            // Drive the actual combo box, then the same update used by MCP.
            InspectionMode.SelectedIndex=Array.IndexOf(modes,"clay");
            UpdateLayout();
            var clay=Snapshot();
            if(view.mode!="clay" || clay.SequenceEqual(changed))throw new Exception("Desktop clay invisible");
            ApplyInspection(System.Text.Json.JsonSerializer.SerializeToElement(new {mode="textured"}));
            UpdateLayout();
            if(InspectionMode.SelectedIndex!=0 || !Snapshot().SequenceEqual(changed) ||
               !Solo.IsChecked.GetValueOrDefault() || camera.Position!=cameraBefore)
                throw new Exception("Clay displaced override, framing or material selection");
            ApplyInspection(System.Text.Json.JsonSerializer.SerializeToElement(new {mode="clay"}));
            UpdateLayout();
            if(!clay.SequenceEqual(Snapshot()))throw new Exception("Desktop/MCP clay mismatch");
            InspectionMode.SelectedIndex=0;
            UpdateLayout();
            File.AppendAllText(log," Desktop/MCP clay PASS.");
            scratch.Write(Colors.Blue);
            var timer=Stopwatch.StartNew();
            Reload(this,new RoutedEventArgs());
            var ms=timer.ElapsedMilliseconds;
            var reloaded=Snapshot();
            if(changed.SequenceEqual(reloaded))throw new Exception("Reload stale");
            File.WriteAllText(scratch.Path,"broken");
            Reload(this,new RoutedEventArgs());
            if(!Status.Text.StartsWith("Reload failed") || !reloaded.SequenceEqual(Snapshot()))
                throw new Exception("Failed reload changed view");
            Original.IsChecked=true;Draw();
            if(!baseline.SequenceEqual(Snapshot()))throw new Exception("Original mismatch");
            Restore(this,new RoutedEventArgs());
            Solo.IsChecked=false;Draw();
            if(!original.SequenceEqual(Snapshot()) || cameraBefore!=camera.Position)
                throw new Exception("Restore mismatch");
            if(await ShowModel(scratch.Path) || !original.SequenceEqual(Snapshot()))
                throw new Exception("Invalid model displaced working view");
            var realSize=StampSize(36.32,256,128,0);
            if(realSize!=StampSize(36.32,1024,512,0) ||
               realSize!=(StampSize(36.32,128,256,1).height,StampSize(36.32,128,256,1).width) ||
               Math.Abs(realSize.width/15.897722721099854-36.32/305)>1e-8)
                throw new Exception("Resolution or rotation changed real width");
            Tint.IsChecked=false;Draw();
            if(pack!=null && original.SequenceEqual(Snapshot()))throw new Exception("No illumination tint response");
            Tint.IsChecked=true;Draw();
            if(!original.SequenceEqual(Snapshot()))throw new Exception("Tint restore");
            if(pack!=null)
            {
                await LoadArt(pack,0,false);
                if(anchor==null || cards.Length==0)throw new Exception("No stamp: "+Status.Text);
                bool single=cards[0].levels.Length==1;
                var heavy=Snapshot(log+".heavy.png");
                if(ue)
                {
                    var timerUE=Stopwatch.StartNew();
                    await RenderSnapshot();
                    if(snapshot==null || !snapshot.IsVisible)throw new Exception(Status.Text);
                    var rendered=snapshot.Rendered;
                    var fileName=log+".ue.png";
                    snapshot.Width=420;
                    snapshot.Height=300;
                    snapshot.UpdateLayout();
                    snapshot.SaveTo(fileName);
                    using(var savedFile=File.OpenRead(fileName))
                    {
                        var savedFrame=BitmapFrame.Create(savedFile,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
                        if(savedFrame.PixelWidth!=rendered.PixelWidth || savedFrame.PixelHeight!=rendered.PixelHeight)
                            throw new Exception("Saved PNG was scaled");
                        byte[] Pixels(BitmapSource source){
                            var data=new byte[source.PixelWidth*source.PixelHeight*4];
                            new FormatConvertedBitmap(source,PixelFormats.Bgra32,null,0).CopyPixels(data,source.PixelWidth*4,0);
                            return data;
                        }
                        if(!Pixels(savedFrame).SequenceEqual(Pixels(rendered)))throw new Exception("Saved image changed");
                        File.AppendAllText(log,$" Saved PNG {rendered.PixelWidth}x{rendered.PixelHeight} PASS.");
                    }
                    if(new FileInfo(fileName).Length<4000)throw new Exception("Blank UE snapshot");
                    File.AppendAllText(log,$" UE {timerUE.ElapsedMilliseconds} ms.");
                    var previous=snapshot;
                    var saved=profilePath;
                    profilePath=scratch.Path;
                    await RenderSnapshot();
                    profilePath=saved;
                    if(snapshot!=previous || !previous.IsVisible || !Status.Text.StartsWith("Snapshot failed"))
                        throw new Exception("Failed UE render displaced snapshot");
                    previous.Close();
                    if(snapshot!=null || camera.Position!=cameraBefore)throw new Exception("Snapshot cleanup failed");
                    Draw();
                }
                window.Clear();
                window.Render((System.Windows.Controls.DockPanel)Content);
                var preview=new PngBitmapEncoder();
                preview.Frames.Add(BitmapFrame.Create(window));
                using(var file=File.Create(log+".art.png"))preview.Save(file);
                int dark=0;
                for(int i=0;i<heavy.Length;i+=4)if(heavy[i]+32<original[i])dark++;
                if(!single && dark<25)throw new Exception("No visible dark coverage: "+dark);
                File.AppendAllText(log,$" Dark pixels {dark}.");
                Scale.Value=2;
                if(heavy.SequenceEqual(Snapshot()))throw new Exception("Size stale");
                Scale.Value=1;
                if(!single)
                {
                    Tier.Value=1;
                    var light=Snapshot();
                    Tier.Value=2;
                    if(light.SequenceEqual(Snapshot()) || heavy.SequenceEqual(Snapshot()))throw new Exception("Stale tier");
                    Tier.Value=1;
                    if(!light.SequenceEqual(Snapshot()))throw new Exception("Repair failed");
                }
                Tier.Value=0;
                if(!original.SequenceEqual(Snapshot()))throw new Exception("Clean differs");
                Tier.Value=Tier.Maximum;
                for(int i=1;i<channels.Length;i++)
                {
                    ArtMode.SelectedIndex=i;
                    if(Tile.Source==null || (!single && original.SequenceEqual(Snapshot())))throw new Exception(channels[i]+" missing");
                }
                ArtMode.SelectedIndex=0;
                Original.IsChecked=true;Draw();
                if(!original.SequenceEqual(Snapshot()))throw new Exception("Art compare changed original");
                Original.IsChecked=false;Draw();
                if(!heavy.SequenceEqual(Snapshot()))throw new Exception("Art compare failed to restore");
                var first=Stamps.SelectedIndex;
                for(int k=0;k<cards.Length;k++)
                {
                    Stamps.SelectedIndex=k;
                    if(Tile.Source==null)throw new Exception("Missing stamp "+cards[k].id);
                }
                Stamps.SelectedIndex=first;
                await LoadArt(pack,1,true);
                var flipped=Snapshot();
                if(flipped.SequenceEqual(heavy))throw new Exception("Orientation stale");
                await LoadArt(scratch.Path,0,false);
                if(!flipped.SequenceEqual(Snapshot()))throw new Exception("Invalid pack displaced view");
                ClearArt(this,new RoutedEventArgs());
                if(!original.SequenceEqual(Snapshot()) || cameraBefore!=camera.Position)throw new Exception("Clear displaced view");
                File.AppendAllText(log," Art PASS.");
            }
            File.AppendAllText(log,$" Reload {ms} ms. PASS");
            Application.Current.Shutdown(0);
        }
        catch(Exception ex){File.AppendAllText(log,ex.ToString());Application.Current.Shutdown(1);}
    }

    sealed class TempImage(string folder) : IDisposable
    {
        public readonly string Path=System.IO.Path.Combine(folder,Guid.NewGuid()+".png");
        public void Write(Color c)
        {
            var encoder=new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(BitmapSource.Create(1,1,96,96,PixelFormats.Bgra32,null,new byte[]{c.B,c.G,c.R,255},4)));
            using var stream=File.Create(Path);
            encoder.Save(stream);
        }
        public void Dispose()=>File.Delete(Path);
    }
}
