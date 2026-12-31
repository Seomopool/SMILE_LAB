// Four-layer grid router for this review design. Input is a geometric pad list from boards.py.
// Each trace/via is additionally checked using exact vector geometry after routing.
#include <iostream>
#include <vector>
#include <cmath>
#include <cstring>
#include <algorithm>
#include <queue>
#include <string>
#include <tuple>
#include <limits>
using namespace std;
const double grid=.1, r=.08, clr=.168;
double vd=.275, pad_clear=.168;
const int inf=1000000000;
struct Node{int x,y,z;};
struct Pad{double x,y,w,h;int z,net,circ;};
struct Net{string name; vector<Pad> p;};
vector<Net> nets;
int W,H,S,N;
vector<int> occ,blockV,viaBias,cost,back,hit,done,dir;
int serial=0;
int node(int x,int y,int z){return x+W*y+S*z;}
Node at(int p){return {p%W,p%S/W,p/S};}
inline void cover(int &dst,int n){if(!dst)dst=n; else if(dst!=n)dst=-1;}
void mark(double x,double y,double w,double h,int z,int n,bool circle,bool fixed,bool via=false){
    int x0=round(x/grid),y0=round(y/grid),u=ceil((w/2+clr+vd)/grid)+2,v=ceil((h/2+clr+vd)/grid)+2;
    for(int j=max(0,y0-v);j<=min(H-1,y0+v);j++)
     for(int i=max(0,x0-u);i<=min(W-1,x0+u);i++){
        double dx=abs(i*grid-x),dy=abs(j*grid-y);
        double dist=circle?sqrt(dx*dx+dy*dy)-w/2:std::hypot(max(dx-w/2,0.),max(dy-h/2,0.));
        if(dist<clr+r-1e-6){
            if(z<0)for(int l=0;l<4;l++)cover(occ[node(i,j,l)],n);
            else cover(occ[node(i,j,z)],n);
        }
        if(dist<vd+(fixed?pad_clear:clr)-1e-6)cover(blockV[node(i,j,0)],fixed||via?-1:n);
     }
}
struct Q{int f,g,p;bool operator<(const Q& other) const{return f>other.f||(f==other.f && g<other.g);}};
void path(const vector<int>&route,int id) {
    auto emit=[&](int a,int b){
        Node l=at(a),m=at(b);
        if(l.z!=m.z)cout<<"V "<<nets[id].name<<" "<<l.x<<" "<<l.y<<"\n";
        else cout<<"T "<<nets[id].name<<" "<<l.z<<" "<<l.x<<" "<<l.y<<" "<<m.x<<" "<<m.y<<"\n";
    };
    int a=route[0],l=a,d=0;
    for(int p:route){
        Node t=at(p);
        if(at(l).z!=t.z)mark(grid*t.x,grid*t.y,2*vd,2*vd,-1,id,true,false,true);
        else mark(grid*t.x,grid*t.y,2*r,2*r,t.z,id,true,false);
        if(d&&d!=p-l){emit(a,l);a=l;}
        d=p-l;l=p;
    }
    if(a!=l)emit(a,l);
}
bool grow(int n,vector<int>&tree,Pad pad){
    int x=round(pad.x/grid),y=round(pad.y/grid);
    int corner=inf,near=0;
    for(int v:tree){
        auto t=at(v); int k=max(abs(x-t.x),abs(y-t.y))*10+min(abs(x-t.x),abs(y-t.y))*4+(pad.z<0||pad.z==t.z?0:70);
        if(k<corner){corner=k;near=v;}
    }
    Node target=at(near);
    auto heuristic=[&](int a,int b){return max(abs(a-target.x),abs(b-target.y))*10+min(abs(a-target.x),abs(b-target.y))*4;};
    ++serial;
    for(int v:tree)hit[v]=serial;
    priority_queue<Q> pq;
    vector<int> seen;
    auto put=[&](int p,int g,int h,int prev,int d){
        if(g>=cost[p]||done[p]==serial||(occ[p]&&occ[p]!=n))return;
        if(cost[p]==inf)seen.push_back(p);
        cost[p]=g;back[p]=prev;dir[p]=d;pq.push({g+h,g,p});
    };
    for(int z=0;z<4;z++)if(pad.z<0||pad.z==z)put(node(x,y,z),0,0,-1,-1);
    int dst=-1;
    int dx[]={1,0,-1,0,1,1,-1,-1},dy[]={0,1,0,-1,1,-1,1,-1};
    while(!pq.empty()){
        Q q=pq.top();pq.pop();int u=q.p;
        if(q.g>cost[u]||done[u]==serial)continue;
        done[u]=serial;
        if(hit[u]==serial){dst=u;break;}
        Node t=at(u);
        int j=t.x,k=t.y,z=t.z;
        for(int d=0;d<8;d++){
            int a=j+dx[d],b=k+dy[d];
            if(a<5||a>=W-5||b<5||b>=H-5)continue;
            int v=node(a,b,z);
            int change=dir[u]>=0&&dir[u]!=d?29:0;
            // Reserve inner 1 for ground. Keep other signals off this layer.
            int extra=(z==1 && nets[n].name!="GND")?130:0;
            if(z==2&&nets[n].name!="VCORE"&&nets[n].name!="V33")extra+=2;
            if(z==3&&nets[n].name[0]=='M')extra+=3;
            put(v,q.g+(d>=4?14:10)+change+extra,heuristic(a,b),u,d);
        }
        int lock=blockV[u%S];
        if((lock==0||lock==n)&&j>=7&&k>=7&&j<W-7&&k<H-7)
          for(int l=0;l<4;l++)if(l!=z)put(node(j,k,l),q.g+158+viaBias[u%S],heuristic(j,k),u,-1);
    }
    for(int v:seen)cost[v]=inf;
    if(dst<0)return false;
    vector<int> pts;
    for(int p=dst;p>=0;p=back[p]){
        if(!pts.empty()&&at(pts.back()).z!=at(p).z)
            for(int z=0;z<4;z++)tree.push_back(p%S+z*S);
        pts.push_back(p);
        tree.push_back(p);
    }
    if(pad.z<0)for(int z=0;z<4;z++)tree.push_back(node(x,y,z));
    path(pts,n);return true;
}
bool wire(int n){
    auto pads=nets[n].p;
    if(pads.size()<2)return true;
    vector<int> tree;
    Pad p=pads[0];pads.erase(pads.begin());
    for(int l=0;l<4;l++)if(p.z<0||p.z==l)tree.push_back(node(round(p.x/grid),round(p.y/grid),l));
    while(!pads.empty()){
        double best=1e12;int k=0;
        for(int i=0;i<(int)pads.size();i++){
            int x=round(pads[i].x/grid),y=round(pads[i].y/grid);
            for(int v:tree){
                auto t=at(v);double score=(t.x-x)*(t.x-x)+(t.y-y)*(t.y-y)+(pads[i].z<0||t.z==pads[i].z?0:300);
                if(score<best){best=score;k=i;}
            }
        }
        Pad p=pads[k];
        if(!grow(n,tree,p)){
            cerr<<"Unrouted "<<nets[n].name<<" at "<<p.x<<","<<p.y<<" remaining "<<pads.size()<<"\n";return false;
        }
        pads.erase(pads.begin()+k);
    }
    return true;
}
int main(int argc,char** argv){
    if(argc>1){vd=.25;pad_clear=.155;}
    int count;cin>>W>>H>>count;S=W*H;N=S*4;
    occ.resize(N);blockV.resize(S);viaBias.resize(S);cost.assign(N,inf);dir.resize(N);back.resize(N);done.resize(N);hit.resize(N);nets.resize(count+1);
    for(int i=1;i<=count;i++){
        int sz;cin>>nets[i].name>>sz;
        for(int k=0;k<sz;k++){
            Pad p;cin>>p.x>>p.y>>p.w>>p.h>>p.z>>p.circ;p.net=i;
            mark(p.x,p.y,p.w,p.h,p.z,i,p.circ,true);
            nets[i].p.push_back(p);
        }
    }
    // Keep via openings out from under components even on the same net.
    int boxes=0;cin>>boxes;
    for(int k=0;k<boxes;k++){
        double cx,cy,w,h;int penalty;cin>>cx>>cy>>w>>h>>penalty;
        double extra=argc>1?.20:.25; // drill radius 0.15 plus 0.05 mm for V24 or 0.10 mm otherwise
        for(int j=max(0,int((cy-h/2-extra)/grid));j<=min(H-1,int(ceil((cy+h/2+extra)/grid)));j++)
        for(int i=max(0,int((cx-w/2-extra)/grid));i<=min(W-1,int(ceil((cx+w/2+extra)/grid)));i++){
            if (abs(i*grid-cx)<=w/2+extra-1e-6 && abs(j*grid-cy)<=h/2+extra-1e-6)
            { if(penalty<0)blockV[node(i,j,0)]=-1;else viaBias[node(i,j,0)]=penalty; }
        }
    }
    // Optional fixed copper (repeated analog lanes) and non-target pads.
    int locks=0;
    if(cin>>locks){
        for(int j=0;j<locks;j++){
            int type,n,layer;double x,y,xx,yy;
            cin>>type>>n>>layer>>x>>y>>xx>>yy;
            if(type==0)mark(x,y,xx,yy,layer,n,false,true);
            else if(type==1)mark(x,y,2*vd,2*vd,-1,n,true,false,true);
            else{
                int length=round(max(abs(xx-x),abs(yy-y))/grid);
                for(int k=0;k<=length;k++){
                    double f=k/double(max(1,length));
                    mark(x+(xx-x)*f,y+(yy-y)*f,2*r,2*r,layer,n,true,false);
                }
            }
        }
    }
    int failed=0;
    for(int n=1;n<=count;n++)if(!wire(n))failed++;
    return failed>0;
}
