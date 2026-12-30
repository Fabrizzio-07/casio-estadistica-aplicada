# Interval inversion. "right" is a lower limit and "left" an upper limit.
import SUBDIST as T
from SUBMOD import fmt


def continuous(target, law, df, alpha, tail, estimate, se):
    small = alpha/2 if tail=="two" else alpha
    additive = target=="mean"
    need_a = tail!="left" if not additive else False
    need_b = tail!="right" if not additive else False
    if additive:
        q = T.quantile(law,small,df,True)
        lower = estimate-q*se if tail!="left" else None
        upper = estimate+q*se if tail!="right" else None
        qlo,qhi = (-q if tail!="right" else None),(q if tail!="left" else None)
        formula = "theta=Est-T*EE"
        substitution = "Est=%s, EE=%s"%(fmt(estimate),fmt(se))
        pivot = "T=(Est-theta)/EE"
    else:
        qhi = T.quantile(law,small,df,True) if need_a else None
        qlo = T.quantile(law,small,df) if need_b else None
        numerator = df[0]*estimate if target=="variance" else estimate
        lower = numerator/qhi if qhi is not None else 0.
        upper = numerator/qlo if qlo is not None else None
        formula = "theta=A/T"
        substitution = "A=(n-1)*s^2="+fmt(numerator) if target=="variance" else "A=s1^2/s2^2="+fmt(numerator)
        pivot = "T=A/theta"
    if additive:
        amounts = ("Inf=%s-%s*%s"%(fmt(estimate),fmt(q),fmt(se)) if lower is not None else "",
                   "Sup=%s+%s*%s"%(fmt(estimate),fmt(q),fmt(se)) if upper is not None else "")
    else:
        amounts = ("Inf=%s/%s"%(fmt(numerator),fmt(qhi)) if qhi is not None else "",
                   "Sup=%s/%s"%(fmt(numerator),fmt(qlo)) if qlo is not None else "")
    return {"bounds":(lower,upper),"quantiles":(qlo,qhi),"alpha":alpha,"side":tail,
            "arithmetic":tuple(item for item in amounts if item),
            "pivot":pivot,"solve":formula,"substitution":substitution,
            "kind":"Intervalo pivotal", "open_zero":not additive and lower==0.}
