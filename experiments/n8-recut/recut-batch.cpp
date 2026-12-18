#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using namespace std;
constexpr int INF=10000;
struct Cut {int left,right,ch,off,gap;};
vector<Cut> cuts[16];
string rings[16];
using Ord=array<int,16>;
using State=vector<int>;
int width_at(int v,int l){return v>>(3*(5-l));}
int msk(int l){return (1<<(3*l))-1;}
int enc(const string &s,int off){int a=0;for(int j=0;j<5;j++)a=8*a+s[(off+j)%s.size()]-'0';return a;}
bool valid(const string &s,int p){int m=0;for(int j=0;j<8;j++)m|=1<<(s[(p+j)%s.size()]-'0');return m==255;}
void init(){
 ifstream bf("base.txt"),tf("base.tsv");
 string b,tag;bf>>b;
 for(int i=0;i<16;i++){
  int c,R,start; tf>>tag>>c>>R>>start; assert(tf&&R>=8&&start+R<=(int)b.size());
  auto &r=rings[i];r=b.substr(start,R);
  for(char z:r) assert(z>='0'&&z<='7');
  vector<int> v; for(int p=0;p<R;p++)if(valid(r,p))v.push_back(p);
  assert(!v.empty()); int prior=v.back()-R;
  for(int p:v){int g=p-prior;prior=p;assert(g>=1&&g<=3);
   cuts[i].push_back({enc(r,p),enc(r,p+3-g),3-g,p,g});}
  auto &q=cuts[i];
  sort(q.begin(),q.end(),[](Cut a,Cut b){return array{a.left,a.right,a.ch}<array{b.left,b.right,b.ch};});
  q.erase(unique(q.begin(),q.end(),[](Cut a,Cut b){return a.left==b.left&&a.right==b.right;}),q.end());
 }
}
Ord plan(string file){ifstream f(file);string line;getline(f,line); Ord a{}; int mask=0;
 for(auto &t:a){char c;int x,g,k;f>>c>>t>>x>>g>>k;assert(f&&c=='O'&&t>=0&&t<16); mask|=1<<t;}
 assert(mask==65535);return a;}
long long steps=0;
State nextstep(int t,int before,const State &prev,vector<int>*parents=nullptr){
 ++steps;
 State out; out.reserve(cuts[t].size());
 if(before<0){for(auto u:cuts[t])out.push_back(u.ch);return out;}
 int table[37449],arg[37449]; fill(begin(table),end(table),INF);
 static constexpr int base[]={0,1,9,73,585,4681};
 for(size_t i=0;i<prev.size();i++){
  int s=cuts[before][i].right;
  for(int k=0;k<=5;k++){
   int key=base[k]+(s&msk(k));int val=prev[i]+5-k;
   if(val<table[key]){table[key]=val;arg[key]=i;}
  }
 }
 for(auto u:cuts[t]){
  int best=INF,idx=-1;
  for(int k=0;k<=5;k++){
   int key=base[k]+width_at(u.left,k);
   if(table[key]<best) {best=table[key];idx=arg[key];}
  }
  out.push_back(best+u.ch); if(parents)parents->push_back(idx);
 }
 return out;
}
int minimum(const State &s){return *min_element(s.begin(),s.end());}
int score(const Ord &o,int cutoff){
 State a;for(int j=0;j<16;j++){a=nextstep(o[j],j?o[j-1]:-1,a);if(minimum(a)>cutoff)return INF;}return minimum(a);
}
void render(const Ord &o,const string &file){
 State a;vector<int> back[16];
 for(int j=0;j<16;j++)a=nextstep(o[j],j?o[j-1]:-1,a,&back[j]);
 int ix=min_element(a.begin(),a.end())-a.begin(),v=minimum(a);
 vector<string> p(16);
 for(int j=15;j>=0;j--){auto u=cuts[o[j]][ix];auto &r=rings[o[j]];
  for(int x=0;x<(int)r.size()+8-u.gap;x++)p[j]+=r[(u.off+x)%r.size()];
  if(j)ix=back[j][ix];
 }
 string w=p[0];
 for(int j=1;j<16;j++){int k=5;while(k&&w.substr(w.size()-k)!=p[j].substr(0,k))--k;w+=p[j].substr(k);}
 assert(w.size()==(size_t)(46149+v));ofstream(file)<<w<<'\n';
}
vector<Ord> neighbors(const Ord &a) {
 vector<Ord> b;
 for(int i=0;i<16;i++)for(int j=i+1;j<16;j++)for(int k=j+1;k<=16;k++){
  Ord z=a;rotate(z.begin()+i,z.begin()+j,z.begin()+k);b.push_back(z);}
 return b;
}
const int lim=24;
long long excluded=0,full=0;int best=INF;Ord bout{};
void batch(const vector<Ord>& orders,size_t l,size_t r,int depth,int before,const State &s){
 if(depth==16){++full;int v=minimum(s);if(v<best){best=v;bout=orders[l];}return;}
 for(size_t i=l;i<r;){
  int t=orders[i][depth];size_t j=i+1;while(j<r&&orders[j][depth]==t)++j;
  State q=nextstep(t,before,s);
  if(minimum(q)>lim) excluded+=j-i; else batch(orders,i,j,depth+1,t,q);
  i=j;
 }
}
int main(){
 init();auto ref=plan("reference.plan"), known=plan("solution.plan");
 assert(score(ref,INF)==25&&score(known,INF)==24);render(ref,"reference-recut.txt");render(known,"known-recut.txt");
 auto one=neighbors(ref);
 sort(one.begin(),one.end());one.erase(unique(one.begin(),one.end()),one.end());
 auto orders=one;for(auto &o:one){auto n=neighbors(o);orders.insert(orders.end(),n.begin(),n.end());}
 orders.push_back(ref);sort(orders.begin(),orders.end());orders.erase(unique(orders.begin(),orders.end()),orders.end());
 cout<<"single "<<one.size()<<" depth<=2 "<<orders.size()<<" known_in_search "<<binary_search(orders.begin(),orders.end(),known)<<endl;
 auto clock=[](){return chrono::steady_clock::now();};auto start=clock();steps=0;int hits=0;
 for(auto &o:one)hits+=(score(o,lim)!=INF);
 cout<<"paired_naive hits "<<hits<<" states "<<steps<<" seconds "<<chrono::duration<double>(clock()-start).count()<<endl;
 start=clock();steps=0;batch(one,0,one.size(),0,-1,{});
 cout<<"paired_batch hits "<<full<<" states "<<steps<<" seconds "<<chrono::duration<double>(clock()-start).count()<<endl;assert(hits==full);
 start=clock();steps=excluded=full=0;best=INF;batch(orders,0,orders.size(),0,-1,{});
 cout<<"all states "<<steps<<" excluded "<<excluded<<" hits "<<full<<" best_extra "<<best<<" seconds "<<chrono::duration<double>(clock()-start).count()<<endl;
 assert(orders.size()==(size_t)(excluded+full));if(full)render(bout,"found.txt");
}