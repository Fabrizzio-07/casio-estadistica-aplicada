# Inference requests contain no UI or mutable session state.
import FDATA as D
import SUBDIST as T
from SUBMOD import fmt, mean_model, variance_model


def regular(law, df, alpha, tail, stat, allow):
    if not allow:
        return None,None,None,None
    small = alpha/2 if tail == "two" else alpha
    lo = T.quantile(law,small,df) if tail != "right" else None
    hi = T.quantile(law,small,df,True) if tail != "left" else None
    lower = T.cdf(law,stat,df) if tail!="right" else None
    upper = T.sf(law,stat,df) if tail!="left" else None
    p = min(1., 2*min(lower,upper)) if tail=="two" else lower if tail=="left" else upper
    # When the statistic is numerically on the cut, use the displayed
    # strict region rather than disagreeing because of CDF roundoff.
    cut_reject = (lo is not None and stat<lo) or (hi is not None and stat>hi)
    return lo,hi,p,cut_reject


def validate(request):
    alpha = request["alpha"]
    if not D.numeric(alpha) or not 0<alpha<1 or not alpha/2>0:
        raise ValueError("Alfa debe estar en (0,1)")
    null = request["null"]
    if not D.numeric(null) or request["tail"] not in ("two","left","right"):
        raise ValueError("Hipotesis invalida")
    if request.get("operation")!="ic" and request["target"] in ("variance","ratio","pairsf") and null<=0:
        raise ValueError("Var0 o rho0 debe ser > 0")
    if request.get("design")=="finite":
        raise ValueError("CPF no implementado hasta 01B")


def status(request):
    conditions = request["conditions"]
    if any(state=="incumplido" for _,state,_ in conditions):
        return "descriptivo"
    if any(state=="no comprobable" for _,state,_ in conditions):
        return "condicionado"
    return "resultado"


def evaluate(request, samples):
    validate(request)
    target = request["target"]
    if target=="pairsf":
        return pair_tests(request,samples)
    if target in ("prop","diffprop","category"):
        from SUBPROP import evaluate as proportions
        expected = 2 if target=="diffprop" else 1
        if len(samples)!=expected or any(len(s)!=2 for s in samples):
            raise ValueError("Conteos incompatibles")
        return proportions(request,samples,status(request),regular)
    method = request["method"]
    alpha, tail, null = request["alpha"], request["tail"], request["null"]
    validity = status(request)
    interval_only = request.get("operation")=="ic"
    if interval_only and target in ("variance","ratio"):
        null = 1.
    if target=="mean":
        weights = request["weights"]
        if not 1<=len(samples)<=5 or not all(D.numeric(c) for c in weights):
            raise ValueError("Grupos o pesos invalidos")
        center,ee,law,df,trace = mean_model(samples,weights,method)
        stat = (center-null)/ee
        substitution = "(%s - %s) / %s"%(fmt(center),fmt(null),fmt(ee))
        pivot = "T=(Est-H0)/EE"
    else:
        need = 1 if target=="variance" else 2
        if len(samples)!=need:
            raise ValueError("Numero de fuentes invalido")
        center,stat,law,df,pivot,substitution = variance_model(samples,method,null)
        trace, ee = (), None
    lo = hi = p = reject = None
    if not interval_only:
        lo,hi,p,reject = regular(law,df,alpha,tail,stat,validity!="descriptivo")
    from SUBIC import continuous
    ci = continuous(target,law,df,alpha,tail,center,ee) if validity!="descriptivo" else None
    return {"samples":samples,"interval":ci,"operation":request.get("operation","test"),"estimate":center,"se":ee,"law":law,"df":df,
            "stat":stat,"crit":(lo,hi),"p":p,"reject":reject,"trace":trace,"below_resolution":p==0.,
            "validity":validity,"pivot":pivot,"fit":"t aprox. Satterthwaite" if method in ("Welch","WelchG") else "Exacta bajo modelo",
            "substitution":substitution}


def solve(request, inputs):
    from SUBDATA import summary
    origins = [data for data,_ in inputs]
    for i in range(len(origins)):
        for earlier in origins[:i]:
            current = origins[i]
            if current is earlier or (current[0] is not None and current[0]==earlier[0]):
                raise ValueError("Mismo origen: revise independencia o use pares")
    samples = tuple(summary(data, fields) for data,fields in inputs)
    return evaluate(request,samples)


def pair_tests(request,samples):
    validate(request)
    pairs = []
    if not 3<=len(samples)<=5:
        raise ValueError("F por pares: 3..5 grupos")
    available = tuple((i,j) for i in range(len(samples)) for j in range(i+1,len(samples)))
    comparisons = request.get("comparisons",available)
    count = len(comparisons)
    if not count or len(set(comparisons))!=count or any(pair not in available for pair in comparisons):
        raise ValueError("Seleccion de pares F invalida")
    for i,j in comparisons:
        req = request.copy()
        req["target"] = "ratio"
        req["alpha"] = request["alpha"]/count if request["adjust"] else request["alpha"]
        req["label"] = ("%s / %s"%(request["group_names"][i],request["group_names"][j]),"sin unidad")
        req["pair"] = i,j
        pairs.append((req,evaluate(req,(samples[i],samples[j]))))
    return {"pairs":tuple(pairs),"count":count,"validity":status(request)}
