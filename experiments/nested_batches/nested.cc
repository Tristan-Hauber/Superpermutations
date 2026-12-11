// Experimental optimizer for weighted three-cut reconnections.
// Input: gain x0 x1 y0 y1 z0 z1 new_cost_xy new_cost_yz new_cost_zx.
// See nested_reconnection.md for the interval recurrence and scope.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <iostream>
#include <map>
#include <vector>
using namespace std;
using I = long long;
using Move = array<I,10>;
int main(int argc,char**argv){
 int pad=atoi(argv[1]);
 vector<Move> moves; vector<I> starts,ends;
 Move m;
 while(cin>>m[0]){
   for(int s=1;s<10;s++){cin>>m[s];assert(cin);}
   if(m[2]+pad>=m[3] || m[4]+pad>=m[5])continue;
   moves.push_back(m);
   for(int s:{1,3,5})starts.push_back(m[s]);
 }
 sort(starts.begin(),starts.end()); starts.erase(unique(starts.begin(),starts.end()),starts.end());
 for(auto x:starts)ends.push_back(x);
 for(auto const &m:moves)for(int s:{1,3,5}) ends[lower_bound(starts.begin(),starts.end(),m[s])-starts.begin()]=m[s+1];
 assert(is_sorted(ends.begin(),ends.end()));
 int n=starts.size(); if(!n){cerr<<"no moves\n";return 0;}
 vector<int> lo(n),hi(n);
 for(int i=0;i<n;i++){
   lo[i]=lower_bound(ends.begin(),ends.end(),starts[i]-pad)-ends.begin();
   hi[i]=upper_bound(starts.begin(),starts.end(),ends[i]+pad)-starts.begin();
 }
 auto index=[&](I x){return int(lower_bound(starts.begin(),starts.end(),x)-starts.begin());};
 vector<vector<array<int,3>>> rows(n);
 for(int h=0;h<int(moves.size());h++){auto a=moves[h];rows[index(a[1])].push_back({index(a[3]),index(a[5]),h});}
 const size_t stride=n+1;
 vector<int> val(stride*stride),choice(stride*stride,-1);
 auto at=[&](int i,int j){return size_t(i)*stride+j;};
 auto f=[&](int i,int j){return i>=j?0:val[at(i,j)];};
 for(int i=n-1;i>=0;i--){
   vector<int> vmax(n), best(n,-1);
   for(auto [j,k,h]:rows[i]){
     int score=moves[h][0]+(argc==2?f(hi[i],lo[j])+f(hi[j],lo[k]):0);
     if(score>vmax[k]){vmax[k]=score;best[k]=h;}
   }
   for(int r=i+1;r<=n;r++)val[at(i,r)]=f(i+1,r);
   for(int k=i+2;k<n;k++)if(best[k]!=-1)for(int r=k+1;r<=n;r++){
     int score=vmax[k]+f(hi[k],r);
     if(score>val[at(i,r)]){val[at(i,r)]=score;choice[at(i,r)]=best[k];}
   }
 }
 vector<int> sel;
 auto trace=[&](auto&& self,int i,int r)->void{
   while(i<r){
     int h=choice[at(i,r)];if(h<0){++i;continue;}
     auto m=moves[h];int j=index(m[3]),k=index(m[5]);sel.push_back(h);
     if(argc==2){self(self,hi[i],lo[j]);self(self,hi[j],lo[k]);}i=hi[k];
   }
 };
 trace(trace,0,n);
 int sum=0;for(int h:sel){auto m=moves[h];sum+=m[0];for(int u=0;u<10;u++)cout<<m[u]<<(u==9?'\n':' ');}
 assert(sum==f(0,n));
 cerr<<"active_cuts="<<n<<" moves="<<moves.size()<<" selected="<<sel.size()<<" saved="<<sum<<" pad="<<pad<<"\n";
}
