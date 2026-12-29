using System;
using System.Diagnostics;
using System.IO;
using System.IO.MemoryMappedFiles;
using System.Runtime.InteropServices;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;
using System.Windows;

public partial class Inspector
{
    Process? live;
    bool gpuAvailable;
    string effectiveAA="Off";
    MemoryMappedViewAccessor? rigView;
    void ResetRig(object sender,RoutedEventArgs e)=>Rig.Value=0;
    void TurnRig(object sender,RoutedPropertyChangedEventArgs<double> e)
        =>rigView?.Write(32,(int)e.NewValue);
    int liveRevision,liveUpdates;
    record Response(int pid,int generation,string? pixels,string? error);

    int shownGeneration;
    void ShowPixels(MemoryMappedViewAccessor view,byte[] buffer)
    {
        if(view.ReadInt32(0)!=1)return;
        System.Threading.Thread.MemoryBarrier();
        int w=view.ReadInt32(4),h=view.ReadInt32(8);
        if(w<=0 || w>1920 || h<=0 || h>1080)return;
        int generation=view.ReadInt32(12);
        int seq=view.ReadInt32(16),appliedAA=view.ReadInt32(36);
        view.ReadArray(4096,buffer,0,w*h*4);
        System.Threading.Thread.MemoryBarrier();
        view.Write(0,0);
        if(generation<acceptedGeneration)return;
        AppliedFilters(appliedAA);
        if(LiveImage.Source is not WriteableBitmap frame || frame.PixelWidth!=w || frame.PixelHeight!=h)
        {
            frame=new WriteableBitmap(w,h,96,96,PixelFormats.Bgr32,null);
            LiveImage.Source=frame;
        }
        frame.WritePixels(new Int32Rect(0,0,w,h),buffer,w*4,0);
        Viewport.Opacity=0;
        shownGeneration=generation;
        NoteFrame(seq);
    }

    Process StartWorker(bool check,string? channel=null)
    {
        string root=Environment.GetEnvironmentVariable("SFC_INSPECT_ROOT")!;
        var info=new ProcessStartInfo(Environment.GetEnvironmentVariable("SFC_INSPECT_PYTHON")!)
        {
            UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,
            StandardInputEncoding=new UTF8Encoding(false),RedirectStandardOutput=true,
            RedirectStandardError=true,WorkingDirectory=root
        };
        info.ArgumentList.Add("-B");
        info.ArgumentList.Add(Path.Combine(root,"tools","model_inspector","live_preview.py"));
        info.ArgumentList.Add(check?"--check":channel!);
        info.ArgumentList.Add(Path.Combine(AppContext.BaseDirectory,"InspectorGpu.dll"));
        if(!gpuAvailable)info.Environment["SFC_INSPECT_TRANSPORT"]="cpu";
        return live=Process.Start(info)!;
    }

    static async Task<Response> Send(Process worker,string request)
    {
        await worker.StandardInput.WriteLineAsync(request);
        await worker.StandardInput.FlushAsync();
        var line=await worker.StandardOutput.ReadLineAsync();
        if(line==null)throw new IOException("UE preview ended.");
        return JsonSerializer.Deserialize<Response>(line)??throw new IOException("Invalid preview response.");
    }

    async void ToggleLive(object sender,RoutedEventArgs e)
    {
        if(live!=null)
        {
            LiveButton.IsEnabled=false;
            live.StandardInput.Close();
            return;
        }
        if(hull==null || busy)return;
        string message="Live preview stopped.";
        try
        {
            liveUpdates=0;
            sentSeq=0;
            shownGeneration=0;
            shownSequence=0;
            failedRequest=null;
            acceptedRequest=null;
            var channel=Guid.NewGuid().ToString("B").ToUpperInvariant();
            var mode=Environment.GetEnvironmentVariable("SFC_INSPECT_TRANSPORT");
            useGpu=false;
            gpuReason=mode=="cpu"?"CPU selected":"GPU adapter unavailable";
            if(mode!="cpu" && NativeLibrary.TryLoad(Path.Combine(AppContext.BaseDirectory,"InspectorGpu.dll"),out var module))
            {
                useGpu=NativeLibrary.TryGetExport(module,"PublishPose",out _) && NativeLibrary.TryGetExport(module,"PresentInspectorV2",out _);
                NativeLibrary.Free(module);
                if(useGpu)gpuReason="";
            }
            gpuAvailable=useGpu;
            int owner=0;
            byte[]? pixels=null;
            using var mapping=MemoryMappedFile.CreateNew(channel,1920*1080*4+4096);
            using var view=mapping.CreateViewAccessor();
            using var presenter=new GpuPresenter(this,view);
            var timer=new DispatcherTimer{Interval=TimeSpan.FromMilliseconds(useGpu?4:16)};
            timer.Tick+=(_,_)=>
            {
                if(useGpu)
                {
                    if(owner==0)return;
                    try
                    {
                        presenter.Update(owner,mode=="fail" && shownGeneration>0);
                        return;
                    }
                    catch(Exception failure)
                    {
                        gpuReason=failure.Message;
                        useGpu=false;
                        gpuAvailable=false;
                        view.Write(64,3);
                        timer.Interval=TimeSpan.FromMilliseconds(16);
                        Status.Text="Using CPU preview. "+gpuReason;
                    }
                }
                pixels??=new byte[1920*1080*4];
                ShowPixels(view,pixels);
            };
            var worker=StartWorker(false,channel);
            rigView=view;
            view.Write(32,(int)Rig.Value);
            timer.Start();
            var errors=worker.StandardError.ReadToEndAsync();
            LiveButton.Content="STOP LIVE UE";
            Status.Text="Starting Unreal…";
            string? last=null;
            try
            {
                // Coalesce UI changes while the worker accepts the previous request.
                while(IsVisible && LiveButton.IsEnabled && !worker.HasExited)
                {
                    await Task.Delay(useGpu && mode!="file"?5:16);
                    if(!IsVisible || !LiveButton.IsEnabled)break;
                    if(busy || WindowState==WindowState.Minimized)continue;
                    string next;
                    try {next=PreviewRequest();}
                    catch(InvalidOperationException ex){Status.Text=ex.Message;continue;}
                    if(next==last)continue;
                    NoteSend(++sentSeq);
                    var result=await Send(worker,next);
                    last=next;
                    if(result.error!=null){
                        failedRequest=next;
                        acceptedRequest=null;
                        Status.Text="Previous UE view retained. "+result.error;
                        if(atlas!=null)AtlasLabel.Text=Status.Text;
                    }
                    else
                    {
                        acceptedRequest=next;
                        failedRequest=null;
                        acceptedGeneration=result.generation;
                        owner=result.pid;
                        liveUpdates++;
                        Status.Text=useGpu?"Live UE   /   GPU sharing":"Live UE   /   CPU   /   "+gpuReason;
                    }
                }
            }
            finally
            {
                rigView=null;
                timer.Stop();
                LiveImage.Source=null;
                Viewport.Opacity=1;
                worker.StandardInput.Close();
                await worker.WaitForExitAsync();
                var error=(await errors).Trim();
                if(error.Length>0)message=error;
            }
        }
        catch(Exception ex){if(LiveButton.IsEnabled)message+=" "+ex.Message;}
        finally
        {
            live?.Dispose();
            acceptedRequest=null;
            live=null;
            if(atlas!=null)AtlasNotice.Visibility=Visibility.Visible;
            LiveButton.Content="START LIVE UE";
            LiveButton.IsEnabled=true;
            Status.Text=message;
        }
    }

    async Task CheckLive(string path,string pack)
    {
        string log=Path.Combine(Environment.GetEnvironmentVariable("SFC_INSPECT_ROOT")!,"artifacts","inspector","live-check.txt");
        File.WriteAllText(log,"");
        int exit=1;
        try
        {
            if(!await ShowModel(path))throw new Exception(Status.Text);
            await LoadArt(pack,0,false);
            var previousScale=scaleChoice;var previousFilter=filterChoice;
            InteriorAA.SelectedIndex=1;
            ShipAA.SelectedIndex=1;
            for(int i=0;i<4;i++){
                QualityPreset.SelectedIndex=i;
                if(scaleChoice!=ScaleNames[i]||filterChoice!=FilterNames[PresetFilter[i]]||requestedAA!="Triangle coverage"||requestedInterior!="Adaptive")
                    throw new Exception("Preset changed AA or selected the wrong sampling.");
            }
            QualitySampling.SelectedIndex=1;
            if(QualityPreset.SelectedIndex!=4||requestedAA!="Triangle coverage"||requestedInterior!="Adaptive")throw new Exception("Custom filtering changed AA.");
            SelectQuality(previousScale,previousFilter);
            InteriorAA.SelectedIndex=0;
            ShipAA.SelectedIndex=0;
            if(cards.Length==0 || anchor==null)throw new Exception(Status.Text);
            {
                using var worker=StartWorker(true);
                var errors=worker.StandardError.ReadToEndAsync();
                async Task<Response> Test()
                {
                    var r=await Send(worker,PreviewRequest());
                    File.AppendAllText(log,r+Environment.NewLine);
                    return r;
                }
                try
                {
                    var first=await Test();
                    if(first.pixels==null || first.generation!=1)throw new Exception(first.error);
                    {
                        yaw+=.35;PlaceCamera();
                        var moved=await Test();
                        if(moved.pid!=first.pid || moved.generation!=1 || moved.pixels==first.pixels)throw new Exception("Camera stale");
                        var saved=profilePath;
                        profilePath=log;
                        if((await Test()).error==null)throw new Exception("Invalid profile accepted");
                        profilePath=saved;
                        await LoadArt(pack,1,true);
                        var updated=await Test();
                        if(updated.pid!=first.pid || updated.generation!=2 || updated.pixels==moved.pixels)throw new Exception("Artwork stale");
                        Tier.Value=0;
                        var clean=await Test();
                        if(clean.pid!=first.pid || clean.generation!=3 || clean.pixels==updated.pixels)throw new Exception("Repair stale");
                    }
                }
                finally
                {
                    worker.StandardInput.Close();
                    await worker.WaitForExitAsync();
                    live=null;
                    File.AppendAllText(log,await errors);
                    if(worker.ExitCode!=0)throw new Exception("Worker failed");
                }
            }
            LiveButton.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Button.ClickEvent));
            async Task Until(Func<bool> condition)
            {
                var watch=Stopwatch.StartNew();
                while(!condition())
                {
                    if(live==null || watch.Elapsed.TotalSeconds>95)throw new Exception(Status.Text);
                    await Task.Delay(40);
                }
            }
            await Until(()=>liveUpdates>=1 && shownGeneration==1);
            if(Environment.GetEnvironmentVariable("SFC_INSPECT_TRANSPORT")=="fail")
                await Until(()=>!useGpu && LiveImage.Source is WriteableBitmap);
            pitch=Math.PI/2;PlaceCamera();
            await Until(()=>liveUpdates>=2);
            Tier.Value=Tier.Maximum;
            await Until(()=>liveUpdates>=3 && shownGeneration==2);
            await Task.Delay(700);
            Snapshot(Path.Combine(Path.GetDirectoryName(log)!,"rig-zero.png"));
            var poseCount=liveUpdates;
            Rig.Value=90;
            await Task.Delay(700);
            Snapshot(Path.Combine(Path.GetDirectoryName(log)!,"rig-quarter.png"));
            var stillRequest=PreviewRequest(true);
            ResetRig(this,new RoutedEventArgs());
            await Task.Delay(700);
            Snapshot(Path.Combine(Path.GetDirectoryName(log)!,"rig-reset.png"));
            if(liveUpdates!=poseCount || shownGeneration!=2)throw new Exception("Light edit reloaded the scene");
            var oldWidth=LiveImage.Source.Width;
            Width-=150;
            await Until(()=>shownGeneration>=3 && LiveImage.Source.Width!=oldWidth);
            await Task.Delay(450);
            PickCentre();
            if(anchor==null)throw new Exception("Embedded picking failed");
            var mode=Environment.GetEnvironmentVariable("SFC_INSPECT_TRANSPORT");
            if(mode=="fail" && gpuReason!="Forced fallback")throw new Exception("Injection missed");
            if(mode is "cpu" or "fail" ? useGpu : !useGpu)throw new Exception("Unexpected transport "+gpuReason);
            if(effectiveAA!="Off")throw new Exception("Legacy preview must start Off.");
            int previous=shownGeneration;
            ShipAA.SelectedIndex=1;
            await Until(()=>shownGeneration>previous);
            if(effectiveAA!="Triangle coverage")throw new Exception("Preview did not apply coverage.");
            await Task.Delay(500);
            Snapshot(Path.Combine(Path.GetDirectoryName(log)!,"coverage.png"));
            foreach(int choice in new[]{1,2,0}){
                previous=shownGeneration;
                InteriorAA.SelectedIndex=choice;
                await Until(()=>shownGeneration>previous && effectiveInterior==InteriorNames[choice]);
                if(effectiveAA!="Triangle coverage")throw new Exception("Interior AA changed outline coverage.");
            }
            previous=shownGeneration;
            ShipAA.SelectedIndex=0;
            await Until(()=>shownGeneration>previous);
            if(effectiveAA!="Off" || (mode is "gpu" or "file" && !useGpu))throw new Exception("AA round trip failed. "+gpuReason);
            File.AppendAllText(log,$"Resize, pick and Off/Triangle/Off and interior Adaptive/Bends only/Off PASS, GPU={useGpu} {gpuReason}. ");
            LiveButton.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Button.ClickEvent));
            await Until(()=>live==null);
            var still=await Hull.Read("ue_preview.py",stillRequest);
            using var result=JsonDocument.Parse(still);
            File.WriteAllBytes(Path.Combine(Path.GetDirectoryName(log)!,"rig-still.png"),Convert.FromBase64String(result.RootElement.GetProperty("png").GetString()!));
            File.AppendAllText(log,"Button start, camera, lighting, damage and stop PASS");
            exit=0;
        }
        catch(Exception ex){File.AppendAllText(log,ex.ToString());}
        Application.Current.Shutdown(exit);
    }
}
