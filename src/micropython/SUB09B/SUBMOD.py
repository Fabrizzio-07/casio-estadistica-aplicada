# Pivots for continuous parameters. Each result carries its algebraic trace.
import math


def fmt(x):
    return "%.10g"%x if type(x) in (int,float) else str(x)


def mean_model(samples, weights, method):
    active = [(s,c) for s,c in zip(samples,weights) if c!=0]
    if len(samples)!=len(weights) or not active:
        raise ValueError("Pesos o grupos invalidos")
    center = sum(c*s[1] for s,c in active)
    index = 3 if method=="Z" else 2
    if any(s[index] is None or s[index]<=0 for s,c in active):
        raise ValueError("EE requiere var. positiva")
    if method!="Z" and any(s[0]<2 for s,c in active):
        raise ValueError("t requiere n >= 2")
    factor = sum(c*c/s[0] for s,c in active)
    terms = [c*c*s[index]/s[0] for s,c in active]
    total = sum(terms)
    trace = ["Est=sum(c_i*xbar_i)", "Est="+" + ".join("(%s*%s)"%(fmt(c),fmt(s[1])) for s,c in active)]
    if method=="Z":
        law, df = "Normal", ()
        trace.append("EE^2=sum(c_i^2*sig_i^2/n_i)")
    elif method=="pooled":
        law = "t"
        gl = sum(s[0]-1 for s,c in active)
        pooled = sum((s[0]-1)*s[2] for s,c in active)/gl
        total = pooled*factor
        df = (gl,)
        trace.extend(("Sp^2=sum((n_i-1)*s_i^2)/gl","Sp^2="+fmt(pooled),
                      "EE^2=Sp^2*sum(c_i^2/n_i)", "EE^2=%s*%s"%(fmt(pooled),fmt(factor))))
    elif method in ("Welch","WelchG"):
        law = "t"
        df = (1/sum((v/total)**2/(s[0]-1) for v,(s,c) in zip(terms,active)),)
        trace.extend(("v_i=c_i^2*s_i^2/n_i","EE^2=sum(v_i)","gl=1/sum((v_i/EE^2)^2/(n_i-1))"))
    elif method=="t" and len(active)==1:
        law, df = "t", (active[0][0][0]-1,)
        trace.append("EE^2=c^2*s^2/n")
    else:
        raise ValueError("Metodo de medias invalido")
    if method!="pooled":
        for (s,c),v in zip(active,terms):
            trace.append("(%s)^2*%s/%d = %s"%(fmt(c),fmt(s[index]),s[0],fmt(v)))
    if total<=0:
        raise ValueError("EE fuera de rango")
    return center, math.sqrt(total), law, df, tuple(trace)


def variance_model(samples, method, null):
    n, _, var, _ = samples[0]
    if var is None or not var>0 or n<2:
        raise ValueError("n>=2 y s^2 positiva")
    if method=="chi2":
        stat = (n-1)*var/null
        return (var, stat, "Chi2", (n-1,), "T=(n-1)*s^2/var0",
                "(%d*%s)/%s"%(n-1,fmt(var),fmt(null)))
    n2, _, v2, _ = samples[1]
    if v2 is None or not v2>0 or n2<2:
        raise ValueError("n2>=2 y s2^2 positiva")
    estimate = var/v2
    return (estimate, estimate/null, "F", (n-1,n2-1), "T=(s1^2/s2^2)/rho0",
            "(%s/%s)/%s"%(fmt(var),fmt(v2),fmt(null)))
