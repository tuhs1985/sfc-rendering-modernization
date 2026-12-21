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
using System.Windows.Media.Media3D;

record Map(string name,string? path,string status);
record Slot(int faces,Map? diffuse,Map? illumination);
record Packet(string model,int levels,Slot[] materials,double[][] points,JsonElement[] corners,int[][] polygons,int[] piece_ids);
record Hull(Packet Data, MeshGeometry3D[] Groups, Rect3D Bounds, Dictionary<string,ImageBrush> Images)
{
    public static ImageBrush Texture(string path)
    {
        using var stream=File.OpenRead(path);
        var bitmap=BitmapFrame.Create(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad);
        var brush=new ImageBrush(bitmap){TileMode=TileMode.Tile, Stretch=Stretch.Fill,
            ViewportUnits=BrushMappingMode.Absolute,Viewport=new Rect(0,0,1,1)};
        brush.Freeze();
        return brush;
    }

    internal static async Task<string> Read(string script, params string[] args)
    {
        string root=Environment.GetEnvironmentVariable("SFC_INSPECT_ROOT")!;
        var info=new ProcessStartInfo(Environment.GetEnvironmentVariable("SFC_INSPECT_PYTHON")!)
        {
            UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,
            RedirectStandardError=true,RedirectStandardInput=script=="ue_preview.py",WorkingDirectory=root
        };
        info.ArgumentList.Add("-B");
        info.ArgumentList.Add(Path.Combine(root,"tools","model_inspector",script));
        if(!info.RedirectStandardInput)foreach(var arg in args)info.ArgumentList.Add(arg);
        using var child=Process.Start(info)!;
        var error=child.StandardError.ReadToEndAsync();
        var output=child.StandardOutput.ReadToEndAsync();
        if(info.RedirectStandardInput)
        {
            await child.StandardInput.WriteAsync(args.Single());
            child.StandardInput.Close();
        }
        await child.WaitForExitAsync();
        if(child.ExitCode!=0)throw new InvalidDataException((await error).Trim());
        return await output;
    }

    public static async Task<Hull> Load(string path)
    {
        var raw=await Read("load_model.py",Path.GetFullPath(path),"0");
        return await Task.Run(()=>Build(JsonSerializer.Deserialize<Packet>(raw)!));
    }

    static Hull Build(Packet p)
    {
        var meshes=p.materials.Select(_=>new MeshGeometry3D()).ToArray();
        var images=new Dictionary<string,ImageBrush>(StringComparer.OrdinalIgnoreCase);
        foreach(var tri in p.polygons)
        {
            var m=meshes[tri[0]];
            // Reverse winding for WPF without reflecting the hull or lettering.
            for(int j=2;j>=0;j--)
            {
                var c=p.corners[tri[1]+j];
                var v=p.points[c[0].GetInt32()];
                var n=c[1]; var uv=c[2];
                m.TriangleIndices.Add(m.Positions.Count);
                m.Positions.Add(new Point3D(v[0],v[1],v[2]));
                m.Normals.Add(new Vector3D(n[0].GetDouble(),n[1].GetDouble(),n[2].GetDouble()));
                m.TextureCoordinates.Add(new Point(uv[0].GetDouble(),uv[1].GetDouble()));
            }
        }
        var bounds=Rect3D.Empty;
        foreach(var m in meshes){m.Freeze();bounds.Union(m.Bounds);}
        if(bounds.IsEmpty || bounds.SizeX+bounds.SizeY+bounds.SizeZ<=0)
            throw new InvalidDataException("The model has no visible extent.");
        foreach(var s in p.materials.Where(s=>s.faces>0))
        foreach(var map in new[]{s.diffuse,s.illumination})
        {
            if(map?.path is not string file || images.ContainsKey(file))continue;
            try{images.Add(file,Texture(file));}
            catch(Exception e) when(e is IOException or NotSupportedException or UnauthorizedAccessException or ArgumentException)
            { /* Report undecodable bindings alongside missing files in the inspector. */ }
        }
        return new Hull(p,meshes,bounds,images);
    }
}
