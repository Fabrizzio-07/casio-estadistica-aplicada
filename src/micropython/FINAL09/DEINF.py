import math
import DECAL as M


def basis(fit, role=0):
    return fit["cells"] if fit["design"]==2 else fit["parts"][role]


def weights(fit, mode, index, role=0):
    counts, _, means = basis(fit,role)
    if fit["design"] != 2 or mode == "celda":
        if index not in means:
            raise ValueError("Nivel no observado")
        return {index:1.}
    a,b = (len(part[0]) for part in fit["parts"])
    if mode == "A":
        return {k:1./b for k in counts if k[0]==index}
    if mode == "B":
        return {k:1./a for k in counts if k[1]==index}
    raise ValueError("Media factorial invalida")


def subtract(left, right):
    return {key:left.get(key,0.)-right.get(key,0.) for key in set(left)|set(right)}


def effect(fit, target, role=0):
    groups = basis(fit,role)
    return subtract(target,{key:n/fit["n"] for key,n in groups[0].items()})


def interaction(fit, i, j):
    cell = weights(fit,"celda",(i,j))
    marginal_a = weights(fit,"A",i)
    marginal_b = weights(fit,"B",j)
    grand = effect(fit,{})
    return subtract(subtract(subtract(cell,marginal_a),marginal_b),grand)


def contrast(fit, w, alpha=.05, family=1, role=0, prediction=False, quantile=None):
    from PROB import t_inv, t_cdf
    if not fit["MSE"] or family < 1 or not 0 < alpha/family/2 < .5:
        raise ValueError("MSE/gl o alfa invalidos")
    counts, _, means = basis(fit,role)
    if not w or not any(w.values()) or any(key not in counts for key in w):
        raise ValueError("Pesos invalidos o todos cero")
    if prediction and (fit["design"] not in (0,2) or min(w.values())<0
                       or sum(w.values())!=1 or len(w)!=1):
        raise ValueError("IP solo nueva Y en trat/celda")
    estimate = sum(value*means[key] for key,value in w.items())
    variance_factor = sum(value*value/counts[key] for key,value in w.items())
    ee = math.sqrt(fit["MSE"]*(variance_factor+int(prediction)))
    t = estimate/ee
    quantile = t_inv(1-alpha/family/2, fit["gl"]) if quantile is None else quantile
    p = min(1.,2*t_cdf(-abs(t),fit["gl"]))
    return (estimate,ee,t,p,min(1.,family*p),quantile,
            estimate-quantile*ee,estimate+quantile*ee,fit["gl"])


def pair_list(levels, first=None, second=None):
    if first is not None:
        if first == second or first not in levels or second not in levels:
            raise ValueError("Elige dos niveles distintos")
        return [(first,second)]
    return [(i,j) for pos,i in zip(range(len(levels)),levels) for j in levels[pos+1:]]


def comparisons(fit, targets, pairs, alpha, method, role=0, source="Trat", family=None):
    from PROB import t_inv
    if not fit["MSE"]:
        raise ValueError("Sin MSE positivo o gl residual")
    if method == "protegido":
        term = None
        for row in fit["terms"]:
            if row[0]==source:
                term = row
                break
        if source=="Celdas":
            term = (source,fit["SST"]-fit["SSE"],len(fit["cells"][0])-1)
        if source=="Simple":
            values = [sum(value*fit["cells"][2][key] for key,value in weights.items())
                      for weights in targets.values()]
            mean = sum(values)/len(values)
            term = (source,fit["rep"]*sum((value-mean)**2 for value in values),len(values)-1)
        if term is None:
            raise ValueError("LSD protegido: usa omnibus pertinente")
        check = M.f_row(term[1],term[2],fit,alpha)
        if check is None or not check["rechaza"]:
            raise ValueError("F global no significativa")
    if method == "bonf":
        m = family if family is not None else len(pairs)
        if m<len(pairs):
            raise ValueError("Familia menor a pares calculados")
    else:
        m = 1
    t = t_inv(1-alpha/(2*m),fit["gl"])
    for i,j in pairs:
        w = subtract(targets[i],targets[j])
        yield i,j,contrast(fit,w,alpha,m,role,quantile=t)


def bartlett(samples, alpha=.05):
    from PC4VAL import chi_test
    k = len(samples)
    if k<2 or any(len(group)<2 for group in samples):
        raise ValueError("Bartlett: k>=2 y ni>=2")
    df = [len(g)-1 for g in samples]
    averages = [sum(g)/len(g) for g in samples]
    variances = [sum((y-m)**2 for y in g)/v for g,v,m in zip(samples,df,averages)]
    if min(variances)<=0:
        raise ValueError("Bartlett: todas s^2 positivas")
    total = sum(df)
    pooled = sum(v*s for v,s in zip(df,variances))/total
    correction = 1+(sum(1/v for v in df)-1/total)/(3*(k-1))
    stat = max(0.,(total*math.log(pooled)-sum(v*math.log(s) for v,s in zip(df,variances)))/correction)
    test = chi_test(stat,k-1,alpha)
    test.update({"var":variances,"pool":pooled,"factor":correction})
    return test


def eff(reduced, full, alpha):
    if reduced["data"] is None or reduced["data"] is not full["data"]:
        raise ValueError("Compara las mismas filas")
    a,b = reduced["design"],full["design"]
    is_nested = (a==0 and b!=0 and reduced["fields"][0] in full["fields"]
                 or a==1 and b==3 and reduced["fields"][0]==full["fields"][0]
                 and reduced["fields"][1] in full["fields"][1:]
                 or a==b==2 and reduced["fields"]==full["fields"]
                 and len(reduced["terms"])==2 and len(full["terms"])==3)
    if not is_nested:
        raise ValueError("Modelos no anidados en esta ruta")
    if reduced["gl"]<=full["gl"] or not full["MSE"] or reduced["MSE"] is None:
        return None,None
    ratio = reduced["MSE"]/full["MSE"]
    extra = max(0.,reduced["SSE"]-full["SSE"])
    df = reduced["gl"]-full["gl"]
    return ratio,M.f_row(extra,df,full,alpha)


def additive(full):
    if full["design"]!=2:
        raise ValueError("Elije factorial con replicas")
    reduced = full.copy()
    reduced["terms"] = full["terms"][:2]
    reduced["SSE"] += full["terms"][2][1]
    reduced["gl"] += full["terms"][2][2]
    reduced["MSE"] = reduced["SSE"]/reduced["gl"]
    return reduced
