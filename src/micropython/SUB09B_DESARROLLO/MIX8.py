"""Total probability and posterior class weights."""
from STORE import finite


def compose(weights, probabilities):
    if not weights or len(weights)!=len(probabilities):
        raise ValueError("Indica un peso y P(evento|grupo) para cada grupo")
    if any(not finite(w) or w<0 for w in weights) or any(not finite(p) or not 0<=p<=1 for p in probabilities):
        raise ValueError("Pesos no negativos y probabilidades entre 0 y 1")
    largest=max(weights)
    if largest==0:
        raise ValueError("Al menos un grupo debe tener peso positivo")
    relative=tuple(w/largest for w in weights)
    normalized=tuple(w/sum(relative) for w in relative)
    terms=tuple(w*p for w,p in zip(normalized,probabilities))
    total=sum(terms)
    return normalized,terms,total,tuple(v/total for v in terms) if total else None


def run(session):
    import SUBCAP as C
    import SUBDLAW as Law
    from SUBDUI import parameters,publish,source
    from SUBMOD import fmt
    n=C.number("Grupos","Componentes disjuntos y exhaustivos.",kind="int",low=2,high=8)
    side=C.choose("Evento comun",("X <= corte","X > corte","A < X <= B","P condicionada dada"))
    cuts=() if side==3 else (C.number("Corte A","Corte comun a todas las leyes."),)
    if side==2:
        cuts+=(C.number("Corte B","Limite superior incluido."),)
        if cuts[0]>=cuts[1]:
            raise ValueError("B debe superar a A")
    weights=[]
    likelihoods=[]
    labels=[]
    for i in range(n):
        weights.append(C.number("Peso grupo "+str(i+1),"Fraccion o peso proporcional de este grupo.",low=0))
        if side==3:
            likelihoods.append(C.number("P(A|grupo)","Probabilidad del mismo suceso en este grupo.",low=0,high=1))
            labels.append("Dada")
            continue
        name=Law.NAMES[C.choose("Ley del grupo "+str(i+1),Law.NAMES)]
        params=parameters(name)
        labels.append(name+" "+str(params))
        if side<2:
            prob=Law.cdf_sf(name,cuts[0],params)[side]
        else:
            a,b=(Law.cdf_sf(name,x,params) for x in cuts)
            prob=a[1]-b[1] if a[0]>.5 else b[0]-a[0]
        likelihoods.append(prob)
    weights,terms,total,posterior=compose(weights,likelihoods)
    quick=("P(A)="+fmt(total),"Bayes: "+str(posterior) if posterior is not None else "Bayes indefinido si P(A)=0")
    substitution=tuple("%s: %s * %s = %s"%(label,fmt(w),fmt(q),fmt(term))
                       for label,w,q,term in zip(labels,weights,likelihoods,terms))
    result={"kind":"mixture","quick":quick,"model":("Evento: "+str(side+1)+" cortes "+str(cuts),
            "Los grupos forman una particion."),"formula":("P(A)=sum w_i P(A|G_i)",
            "P(G_i|A)=w_i P(A|G_i)/P(A)"),"substitution":substitution,
            "interpretation":("P(A) promedia las tasas de los grupos por su participacion.",)}
    if C.choose("Usar P(A)",("Solo consultar","Binomial: ensayos iid"))==1:
        trials=C.number("n ensayos","Ensayos independientes con la misma mezcla.",kind="int",low=1)
        k=C.number("Corte k","Se calcula P(X<=k) para el numero de exitos.",kind="int",low=0,high=trials)
        cdf=Law.cdf_sf("Bin",k,(trials,total))[0]
        result["quick"]+=("Bin("+str(trials)+","+fmt(total)+")","P(X<=%d)=%s"%(k,fmt(cdf)))
        result["formula"]+=("Binomial solo si ensayos independientes y p constante.",)
    publish(session,"Probabilidad total y Bayes",result,source("Mezcla",zip(weights,likelihoods)))
