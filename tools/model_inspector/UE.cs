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
        if(File.Exists(path))UseProfile(path);
    }

    void UseProfile(string path)
    {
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
        var factor=Math.Min(2,Math.Min(1920/CanvasArea.ActualWidth,1080/CanvasArea.ActualHeight));
        bool original=Original.IsChecked==true;
        object? art=null;
        if(ShowDamage && atlas==null && !original && cards.Length!=0 && Tier.Value>0)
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
            rig_degrees=snapshotRequest?Rig.Value:0,
            sky_offset=Studio && view.sky_contrast>0 && !snapshotRequest?Rig.Value:0,
            inspection=view,inspection_revision=inspectionRevision,legend=Entries(),
            atlas=!ShowDamage || atlas==null?null:new {atlas.key,stage=damageStage},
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
        var revision=inspectionRevision;
        var request=PreviewRequest(true);
        var raw=await Hull.Read("ue_preview.py",request);
        if(revision!=inspectionRevision || request!=PreviewRequest(true))
            throw new InvalidOperationException("View changed during capture. Retry.");
        return Convert.FromBase64String(raw);
    }

    async void RenderUE(object sender,RoutedEventArgs e)=>await RenderSnapshot();

    async Task RenderSnapshot()
    {
        if(busy || rendering || hull==null)return;
        string model=hull.Data.model;
        string detail=!ShowDamage?"Damage hidden":atlas!=null?AtlasLabel.Text:Original.IsChecked==true?"Original":cards.Length==0 || Tier.Value==0?"Clean":
            $"{Stamps.SelectedItem}   /   stage {(int)Tier.Value}   /   {Scale.Value:0.##}×";
        string title=$"Tus Staryards   /   UE 5.8   /   {NameLabel.Text}   /   {view.mode}   /   {ProfileLabel.Text}   /   lights {Rig.Value:0}°   /   {detail}";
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
