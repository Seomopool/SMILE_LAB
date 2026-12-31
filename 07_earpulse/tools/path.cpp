// Two-sided 45-degree grid router. All dimensions in 0.05 mm cells.
#include <cstdint>
#include <cmath>
#include <vector>
#include <queue>
#include <algorithm>
using namespace std;
struct State {int cost;int i; bool operator<(const State& rhs)const{return cost>rhs.cost;}};
extern "C" int trace(int w,int h,const uint8_t* clear,const uint8_t* via,const uint8_t* goal,
    const int* src,int count,int* backtrack,int stopAtPlane,int favorTop) {
    int n=w*h;
    vector<int> dist(2*n,2000000000),prev(2*n,-1);
    priority_queue<State> q;
    for(int j=0;j<count;j++){
        int i=src[j]; if(!clear[i])continue;
        dist[i]=0;q.push({0,i});
    }
    int d[8]={-w-1,-w,-w+1,1,w+1,w,w-1,-1};
    while(!q.empty()){
        State s=q.top();q.pop();
        int i=s.i;
        if(s.cost!=dist[i])continue;
        if(goal[i] || (stopAtPlane && via[i%n])){
            int l=0;
            do{backtrack[l++]=i;i=prev[i];}while(i!=-1);
            return l;
        }
        for(int j=0;j<9;j++){
            int k;
            int val;
            if(j==8){
                if(!via[i%n]||stopAtPlane)continue;
                k=(i+n)%(2*n);val=1850;
            }else{
                k=i+d[j];
                val=(j%2==0?14:10);
                if(k>=n && favorTop)val+=3;
                if(prev[i]!=-1 && (i-prev[i])!=d[j])val+=65;
            }
            if(!clear[k])continue;
            val+=clear[k]-1;
            if(s.cost+val<dist[k]){
                dist[k]=s.cost+val;prev[k]=i;q.push({dist[k],k});
            }
        }
    }
    return 0;
}
