#pragma once
#include <thread>

// Passive CPU timestamp of a D3D11 shared ready-fence event. The same fence
// is consumed by UE. Never put a new GPU dependency on either graphics queue.
class FinalFenceObserver {
    struct Observation{uint64_t sequence,stamp,value;};
    std::vector<Observation> rows;
    Microsoft::WRL::ComPtr<ID3D11Fence> fence;
    sfc_pair::NtHandle wake,stop;
    std::thread worker;
    HRESULT failure=S_OK;
    void measure(){
        HANDLE waits[]={stop.value,wake.value};
        for(uint64_t sequence=1;sequence<=3600;++sequence){
            const HRESULT hr=fence->SetEventOnCompletion(sequence,wake.value);
            if(FAILED(hr)){failure=hr;return;}
            const auto result=WaitForMultipleObjects(2,waits,FALSE,2000);
            if(result==WAIT_OBJECT_0)return;
            if(result!=WAIT_OBJECT_0+1){failure=E_FAIL;return;}
            const auto observed=sfc_pair::ticks();
            const auto completed=fence->GetCompletedValue();
            if(completed==UINT64_MAX || completed<sequence){failure=E_FAIL;return;}
            rows.push_back({sequence,observed,completed});
        }
    }
    void finish(){
        if(worker.joinable()){
            SetEvent(stop.value);
            worker.join();
        }
    }
public:
    void start(ID3D11DeviceContext* context,uint64_t handle){
        Microsoft::WRL::ComPtr<ID3D11Device> base;
        context->GetDevice(&base);
        Microsoft::WRL::ComPtr<ID3D11Device5> device;
        wake.value=CreateEventW(nullptr,FALSE,FALSE,nullptr);
        stop.value=CreateEventW(nullptr,TRUE,FALSE,nullptr);
        if(!wake.value||!stop.value||FAILED(base.As(&device))||
           FAILED(device->OpenSharedFence(reinterpret_cast<HANDLE>(uintptr_t(handle)),IID_PPV_ARGS(&fence))))
            throw std::runtime_error("Cannot observe synthetic ready fence");
        rows.reserve(3600);
        worker=std::thread([this]{measure();});
    }
    void save(const std::filesystem::path& path){
        if(!worker.joinable())return;
        finish();
        if(FAILED(failure))throw std::runtime_error("Synthetic fence clock incomplete");
        std::ofstream file(path/"final-fence.csv");
        file<<"sequence,observed,completed\n";
        for(auto& r:rows)file<<r.sequence<<','<<r.stamp<<','<<r.value<<'\n';
        if(!file)throw std::runtime_error("Cannot save synthetic fence clock");
    }
    ~FinalFenceObserver(){finish();}
};
