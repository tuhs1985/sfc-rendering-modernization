using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Microsoft.Win32;

public partial class Inspector
{
    string? profilePath;
    string snapshotEffectiveAA="No snapshot yet";
    SnapshotWindow? snapshot;

    sealed class SnapshotWindow : Window
    {
        readonly byte[] png;
        readonly string suggested;
        readonly TextBlock info;
        public BitmapFrame Rendered {get;}

        public SnapshotWindow(Inspector owner,string title,string model,byte[] image)
        {
            png=image;
            suggested=$"{Path.GetFileNameWithoutExtension(model)}-UE-{DateTime.Now:yyyyMMdd-HHmmss}.png";
            using var stream=new MemoryStream(png);
            Rendered=BitmapFrame.Create(stream,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
            Owner=owner;
            Title=title;
            Background=Brushes.Black;
            WindowStartupLocation=WindowStartupLocation.CenterOwner;
            Width=Math.Min(SystemParameters.WorkArea.Width*.9,Rendered.PixelWidth+20);
            Height=Math.Min(SystemParameters.WorkArea.Height*.9,Rendered.PixelHeight+92);
            MinWidth=320;
            MinHeight=180;
            var panel=new DockPanel();
            var bar=new DockPanel{Background=new SolidColorBrush(Color.FromRgb(7,23,31)),LastChildFill=true};
            var save=new Button{Content="Save PNG…",Padding=new Thickness(16,5,16,5),
                Margin=new Thickness(8),Background=new SolidColorBrush(Color.FromRgb(130,220,213)),
                Style=(Style)owner.FindResource(typeof(Button)),ToolTip="Save full resolution (Ctrl+S)"};
            save.Click+=(_,_)=>ChooseFile();
            CommandBindings.Add(new System.Windows.Input.CommandBinding(
                System.Windows.Input.ApplicationCommands.Save,(_,_)=>ChooseFile(),(_,e)=>e.CanExecute=true));
            DockPanel.SetDock(save,Dock.Right);
            bar.Children.Add(save);
            info=new TextBlock{Text=$"{Rendered.PixelWidth} × {Rendered.PixelHeight}   /   PNG",
                Foreground=Brushes.White,Margin=new Thickness(14,0,0,0),
                VerticalAlignment=VerticalAlignment.Center,TextTrimming=TextTrimming.CharacterEllipsis};
            bar.Children.Add(info);
            DockPanel.SetDock(bar,Dock.Top);
            panel.Children.Add(bar);
            panel.Children.Add(new Image{Source=Rendered,Stretch=Stretch.Uniform});
            Content=panel;
        }

        void ChooseFile()
        {
            var dialog=new SaveFileDialog{Title="Save UE render",FileName=suggested,
                Filter="PNG image (*.png)|*.png",DefaultExt=".png",AddExtension=true,
                OverwritePrompt=true,InitialDirectory=Environment.GetFolderPath(Environment.SpecialFolder.MyPictures)};
            if(dialog.ShowDialog(this)!=true)return;
            try
            {
                SaveTo(dialog.FileName);
                info.Text="Saved   /   "+Path.GetFileName(dialog.FileName);
                info.ToolTip=dialog.FileName;
            }
            catch(Exception ex)
            {
                MessageBox.Show(this,ex.Message,"Could not save PNG",MessageBoxButton.OK,MessageBoxImage.Error);
            }
        }

        public void SaveTo(string path)
        {
            if(!string.Equals(Path.GetExtension(path),".png",StringComparison.OrdinalIgnoreCase))
                throw new IOException("Choose a filename ending in .png.");
            // Finish the write before replacing any previously saved image.
            var temp=Path.Combine(Path.GetDirectoryName(path)!,Guid.NewGuid()+".tmp");
            try
            {
                File.WriteAllBytes(temp,png);
                File.Move(temp,path,true);
            }
            finally {File.Delete(temp);}
        }
    }
    bool rendering;

    void SetDefaultProfile()
    {
        var path=Path.GetFullPath(Path.Combine(Environment.GetEnvironmentVariable("SFC_INSPECT_ROOT")!,
            "..","SFC-Modernize Engine","artifacts","ue-foundation","appearance","profiles","calibration.json"));
        QualityPreset.ItemsSource=new[]{"Performance","Balanced","High","Ultra","Custom"};
        QualityScale.ItemsSource=ScaleNames;
        QualitySampling.ItemsSource=FilterNames;
        SelectQuality("200%","Original");
        if(File.Exists(path))UseProfile(path);
    }

    // Legacy inspector profiles used 2x within the existing shared-surface limit.
    string requestedAA="Off";
    static readonly string[] InteriorNames={"Off","Adaptive","Bends only"};
    string requestedInterior="Off",effectiveInterior="Off",snapshotInterior="No snapshot yet";
    void ChangeInteriorAA(object sender,SelectionChangedEventArgs e){
        requestedInterior=InteriorNames[Math.Max(0,InteriorAA.SelectedIndex)];
        liveRevision++;
    }
    void AppliedFilters(int flags){
        effectiveAA=(flags&3)==1?"Triangle coverage":(flags&3)==2?"Off (coverage unavailable)":"Off";
        int choice=(flags>>2)&3;
        effectiveInterior=choice<InteriorNames.Length?InteriorNames[choice]:"Off";
    }
    void ChangeShipAA(object sender,SelectionChangedEventArgs e){requestedAA=ShipAA.SelectedIndex==1?"Triangle coverage":"Off";liveRevision++;}
    static readonly string[] ScaleNames={"100%","125%","150%","200%"};
    static readonly string[] FilterNames={"Original","Trilinear","Anisotropic 4x","Anisotropic 8x","Anisotropic 16x"};
    static readonly int[] PresetFilter={0,2,3,4};
    bool updatingQuality;
    double requestedScale=2;
    string scaleChoice="200%",filterChoice="Original";
    void SelectQuality(string? scale,string? sampling)
    {
        int i=Array.IndexOf(ScaleNames,scale),j=Array.IndexOf(FilterNames,sampling);
        if(i<0||j<0)throw new InvalidDataException("Unknown preview quality");
        updatingQuality=true;
        try{
            scaleChoice=ScaleNames[i];
            filterChoice=FilterNames[j];
            requestedScale=PreviewScale(scaleChoice);
            QualityScale.SelectedIndex=i;
            QualitySampling.SelectedIndex=j;
            QualityPreset.SelectedIndex=j==PresetFilter[i]?i:4;
            ShipQuality.Header=$"UE quality    /    {scaleChoice}    /    {filterChoice}";
            liveRevision++;
        }finally{updatingQuality=false;}
    }
    void ChangePreset(object sender,SelectionChangedEventArgs e)
    {
        if(updatingQuality)return;
        var i=QualityPreset.SelectedIndex;
        if(i>=0&&i<PresetFilter.Length)SelectQuality(ScaleNames[i],FilterNames[PresetFilter[i]]);
    }
    void ChangeQuality(object sender,SelectionChangedEventArgs e)
    {
        if(!updatingQuality && QualityScale.SelectedItem is string scale && QualitySampling.SelectedItem is string sampling)
            SelectQuality(scale,sampling);
    }
    static double PreviewScale(string? scale)=>scale switch {
        "100%"=>1, "125%"=>1.25, "150%"=>1.5, _=>2
    };
    void UseProfile(string path)
    {
        try{
            using var input=File.OpenRead(path);
            if(input.Length>65536)throw new InvalidDataException("Oversized appearance profile");
            using var doc=JsonDocument.Parse(input);
            var values=doc.RootElement.GetProperty("values");
            var selected=values.TryGetProperty("quality_aa",out var aa)?aa.GetString():"Off";
            if(selected!="Off"&&selected!="Triangle coverage")throw new InvalidDataException("Unknown preview AA");
            SelectQuality(values.TryGetProperty("quality_scale",out var scale)?scale.GetString():"200%",
                          values.TryGetProperty("quality_sampling",out var sampling)?sampling.GetString():"Original");
            var interior=values.TryGetProperty("quality_interior_aa",out var filterAA)?filterAA.GetString():"Off";
            var index=Array.IndexOf(InteriorNames,interior);
            if(index<0)throw new InvalidDataException("Unknown interior AA");
            requestedInterior=InteriorNames[index];InteriorAA.SelectedIndex=index;
            requestedAA=selected;
            ShipAA.SelectedIndex=requestedAA=="Triangle coverage"?1:0;
        }catch(Exception error) when(error is IOException or JsonException or UnauthorizedAccessException or InvalidOperationException or System.Collections.Generic.KeyNotFoundException or InvalidDataException){
            Status.Text="Cannot load quality settings: "+error.Message;
            return;
        }
        liveRevision++;
        profilePath=path;
        ProfileLabel.Text=Path.GetFileName(path);
        ProfileLabel.ToolTip=path;
    }

    void ChooseProfile(object sender,RoutedEventArgs e)
    {
        var dialog=new OpenFileDialog{Filter="UE appearance profile|*.json"};
        if(profilePath!=null)dialog.InitialDirectory=Path.GetDirectoryName(profilePath);
        if(dialog.ShowDialog(this)==true)UseProfile(dialog.FileName);
    }

    string PreviewRequest(bool snapshotRequest=false)
    {
        if(hull==null)throw new InvalidOperationException("Open a model first.");
        var position=camera.Position;
        var direction=camera.LookDirection;
        var factor=Math.Min(requestedScale,Math.Min(1920/CanvasArea.ActualWidth,1080/CanvasArea.ActualHeight));
        bool original=Original.IsChecked==true;
        object? art=null;
        if(atlas==null && !original && cards.Length!=0 && Tier.Value>0)
        {
            var a=anchor??throw new InvalidOperationException("Shift-click the hull to place the artwork.");
            var tri=hull.Data.polygons.Where(p=>p[0]==a.slot).ElementAt(a.triangle);
            art=new{
                path=packPath,id=cards[Stamps.SelectedIndex].id,tier=(int)Tier.Value,
                scale=Scale.Value,turns,mirror,face=tri[1]/3,
                point=new[]{a.point.X,a.point.Y,a.point.Z},
                normal=new[]{a.normal.X,a.normal.Y,a.normal.Z},
                right=new[]{a.right.X,a.right.Y,a.right.Z}
            };
        }
        var request=new{
            quality_aa=requestedAA,quality_interior_aa=requestedInterior,quality_scale=scaleChoice,quality_sampling=filterChoice,include_receipt=snapshotRequest,
            rig_degrees=snapshotRequest?Rig.Value:0,
            atlas=atlas==null?null:new {atlas.key,atlas.variant,stage=damageStage},
            hull.Data.model,art,profile=profilePath,revision=liveRevision,
            position=new[]{position.X,position.Y,position.Z},
            up=new[]{camera.UpDirection.X,camera.UpDirection.Y,camera.UpDirection.Z},
            direction=new[]{direction.X,direction.Y,direction.Z},
            width=(int)Math.Round(CanvasArea.ActualWidth*factor),
            height=(int)Math.Round(CanvasArea.ActualHeight*factor),
            solo=Solo.IsChecked==true?Materials.SelectedIndex:-1,
            edits=edits.Where(e=>!original).ToDictionary(e=>$"{e.Key.Item1}:{e.Key.Item2}",e=>e.Value.file)
        };
        return JsonSerializer.Serialize(request);
    }

    async Task<byte[]> SnapshotUE()
    {
        var raw=await Hull.Read("ue_preview.py",PreviewRequest(true));
        using var response=JsonDocument.Parse(raw);
        snapshotEffectiveAA=response.RootElement.GetProperty("effective_aa").GetString()??"Off";
        snapshotInterior=response.RootElement.GetProperty("effective_interior_aa").GetString()??"Off";
        return Convert.FromBase64String(response.RootElement.GetProperty("png").GetString()!);
    }

    async void RenderUE(object sender,RoutedEventArgs e)=>await RenderSnapshot();

    async Task RenderSnapshot()
    {
        if(busy || rendering || hull==null)return;
        string model=hull.Data.model;
        string detail=atlas!=null?AtlasLabel.Text:Original.IsChecked==true?"Original":cards.Length==0 || Tier.Value==0?"Clean":
            $"{Stamps.SelectedItem}   /   stage {(int)Tier.Value}   /   {Scale.Value:0.##}×";
        string title=$"Tus Staryards   /   UE 5.8   /   {NameLabel.Text}   /   {ProfileLabel.Text}   /   lights {Rig.Value:0}°   /   {detail}";
        rendering=true;
        RenderButton.IsEnabled=false;
        RenderButton.Content="RENDERING IN UE 5.8…";
        try
        {
            var image=await SnapshotUE();
            if(!IsVisible)return;
            var next=new SnapshotWindow(this,title,model,image);
            snapshot?.Close();
            snapshot=next;
            snapshot.Closed+=(_,_)=>snapshot=null;
            snapshot.Show();
            Status.Text=title+"    /    Render again after changing the view.";
        }
        catch(Exception ex){Status.Text="Snapshot failed. "+ex.Message;}
        finally
        {
            rendering=false;
            RenderButton.IsEnabled=true;
            RenderButton.Content="RENDER IN UE 5.8";
        }
    }
}
