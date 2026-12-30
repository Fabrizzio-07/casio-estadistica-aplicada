# B2: algoritmos numericos sin SciPy.
import math
EPS = 1e-12
MAXITER = 300
TINY = 1e-300

def finite(x):
    try:
        y = float(x)
        return y == y and abs(y) <= 1e100
    except (TypeError, ValueError, OverflowError):
        return False


def integrate(f, lo, hi, n=200):
    if not finite(lo) or not finite(hi) or n < 2 or n > 3000:
        raise ValueError('Integral invalida')
    if n % 2:
        n += 1
    if lo == hi:
        return 0.0
    step = (hi - lo) / n
    a = f(lo) + f(hi)
    for i in range(1, n):
        x = lo + step * i
        a += (4 if i % 2 else 2) * f(x)
    return a * step / 3.0


def root(f, lo, hi, tol=1e-9, steps=150):
    a, b = f(lo), f(hi)
    if not finite(a) or not finite(b) or a*b > 0:
        raise ValueError('Sin intervalo raiz')
    if a == 0:
        return lo
    if b == 0:
        return hi
    for _ in range(steps):
        mid = (lo + hi)/2
        fm = f(mid)
        if abs(fm) < tol or abs(hi-lo) < tol*max(1,abs(mid)):
            return mid
        if fm*a > 0:
            lo, a = mid, fm
        else:
            hi, b = mid, fm
    raise ValueError('Raiz no converge')


def loggamma(z):
    # Lanczos, z>0. Sin math.lgamma no garantizado.
    if z <= 0 or not finite(z):
        raise ValueError('Gamma exige x>0')
    c=[0.9999999999998099,676.5203681218851,-1259.1392167224028,
       771.3234287776531,-176.6150291621406,12.5073432786869,
       -0.13857109526572012,9.984369578019572e-6,1.5056327351493116e-7]
    if z < 0.5:
        return math.log(math.pi)-math.log(math.sin(math.pi*z))-loggamma(1-z)
    t=z-1.0
    x=c[0]
    for i in range(1,9):
        x += c[i]/(t+i)
    a=t+7.5
    return 0.9189385332046727 + (t+0.5)*math.log(a) - a + math.log(x)


def gammatails(a, x):
    # Colas P y Q regularizadas, a>0, x>=0.
    if a <= 0 or x < 0 or not finite(a) or not finite(x):
        raise ValueError('Parametros Gamma')
    if x == 0:
        return 0.0,1.0
    front = math.exp(-x + a*math.log(x) - loggamma(a))
    iterations = max(MAXITER,min(20000,int(16*math.sqrt(a))))
    if x < a + 1:
        term = 1.0/a
        acc = term
        for i in range(1, iterations+1):
            term *= x/(a+i)
            acc += term
            if abs(term) < EPS*abs(acc):
                p = max(0.0,min(1.0,acc*front))
                return p,1-p
    else:
        b = x+1-a
        c = 1/TINY
        d = 1/b if abs(b) > TINY else 1/TINY
        h = d
        for i in range(1,iterations+1):
            an=-i*(i-a)
            b += 2
            d=an*d+b
            if abs(d)<TINY: d=TINY
            c=b+an/c
            if abs(c)<TINY: c=TINY
            d=1/d
            fac=d*c
            h *= fac
            if abs(fac-1)<EPS:
                q = max(0.0,min(1.0,front*h))
                return 1-q,q
    raise ValueError('Gamma no converge')


def gammacdf(a,x):
    return gammatails(a,x)[0]


def _betacf(a,b,x):
    qab=a+b; qap=a+1; qam=a-1
    c=1.0
    d=1.0-qab*x/qap
    if abs(d)<TINY: d=TINY
    d=1.0/d; h=d
    for m in range(1, MAXITER+1):
        m2=2*m
        aa=m*(b-m)*x/((qam+m2)*(a+m2))
        d=1+aa*d
        if abs(d)<TINY:d=TINY
        c=1+aa/c
        if abs(c)<TINY:c=TINY
        d=1/d; h *= d*c
        aa=-(a+m)*(qab+m)*x/((a+m2)*(qap+m2))
        d=1+aa*d
        if abs(d)<TINY:d=TINY
        c=1+aa/c
        if abs(c)<TINY:c=TINY
        d=1/d; fac=d*c; h *= fac
        if abs(fac-1) < EPS:
            return h
    raise ValueError('Beta no converge')


def betacdf(a,b,x):
    if a<=0 or b<=0 or x<0 or x>1:
        raise ValueError('Parametros Beta')
    if x==0:return 0.0
    if x==1:return 1.0
    bt=math.exp(loggamma(a+b)-loggamma(a)-loggamma(b)+a*math.log(x)+b*math.log(1-x))
    if x < (a+1)/(a+b+2):
        return max(0.0,min(1.0,bt*_betacf(a,b,x)/a))
    return max(0.0,min(1.0,1-bt*_betacf(b,a,1-x)/b))


def quantile(cdf,p,lo,hi,tol=1e-9):
    if p<0 or p>1:
        raise ValueError('p fuera de [0,1]')
    return root(lambda x:cdf(x)-p,lo,hi,tol)


def mean(x):
    if not x:raise ValueError('Datos vacios')
    return sum(x)/len(x)


def variance(x):
    n=len(x)
    if n<2:raise ValueError('n<2')
    mu=mean(x)
    return sum((v-mu)**2 for v in x)/(n-1)


def logsumexp(seq):
    if not seq:raise ValueError('Sin elementos')
    mx=max(seq)
    return mx+math.log(sum(math.exp(z-mx) for z in seq))
