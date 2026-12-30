# H0: orden aleatorio. Modo: 1 binaria 0/1; 2 mediana; 3 corte.
import math
import PROB
import NPEX

def median(x):
    s=sorted(x);n=len(s)
    if not n:raise ValueError('Sin observaciones')
    return s[n//2] if n%2 else (s[n//2-1]+s[n//2])/2.0

def _normal_bound(max_r, mu, sd, alpha, upper):
    # La misma cola con continuidad que se usa para el p-valor.
    lo, hi = 2, max_r
    bound = max_r+1 if upper else 0
    while lo <= hi:
        mid = (lo+hi)//2
        z = (mu-(mid-.5))/sd if upper else (mid+.5-mu)/sd
        rejects = PROB.normcdf(z) <= alpha
        if rejects:
            bound = mid
        if rejects == upper:
            hi = mid-1
        else:
            lo = mid+1
    return bound

def test(values,cut=0,mode=3,alpha=0.05,alt=1,r_query=None,joint=None):
    if mode not in (1,2,3) or alt not in (1,2,3) or not 0<alpha<1:
        raise ValueError('Modo, cola o alfa')
    if mode==2:cut=median(values)
    bits=[]
    for x in values:
        if mode==1:
            if x!=0 and x!=1:raise ValueError('Binaria: solo 0/1')
            bits.append(int(x))
        elif x>cut:bits.append(1)
        elif x<cut:bits.append(0)
    n1=sum(bits);n2=len(bits)-n1;n=n1+n2
    if n1<1 or n2<1:raise ValueError('Faltan 2 categorias')
    r=1;r1=1 if bits[0]==1 else 0;r2=1-r1
    for i in range(1,n):
        if bits[i]!=bits[i-1]:
            r+=1
            if bits[i]==1:r1+=1
            else:r2+=1
    mu=1+2.0*n1*n2/n
    var=2.0*n1*n2*(2.0*n1*n2-n)/(n*n*(n-1))
    sd=math.sqrt(var)
    low=NPEX.runs_cdf(n1,n2,r)
    high=NPEX.runs_upper(n1,n2,r)
    pexact=min(1.0,2*min(low,high)) if alt==1 else (low if alt==2 else high)
    useexact=(n1<=20 or n2<=20)
    z=zc=pa=None
    if sd>0:
        z=(r-mu)/sd
        zl=(r+.5-mu)/sd
        zh=(r-.5-mu)/sd
        pl=PROB.normcdf(zl)
        ph=PROB.normcdf(-zh)
        if alt==1:
            zc=zl if r<mu else (zh if r>mu else 0.0)
            pa=min(1.0,2*min(pl,ph))
        elif alt==2:
            zc,pa=zl,pl
        else:
            zc,pa=zh,ph
    ri,rs=NPEX.runs_bounds(n1,n2,alpha,alt) if useexact else (0,n+1)
    if not useexact:
        half=alpha/2.0 if alt==1 else alpha
        max_r=min(n,2*min(n1,n2)+1)
        if alt in (1,2):ri=_normal_bound(max_r,mu,sd,half,False)
        if alt in (1,3):rs=_normal_bound(max_r,mu,sd,half,True)
    p=pexact if useexact else pa
    result={'R':r,'R1':r1,'R2':r2,'N1':n1,'N2':n2,'n':n,
            'ceros':len(values)-n,'corte':cut,'muR':mu,'varR':var,'sigR':sd,
            'Z':z,'Zc':zc,'P(R=r)':NPEX.runs_prob(n1,n2,r),
            'P(R<=r)':low,'P(R>=r)':high,'RI':ri,'RS':rs,
            'p':p,'p_exacto':pexact,'p_normal':pa,'metodo':
            ('EXACTA DEGENERADA' if sd==0 else ('TABLA EXACTA' if useexact else 'NORMAL CC'))}
    if r_query is not None:
        rr=int(r_query)
        result['P(R=q)']=NPEX.runs_prob(n1,n2,rr)
        result['P(R<=q)']=NPEX.runs_cdf(n1,n2,rr)
        result['P(R>=q)']=NPEX.runs_upper(n1,n2,rr)
    if joint is not None:
        y1,y2=joint
        result['P(Y1,Y2)']=NPEX.runs_joint(n1,n2,y1,y2)
    return result
