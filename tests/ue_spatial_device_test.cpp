#define NOMINMAX
#include "../tools/remix_runtime/ship_replacement_compositor.h"
#include <cstdio>
int main(){
 using Microsoft::WRL::ComPtr;
 for(auto level:{D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_11_0}){
  ComPtr<ID3D11Device> device;
  auto hr=D3D11CreateDevice(nullptr,D3D_DRIVER_TYPE_HARDWARE,nullptr,0,&level,1,D3D11_SDK_VERSION,&device,nullptr,nullptr);
  if(FAILED(hr)){printf("device %x failed %lx\n",level,hr);return 2;}
  for(bool spatial:{false,true}){
   try{ship_replacement::DepthCompositor c(device.Get(),spatial);}
   catch(const std::exception& e){printf("%x spatial=%d failed %s\n",level,spatial,e.what());return 1;}
   printf("%x spatial=%d passed\n",level,spatial);
  }
 }
}
