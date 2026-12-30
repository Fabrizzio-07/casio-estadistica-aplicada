"""Univariate probability laws. CDF includes the cut; SF excludes it."""
import math
import NUM
import SUBDIST

DISCRETE=("Bern","UnifD","Bin","Hip","Poi","Geo","BN","Pas","BetaBin","Skellam")
CONTINUOUS=("UnifC","Normal","Exp","Gamma","Beta","Chi2","t","F")
NAMES=DISCRETE+CONTINUOUS

def integer(x):
    return NUM.finite(x) and int(x)==x

def validate(name,p):
    if name not in NAMES or not all(NUM.finite(v) for v in p):
        raise ValueError("Familia o parametro invalido")
    required={"Bern":1,"UnifD":2,"Bin":2,"Hip":3,"Poi":1,"Geo":1,
              "BN":2,"Pas":2,"BetaBin":3,"Skellam":2,"UnifC":2,
              "Normal":2,"Exp":1,"Gamma":2,"Beta":2,"Chi2":1,"t":1,"F":2}
    if len(p)!=required[name]:raise ValueError("Numero de parametros")
    if name in ("Bern","Geo") and not 0<=p[0]<=1:raise ValueError("p en [0,1]")
    if name in ("Bin","BetaBin") and (not integer(p[0]) or p[0]<0):raise ValueError("n entero >=0")
    if name=="Bin" and not 0<=p[1]<=1:raise ValueError("p en [0,1]")
    if name=="UnifD" and (not integer(p[0]) or not integer(p[1]) or p[1]<p[0]):raise ValueError("a,b enteros")
    if name=="Hip" and (not all(integer(v) for v in p) or p[0]<1 or not 0<=p[1]<=p[0] or not 0<=p[2]<=p[0]):raise ValueError("N,K,m invalidos")
    if name=="Poi" and p[0]<0:raise ValueError("lambda >=0")
    if name in ("Exp","Chi2","t") and p[0]<=0:raise ValueError("Parametro >0")
    if name in ("BN","Pas") and (p[0]<1 or not integer(p[0]) or not 0<p[1]<=1):raise ValueError("r entero y p>0")
    if name=="Geo" and p[0]==0:raise ValueError("p>0")
    if name=="BetaBin" and (p[1]<=0 or p[2]<=0):raise ValueError("a,b>0")
    if name=="Skellam" and (p[0]<0 or p[1]<0):raise ValueError("Tasas >=0")
    if name=="UnifC" and p[1]<=p[0]:raise ValueError("b>a")
    if name=="Normal" and p[1]<=0:raise ValueError("sigma>0")
    if name in ("Gamma","Beta","F") and (p[0]<=0 or p[1]<=0):raise ValueError("Parametros >0")
    return tuple(p)

def support(name,p):
    validate(name,p)
    if name=="Bern":return 0,1
    if name=="UnifD":return p
    if name in ("Bin","BetaBin"):return 0,p[0]
    if name=="Hip":return max(0,p[2]-(p[0]-p[1])),min(p[1],p[2])
    if name in ("Poi","Geo","BN"):return 0,None
    if name=="Skellam":return None,None
    if name=="Pas":return p[0],None
    if name=="UnifC":return p
    if name=="Beta":return 0,1
    if name in ("Exp","Gamma","Chi2","F"):return 0,None
    return None,None

def logcomb(n,k):
    if k<0 or k>n:return None
    return NUM.loggamma(n+1)-NUM.loggamma(k+1)-NUM.loggamma(n-k+1)

def pois(k,lam):
    if k<0:return 0.
    if lam==0:return float(k==0)
    return math.exp(-lam+k*math.log(lam)-NUM.loggamma(k+1))

def pmf(name,k,p):
    validate(name,p)
    if name not in DISCRETE:raise ValueError("Masa solo discreta")
    if not integer(k):return 0.
    lo,hi=support(name,p)
    if lo is not None and k<lo or hi is not None and k>hi:return 0.
    if name=="Bern":return p[0] if k==1 else 1-p[0]
    if name=="UnifD":return 1/(p[1]-p[0]+1)
    if name=="Bin":
        n,q=p
        if n==0:return float(k==0)
        if q==0:return float(k==0)
        if q==1:return float(k==n)
        return math.exp(logcomb(n,k)+k*math.log(q)+(n-k)*math.log(1-q))
    if name=="Hip":
        n,a,m=p
        return math.exp(logcomb(a,k)+logcomb(n-a,m-k)-logcomb(n,m))
    if name=="Poi":return pois(k,p[0])
    if name in ("Geo","BN","Pas"):
        r,q=(1,p[0]) if name=="Geo" else p
        fails=k if name=="Geo" else (k-r if name=="Pas" else k)
        if q==1:return float(fails==0)
        return math.exp(logcomb(fails+r-1,fails)+r*math.log(q)+fails*math.log(1-q))
    if name=="BetaBin":
        n,a,b=p
        return math.exp(logcomb(n,k)+NUM.loggamma(k+a)+NUM.loggamma(n-k+b)
                        -NUM.loggamma(n+a+b)+NUM.loggamma(a+b)-NUM.loggamma(a)-NUM.loggamma(b))
    if name=="Skellam":
        a,b=p
        if a==0 and b==0:return float(k==0)
        high=int(max(a,b)+15*math.sqrt(max(a,b))+40)
        if high>1200:raise ValueError("Skellam fuera de limite")
        return sum(pois(j+k,a)*pois(j,b) for j in range(max(0,-k),high+1))

def pdf(name,x,p):
    validate(name,p)
    if name not in CONTINUOUS:raise ValueError("Densidad solo continua")
    lo,hi=support(name,p)
    if lo is not None and x<lo or hi is not None and x>hi:return 0.
    if name=="UnifC":return 1/(p[1]-p[0]) if p[0]<=x<=p[1] else 0.
    if name=="Normal":
        z=(x-p[0])/p[1]
        return math.exp(-z*z/2)/(p[1]*math.sqrt(2*math.pi))
    if name=="Exp":return math.exp(-x/p[0])/p[0] if x>=0 else 0.
    if name=="t":
        v=p[0]
        return math.exp(NUM.loggamma((v+1)/2)-NUM.loggamma(v/2)
                        -.5*math.log(v*math.pi)-(v+1)/2*math.log(1+x*x/v))
    if x<=0:
        if name in ("Gamma","Beta","Chi2","F"):
            shape=p[0]/2 if name in ("Chi2","F") else p[0]
            if x<0 or shape>1:return 0.
            if shape<1:return float("inf")
            if name=="Gamma":return 1/p[1]
            if name=="Chi2":return .5
            if name=="Beta":return p[1]
            return 1.
        return 0.
    if name=="Gamma":
        a,b=p;log=(a-1)*math.log(x)-x/b-NUM.loggamma(a)-a*math.log(b)
    elif name=="Beta":
        a,b=p
        if x>=1:return (float("inf") if b<1 else (a if b==1 else 0.)) if x==1 else 0.
        log=(a-1)*math.log(x)+(b-1)*math.log(1-x)+NUM.loggamma(a+b)-NUM.loggamma(a)-NUM.loggamma(b)
    elif name=="Chi2":
        a=p[0]/2;log=(a-1)*math.log(x)-x/2-a*math.log(2)-NUM.loggamma(a)
    else:
        a,b=p;u=a/2;v=b/2
        log=u*math.log(a/b)+(u-1)*math.log(x)-(u+v)*math.log(1+a*x/b)+NUM.loggamma(u+v)-NUM.loggamma(u)-NUM.loggamma(v)
    return math.exp(log)

def cdf_sf(name,x,p):
    validate(name,p)
    if name in DISCRETE:
        k=math.floor(x)
        lo,hi=support(name,p)
        if lo is not None and k<lo:return 0.,1.
        if hi is not None and k>=hi:return 1.,0.
        if name=="Bin":return SUBDIST.binom_tails(k,p[0],p[1])
        if name=="Poi":
            q,c=NUM.gammatails(k+1,p[0]);return c,q
        if name=="Geo":
            upper=(1-p[0])**(k+1);return 1-upper,upper
        if name in ("BN","Pas"):
            r,q=p;fails=k if name=="BN" else k-r
            return SUBDIST.beta_tails(r,fails+1,q,1-q)
        if name=="Skellam":
            high=int(max(p)+15*math.sqrt(max(p))+40)
            if high>1200:raise ValueError("Skellam fuera de limite")
            if k < -high:return 0.,1.
            if k >= high:return 1.,0.
            c=sum(pmf(name,j,p) for j in range(-high,k+1))
            s=sum(pmf(name,j,p) for j in range(k+1,high+1))
            z=c+s
            if z<1-1e-9:raise ValueError("Truncamiento Skellam")
            return c/z,s/z
        start=lo if lo is not None else 0
        if k-start>1800:raise ValueError("Suma CDF demasiado larga")
        c=sum(pmf(name,j,p) for j in range(start,k+1))
        if hi is None:
            raise ValueError("CDF no habilitada")
        s=sum(pmf(name,j,p) for j in range(k+1,hi+1))
        return min(1.,c),min(1.,s)
    if name=="UnifC":
        c=max(0.,min(1.,(x-p[0])/(p[1]-p[0])));return c,1-c
    if name=="Normal":return SUBDIST.tails("Normal",(x-p[0])/p[1])
    if name=="Exp":
        if x<=0:return 0.,1.
        s=math.exp(-x/p[0]);return 1-s,s
    if name=="Gamma":return NUM.gammatails(p[0],x/p[1]) if x>0 else (0.,1.)
    if name=="Beta":return SUBDIST.beta_tails(p[0],p[1],x,1-x) if 0<x<1 else ((0.,1.) if x<=0 else (1.,0.))
    return SUBDIST.tails(name,x,p)

def moment(name,p):
    validate(name,p)
    if name=="Bern":return p[0],p[0]*(1-p[0])
    if name=="UnifD":return (p[0]+p[1])/2,((p[1]-p[0]+1)**2-1)/12
    if name=="Bin":return p[0]*p[1],p[0]*p[1]*(1-p[1])
    if name=="Hip":
        n,k,m=p;q=k/n
        return m*q,m*q*(1-q)*(n-m)/(n-1) if n>1 else 0.
    if name=="Poi":return p[0],p[0]
    if name=="Geo":return (1-p[0])/p[0],(1-p[0])/p[0]**2
    if name in ("BN","Pas"):
        r,q=p;return r*(1-q)/q+(r if name=="Pas" else 0),r*(1-q)/q**2
    if name=="BetaBin":
        n,a,b=p;return n*a/(a+b),n*a*b*(n+a+b)/((a+b)**2*(a+b+1))
    if name=="Skellam":return p[0]-p[1],p[0]+p[1]
    if name=="UnifC":return (p[0]+p[1])/2,(p[1]-p[0])**2/12
    if name=="Normal":return p[0],p[1]**2
    if name=="Exp":return p[0],p[0]**2
    if name=="Gamma":return p[0]*p[1],p[0]*p[1]**2
    if name=="Beta":return p[0]/sum(p),p[0]*p[1]/(sum(p)**2*(sum(p)+1))
    if name=="Chi2":return p[0],2*p[0]
    if name=="t":return (0. if p[0]>1 else None),(p[0]/(p[0]-2) if p[0]>2 else None)
    if name=="F":
        a,b=p
        return (b/(b-2) if b>2 else None),(2*b*b*(a+b-2)/(a*(b-2)**2*(b-4)) if b>4 else None)

def event(name,p,lo,hi):
    if lo>hi:raise ValueError("Limites invertidos")
    if name in DISCRETE:
        first=cdf_sf(name,math.ceil(lo)-1,p)
    else:first=cdf_sf(name,lo,p)
    last=cdf_sf(name,hi,p)
    return max(0.,first[1]-last[1] if first[0]>.5 else last[0]-first[0])

def quantile(name,p,q):
    validate(name,p)
    if not 0<q<1:raise ValueError("Cuantil requiere 0<q<1")
    lo,hi=support(name,p)
    if name in DISCRETE:
        low=int(lo) if lo is not None else -1
        if name=="Skellam":
            low=-int(max(p)+15*math.sqrt(max(p))+40)
        high=int(hi) if hi is not None else max(1,low+1)
        while cdf_sf(name,high,p)[0]<q:
            high=max(high+1,2*high+1)
            if high>10000:raise ValueError("Cuantil fuera de limite")
        while low<high:
            mid=(low+high)//2
            if cdf_sf(name,mid,p)[0]>=q:high=mid
            else:low=mid+1
        return low
    if name in ("Normal","t","Chi2","F"):
        if name=="Normal":return p[0]+p[1]*SUBDIST.quantile("Normal",q)
        return SUBDIST.quantile(name,q,p)
    lower=lo if lo is not None else -1.
    upper=hi if hi is not None else 1.
    while cdf_sf(name,upper,p)[0]<q:
        upper=2*upper+1
        if upper>1e100:raise ValueError("Cuantil fuera de precision")
    for i in range(90):
        mid=(lower+upper)/2
        if cdf_sf(name,mid,p)[0]>=q:upper=mid
        else:lower=mid
    return (lower+upper)/2
