"""Causal set propagation, exact finite sequence screen and fixed V5.1 controller (SI)."""
import math
from typing import NamedTuple
T=.1
L=16.5
BP=5.2
A=1.
D0=5.
AE=9.81*.06+.12
GRADE=.06*9.81
def mov(v,a,h):
    h=min(h,-v/a) if a<0 else h
    return v*h+.5*a*h*h,max(0.,v+a*h)
def peak(v,a,w,b,h):
    knots=[0.,h]
    if a<0 and 0<-v/a<h: knots.append(-v/a)
    if b<0 and 0<-w/b<h: knots.append(-w/b)
    if a!=b:
        root=(w-v)/(a-b)
        if 0<root<h and v+a*root>=0 and w+b*root>=0:knots.append(root)
    return max(mov(v,a,s)[0]-mov(w,b,s)[0] for s in knots)
def fade(th):return 5.-.01*min(280.,max(0.,th-220.))
def authority(hot,low,v,tau):
    vr=v+tau
    floor=.9*2.2-AE
    hi=hot+.012*(BP*vr*tau+.5*vr*vr*(1+AE/floor))
    lo=25+(low-25)*math.exp(-(29.3+1.58*vr)*(tau+vr/floor)/3e6)
    if hi>500 or lo<80 or low<80 or hot>500:return 0.
    return .9*fade(hi)-AE
def stop(v,w,b,tau):
    if b<=0:return math.inf
    # All admissible b <= BP. Relative displacement before predecessor rest
    # is convex across the reaction and braking pieces while both are moving.
    assert b<=BP
    return D0+max(0.,v*tau+.5*tau*tau+(v+tau)**2/(2*b)-w*w/(2*BP))
class Anchor(NamedTuple):
    k:int
    x:float
    v:float
    ex:float
    ev:float
    plan:float=0.
def reach(z,k):
    h=(k-z.k)*T
    assert h>=0
    dx,vl=mov(max(0.,z.v-z.ev),-BP,h)
    dxu,vu=mov(z.v+z.ev,A,h)
    return (z.x-z.ex+dx,z.x+z.ex+dxu,vl,vu)
def intersect(r,p):
    a,b,c,d=max(r[0],p[0]),min(r[1],p[1]),max(r[2],p[2]),min(r[3],p[3])
    return (a,b,c,d) if a<=b+1e-10 and c<=d+1e-10 else None
def screen(g,v,w,th,queue,base,bt):
    cand=[base]+[(max(-bt,min(base[0],f)),max(-bt,min(base[1],f))) for f in (-.35,-.8,-1.6,-bt)]
    def step(g,v,w,hi,lo,u):
        b=authority(hi,lo,v,.2)
        if b<=0:return None
        a=max(u,-b)
        m=g-peak(v,a,w,-BP,T)-D0
        dx,v1=mov(v,a,T);dp,w1=mov(w,-BP,T)
        g1=g+dp-dx;h1=hi+.012*BP*dx
        l1=25+(lo-25)*math.exp(-(29.3+1.58*max(v,v1))*T/3e6)
        s=min(m,g1-stop(v1,w1,authority(h1,l1,v1,T),T))
        return (g1,v1,w1,h1,l1,s) if s>=0 else None
    first=step(g,v,w,th+.25,th-.25,queue)
    if first:
        seen=set()
        for j,pair in enumerate(cand):
            if pair in seen:continue
            seen.add(pair)
            st=step(*first[:5],pair[0])
            if st:
                end=step(*st[:5],pair[1])
                if end:return j,*pair,min(first[5],st[5],end[5])
    return -1,-BP,-BP,-math.inf
def bounded(x,lo,hi):return max(lo,min(hi,x))
def proposal(s,rg,rp,v,ref,queue,ff,bt):
    def command(g,p,w,u):
        raw=1.2*(g-ref-.6*(w-22))+1.6*(p-w)+ff
        return bounded(bounded(raw,u-.25,u+.25),-bt,1.),raw
    u,raw=command(rg,rp,v,queue)
    df,v1=mov(v,bounded(queue,-bt,1.),T)
    u2,_=command(rg+rp*T-df,rp,v1,u)
    return (u,u2),raw
def correction(last,radio,radar,k,allowed):
    ff=.8*last
    if allowed and radio:
        age=(k-radio.k)*T;h=(k-radar.k)*T
        if h<=age+1e-9 and age<=.5+1e-9:
            a0=max(0.,age-h);_,v0=mov(radio.v,radio.plan,a0);_,v1=mov(v0,radio.plan,h)
            if abs(v0-radar.v)<=radio.ev+radar.ev+(BP+A)*a0+1e-9:
                ff+=.2*bounded(.6*(v1-v0)*max(0.,1.-age/.5),-.12,.12)
    return ff
def preview(queue,second):
    def integral(t):return min(t,T)*queue+max(0.,t-T)*second
    return [int(round(1000*bounded((integral((j+1)*.8/3)-integral(j*.8/3))/(.8/3),-BP,1))) for j in range(3)]
