"""Expected additional tracking approvals with native delay/loss, supersession and expiry."""
from physics import *
def phase(seed,src,p):return (seed*13+src*7)%p
def due(k,seed,src,p):return k%p==phase(seed,src,p)
def gains(k,seed,i,p,rad,cache,xe,ve,th,fit,cold,ref,queued,planned,second,last_ff):
    age=k-rad.k;xp=rad.x+rad.v*age*T
    default=[s for s in range(-4,10) if k+s>=0 and due(k+s,seed,i-1,p) and (cache is None or k+s>cache.k)]
    extra=[s for s in (3,7) if s not in default]
    if not extra:return 0.,0.,0
    fx=fit['forward'];rv=fit['reverse'];temp=180. if cold else th
    bt=max(.1,.88*(fade(temp)-GRADE))
    def cdf(probs,t):return sum(probs[:min(len(probs),max(0,t)+1)]) if t>=0 else 0.
    def arrival(s,h):
        # A scheduled packet still in flight is conditioned on not yet visible.
        old=cdf(fx,-s) if s<=0 else 0.
        return max(0.,cdf(fx,min(5,h-s))-old)/max(1e-12,1.-old)
    answers={};expected=0.;value=0.
    def approved(h,s):
        key=h,s
        if key in answers:return answers[key]
        dr=1 if age<=1 else age+h
        rr=Anchor(k+h-dr,xp+rad.v*(h-dr)*T,rad.v,rad.ex,rad.ev)
        rrnow=reach(rr,k+h);rh=rr.x+rr.v*dr*T
        ego=xe;speed=ve
        for j in range(h):
            dx,speed=mov(speed,bounded((queued if j==0 else planned if j==1 else second),-bt,1.),T)
            ego+=dx
        queue_h=planned if h==1 else second
        enc=cache if s is None else Anchor(k+s,xp+rad.v*s*T,rad.v,.25,.15,cache.plan if cache else 0.)
        use=enc is not None and 0<=k+h-enc.k<=30
        jj=intersect(rrnow,reach(enc,k+h)) if use else rrnow
        def permitted(box,use_ff):
            if box is None:return False
            g=box[0]-ego-.075-L
            if g<stop(speed+.05,box[2],authority(temp+.25,temp-.25,speed+.05,.2),.2):return False
            ff=correction(last_ff*.8**max(0,h-1),enc,rr,k+h,use_ff)
            base,_=proposal(k+h,rh-ego-L,rr.v,speed,ref,queue_h,ff,bt)
            return screen(g,speed+.05,box[2],temp,queue_h,base,bt)[0]>=0
        ok=jj is not None and (permitted(jj,use) or (use and permitted(rrnow,False)))
        answers[key]=float(ok)
        return answers[key]
    def chance(h,send):
        # A newer timely generation supersedes an earlier one. Failed attempts
        # retain the cache; independent forward outcomes are a fitted approximation.
        survive=1.;v=0.
        for s in sorted(send,reverse=True):
            if s>=h:continue
            q=arrival(s,h)
            if q>0:v+=survive*q*approved(h,s);survive*=1-q
        return v+survive*approved(h,None)
    for delay,prob in enumerate(rv):
        if not prob:continue
        usable=[s for s in extra if delay<=s]
        expected+=prob*len(usable)
        if usable:
            for h in range(1,11):value+=prob*(chance(h,default+usable)-chance(h,default))
    return value,54.+88.*expected,len(extra)
