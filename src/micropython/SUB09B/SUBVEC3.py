"""Finite discrete joint models and bounded continuous integration."""
import math
import NUM
import VECDISC
import VECPROB
import VECREG
import HYPERM

def table(rows):
    if len(rows)>200:raise ValueError("Tabla conjunta: maximo 200 puntos")
    if any(len(row)!=3 or not all(NUM.finite(v) for v in row) for row in rows):
        raise ValueError("Puntos y masas finitos")
    a=VECDISC.joint(rows)
    a["independent"]=VECDISC.independent(rows)
    a["rho"]=a["Cov"]/(a["VarX"]*a["VarY"])**.5 if a["VarX"]>0 and a["VarY"]>0 else None
    return a

def marginal_conditional(py,conditional):
    if not py or any(not NUM.finite(y) for y in py) or any(p<0 or not NUM.finite(p) for p in py.values()) or abs(sum(py.values())-1)>1e-9:
        raise ValueError("Marginal Y invalida")
    rows=[]
    for y,p in py.items():
        dist=conditional.get(y)
        if dist is None or any(not NUM.finite(x) for x in dist) or any(q<0 or not NUM.finite(q) for q in dist.values()) or abs(sum(dist.values())-1)>1e-9:
            raise ValueError("Condicional X|Y invalida")
        for x,q in dist.items():rows.append((x,y,p*q))
    return table(rows)

def binomial_conditional(weights,success):
    import SUBDLAW as D
    if not 0<=success<=1:raise ValueError("Probabilidad condicional")
    cond={}
    for y in weights:
        if not D.integer(y) or y<0:raise ValueError("Y conteo entero")
        cond[y]={x:D.pmf("Bin",x,(y,success)) for x in range(y+1)}
    return marginal_conditional(weights,cond)

def event(rows,relation,a,b=None):
    if relation=="sum_le":return VECPROB.event(rows,a,0,1)
    if relation=="x_ge_y_le":return VECPROB.event(rows,a,b,2)
    if relation=="cdf":return {"p":VECPROB.cdf(rows,a,b),"terms":()}
    if relation=="sum_ge":return VECPROB.event(rows,a,0,4)
    raise ValueError("Evento no habilitado")

def transform(rows,kind):
    if kind not in ("sum","difference","product"):raise ValueError("Funcion no habilitada")
    result={}
    for x,y,p in rows:
        value=x+y if kind=="sum" else (x-y if kind=="difference" else x*y)
        result[value]=result.get(value,0)+p
    return result

def multinomial(counts,probabilities):
    if len(counts)!=len(probabilities) or len(counts)<2 or len(counts)>8:
        raise ValueError("Categorias 2..8")
    if any(not NUM.finite(v) or int(v)!=v or v<0 for v in counts):raise ValueError("Conteos enteros")
    if any(not NUM.finite(v) or v<0 or v>1 for v in probabilities) or abs(sum(probabilities)-1)>1e-9:
        raise ValueError("Probabilidades suman 1")
    n=sum(counts);log=NUM.loggamma(n+1)
    for count,p in zip(counts,probabilities):
        log-=NUM.loggamma(count+1)
        if count and p==0:return {"p":0.,"mean":tuple(n*q for q in probabilities)}
        if count:log+=count*math.log(p)
    mean=tuple(n*p for p in probabilities)
    cov=tuple(tuple(n*probabilities[i]*((1-probabilities[i]) if i==j else -probabilities[j])
                    for j in range(len(counts))) for i in range(len(counts)))
    return {"p":math.exp(log),"mean":mean,"cov":cov,"n":n}

def hypermulti(sizes,counts):
    if len(sizes)!=len(counts):raise ValueError("Dimensiones incompatibles")
    a=HYPERM.summary(sizes,sum(counts))
    a["p"]=HYPERM.pmf(sizes,counts)
    return a

def _splits(ax,bx,lower,upper,cap):
    points=[ax,bx]
    for bound in (lower,upper):
        def difference(x):return VECREG.polybound(bound,x)-cap(x)
        previous=ax;old=difference(ax)
        for i in range(1,33):
            x=ax+(bx-ax)*i/32;new=difference(x)
            if old*new<0:points.append(NUM.root(difference,previous,x))
            previous=x;old=new
    return sorted(set(points))

def _capped(pdf,ax,bx,lower,upper,cap,steps):
    points=_splits(ax,bx,lower,upper,cap)
    def inner(x):
        lo=VECREG.polybound(lower,x);hi=min(VECREG.polybound(upper,x),cap(x))
        return NUM.integrate(lambda y:pdf(x,y),lo,hi,steps) if hi>lo else 0.
    return sum(NUM.integrate(inner,points[i],points[i+1],steps)
               for i in range(len(points)-1))

def _marginal_y(pdf,ax,bx,lower,upper,y,steps):
    points=_splits(ax,bx,lower,upper,lambda x:y)
    total=0.
    for i in range(len(points)-1):
        a,b=points[i],points[i+1];mid=(a+b)/2
        if VECREG.polybound(lower,mid)<=y<=VECREG.polybound(upper,mid):
            total+=NUM.integrate(lambda x:pdf(x,y),a,b,steps)
    return total

def continuous(coeff,ax,bx,lower,upper,limit=None,x0=None,y0=None,steps=32,joint=False):
    if len(coeff)!=6 or len(lower)!=3 or len(upper)!=3 or not all(NUM.finite(v) for v in coeff+lower+upper):
        raise ValueError("Polinomio o limites invalidos")
    base=VECREG.summary(coeff,ax,bx,lower,upper,steps)
    base["warning"]="Malla no prueba positividad global; Simpson aproximado"
    if abs(base["norm"]-1)>1e-3:
        base["warning"]+="; masa distinta de 1, revisar modelo"
    base["integrals"]=("int_x=%g..%g int_y=L(x)..U(x) f(x,y) dy dx"%(ax,bx),
                         "fX(x)=int_L(x)^U(x) f(x,y)dy",
                         "fY(y)=int_{x:(x,y) en S} f(x,y)dx")
    if limit is not None:
        pdf=VECREG.polynomial(coeff)
        base["event"]=_capped(pdf,ax,bx,lower,upper,lambda x:limit-x,steps)
        base["event_integral"]="int_%g^%g int_L(x)^min(U(x),%g-x) f(x,y)dy dx"%(ax,bx,limit)
        base["error"]="Comparar Simpson n y 2n; discontinuidades segmentadas"
        if steps<=75:
            finer=_capped(pdf,ax,bx,lower,upper,lambda x:limit-x,2*steps)
            base["error_abs"]=abs(base["event"]-finer)
    if x0 is not None:
        if y0 is None:raise ValueError("Falta y")
        pdf=VECREG.polynomial(coeff)
        if joint:
            base["joint_cdf"]=_capped(pdf,ax,min(bx,x0),lower,upper,lambda x:y0,steps) if x0>ax else 0.
            base["joint_cdf_integral"]="int_ax^min(x,bx) int_L(t)^min(y,U(t)) f(t,s)ds dt"
        else:
            if not ax<=x0<=bx:raise ValueError("x fuera de soporte")
            base["conditional"]=VECREG.conditional_y_cdf(coeff,x0,y0,lower,upper,steps)
            base["fX"]=base["conditional"]["fX"]
            base["fY"]=_marginal_y(pdf,ax,bx,lower,upper,y0,steps)
            base["fY_given_X"]=(pdf(x0,y0)/base["fX"] if
                   VECREG.polybound(lower,x0)<=y0<=VECREG.polybound(upper,x0) else 0.)
            base["conditional_integral"]="int_L(x)^min(y,U(x)) f(x,t)dt / int_L(x)^U(x) f(x,t)dt"
    return base
