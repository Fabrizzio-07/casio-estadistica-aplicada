# CDF(x)=P(X<=x); SF(x)=P(X>x), also on integer support.
import math
import NUM

MAX_BINOM = 10000


def beta_tails(a,b,x,y):
    if x<=0:
        return 0.,1.
    if y<=0:
        return 1.,0.
    front = (NUM.loggamma(a+b)-NUM.loggamma(a)-NUM.loggamma(b)
             +a*math.log(x)+b*math.log(y))
    if x < (a+1)/(a+b+2):
        p = min(1.,math.exp(front+math.log(NUM._betacf(a,b,x))-math.log(a)))
        return p,1-p
    q = min(1.,math.exp(front+math.log(NUM._betacf(b,a,y))-math.log(b)))
    return 1-q,q


def binom_tails(k,n,p):
    if not NUM.finite(n) or not 0<=n<=MAX_BINOM or int(n)!=n or not 0<=p<=1:
        raise ValueError("Parametros binomiales")
    if not NUM.finite(k):
        raise ValueError("Corte binomial invalido")
    if k<0:
        return 0.,1.
    if k>=n or p==0:
        return 1.,0.
    if p==1:
        return 0.,1.
    k = int(k)
    return beta_tails(n-k,k+1,1-p,p)


def binom_cdf(k,n,p):
    return binom_tails(k,n,p)[0]


def binom_sf(k,n,p):
    return binom_tails(k,n,p)[1]


def student_small(x,df):
    scaled = abs(x)/math.sqrt(df)
    a = df/2
    if scaled>1.e8:
        # Leading beta term; omitted relative terms are O(scaled**-2).
        if df==1:
            return math.atan(1/abs(x))/math.pi
        logp = NUM.loggamma(a+.5)-NUM.loggamma(a)-NUM.loggamma(.5)
        return math.exp(logp-2*a*math.log(scaled)-math.log(2*a))
    t = scaled*scaled
    return .5*beta_tails(a,.5,1/(1+t),t/(1+t))[0]


def tails(law,x,df=()):
    if law=="Normal":
        small = .5*NUM.gammatails(.5,x*x/2)[1] if abs(x)<40 else 0.
        return (small,1-small) if x<0 else (1-small,small)
    if not df or any(not NUM.finite(v) or v<=0 for v in df):
        raise ValueError("gl positivos requeridos")
    if law=="t":
        small = student_small(x,df[0])
        return (small,1-small) if x<0 else (1-small,small)
    if x<=0:
        return 0.,1.
    if law=="Chi2":
        if x>1.e100:
            return 1.,0.
        return NUM.gammatails(df[0]/2,x/2)
    if law=="F":
        a,b = df
        if x>1:
            relative = (b/a)/x
            return beta_tails(a/2,b/2,1/(1+relative),relative/(1+relative))
        relative = (a/b)*x
        return beta_tails(a/2,b/2,relative/(1+relative),1/(1+relative))
    raise ValueError("Ley no disponible")


def cdf(law,x,df=()):
    return tails(law,x,df)[0]


def sf(law,x,df=()):
    return tails(law,x,df)[1]


def quantile(law,p,df=(),upper=False):
    if not 0<p<1:
        raise ValueError("Cuantil requiere 0<p<1")
    if law in ("Normal","t"):
        if p==.5:
            return 0.
        sign = 1 if (p<.5)==upper else -1
        return sign*positive_quantile(law,min(p,1-p),df,True)
    if p>.5:
        upper = not upper
        p = 1-p
    return positive_quantile(law,p,df,upper)


def positive_quantile(law,p,df,upper):
    def after(x):
        return sf(law,x,df)<=p if upper else cdf(law,x,df)>=p

    hi = max(1.,df[0]) if law=="Chi2" else 1.
    for _ in range(1000):
        if after(hi):
            break
        hi *= 2
    else:
        raise ValueError("Cuantil fuera de precision")
    lo = 0.
    if not upper and p<1.e-6:
        # Log-scale bracket for very small positive quantiles.
        lo_log,hi_log = -744.,math.log(hi)
        if after(math.exp(lo_log)):
            raise ValueError("Cuantil fuera de precision")
        for _ in range(64):
            mid = (lo_log+hi_log)/2
            if after(math.exp(mid)):
                hi_log = mid
            else:
                lo_log = mid
        return math.exp((lo_log+hi_log)/2)
    for _ in range(90):
        mid = (lo+hi)/2
        if mid==lo or mid==hi:
            break
        if after(mid):
            hi = mid
        else:
            lo = mid
    return (lo+hi)/2
