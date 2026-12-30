# B4: Spearman con rangos promedios y p via aproximacion t.
import math
import RANK
import PROB
import NUM

def test(x,y):
    n=len(x)
    if n!=len(y) or n<3:raise ValueError('n>=3 pares')
    a=RANK.ranks(x);b=RANK.ranks(y)
    ma=NUM.mean(a);mb=NUM.mean(b)
    sa=sum((v-ma)**2 for v in a)
    sb=sum((v-mb)**2 for v in b)
    if sa==0 or sb==0:raise ValueError('Rango constante')
    rho=sum((a[i]-ma)*(b[i]-mb) for i in range(n))/math.sqrt(sa*sb)
    rho=max(-1,min(1,rho))
    if abs(rho)==1:p=0.0
    else:
        t=abs(rho)*math.sqrt((n-2)/(1-rho*rho))
        p=min(1.0,2*(1-PROB.t_cdf(t,n-2)))
    return {'rho':rho,'df':n-2,'p_aprox':p,'empates':bool(RANK.ties(x) or RANK.ties(y)),
            'rangos_x':a,'rangos_y':b}
