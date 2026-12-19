using System;
using System.IO;
using System.Text.Json;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

public partial class Inspector
{
    record Selection(string name,string key,string source,string planes,double seconds,string[] ids,int[] first,int variant,int variants);
    Selection? atlas;
    string? acceptedRequest;
    int acceptedGeneration,shownSequence;
    string? failedRequest;
    int damageStage;

    bool Ready()=>atlas!=null && live!=null && LiveImage.Source!=null &&
        shownGeneration==acceptedGeneration && shownSequence==sentSeq && acceptedRequest==PreviewRequest();

    object? AtlasState()=>atlas==null?null:new {
        selection=atlas,stage=damageStage,ready=Ready()
    };

    void ManualMode()
    {
        atlas=null;
        Timeline.Visibility=Visibility.Collapsed;
        ManualPanel.Visibility=Visibility.Visible;
        AtlasNotice.Visibility=Visibility.Collapsed;
        AtlasButton.Content="Load atlas + live UE";
    }

    async Task LoadAtlas(int variant=0)
    {
        if(hull==null || busy)throw new InvalidOperationException("Open a model first.");
        busy=true;
        Panel.IsEnabled=false;
        Status.Text="Checking prepared atlas…";
        try {
            var raw=await Hull.Read("prepared_atlas.py",hull.Data.model,variant.ToString());
            atlas=JsonSerializer.Deserialize<Selection>(raw)??throw new IOException("Empty atlas.");
            Timeline.Visibility=Visibility.Visible;
            ManualPanel.Visibility=Visibility.Collapsed;
            AtlasNotice.Visibility=live==null?Visibility.Visible:Visibility.Collapsed;
            liveRevision++;
            AtlasButton.Content="Return to manual artwork";
            SwitchPage(ArtTab,new RoutedEventArgs());
            SetStage(0);
            Status.Text="Atlas loaded. Start live UE or render a UE still.";
        }
        finally {busy=false;Panel.IsEnabled=true;}
    }

    async void ToggleAtlas(object sender,RoutedEventArgs e)
    {
        if(atlas!=null){ManualMode();return;}
        try {
            await LoadAtlas();
            if(live==null)ToggleLive(sender,e);
        }
        catch(Exception ex){Status.Text=ex.Message;}
    }

    void SetStage(int value)
    {
        if(atlas==null)return;
        if(value<0 || value>3)throw new ArgumentOutOfRangeException(nameof(value));
        damageStage=value;
        AtlasLabel.Text=$"{atlas.name} · {atlas.ids.Length} scars · Layout {atlas.variant+1}/{atlas.variants}";
        NextLayout.Visibility=atlas.variants>1?Visibility.Visible:Visibility.Collapsed;
        foreach(Button button in StageButtons.Children){
            if((string)button.Tag==value.ToString())button.Foreground=Brushes.Orange;
            else button.ClearValue(Control.ForegroundProperty);
        }
    }

    async void CycleLayout(object sender,RoutedEventArgs e)
    {
        if(atlas==null || busy)return;
        int stage=damageStage;
        try {
            await LoadAtlas((atlas.variant+1)%atlas.variants);
            SetStage(stage);
        }
        catch(Exception ex){Status.Text=ex.Message;}
    }

    void SelectStage(object sender,RoutedEventArgs e)=>SetStage(int.Parse((string)((Button)sender).Tag));

    async Task ControlAtlas(JsonElement args)
    {
        if(atlas==null)throw new InvalidOperationException("Load a prepared atlas first.");
        switch(args.GetProperty("action").GetString()){
            case "manual": ManualMode();break;
            case "next": SetStage(Math.Min(3,damageStage+1));break;
            case "previous": SetStage(Math.Max(0,damageStage-1));break;
            case "seek": SetStage(args.GetProperty("stage").GetInt32());break;
            case "wait":
                var end=DateTime.UtcNow.AddSeconds(100);
                while(!Ready()){
                    if(live==null || atlas==null || failedRequest==PreviewRequest() || DateTime.UtcNow>end)
                        throw new IOException("No matching live frame. "+Status.Text);
                    await Task.Delay(35);
                }
                break;
            default: throw new ArgumentException("Unknown atlas action.");
        }
    }
}
