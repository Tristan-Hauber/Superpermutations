// Search positive three-cut moves, permitting overlapping spans and requiring one path.
// Usage: crossing PAD TRIALS [SEED_FILE] < moves.txt. TRIALS=0 runs an exact
// small-panel search (at most twelve cuts), including disconnected partial batches.
#include <algorithm>
#include <array>
#include <climits>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>

using Row = std::array<long long, 10>;
using Triple = std::array<int, 3>;

std::vector<Row> read(std::istream& in) {
    std::vector<Row> rows;
    for (Row row; in >> row[0]; rows.push_back(row))
        for (int j = 1; j < 10; ++j)
            if (!(in >> row[j])) throw std::runtime_error("incomplete move");
    return rows;
}

struct Search {
    std::vector<Row> rows;
    std::vector<long long> start, end;
    std::vector<Triple> cuts;
    std::vector<std::vector<int>> near;
    std::vector<int> next, rank, blocked, selected, best;
    long long score = 0, high = -1;

    Search(std::vector<Row> input, long long pad): rows(std::move(input)) {
        std::vector<std::array<long long,2>> coordinates;
        for (const auto& r : rows) {
            if (r[0] <= 0) throw std::runtime_error("move gain must be positive");
            for (int j : {1,3,5}) {
                if (r[j] >= r[j+1]) throw std::runtime_error("invalid window coordinates");
                coordinates.push_back({r[j],r[j+1]});
            }
        }
        std::sort(coordinates.begin(),coordinates.end());
        for (auto c: coordinates) {
            if (!start.empty() && start.back()==c[0]) {
                if (end.back()!=c[1]) throw std::runtime_error("conflicting cut ends");
                continue;
            }
            start.push_back(c[0]); end.push_back(c[1]);
        }
        near.resize(start.size());
        for (int i=0;i<int(start.size());++i)
            for (int j=0;j<int(start.size());++j)
                if (end[i]+pad>=start[j] && end[j]+pad>=start[i]) near[i].push_back(j);
        auto index=[&](long long p){return int(std::lower_bound(start.begin(),start.end(),p)-start.begin());};
        for (const auto& r: rows) cuts.push_back({index(r[1]),index(r[3]),index(r[5])});
        next.resize(start.size()+1); rank.resize(next.size()); blocked.resize(start.size());
        clear();
    }

    void clear() {
        std::iota(next.begin(),next.end(),1);
        std::fill(blocked.begin(),blocked.end(),0);
        selected.clear(); score=0;
    }
    bool connected() {
        int n=next.size(), x=0;
        std::fill(rank.begin(),rank.end(),-1);
        for (int i=0;i<n;++i) {
            if(x>=n || rank[x]!=-1) return false;
            rank[x]=i; x=next[x];
        }
        return x==n;
    }
    bool free(int h) const {
        const auto [a,b,c]=cuts[h];
        if (!(a<b && b<c) || blocked[a] || blocked[b] || blocked[c]) return false;
        for (int i : near[a]) if(i==b || i==c) return false;
        for (int i : near[b]) if(i==c) return false;
        return true;
    }
    void apply(int h, bool add) {
        const auto [a,b,c]=cuts[h];
        const int d=add?1:-1;
        next[a]=(add?b:a)+1; next[b]=(add?c:b)+1; next[c]=(add?a:c)+1;
        for (int i : {a,b,c}) for (int j:near[i]) blocked[j]+=d;
        score += d*rows[h][0];
        if (add) selected.push_back(h); else selected.pop_back();
    }
    void keep() {
        if (score>high) {high=score;best=selected;}
    }
    void exact(int from) {
        // Connectivity is not monotone. Check before storing a batch, never
        // use disconnectedness to cut off supersets in this exact mode.
        if (score>high && connected()) keep();
        for (int h=from; h<int(rows.size()); ++h) if(free(h)) {
            apply(h,true); exact(h+1); apply(h,false);
        }
    }
    void greedy(const std::vector<int>& order) {
        bool grew;
        do {
            grew=false;
            for (int h:order) if (free(h)) {
                const auto [a,b,c]=cuts[h];
                // In current traversal order, the rotation must follow the
                // cyclic order of these three tails, rather than reverse it.
                const int x=rank[a],y=rank[b],z=rank[c];
                if (!((x<y&&y<z)||(y<z&&z<x)||(z<x&&x<y))) continue;
                apply(h,true);
                if (!connected()) throw std::logic_error("path invariant failed");
                grew=true;
            }
        } while(grew);
        keep();
    }
};

int main(int argc,char** argv) {
    if(argc<3 || argc>4) {std::cerr<<"usage: crossing PAD TRIALS [SEED_FILE]\n";return 2;}
    int pad=std::stoi(argv[1]), trials=std::stoi(argv[2]);
    if(pad<0 || trials<0) throw std::runtime_error("parameters must be nonnegative");
    Search s(read(std::cin),pad);
    if(trials==0) {
        if(s.start.size()>12) throw std::runtime_error("exact mode is limited to twelve cuts");
        s.exact(0);
    } else {
        std::vector<int> seed;
        if(argc==4) {
            std::ifstream f(argv[3]); if(!f) throw std::runtime_error("cannot read seed");
            for(const auto& row:read(f)) {
                const auto i=std::find(s.rows.begin(),s.rows.end(),row);
                if(i==s.rows.end()) throw std::runtime_error("seed not present in input");
                seed.push_back(i-s.rows.begin());
            }
            for(int h:seed){
                if(!s.free(h)) throw std::runtime_error("seed has incompatible cuts");
                s.apply(h,true);
            }
            if(!s.connected())throw std::runtime_error("seed is disconnected");
            s.keep();
        }
        std::vector<int> order(s.rows.size());std::iota(order.begin(),order.end(),0);
        auto descending=[&](int a,int b){return s.rows[a][0]>s.rows[b][0];};
        std::stable_sort(order.begin(),order.end(),descending);
        std::vector<std::pair<size_t,size_t>> buckets;
        for(size_t a=0,b;a<order.size();a=b){
            b=a+1;
            while(b<order.size() && s.rows[order[a]][0]==s.rows[order[b]][0]) ++b;
            buckets.push_back({a,b});
        }
        std::mt19937 rng(153);
        for(int trial=0;trial<trials;trial++){
            if(trial)for(auto [a,b]:buckets)std::shuffle(order.begin()+a,order.begin()+b,rng);
            s.clear();
            if(trial%4!=1)for(int h:seed)
                if(trial%4==0 || rng()%4!=0) s.apply(h,true);
            if(!s.connected())continue;
            s.greedy(order);
        }
    }
    for(int h:s.best) for(int i=0;i<10;++i)
        std::cout<<s.rows[h][i]<<(i==9?'\n':' ');
    std::cerr<<"cut_count="<<s.start.size()<<" move_count="<<s.rows.size()
             <<" selected="<<s.best.size()<<" saved="<<s.high<<'\n';
}
