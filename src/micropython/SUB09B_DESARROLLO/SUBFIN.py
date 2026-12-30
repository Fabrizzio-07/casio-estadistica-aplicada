"""Finite-population tests and confidence intervals (MAS without replacement).

Z if population variance known; approximate Student t if sample variance estimated.
"""
import SUBCAP as C
import SUBDATA as S
import SUBDIST as D
import SUBPLAN as P
import FVIEW as V
from SUBMOD import fmt


def _cut(law,alpha,df=(),tail="two"):
    return D.quantile(law,alpha/(2 if tail=="two" else 1),df,upper=True)


def _pvalue(law,t,tail,df=()):
    if tail=="two":
        return min(1.,2*D.sf(law,abs(t),df))
    if tail=="right":
        return D.sf(law,t,df)
    return D.cdf(law,t,df)


def one_result(sample,N,alpha,kind,null=0.,tail="two",interval=False):
    if not 0<alpha<1 or tail not in ("two","left","right"):
        raise ValueError("Alfa/cola invalidos")
    if kind==0:
        n,estimate,s2,sigma2=sample
        known=sigma2 is not None
        variance=sigma2 if known else s2
        if variance is None or variance<0:
            raise ValueError("Falta varianza")
        if not known and n<2:
            raise ValueError("t necesita n>=2")
        law,df=("Normal",()) if known else ("t",(n-1,))
        denominator="N-1" if known else "N"
        explanation=("Z: varianza poblacional conocida" if known else
                     "t aproximada: s2 muestral, gl=n-1")
        altvar=variance
    else:
        x,n=sample
        if n<2:
            raise ValueError("Proporcion CPF requiere n>=2")
        if not 0<=x<=n:
            raise ValueError("Exitos invalidos")
        if not interval and not 0<null<1:
            raise ValueError("p0 en (0,1)")
        estimate=x/n
        law,df="Normal",()
        denominator="N-1"
        variance=(estimate*(1-estimate) if interval else null*(1-null))
        altvar=estimate*(1-estimate)*n/(n-1)
        explanation="Z aproximada: proporcion MAS finito"
    if not isinstance(N,int) or N<2 or n>N:
        raise ValueError("N entero >=n y >=2")
    if kind==1 and n<N:
        p0=estimate if interval else null
        if min(n,N-n)*min(p0,1-p0)<5:
            raise ValueError("Z de proporcion no calibrada; recuentos bajos")
    if n==N:
        return {"estimate":estimate,"se":0.,"stat":None,"p":None,
                "critical":None,"reject":None,"ci":(estimate,estimate),
                "n":n,"N":N,"law":"Censo","df":None,"description":
                "Censo: sin error de muestreo; no se usa pivote t/Z"}
    se=P.se(variance,n,N,denominator)
    if se<=0:
        raise ValueError("EE nulo; contraste no definido")
    crit=_cut(law,alpha,df,tail)
    stat=None if interval else (estimate-null)/se
    pv=None if interval else _pvalue(law,stat,tail,df)
    ci_se=P.se(altvar,n,N,"N" if kind==1 else denominator)
    ci=(estimate-crit*ci_se if tail!="left" else None,
        estimate+crit*ci_se if tail!="right" else None)
    return {"estimate":estimate,"se":se,"se_ic":ci_se,"stat":stat,"p":pv,
            "critical":crit,"reject":None if interval else pv<alpha,
            "ci":ci,"n":n,"N":N,"law":law,"df":df[0] if df else None,
            "description":explanation}


def run(session,kind=None,interval=None):
    if kind is None:
        kind=C.choose("MAS finito",("Una media","Una proporcion","Dos medias","Dos proporciones"))
    if interval is None:
        interval=C.choose("Operacion CPF",("Contraste","Intervalo IC"))==1
    if kind>=2:
        from CPF09 import run as difference
        difference(session,kind==3,interval)
        return None
    source=C.mean_data(session) if kind==0 else (C.capture("count"),())
    sample=S.summary(*source)
    N=int(C.number("Poblacion N","MAS sin reemplazo, N>=n.",None,"int",2,1000000))
    alpha=C.number("Alfa","Nivel de significacion o 1-confianza",.05,low=0)
    if interval:
        null=0.
        tail=("two","right","left")[C.choose("Tipo IC",("Bilateral","Limite inferior","Limite superior"))]
    else:
        null=C.number("H0 theta","Media o proporcion poblacional nula")
        tail=("two","left","right")[C.choose("Alternativa",("Distinta","Menor","Mayor"))]
    res=one_result(sample,N,alpha,kind,null,tail,interval)
    param="mu" if kind==0 else "p"
    hypo=("IC para "+param+"; confianza "+fmt(1-alpha)) if interval else          ("H0: "+param+"="+fmt(null)+"; H1: "+param+
          ("!=" if tail=="two" else "<" if tail=="left" else ">")+fmt(null))
    law=res["law"]
    gl="" if res["df"] is None else "gl="+fmt(res["df"])
    formula=("EE=sqrt(v/n * (N-n)/%s)"%("N-1" if kind==1 or (kind==0 and sample[3] is not None) else "N"),
             res["description"],"IC: estimador +/- critico*EE(IC)",
             "Test: (estimador-H0)/EE; "+law+" "+gl)
    trace=("n="+str(res["n"])+" N="+str(N),
           "Estimador="+fmt(res["estimate"]),"EE="+fmt(res["se"]),
           "Ley "+law+" "+gl,"Critico="+fmt(res["critical"]) if res["critical"] is not None else "Sin critico")
    req={"title":("IC" if interval else "Contraste")+" MAS finito: "+param,
         "hypothesis":hypo,"alpha":alpha,"type":"finite","trace":formula+trace}
    res["operation"]="ic" if interval else "test"
    res["tail"]=tail
    res["null"]=null
    return req,res,(source,)
