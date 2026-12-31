// Periodic light. Exact RC update for each short midpoint-current segment.
// Crossings are interpolated, and both propagation delays elapse before reintegration.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <iomanip>
#include <vector>
using namespace std;
int main(){
    double ph,c,r,i0,depth,hz,vh,bias,kick,td;
    cout<<setprecision(12);
    while(cin>>i0>>c>>r>>vh>>bias>>kick>>td>>hz>>depth>>ph){
        double start=-.5,end=.5,dt=20e-6,tau=c*r*1e-6,drop=-expm1(-dt/tau);
        const double W=6.283185307179586*hz;
        double ready=start,v=0;
        vector<double>times;
        for(int j=0;j<50000;j++){
            const double l=start+j*dt,u=l+dt;
            if(u<=ready)continue;
            double a=max(ready,l),span=u-a;
            double i=i0*(1+depth*sin(W*(a+u)*.5+ph))-bias;
            double eq=i*r*.001;
            double nv=v+(eq-v)*(l>=ready?drop:-expm1(-span/tau));
            if(nv>=vh&&v<vh){
                double crossing=a+tau*log1p((vh-v)/(eq-vh));
                if(!isfinite(crossing))crossing=u;
                double edge=crossing+.5*td;
                if(edge>=0&&edge<end)times.push_back(edge);
                ready=crossing+td;
                double iph=i0*(1+depth*sin(W*ready+ph))-bias;
                v=max(0.,iph)*300.e-9+kick*1000/c;
            }else v=nv;
        }
        cout<<times.size();
        for(double t:times)cout<<" "<<t;
        cout<<"\n";
    }
}
