# Proportion pivots, binomial rejection regions and interval inversion.
import math
import SUBDIST as T
from SUBMOD import fmt


def boundary(n, passes, upper):
    lo,hi = -1,n+1
    while hi-lo>1:
        mid = (lo+hi)//2
        if passes(mid)==upper:
            hi = mid
        else:
            lo = mid
    return (hi if hi<=n else None) if upper else (lo if lo>=0 else None)


def exact(x,n,p0,alpha,side,allow):
    if not allow:
        return (None,None),None,None,None
    a = alpha/2 if side=="two" else alpha
    low = lambda k:T.binom_cdf(k,n,p0)
    high = lambda k:T.binom_sf(k-1,n,p0)
    lo = boundary(n,lambda k:low(k)<a,False) if side!="right" else None
    hi = boundary(n,lambda k:high(k)<a,True) if side!="left" else None
    if side=="two":
        p = min(1.,2*min(low(x),high(x)))
    elif side=="right":
        p = high(x)
    else:
        p = low(x)
    effective = (low(lo) if lo is not None else 0.)+(high(hi) if hi is not None else 0.)
    reject = (lo is not None and x<=lo) or (hi is not None and x>=hi)
    return (lo,hi),p,reject,effective


def beta_limit(x,n,level,lower):
    left,right = 0.,1.
    for _ in range(70):
        middle = (left+right)/2
        if middle==left or middle==right:
            break
        p = T.binom_sf(x-1,n,middle) if lower else T.binom_cdf(x,n,middle)
        if (p<level)==lower:
            left = middle
        else:
            right = middle
    return left if lower else right


def wilson(p,n,z):
    den = 1+z*z/n
    center = (p+z*z/(2*n))/den
    radius = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0.,center-radius),min(1.,center+radius)


def interval(counts,method,alpha,side):
    small = alpha/2 if side=="two" else alpha
    x,n = counts[0]
    p = x/n
    z = None
    if method=="exact":
        lower = beta_limit(x,n,small,True) if x>0 and side!="left" else 0.
        upper = beta_limit(x,n,small,False) if x<n and side!="right" else 1.
        kind = "Clopper-Pearson"
        pivot = "X~Bin(n,p)"
        formula = ("P_p(X>=x)=a para inf","P_p(X<=x)=a para sup","a="+fmt(small))
    else:
        z = T.quantile("Normal",small,upper=True)
        lower,upper = wilson(p,n,z)
        kind = "Wilson (A)"
        pivot = "Score Z(p0)"
        formula = ("(pH-p)^2 <= z^2*p*(1-p)/n","Resolver en p; usar cara","segun tipo de limite")
        if method=="diff":
            if z<0:
                raise ValueError("Newcombe: nivel > 50%")
            y,m = counts[1]
            q = y/m
            l2,u2 = wilson(q,m,z)
            d = p-q
            lower,upper = d-math.sqrt((p-lower)**2+(u2-q)**2),d+math.sqrt((upper-p)**2+(q-l2)**2)
            kind = "Newcombe-Wilson (A)"
            pivot = "Combinacion de IC score"
            formula = ("Inferior=d-sqrt((p1-L1)^2+(U2-p2)^2)",
                       "Superior=d+sqrt((U1-p1)^2+(p2-L2)^2)")
        low,high = (-1.,1.) if method=="diff" else (0.,1.)
        lower = low if side=="left" else max(low,lower)
        upper = high if side=="right" else min(high,upper)
    return {"bounds":(lower,upper),"quantiles":(None,z),"alpha":alpha,"side":side,
            "pivot":pivot,"solve":" ".join(formula),"criterion":kind+" al nivel indicado.",
            "substitution":"; ".join("%s/%s"%(fmt(y),fmt(m)) for y,m in counts),
            "kind":kind,"open_zero":False}


def score(counts, target, null):
    x,n = counts[0]
    center = x/n
    if target=="diffprop":
        y,m = counts[1]
        if null!=0:
            raise ValueError("Z combinada solo admite p1-p2=0")
        pool = (x+y)/(n+m)
        center -= y/m
        variance = pool*(1-pool)*(1/n+1/m)
        expected = (n*pool,n*(1-pool),m*pool,m*(1-pool))
        trace = ("p0 pooled=(x1+x2)/(n1+n2)","p0 pooled="+fmt(pool),
                 "EE^2=p0*(1-p0)*(1/n1+1/n2)")
    else:
        variance = null*(1-null)/n
        expected = (n*null,n*(1-null))
        trace = ("EE^2=p0*(1-p0)/n","EE^2="+fmt(variance))
    ee = math.sqrt(variance)
    return center,ee,expected,trace


def evaluate(request,counts,validity,regular):
    target, method = request["target"],request["method"]
    alpha, tail, p0 = request["alpha"],request["tail"],request["null"]
    test = request.get("operation")!="ic"
    x,n = counts[0]
    estimate = x/n
    if target=="diffprop":
        estimate -= counts[1][0]/counts[1][1]
    if test and target!="diffprop" and not 0<=p0<=1:
        raise ValueError("p0 debe estar en [0,1]")
    if target=="category" and (method!="bin" or p0!=.5):
        raise ValueError("Categorias: igualdad condicional p0=.5")
    stat = ee = p = reject = attained = None
    crit,df,trace,extra = (None,None),(),(),()
    exact_method = method=="bin"
    law = "Binomial" if exact_method else "Normal"
    fit = "Exacta condicional" if target=="category" else "Exacta binomial" if exact_method else "Normal aproximada"
    pivot = "X~Bin(n,p0)" if exact_method else "Z=(pH-p0)/EE"
    substitution = "x/n = %d/%d"%(x,n)
    if test and exact_method:
        if n>T.MAX_BINOM:
            raise ValueError("Exacta: n hasta "+str(T.MAX_BINOM))
        df = n,p0
        stat = x
        crit,p,reject,attained = exact(x,n,p0,alpha,tail,validity!="descriptivo")
        trace = ("P(X<=x) izquierda","P(X>=x) derecha","Bilateral: 2*min, tope 1")
        if p is not None:
            trace += ("P(X<=%d)=%s"%(x,fmt(T.binom_cdf(x,n,p0))),
                      "P(X>=%d)=%s"%(x,fmt(T.binom_sf(x-1,n,p0))))
    elif test:
        estimate,ee,expected,trace = score(counts,target,p0)
        ok = min(expected)>=5 and ee>0
        extra = (("Esperadas bajo H0","comprobado" if ok else "incumplido",
                  "Min.="+fmt(min(expected))+"; umbral 5"),)
        if not ok:
            validity = "descriptivo"
        if ee>0:
            stat = (estimate-p0)/ee
            substitution = "(%s - %s) / %s"%(fmt(estimate),fmt(p0),fmt(ee))
        lo,hi,p,reject = regular(law,df,alpha,tail,stat,validity!="descriptivo")
        crit = lo,hi
    ci_kind = "diff" if target=="diffprop" else "exact" if exact_method else "Wilson"
    if ci_kind=="exact" and n>T.MAX_BINOM:
        raise ValueError("Exacta: n hasta "+str(T.MAX_BINOM))
    ci = None
    if validity!="descriptivo":
        ci = interval(counts,ci_kind,alpha,tail)
        if test and target=="diffprop":
            ci["kind"] += " adicional"
    return {"layout":"counts","samples":counts,"estimate":estimate,"se":ee,"law":law,"df":df,
            "stat":stat,"crit":crit,"p":p,"reject":reject,"trace":trace,"fit":fit,"extra":extra,
            "validity":validity,"pivot":pivot,"substitution":substitution,"attained":attained,
            "interval":ci,"operation":request["operation"],"discrete":exact_method,
            "below_resolution":p==0. and (not exact_method or 0<p0<1)}
