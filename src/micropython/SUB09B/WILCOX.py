# Wilcoxon rangos con signo. e = (X-Y)-d0.
import math
import PROB
import RANK
import NPEX

def test(a,b=None,mu=0,alpha=0.05,alt=1):
    if b is not None and len(a)!=len(b):raise ValueError('Pares desiguales')
    diff=[a[i]-(b[i] if b is not None else 0)-mu for i in range(len(a))]
    d=[z for z in diff if z!=0]
    n=len(d)
    if n<1:raise ValueError('Solo ceros')
    vals=[abs(z) for z in d];ranks=RANK.ranks(vals)
    wp=sum(ranks[i] for i in range(n) if d[i]>0)
    wm=n*(n+1)/2.0-wp
    muw=n*(n+1)/4.0
    var=sum(t*t for t in ranks)/4.0
    sd=math.sqrt(var)
    z=(wp-muw)/sd
    zc=(wp-muw+(.5 if wp<muw else -.5))/sd
    if wp==muw:zc=0.0
    if alt==1:pa=min(1.0,2*PROB.normcdf(-abs(zc)))
    elif alt==2:pa=1-PROB.normcdf(zc)
    else:pa=PROB.normcdf(zc)
    exact=n<=20
    if exact:
        pl=NPEX.wilcoxon_tail(ranks,wp)
        ph=NPEX.wilcoxon_tail(ranks,wp,True)
        pe=min(1.0,2*min(pl,ph)) if alt==1 else (ph if alt==2 else pl)
    else:pl=ph=pe=None
    p=pe if exact else pa
    return {'n0':len(diff),'n*':n,'ceros':len(diff)-n,'T+':wp,'T-':wm,
            'Tmin':min(wp,wm),'muT':muw,'varT':var,'sigT':sd,
            'emp_t':RANK.tie_sum(vals),'Z':z,'Zc':zc,
            'p':p,'p_exacto':pe,'p_normal':pa,'P(T+<=t)':pl,'P(T+>=t)':ph,
            'metodo':'TABLA/PERM EXACT' if exact else 'NORMAL CC'}
