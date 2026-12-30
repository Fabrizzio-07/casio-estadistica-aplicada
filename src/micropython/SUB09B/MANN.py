# Formula PDF: U1=n1*n2+n1(n1+1)/2 - R1.
import math
import PROB
import RANK
import NPEX

def test(a,b,alpha=0.05,alt=1):
    n=len(a);m=len(b);N=n+m
    if n<1 or m<1:raise ValueError('Muestras vacias')
    v=a+b;r=RANK.ranks(v);R1=sum(r[:n]);R2=sum(r[n:])
    u1=n*m+n*(n+1)/2.0-R1;u2=n*m-u1
    tsum=RANK.tie_sum(v)
    var=n*m/12.0*(N+1.0-tsum/(N*(N-1)))
    if var<=0:raise ValueError('Todos iguales')
    mu=n*m/2.0;sd=math.sqrt(var)
    # Z principal: formula sin correcciones de las diapositivas.
    var0=n*m*(N+1)/12.0
    z=(u1-mu)/math.sqrt(var0)
    # CC hacia la media, orientada segun cola de p.
    zc=(u1-mu+(.5 if u1<mu else -.5))/sd
    if u1==mu:zc=0.0
    if alt==1:
        pa=min(1.0,2*PROB.normcdf(-abs(z)))
        pcor=min(1.0,2*PROB.normcdf(-abs(zc)))
    elif alt==2:
        pa=PROB.normcdf(z)
        pcor=PROB.normcdf(zc)
    else:
        pa=1-PROB.normcdf(z)
        pcor=1-PROB.normcdf(zc)
    exact=(min(n,m)<=10 and N<=30 and n*m<=225)
    if exact:
        pl,ph=NPEX.rank_u_cdf(r,n,m,u1)
        pe=min(1.0,2*min(pl,ph)) if alt==1 else (pl if alt==2 else ph)
        p=pe
    else:pl=ph=pe=None;p=pa
    return {'n1':n,'n2':m,'N':N,'R1':R1,'R2':R2,
            'U1':u1,'U2':u2,'Umin':min(u1,u2),'muU':mu,'varU':var,'sigU':sd,
            'emp_t':tsum,'varU0':var0,'Z':z,'Zc':zc,'p':p,'p_normal':pa,'p_cor':pcor,'p_exacto':pe,
            'P(U<=u)':pl,'P(U>=u)':ph,'metodo':'TABLA/PERM EXACT' if exact else ('NORMAL PDF CAUT' if min(n,m)<=10 else 'NORMAL PDF')}
