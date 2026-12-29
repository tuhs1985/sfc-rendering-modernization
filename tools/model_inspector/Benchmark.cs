using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

public partial class Inspector
{
    int sentSeq;
    OrbitSample? sample;
    sealed class OrbitSample
    {
        public Stopwatch Clock=Stopwatch.StartNew();
        public Dictionary<int,double> Input=new();
        public List<double> Age=new(),Intervals=new();
        public double PoseTime,Last;
        public int Sequence,Frames,Busy,Poll,Idle;
        public int[] Bins=new int[8];
    }

    void NoteSend(int sequence)
    {
        if(sample is {} s)s.Input[sequence]=s.PoseTime;
    }

    void NoteFrame(int sequence)
    {
        shownSequence=sequence;
        if(atlas!=null && shownGeneration==acceptedGeneration && sequence==sentSeq)
            AtlasNotice.Visibility=System.Windows.Visibility.Collapsed;
        if(sample is not {} s)return;
        double now=s.Clock.Elapsed.TotalMilliseconds;
        if(now<1500 || now>=9500)return;
        s.Frames++;s.Bins[(int)((now-1500)/1000)]++;
        if(sequence<=s.Sequence || !s.Input.TryGetValue(sequence,out double pose))return;
        if(s.Last>0)s.Intervals.Add(now-s.Last);
        s.Age.Add(now-pose);
        s.Last=now;
        s.Sequence=sequence;
    }

    async Task Bench(string model,string art,bool coverage)
    {
        string folder=Path.Combine(Environment.GetEnvironmentVariable("SFC_INSPECT_ROOT")!,"artifacts","inspector","checks");
        Directory.CreateDirectory(folder);
        string mode=Environment.GetEnvironmentVariable("SFC_INSPECT_TRANSPORT")??"default";
        var log=Path.Combine(folder,"orbit-"+(mode is "gpu" or "cpu" or "file" or "fail"?mode:"default"));
        if(coverage)log+="-coverage";
        int code=1;
        void Click()=>LiveButton.RaiseEvent(new RoutedEventArgs(System.Windows.Controls.Button.ClickEvent));
        try
        {
            if(!await ShowModel(model))throw new Exception(Status.Text);
            await LoadArt(art,0,false);
            if(cards.Length==0 || anchor==null)throw new Exception(Status.Text);
            ShipAA.SelectedIndex=coverage?1:0;
            Click();
            var start=Stopwatch.StartNew();
            while(shownGeneration!=1 || LiveImage.Source==null){
                if(live==null || start.Elapsed.TotalSeconds>95)throw new Exception(Status.Text);
                await Task.Delay(25);
            }
            var first=start.ElapsedMilliseconds;
            await Task.Delay(700);
            void Save(string suffix){
                var bmp=new RenderTargetBitmap((int)LiveImage.ActualWidth,(int)LiveImage.ActualHeight,96,96,PixelFormats.Pbgra32);
                bmp.Render(LiveImage);
                var enc=new PngBitmapEncoder();
                enc.Frames.Add(BitmapFrame.Create(bmp));
                using var file=File.Create(log+suffix+".png");enc.Save(file);
            }
            if(effectiveAA!=requestedAA)throw new Exception($"AA {effectiveAA} instead of {requestedAA}");
            Save("-initial");
            var s=sample=new OrbitSample();
            var cpu=Process.GetCurrentProcess().TotalProcessorTime;
            while(s.Clock.Elapsed.TotalMilliseconds<9500){
                if(live==null)throw new Exception(Status.Text);
                s.PoseTime=s.Clock.Elapsed.TotalMilliseconds;
                yaw=.46+s.PoseTime*.0007; pitch=.54+.3*Math.Sin(s.PoseTime*.001);
                PlaceCamera();
                await Task.Delay(8);
            }
            sample=null;
            double cpuMs=(Process.GetCurrentProcess().TotalProcessorTime-cpu).TotalMilliseconds;
            if(mode is "gpu" or "file" && !useGpu)throw new Exception("GPU preview unavailable "+gpuReason);
            if(s.Age.Count<20 || s.Bins.Min()==0)throw new Exception($"Too few poses. frames {s.Frames}, calls {s.Poll}, idle {s.Idle}, lock {s.Busy}, requests {s.Input.Count} bins {string.Join(',',s.Bins)} "+Status.Text);
            await Task.Delay(600);
            Save("-end");
            double P(List<double> values,double p)=>values.Order().ElementAt((int)((values.Count-1)*p));
            File.WriteAllText(log+".json",JsonSerializer.Serialize(new {
                mode,useGpu,gpuReason,requestedAA,effectiveAA,first,s.Bins,s.Busy,s.Poll,s.Idle,s.Last,requests=s.Input.Count,frames=s.Frames/8.0,poses=s.Age.Count/8.0,
                median=P(s.Age,.5),p95=P(s.Age,.95),interval95=P(s.Intervals,.95),cpuMs,
                LiveImage.Source.Width,LiveImage.Source.Height
            }));
            code=0;
        }
        catch(Exception ex){File.WriteAllText(log+".json",ex.ToString());}
        if(live!=null && LiveButton.IsEnabled)Click();
        while(live!=null)await Task.Delay(50);
        Application.Current.Shutdown(code);
    }
}
