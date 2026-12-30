# KS continuo: normal, uniforme; H0 parametros conocidos o estimados.
# Tablas finitas precalibradas: conocido exacto, normal estimado
# Lilliefors, uniforme min/max Monte Carlo. No extrapolar p extremos.
import math
import PROB
import KSTAB

def _crit(tab,n,alpha):
    row=tab[n-3];xs=KSTAB.ALPHA
    if alpha<=xs[0]:return row[0]
    if alpha>=xs[-1]:return row[-1]
    for i in range(len(xs)-1):
        if xs[i]<=alpha<=xs[i+1]:
            w=(alpha-xs[i])/(xs[i+1]-xs[i])
            return row[i]+w*(row[i+1]-row[i])
    return row[-1]

def _p_from_crit(tab,n,d):
    r=tab[n-3];aa=KSTAB.ALPHA
    if d>r[0]:return aa[0],'<0.001'
    if d<r[-1]:return aa[-1],'>0.99'
    for i in range(len(aa)-1):
        if r[i]>=d>=r[i+1]:
            w=(r[i]-d)/(r[i]-r[i+1]) if r[i]>r[i+1] else 0.0
            return aa[i]+w*(aa[i+1]-aa[i]),'TAB INTERP'
    return 0.5,'TAB INTERP'

def one_sample(x,cdf,alpha=0.05,estimated=False,dist='NORMAL',calibrated=True):
    n=len(x)
    if n<3:raise ValueError('KS: minimo n=3')
    if n>50:raise ValueError('KS: max n=50')
    xs=sorted(x);dp=0.0;dm=0.0
    if xs[0]==xs[-1]:raise ValueError('Datos constantes')
    rows=[]
    tied=False
    i=0
    while i<n:
        j=i+1
        while j<n and xs[j]==xs[i]:
            j+=1
        f=cdf(xs[i])
        if f<0 or f>1:raise ValueError('CDF invalida')
        left,right=i/n,j/n
        plus,minus=right-f,f-left
        dp=max(dp,plus)
        dm=max(dm,minus)
        rows.extend([(xs[i],left,right,f,plus,minus)]*(j-i))
        tied=tied or j-i>1
        i=j
    d=max(dp,dm)
    if not calibrated:
        dc=p=lim=None
        method='D descriptivo'
    elif estimated:
        table=KSTAB.NORM_EST if dist=='NORMAL' else KSTAB.UNIF_EST
        method='LILLIE TAB' if dist=='NORMAL' else 'UNIF MC TAB'
    else:
        table=KSTAB.KNOWN;method='KS TAB FINITA'
    if calibrated:
        dc=_crit(table,n,alpha)
        p,lim=_p_from_crit(table,n,d)
    return {'n':n,'D1':dp,'D2':dm,'D':d,'Dcrit':dc,'p':p,'lim_p':lim,
            'metodo':method,'estimado':1 if estimated else 0,'filas':rows,'empates':tied}

def normal(x,mu=None,sigma=None,alpha=0.05,estimated=False,calibrated=True):
    if estimated:
        n=len(x)
        if n<(4 if calibrated else 3):raise ValueError('Lillie n>=4; D descriptivo n>=3')
        mu=sum(x)/float(n)
        sigma=math.sqrt(sum((z-mu)**2 for z in x)/(n-1))
    if mu is None or sigma is None or sigma<=0:raise ValueError('sigma>0')
    res=one_sample(x,lambda v:PROB.normcdf((v-mu)/sigma),alpha,estimated,'NORMAL',calibrated)
    res['mu']=mu;res['sigma']=sigma
    return res

def uniform(x,a=None,b=None,alpha=0.05,estimated=False):
    if estimated:
        a=min(x);b=max(x)
    if a is None or b is None or b<=a:raise ValueError('a<b')
    def f(v):
        return 0 if v<=a else (1 if v>=b else (v-a)/(b-a))
    res=one_sample(x,f,alpha,estimated,'UNIFORME')
    res['a']=a;res['b']=b
    return res

def qq_normal(x):
    n=len(x)
    if n<2:raise ValueError('n>=2')
    vals=sorted(x)
    return [(PROB.norminv((i+0.625)/(n+0.25)),vals[i]) for i in range(n)]

def plot_qq(x):
    try:import casioplot
    except ImportError:raise ValueError('Sin casioplot')
    pts=qq_normal(x)
    v=[t[1] for t in pts];q=[t[0] for t in pts]
    if min(v)==max(v):raise ValueError('Datos iguales')
    casioplot.clear_screen()
    for px in range(18,365):casioplot.set_pixel(px,170,(80,80,80))
    for py in range(15,171):casioplot.set_pixel(18,py,(80,80,80))
    casioplot.draw_string(24,2,'QQ NORMAL',(0,0,0),'small')
    for ix in range(len(pts)):
        px=18+int(345*(q[ix]-min(q))/(max(q)-min(q)))
        py=170-int(150*(v[ix]-min(v))/(max(v)-min(v)))
        casioplot.set_pixel(px,py,(0,0,255))
    casioplot.show_screen()
    return len(pts)
