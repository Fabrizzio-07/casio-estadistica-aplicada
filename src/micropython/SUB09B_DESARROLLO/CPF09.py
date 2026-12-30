"""Two independent finite-population means/proportions, Z and approximate Welch t."""
import math
import SUBPLAN as P
import SUBDIST as D


def _pvalue(law,stat,tail,df):
    args=(df,) if df is not None else ()
    if tail=="two":return min(1.,2*D.sf(law,abs(stat),args))
    if tail=="right":return D.sf(law,stat,args)
    return D.cdf(law,stat,args)


def analyze(stats,populations,null,tail,alpha,prop=False,interval=False):
    if not 0<alpha<1 or tail not in ("left","right","two"):
        raise ValueError("Revisa alfa y cola")
    n1,x1,v1=stats[0]
    n2,x2,v2=stats[1]
    if len(populations)!=2:
        raise ValueError("Se requieren dos poblaciones")
    for n,N in zip((n1,n2),populations):
        if n<2 or N is not None and (N<2 or n>N):
            raise ValueError("n>=2, N>=n; dos muestras independientes")
    estimate=x1-x2
    if prop:
        if not interval and null!=0:
            raise ValueError("Z agrupada de proporciones requiere H0: p1-p2=0")
        if not 0<=x1<=1 or not 0<=x2<=1:
            raise ValueError("Proporcion fuera de [0,1]")
        pool=(x1*n1+x2*n2)/(n1+n2)
        testvars=((pool*(1-pool),"N-1"),)*2
        civars=((x1*(1-x1)*n1/(n1-1),"N"),
                (x2*(1-x2)*n2/(n2-1),"N"))
        law,df="Normal",None
        known=True
    else:
        testvars=civars=(v1,v2)
        known=all(v[1]=="N-1" for v in testvars)
        law="Normal" if known else "t"
        df=None
    parts=[P.se(v,n,N,den)**2 for (v,den),n,N in zip(testvars,(n1,n2),populations)]
    if not prop:
        # A censused group contributes no sampling variance or t degrees of freedom.
        known=all(v[1]=="N-1" or term==0 for v,term in zip(testvars,parts))
        law="Normal" if known else "t"
    if prop and not interval:
        for n,N in zip((n1,n2),populations):
            if N!=n and min(n,N-n)*min(pool,1-pool)<5:
                raise ValueError("Z no calibrada: esperadas bajas")
    se=math.sqrt(sum(parts))
    ci_se=math.sqrt(sum(P.se(v,n,N,den)**2 for (v,den),n,N in
                        zip(civars,(n1,n2),populations)))
    if not prop and not known:
        denom=sum(z*z/(n-1) for z,n,v in zip(parts,(n1,n2),testvars)
                  if v[1]!="N-1")
        df=(sum(parts)**2/denom) if denom>0 else None
        if df is None and se>0:
            raise ValueError("Grados de libertad no identificables")
    if se==0:
        return {"estimate":estimate,"se":0.,"se_ic":0.,"stat":None,
                "p":None,"critical":None,"reject":None,"ci":(estimate,estimate),
                "law":"Censo","df":None,"parts":parts}
    args=(df,) if df is not None else ()
    crit=D.quantile(law,alpha/(2 if tail=="two" else 1),args,upper=True)
    stat=None if interval else (estimate-null)/se
    pv=None if interval else _pvalue(law,stat,tail,df)
    ci=(estimate-crit*ci_se if tail!="left" else None,
        estimate+crit*ci_se if tail!="right" else None)
    return {"estimate":estimate,"se":se,"se_ic":ci_se,"stat":stat,
            "p":pv,"critical":crit,"reject":None if interval else pv<alpha,
            "ci":ci,"law":law,"df":df,"parts":parts}


def contrast(stats,populations,null,tail,alpha,prop=False):
    """Keep legacy seven-position return for other calling modules."""
    r=analyze(stats,populations,null,tail,alpha,prop,False)
    return r["estimate"],r["se"],r["se_ic"],r["stat"],r["p"],r["critical"],r["ci"]


def run(session,prop,interval=False):
    import SUBCAP as C
    import SUBDATA as S
    import FVIEW as V
    from SUBMOD import fmt
    from SUB1BUI import finite
    from SUBDREP import view
    sources=tuple((C.capture("count"),()) if prop else C.mean_data(session) for _ in range(2))
    stats=[]
    for source in sources:
        if prop:
            success,n=S.summary(*source)
            stats.append((n,success/n,()))
        else:
            n,mean,var,known=S.summary(*source)
            if known is None and var is None:
                raise ValueError("Se necesita s^2 o sigma^2")
            stats.append((n,mean,(known,"N-1") if known is not None else (var,"N")))
    if not V.confirm("Muestras independientes?"):
        raise V.Cancel()
    populations=(finite(),finite())
    if interval:
        null=0.
        tail=("two","right","left")[C.choose("Tipo IC",("Bilateral","Limite inferior","Limite superior"))]
    else:
        null=0. if prop else V.number("Diferencia H0",default=0.)
        tail=("two","left","right")[C.choose("Alternativa",("Distinta","Menor","Mayor"))]
    alpha=V.alpha()
    r=analyze(stats,populations,null,tail,alpha,prop,interval)
    param="p1-p2" if prop else "mu1-mu2"
    model=(("IC para "+param+" confianza "+fmt(1-alpha),) if interval else
           ("H0: "+param+"="+fmt(null),
            "H1: "+param+("!=" if tail=="two" else "<" if tail=="left" else ">")+fmt(null)))
    label="Z Normal aproximada" if prop or r["law"]=="Normal" else "t Welch-CPF aproximada"
    formula=("EE^2=sum(v_i/n_i * factor_i)",
             "Factor=(N-n)/(N-1) si var_N conocida",
             "Factor=(N-n)/N con s2 muestral",
             label,"gl Satterthwaite usando aportes de s2" if r["df"] is not None else "")
    substitution=("Grupo1 "+str(stats[0]),"Grupo2 "+str(stats[1]),
                  "N1,N2 "+str(populations),"v1="+fmt(r["parts"][0]),
                  "v2="+fmt(r["parts"][1]))
    quick=("Diferencia="+fmt(r["estimate"]),"EE="+fmt(r["se"]),
           "Ley="+r["law"]+(" gl="+fmt(r["df"]) if r["df"] is not None else ""),
           "IC="+str(r["ci"]),"Critico="+fmt(r["critical"]))
    if r["stat"] is not None:
        substitution+=("T/Z=(%s-%s)/%s=%s"%(fmt(r["estimate"]),fmt(null),fmt(r["se"]),fmt(r["stat"])),)
        quick+=("Estadistico="+fmt(r["stat"]),"p="+fmt(r["p"]),
                "Rechazar H0" if r["reject"] else "No rechazar H0")
    interpretation=(("IC aproximado para el parametro; no es contraste de H0",) if interval else
                    ("Evidencia a favor de H1" if r["reject"] else
                     "No hay evidencia suficiente para H1",))
    interpretation+=("Referencia t-CPF no es exacta bajo MAS sin reemplazo",) if r["law"]=="t" else ()
    payload={"kind":"cpf","model":model,"formula":tuple(x for x in formula if x),
             "substitution":substitution,"quick":quick,"interpretation":interpretation}
    view(session,session.calculate(sources,{"target":"d03","title":"Dos grupos CPF"},payload))
