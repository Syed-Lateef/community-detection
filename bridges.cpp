// Optional acceleration of the exact, unweighted edge-betweenness pass.
// Each worker accumulates its own edge scores, with a fixed source order.
#include <algorithm>
#include <thread>
#include <vector>
#include <utility>
using namespace std;

extern "C" void scores(int n, int m, int* ends, double* out, int workers) {
    vector<vector<pair<int,int>>> graph(n);
    for(int i=0; i<m; ++i) {
        int a=ends[2*i], b=ends[2*i+1];
        graph[a].emplace_back(b,i);
        graph[b].emplace_back(a,i);
    }
    vector<vector<double>> partial(workers,vector<double>(m));
    vector<thread> pool;
    for(int t=0; t<workers; ++t) pool.emplace_back([&,t] {
        vector<int> depth(n), order(n);
        vector<double> paths(n), credit(n);
        for(int root=t; root<n; root+=workers) {
            fill(depth.begin(),depth.end(),-1);
            order[0]=root;
            depth[root]=0;
            paths[root]=1;
            credit[root]=0;
            int end=1;
            // Count all shortest paths out of this source.
            for(int i=0; i<end; ++i) {
                int u=order[i];
                for(auto [v,id]:graph[u]) {
                    if(depth[v]<0) {
                        depth[v]=depth[u]+1;
                        paths[v]=0;
                        credit[v]=0;
                        order[end++]=v;
                    }
                    if(depth[v]==depth[u]+1) paths[v]+=paths[u];
                }
            }
            // Split each destination's credit between all predecessors.
            for(int i=end-1; i>0; --i) {
                int v=order[i];
                double unit=(1+credit[v])/paths[v];
                for(auto [u,id]:graph[v]) if(depth[u]+1==depth[v]) {
                    double share=unit*paths[u];
                    partial[t][id]+=share;
                    credit[u]+=share;
                }
            }
        }
    });
    for(auto& worker:pool) worker.join();
    for(int j=0; j<m; ++j) {
        out[j]=0;
        for(auto& row:partial) out[j]+=row[j]/2;
    }
}
