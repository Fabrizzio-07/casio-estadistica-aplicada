"""Linear proportions from a single multinomial sample."""
import math
from STORE import finite
import SUBDIST as D


def contrast(counts,weights,null,tail="two",alpha=.05,design=True):
    if not 2<=len(counts)<=8 or len(counts)!=len(weights):
        raise ValueError("Agrega cada categoria de la muestra y su peso, entre 2 y 8")
    if any(not finite(x) or x<0 or x!=int(x) for x in counts) or not all(finite(w) for w in weights):
        raise ValueError("Conteos enteros no negativos y pesos finitos")
    n=sum(counts)
    if not n or min(weights)==max(weights):
        raise ValueError("Total positivo y al menos dos pesos distintos")
    if not min(weights)<null<max(weights):
        raise ValueError("Para Wald el nulo debe estar en el interior del rango de pesos")
    proportions=tuple(x/n for x in counts)
    center=sum(w*p for w,p in zip(weights,proportions))
    variance=sum(p*(w-center)**2 for w,p in zip(weights,proportions))/n
    ee=math.sqrt(variance)
    if not design or min(counts)<10 or ee==0:
        return center,ee,None,None,None,None
    z=(center-null)/ee
    cv=D.quantile("Normal",alpha/2 if tail=="two" else alpha,upper=True)
    p=(2*D.sf("Normal",abs(z)) if tail=="two" else
       D.cdf("Normal",z) if tail=="left" else D.sf("Normal",z))
    ic=(max(min(weights),center-cv*ee) if tail!="left" else None,
        min(max(weights),center+cv*ee) if tail!="right" else None)
    return center,ee,z,p,cv,ic


def run(session):
    import FVIEW as V
    import SUBCAP as C
    from SUBMOD import fmt
    from REGUI8 import report
    n=C.number("Categorias exhaustivas","Una sola muestra, incluye categorias con peso cero.",
               kind="int",low=2,high=8)
    counts=[]
    weights=[]
    for i in range(n):
        counts.append(C.number("Conteo "+str(i+1),"Casos de la categoria.",kind="int",low=0))
        weights.append(C.number("Peso "+str(i+1),"Ejemplo diferencia: +1, -1 y 0 para el resto."))
    null=C.number("Referencia L0","Frontera nula de la combinacion.",0.)
    tail=("two","left","right")[C.choose("Alternativa",("Distinta","Menor","Mayor"))]
    alpha=V.alpha()
    design=V.confirm("Muestra iid multinomial?")
    h0,h1={"two":("=","!="),"left":(">=","<"),"right":("<=",">")}[tail]
    hypo=("H0: L %s %s"%(h0,fmt(null)),"H1: L %s %s"%(h1,fmt(null)),
          "L: suma de proporciones poblacionales ponderadas.")
    V.report("Antes de calcular",hypo+("Wald aproximado. Se exige al menos 10 observadas por categoria.",))
    if not V.confirm("Calcular combinacion?"):
        raise V.Cancel()
    estimate,ee,z,p,critical,ic=contrast(counts,weights,null,tail,alpha,design)
    quick=("L estimado="+fmt(estimate),"EE="+fmt(ee))
    substitution=("Conteos "+str(tuple(counts)), "Pesos "+str(tuple(weights)))
    formula=("p_i=x_i/n; Lhat=sum w_i*p_i","Cov(p_i,p_j)=-p_i*p_j/n (i distinto de j)",
             "EE=sqrt(sum p_i*(w_i-Lhat)^2/n)","Z=(Lhat-L0)/EE")
    conclusion=("Solo descriptivo: diseno no declarado o conteos escasos.",)
    region=("Sin region calibrada",)
    if p is not None:
        region=({"two":"|Z| > ","left":"Z < -","right":"Z > "}[tail]+fmt(critical),)
        substitution+=("Z=(%s-%s)/%s=%s"%(fmt(estimate),fmt(null),fmt(ee),fmt(z)),)
        quick+=("Z="+fmt(z),"p="+fmt(p),"IC "+str(ic))
        conclusion=("Evidencia a favor de H1" if p<alpha else "Evidencia insuficiente para H1",hypo[1])
    exam=(1,"1 Hipotesis",hypo,2,"2 Alfa "+fmt(alpha),3,"3 Pivote Normal aproximado",formula,
          4,"4 Region",region,5,"5 Sustituir",substitution,quick,6,"6 Conclusion",conclusion)
    report(session,"Proporciones ponderadas",hypo,formula,substitution,quick,conclusion,
           tuple(zip(counts,weights)),exam)
