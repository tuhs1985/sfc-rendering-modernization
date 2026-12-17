#include "damage_projection_math.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <fstream>
int main(int argc,char** argv){
 using namespace sfc_ue_damage_projection;
 // Cross-square below UE's default1e-8 yet physically valid. Scaling a ship
 // must not turn off its projection. Source arrays are not normalized in place.
 for(double scale:{1e-12,1e-5,1.,1e12}){
  auto n=normal({0,0,0},{scale,0,0},{0,scale,0});
  assert(n.valid&&std::abs(n.value[2]-1)<1e-12);
  auto reverse=normal({0,0,0},{0,scale,0},{scale,0,0});assert(reverse.valid&&reverse.value[2]==-1);
 }
 auto zero=normal({0,0,0},{0,0,0},{1,0,0});assert(!zero.valid);
 auto diagonal=normal({0,0,0},{1,0,-1},{0,1,-1});
 assert(diagonal.valid&&std::abs(diagonal.value[0]-1/std::sqrt(3.))<1e-12);
 if(argc==2){
  std::ifstream input(argv[1]);assert(input);int count=0;
  std::array<double,3> a,b,c,want;
  while(input>>a[0]>>a[1]>>a[2]>>b[0]>>b[1]>>b[2]>>c[0]>>c[1]>>c[2]>>want[0]>>want[1]>>want[2]){
   const auto got=normal(a,b,c);assert(got.valid);
   for(int i=0;i<3;++i)assert(std::abs(got.value[i]-want[i])<1e-10);
   ++count;
  }
  assert(input.eof()&&count>0);std::cout<<"SAVED_NORMALS_PASS faces="<<count<<"\n";
 }
 std::cout<<"DAMAGE_PROJECTION_NORMAL_PASS\n";
}
