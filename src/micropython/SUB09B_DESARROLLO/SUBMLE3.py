"""Validated iterative Gamma/Beta MLE from 01_EST/STATLIB.py."""
import math
def digamma(x):
    if x<=0: raise ValueError('x>0')
    ans=0.
    while x<8.:
        ans-=1./x; x+=1.
    r=1./x; r2=r*r
    return ans+math.log(x)-r/2-r2*(1./12-r2*(1./120-r2*(1./252-r2/240)))

def trigamma(x):
    if x<=0:raise ValueError('x>0')
    ans=0.
    while x<8.:
        ans+=1./(x*x);x+=1.
    r=1./x;r2=r*r
    return ans+r+r2/2+r*r2*(1./6-r2*(1./30-r2*(1./42-r2/30)))

def gamma_mv(mean,mlog):
    if mean<=0:raise ValueError('media>0')
    h=math.log(mean)-mlog
    if h<=0:raise ValueError('log media invalid')
    a=max(0.01,(3-h+math.sqrt((h-3)**2+24*h))/(12*h))
    for step in range(80):
        f=math.log(a)-digamma(a)-h
        der=1./a-trigamma(a)
        delta=f/der
        anew=a-delta
        if anew<=0 or anew>a*10:anew=a/2.
        if abs(anew-a)<1.e-9*max(1.,a):
            return anew,mean/anew
        a=anew
    raise ValueError('gamma MV no conv')

def beta_mv(mean,mlog,mlog1,variance):
    if not (0<mean<1 and 0<variance<mean*(1-mean)):
        raise ValueError('momentos Beta')
    k=mean*(1-mean)/variance-1.
    a=max(.02,mean*k);b=max(.02,(1-mean)*k)
    for it in range(70):
        c=digamma(a+b)
        g1=digamma(a)-c-mlog
        g2=digamma(b)-c-mlog1
        error=abs(g1)+abs(g2)
        if error<1.e-10:return a,b
        t=trigamma(a+b)
        aa=trigamma(a)-t
        bb=trigamma(b)-t
        det=aa*bb-t*t
        if abs(det)<1.e-17:raise ValueError('MV singular')
        da=(bb*g1+t*g2)/det
        db=(t*g1+aa*g2)/det
        rate=1.
        moved=False
        for j in range(35):
            na=a-rate*da;nb=b-rate*db
            if na>0 and nb>0:
                c2=digamma(na+nb)
                err=abs(digamma(na)-c2-mlog)+abs(digamma(nb)-c2-mlog1)
                if err<error:
                    a=na;b=nb;moved=True;break
            rate/=2.
        if not moved:raise ValueError('MV beta no conv')
    raise ValueError('MV beta no conv')
