# B2: distribuciones, CDF y cuantiles. Algunos son aproximados.
import math
import NUM

def normcdf(z):
    if z == 0:return 0.5
    p=0.5*NUM.gammacdf(0.5,z*z/2)
    return max(0.0,min(1.0,(0.5+p if z>0 else 0.5-p)))


def norminv(p):
    if p<=0 or p>=1:raise ValueError('0<p<1')
    return NUM.quantile(normcdf,p,-12,12)


def t_cdf(t,df):
    if df<=0:raise ValueError('gl>0')
    x=NUM.betacdf(df/2.0,0.5,df/(df+t*t))
    return 1-0.5*x if t>=0 else 0.5*x


def t_inv(p,df):
    if p<=0 or p>=1 or df<=0:raise ValueError('t: parametros')
    return NUM.quantile(lambda t:t_cdf(t,df),p,-1e8,1e8,1e-8)


def chi_cdf(x,df):
    if df<=0:raise ValueError('gl>0')
    return 0 if x<0 else NUM.gammacdf(df/2.0,x/2.0)


def chi_inv(p,df):
    if p<=0 or p>=1 or df<=0:raise ValueError('Chi parametros')
    hi=float(df)
    while chi_cdf(hi,df)<p and hi<1e9:hi *= 2
    return NUM.quantile(lambda t:chi_cdf(t,df),p,0,hi)


def f_cdf(x,a,b):
    if a<=0 or b<=0:raise ValueError('gl>0')
    return 0 if x<=0 else NUM.betacdf(a/2,b/2,a*x/(a*x+b))


def f_inv(p,a,b):
    if p<=0 or p>=1:raise ValueError('F: p invalida')
    hi=1.0
    while f_cdf(hi,a,b)<p and hi<1e10:hi *= 2
    return NUM.quantile(lambda t:f_cdf(t,a,b),p,0,hi)


def binom_pmf(k,n,p):
    if n<0 or int(n)!=n or p<0 or p>1:
        raise ValueError('Binom parametros')
    if int(k)!=k or k<0 or k>n:return 0.0
    if p==0:return 1.0 if k==0 else 0.0
    if p==1:return 1.0 if k==n else 0.0
    return math.exp(NUM.loggamma(n+1)-NUM.loggamma(k+1)-NUM.loggamma(n-k+1)+k*math.log(p)+(n-k)*math.log(1-p))


def binom_cdf(k,n,p):
    if n<0 or n>10000 or int(n)!=n or p<0 or p>1:raise ValueError('Binom parametros')
    return min(1.0,sum(binom_pmf(j,n,p) for j in range(max(0,min(n,int(k)+1))))) if k>=0 else 0.0


def pois_pmf(k,lam):
    if lam<0:raise ValueError('lambda>=0')
    if k<0 or int(k)!=k:return 0.0
    if lam==0:return 1.0 if k==0 else 0.0
    return math.exp(-lam+k*math.log(lam)-NUM.loggamma(k+1))


def pois_cdf(k,lam):
    if lam<0:raise ValueError('lambda>=0')
    if k<0:return 0.0
    return 1-NUM.gammacdf(int(k)+1,lam)


def normal_pdf(x,mu=0.0,sigma=1.0):
    if sigma<=0:raise ValueError('sigma>0')
    z=(x-mu)/sigma
    return math.exp(-z*z/2)/(math.sqrt(2*math.pi)*sigma)
