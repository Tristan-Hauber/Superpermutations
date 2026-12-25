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
int cap=6;
int baseline_offset(){return 46149-15*(cap-5);}
int target(){return 46173-baseline_offset();}
vector<int> table(2396745),arg(2396745),seen(2396745);
int stamp=0;
struct Cut {int left,right,ch,off,gap;};
vector<Cut> cuts[16];
string rings[16];
using Ord=array<int,16>;
using State=vector<int>;
int width_at(int v,int l){return v>>(3*(cap-l));}
int msk(int l){return (1<<(3*l))-1;}
int enc(const string &s,int off){int a=0;for(int j=0;j<cap;j++)a=8*a+s[(off+j+(int)s.size())%(int)s.size()]-'0';return a;}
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
   cuts[i].push_back({enc(r,p),enc(r,p+8-g-cap),3-g,p,g});}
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
 ++stamp;
 static constexpr int base[]={0,1,9,73,585,4681,37449,299593};
 for(size_t i=0;i<prev.size();i++){
  int s=cuts[before][i].right;
  for(int k=0;k<=cap;k++){
   int key=base[k]+(s&msk(k));int val=prev[i]+cap-k;
   if(seen[key]!=stamp||val<table[key]){seen[key]=stamp;table[key]=val;arg[key]=i;}
  }
 }
 for(auto u:cuts[t]){
  int best=INF,idx=-1;
  for(int k=0;k<=cap;k++){
   int key=base[k]+width_at(u.left,k);
   if(seen[key]==stamp&&table[key]<best) {best=table[key];idx=arg[key];}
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
 for(int j=1;j<16;j++){int k=cap;while(k&&w.substr(w.size()-k)!=p[j].substr(0,k))--k;w+=p[j].substr(k);}
 assert(w.size()==(size_t)(baseline_offset()+v));ofstream(file)<<w<<'\n';
}
vector<Ord> neighbors(const Ord &a) {
 vector<Ord> b;
 for(int i=0;i<16;i++)for(int j=i+1;j<16;j++)for(int k=j+1;k<=16;k++){
  Ord z=a;rotate(z.begin()+i,z.begin()+j,z.begin()+k);b.push_back(z);}
 return b;
}
int lim; bool use_suffix=true;
int relaxed[16][16],first[16];
vector<array<int,17>> suffix;
void make_relaxed(){
 for(int i=0;i<16;i++){
  first[i]=minimum(nextstep(i,-1,{}));
  for(int j=0;j<16;j++)if(i!=j)relaxed[i][j]=minimum(nextstep(j,i,State(cuts[i].size(),0)));
 }
}
void make_suffix(const vector<Ord>& o){
 suffix.resize(o.size());
 for(size_t i=0;i<o.size();i++){
  suffix[i][16]=0;
  for(int d=15;d>=0;d--)suffix[i][d]=suffix[i][d+1]+(d?relaxed[o[i][d-1]][o[i][d]]:first[o[i][0]]);
 }
}
int suffix_min(size_t l,size_t r,int depth){
 int v=INF;for(size_t i=l;i<r;i++)v=min(v,suffix[i][depth]);return v;
}
long long excluded=0,full=0;int best=INF;Ord bout{};
void batch(const vector<Ord>& orders,size_t l,size_t r,int depth,int before,const State &s){
 if(depth==16){++full;int v=minimum(s);if(v<best){best=v;bout=orders[l];}return;}
 for(size_t i=l;i<r;){
  int t=orders[i][depth];size_t j=i+1;while(j<r&&orders[j][depth]==t)++j;
  if(use_suffix&&(before<0?0:minimum(s))+suffix_min(i,j,depth)>lim){excluded+=j-i;i=j;continue;}
  State q=nextstep(t,before,s);
  if(minimum(q)+(use_suffix?suffix_min(i,j,depth+1):0)>lim) excluded+=j-i; else batch(orders,i,j,depth+1,t,q);
  i=j;
 }
}
// Compare the packed-key transition to direct literal overlaps.
void test_transitions(){
 // Negative offsets occur at the first cut of every ring at cap >= 6.
 for (const auto &r : rings) {
  int expected = 0;
  for (int k = 0; k < cap; ++k)
   expected = 8*expected + r[(int(r.size())-1+k)%int(r.size())]-'0';
  assert(enc(r,-1)==expected);
 }
 for(auto pair: {array{0,2},array{1,7},array{12,14}}){
  int i=pair[0],j=pair[1];
  State prev;for(size_t x=0;x<cuts[i].size();x++)prev.push_back((37*x+11)%61);
  State out=nextstep(j,i,prev);
  auto literal=[](const string &r,int p,int n){
   string s;for(int k=0;k<n;k++)s+=r[(p+k+(int)r.size())%r.size()];return s;
  };
  for(size_t y=0;y<cuts[j].size();y+=max(size_t(1),cuts[j].size()/50)){
   auto v=cuts[j][y];string b=literal(rings[j],v.off,cap);int best=INF;
   for(size_t x=0;x<cuts[i].size();x++){
    auto u=cuts[i][x];string a=literal(rings[i],u.off+8-u.gap-cap,cap);
    int k=cap;while(k&&a.substr(cap-k)!=b.substr(0,k))--k;
    best=min(best,prev[x]+cap-k+v.ch);
   }
   assert(best==out[y]);
  }
 }
 cout<<"literal transition controls passed"<<endl;
}
int main(int argc,char**argv){
 bool one_only=false;
 if(argc>1)cap=stoi(argv[1]);
 for(int i=2;i<argc;i++){string mode=argv[i];if(mode=="plain")use_suffix=false;else if(mode=="one")one_only=true;else return 2;}
 if(cap<5||cap>7)return 2;
 lim=target();
 init();test_transitions();make_relaxed();auto ref=plan("reference.plan"), known=plan("solution.plan");
 cout<<"cap "<<cap<<" ref "<<score(ref,INF)+baseline_offset()<<" known "<<score(known,INF)+baseline_offset()<<endl;render(ref,"reference-recut.txt");render(known,"known-recut.txt");
 auto one=neighbors(ref);
 sort(one.begin(),one.end());one.erase(unique(one.begin(),one.end()),one.end());
 auto orders=one;if(!one_only)for(auto &o:one){auto n=neighbors(o);orders.insert(orders.end(),n.begin(),n.end());}
 orders.push_back(ref);sort(orders.begin(),orders.end());orders.erase(unique(orders.begin(),orders.end()),orders.end());
 cout<<"suffix_bound "<<use_suffix<<" single "<<one.size()<<" depth<=2 "<<orders.size()<<" known_in_search "<<binary_search(orders.begin(),orders.end(),known)<<endl;
 auto clock=[](){return chrono::steady_clock::now();};auto start=clock();steps=0;int hits=0;
 for(auto &o:one)hits+=(score(o,lim)!=INF);
 cout<<"paired_naive hits "<<hits<<" states "<<steps<<" seconds "<<chrono::duration<double>(clock()-start).count()<<endl;
 start=clock();steps=0;if(use_suffix)make_suffix(one);batch(one,0,one.size(),0,-1,{});
 cout<<"paired_batch hits "<<full<<" states "<<steps<<" seconds "<<chrono::duration<double>(clock()-start).count()<<endl;assert(hits==full);
 start=clock();steps=excluded=full=0;best=INF;if(use_suffix)make_suffix(orders);batch(orders,0,orders.size(),0,-1,{});
 cout<<"all states "<<steps<<" excluded "<<excluded<<" hits "<<full<<" best_extra "<<best<<" seconds "<<chrono::duration<double>(clock()-start).count()<<endl;
 assert(orders.size()==(size_t)(excluded+full));if(full){cout<<"best_length "<<best+baseline_offset()<<endl;render(bout,"found.txt");}
}
