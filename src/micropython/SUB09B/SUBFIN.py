"""Finite-population Z analysis with explicit variance convention."""
import FVIEW as V
import SUBCAP as C
import SUBDATA as S
import SUBDIST as D
import SUBPLAN as P
from SUBMOD import fmt


def run(session):
    kind=C.choose("MAS finito",("Una media","Una proporcion","Dos medias","Dos proporciones"))
    if kind>=2:
        from CPF09 import run as difference
        difference(session,kind==3)
        return None
    source=C.mean_data(session) if kind==0 else (C.capture("count"),())
    sample=S.summary(*source)
    population=int(C.number("Poblacion N","N del marco sin reemplazo.",None,"int",2,1000000))
    alpha=C.number("Alfa","Nivel de contraste.",.05,low=0)
    null=C.number("H0 theta","Media o proporcion poblacional.")
    tail=("two","left","right")[C.choose("Alternativa",("Distinta","Menor","Mayor"))]
    if not 0<alpha<1:
        raise ValueError("Alfa invalida")
    if kind==0:
        n,estimate,sample_var,known=sample
        variance=known if known is not None else sample_var
        origin="sigma_N^2 conocida" if known is not None else "S_N^2 piloto (aprox.)"
        denominator="N-1" if known is not None else "N"
    else:
        successes,n=sample
        if not 0<null<1:
            raise ValueError("p0 en (0,1)")
        estimate=successes/n
        variance=null*(1-null)
        denominator="N-1"
        origin="p0(1-p0), aproximacion Normal"
    if n>population:
        raise ValueError("n>N")
    if n==population:
        raise ValueError("Censo: estimando de lote sin error de muestreo")
    if kind==1 and min(n,population-n)*min(null,1-null)<5:
        raise ValueError("Recuentos esperados pequenos en muestra o resto: Z no calibrada")
    standard=P.se(variance,n,population,denominator)
    if standard<=0:
        raise ValueError("EE nulo")
    statistic=(estimate-null)/standard
    lo,hi=D.tails("Normal",statistic)
    p=min(1.,2*min(lo,hi)) if tail=="two" else lo if tail=="left" else hi
    critical=D.quantile("Normal",alpha/(2 if tail=="two" else 1),
                        upper=tail=="right")
    title="Media finita" if kind==0 else "Proporcion finita"
    hypothesis="H0: theta="+fmt(null)+"; H1 "+tail
    V.report("Antes de calcular",(title,hypothesis,"N "+str(population),
             "n "+str(n),"Alfa "+fmt(alpha),origin))
    if not V.confirm("Confirmar aproximacion?"):
        raise V.Cancel()
    req={"title":title,"hypothesis":hypothesis,"alpha":alpha,"type":"finite",
         "trace":("CPF sin reemplazo para todo n<=N",
                  "EE=sqrt(var/n*(N-n)/"+denominator+")",origin,
                  "H0: Z=(estimador-theta0)/EE")}
    result={"estimate":estimate,"se":standard,"stat":stat,"p":p,"critical":critical,
            "reject":p<alpha,"n":n,"N":population,"model":"Normal aproximada"}
    if kind==0 or min(n,population-n)*min(estimate,1-estimate)>=5:
        ee=standard if kind==0 else P.se(estimate*(1-estimate)*n/(n-1),n,population,"N")
        half=abs(critical)*ee
        result["ci"]=(estimate-half if tail!="left" else None,
                      estimate+half if tail!="right" else None)
    return req,result,(source,)
