using System;
using System.IO.MemoryMappedFiles;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;

public partial class Inspector
{
    bool useGpu;
    string gpuReason="";

    sealed class GpuPresenter(Inspector host,MemoryMappedViewAccessor view) : IDisposable
    {
        [DllImport("InspectorGpu.dll")] static extern IntPtr CreateInspector();
        [DllImport("InspectorGpu.dll")] static extern void DestroyInspector(IntPtr reader);
        [DllImport("InspectorGpu.dll")] static extern int PresentInspectorV2(IntPtr reader,
            IntPtr memory,IntPtr hwnd,int pid,out IntPtr surface,out int generation,out int sequence,out int appliedAA);

        readonly D3DImage image=new();
        readonly IntPtr hwnd=new WindowInteropHelper(host).Handle;
        IntPtr reader;
        long since;
        public void Update(int pid,bool fail)
        {
            if(fail)throw new InvalidOperationException("Forced fallback");
            int failure=view.ReadInt32(64);
            if(failure!=0)throw new InvalidOperationException($"UE export unavailable ({failure})");
            if(!image.IsFrontBufferAvailable || host.WindowState==WindowState.Minimized){since=0;return;}
            if(reader==IntPtr.Zero)
            {
                reader=CreateInspector();
                if(reader==IntPtr.Zero)throw new OutOfMemoryException();
            }
            if(host.sample!=null)host.sample.Poll++;
            if(!image.TryLock(new Duration(TimeSpan.Zero))){
                // WPF D3DImage.LockImpl increments its nesting count even on timeout.
                image.Unlock();
                if(host.sample!=null)host.sample.Busy++;
                return;
            }
            try
            {
                int hr=PresentInspectorV2(reader,view.SafeMemoryMappedViewHandle.DangerousGetHandle(),hwnd,pid,
                    out var surface,out int generation,out int sequence,out int appliedAA);
                if(hr<0)throw new InvalidOperationException($"GPU import failed (0x{hr:X8})");
                if(surface==IntPtr.Zero)
                {
                    if(host.sample!=null)host.sample.Idle++;
                    if(since==0)since=Environment.TickCount64;
                    if(Environment.TickCount64-since>5000)throw new TimeoutException("GPU frame timeout");
                    return;
                }
                since=0;
                if(generation<host.acceptedGeneration)return;
                host.AppliedFilters(appliedAA);
                image.SetBackBuffer(D3DResourceType.IDirect3DSurface9,surface);
                image.AddDirtyRect(new Int32Rect(0,0,image.PixelWidth,image.PixelHeight));
                if(host.LiveImage.Source!=image){
                    host.LiveImage.Source=image;
                    host.Viewport.Opacity=0;
                }
                host.shownGeneration=generation;
                host.NoteFrame(sequence);
            }
            finally {image.Unlock();}
        }
        public void Dispose()
        {
            if(reader==IntPtr.Zero)return;
            image.Lock();
            try {image.SetBackBuffer(D3DResourceType.IDirect3DSurface9,IntPtr.Zero);}
            finally {image.Unlock();DestroyInspector(reader);reader=IntPtr.Zero;}
        }
    }
}
