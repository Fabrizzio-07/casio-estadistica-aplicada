"""Normal approximations for two independent finite populations."""
import math
import SUBPLAN as P
import SUBDIST as D


def contrast(stats,populations,null,tail,alpha,prop=False):
    n1,x1,v1=stats[0]
    n2,x2,v2=stats[1]
    n=(n1,n2)
    if not 0<alpha<1 or tail not in ("left","right","two"):
        raise ValueError("Revisa alfa y cola")
    for i,N in zip(n,populations):
        if i<2 or N is not None and N<i:
            raise ValueError("Cada n>=2 y no supera su poblacion")
    estimate=x1-x2
    if prop:
        if null!=0:
            raise ValueError("Z agrupada CPF de proporciones requiere diferencia nula 0")
        pooled=(x1*n1+x2*n2)/(n1+n2)
        for i,N in zip(n,populations):
            if N==i:
                continue
            count=min(i,N-i) if N is not None else i
            if min(count*pooled,count*(1-pooled))<5:
                raise ValueError("Recuentos efectivos bajos: usa otra calibracion")
        testvars=((pooled*(1-pooled),"N-1"),)*2
        ci_vars=tuple((x*(1-x)*i/(i-1),"N") for x,i in zip((x1,x2),n))
    else:
        testvars=ci_vars=(v1,v2)
    def standard(vars):
        return math.sqrt(sum(P.se(v,i,N,den)**2 for (v,den),i,N in zip(vars,n,populations)))
    ee,ci_ee=standard(testvars),standard(ci_vars)
    if ee==0:
        return estimate,ee,ci_ee,None,None,None,(estimate,estimate) if all(i==N for i,N in zip(n,populations)) else None
    stat=(estimate-null)/ee
    crit=D.quantile("Normal",alpha/2 if tail=="two" else alpha,upper=True)
    p=2*D.sf("Normal",abs(stat)) if tail=="two" else D.sf("Normal",stat) if tail=="right" else D.cdf("Normal",stat)
    ci=(estimate-crit*ci_ee if tail!="left" else None,estimate+crit*ci_ee if tail!="right" else None)
    if prop and any(N!=i and min(x*i,(1-x)*i)<5 for x,i,N in zip((x1,x2),n,populations)):
        ci=None
    return estimate,ee,ci_ee,stat,p,crit,ci


def run(session,prop):
    import SUBCAP as C
    import SUBDATA as S
    import FVIEW as V
    from SUBMOD import fmt
    from REGUI8 import report
    from SUB1BUI import finite
    inputs=tuple((C.capture("count"),()) if prop else C.mean_data(session) for _ in range(2))
    stats=[]
    for source in inputs:
        if prop:
            successes,n=S.summary(*source)
            stats.append((n,successes/n,()))
        else:
            n,mean,var,known=S.summary(*source)
            stats.append((n,mean,(known,"N-1") if known is not None else (var,"N")))
    if not V.confirm("Muestras independientes?"):
        raise V.Cancel()
    populations=(finite(),finite())
    null=0. if prop else V.number("Diferencia H0",default=0.)
    tail=("two","left","right")[C.choose("Alternativa",("Distinta","Menor","Mayor"))]
    alpha=V.alpha()
    estimate,ee,ci_ee,z,p,crit,ci=contrast(stats,populations,null,tail,alpha,prop)
    h0,h1={"two":("=","!="),"left":(">=","<"),"right":("<=",">")}[tail]
    param="p1-p2" if prop else "mu1-mu2"
    hypotheses=("H0: "+param+h0+fmt(null),"H1: "+param+h1+fmt(null))
    quick=("Diferencia="+fmt(estimate),"EE="+fmt(ee),"IC "+str(ci))
    formula=("EE^2=sum var_i/n_i por factor_i", "Factor=(N-n)/(N-1) con varianza poblacional",
             "Con s^2 muestral usa (N-n)/N", "Z=(d-d0)/EE; Normal aproximada",
             "Proporciones: EE nulo agrupado, IC Wald sin agrupar." if prop else "EE calculado por grupo.")
    substitution=("Grupo 1 "+str(stats[0]),"Grupo 2 "+str(stats[1]),"N1,N2 "+str(populations))
    conclusion=("Sin pivote cuando EE=0; revisa censo o varianzas.",)
    if p is not None:
        substitution+=("Z=(%s-%s)/%s=%s"%(fmt(estimate),fmt(null),fmt(ee),fmt(z)),)
        quick+=("Critico "+fmt(crit),"p="+fmt(p),"EE del IC "+fmt(ci_ee))
        conclusion=("Evidencia a favor de H1" if p<alpha else "Evidencia insuficiente para H1",
                    "Inferencia aproximada bajo el diseno declarado.")
    payload={"kind":"cpf","model":hypotheses,"formula":formula,"substitution":substitution,
             "quick":quick,"interpretation":conclusion}
    from SUBDREP import view
    view(session,session.calculate(inputs,{"target":"d03","title":"Diferencia CPF"},payload))
