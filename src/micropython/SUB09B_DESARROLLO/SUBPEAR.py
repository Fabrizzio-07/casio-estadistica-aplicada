"""Pearson tables and grouped goodness of fit. Fisher is conditional."""
import math
import SUBDIST as D


def combinations(n,k):
    value=1
    for j in range(1,k+1):
        value=value*(n-j+1)//j
    return value


def gof(observed,expected,estimated=0,alpha=.05,groups=None):
    if len(observed)!=len(expected) or len(observed)<2:
        raise ValueError("Clases incompatibles")
    if any(int(x)!=x or x<0 for x in observed) or any(x<=0 for x in expected):
        raise ValueError("O o E invalidas")
    total=sum(observed)
    if total==0 or abs(sum(expected)-total)>1.e-7*total:
        raise ValueError("E no exhaustivas")
    original=tuple((observed[i],expected[i]) for i in range(len(observed)))
    if groups is None:
        groups=tuple((i,) for i in range(len(observed)))
    indices=[i for group in groups for i in group]
    if sorted(indices)!=list(range(len(observed))) or any(not group for group in groups):
        raise ValueError("Agrupacion no exhaustiva")
    rows=tuple((sum(observed[i] for i in group),sum(expected[i] for i in group))
               for group in groups)
    df=len(rows)-1-estimated
    contributions=tuple((o-e)**2/e for o,e in rows)
    stat=sum(contributions)
    valid=df>0 and min(e for _,e in rows)>=5
    p=D.sf("Chi2",stat,(df,)) if valid else None
    return {"original":original,"rows":rows,"groups":groups,"df":df,
            "contributions":contributions,"stat":stat,"p":p,
            "critical":D.quantile("Chi2",alpha,(df,),True) if valid else None,
            "reject":p<alpha if valid else None,"valid":valid,
            "warning":"E<5 o gl<=0: p pendiente" if not valid else "",
            "alpha":alpha}


def binomial_expected(observed,trials,probability=None):
    if len(observed)!=trials+1 or trials<1:
        raise ValueError("Soporte binomial incompleto")
    n=sum(observed)
    if probability is None:
        probability=sum(k*observed[k] for k in range(len(observed)))/(n*trials)
        fitted=1
    else:
        fitted=0
    expected=tuple(n*combinations(trials,k)*probability**k*
                   (1-probability)**(trials-k) for k in range(trials+1))
    return expected,probability,fitted


def propose_groups(expected,minimum=5):
    groups=[]
    current=[]
    amount=0.
    for i in range(len(expected)):
        current.append(i)
        amount+=expected[i]
        if amount>=minimum:
            groups.append(tuple(current))
            current=[]
            amount=0.
    if current:
        if groups:
            groups[-1]+=tuple(current)
        else:
            groups.append(tuple(current))
    return tuple(groups)


def exponential_expected(n,edges,scale):
    if n<=0 or scale<=0 or edges[0]!=0 or edges[-1]!=float("inf"):
        raise ValueError("Clases exponenciales deben cubrir [0,inf)")
    return tuple(n*(math.exp(-left/scale)-
                    (0. if right==float("inf") else math.exp(-right/scale)))
                 for left,right in zip(edges[:-1],edges[1:]))


def contingency(observed,alpha=.05,kind="independencia"):
    r=len(observed)
    c=len(observed[0]) if r else 0
    if r<2 or c<2 or any(len(row)!=c for row in observed):
        raise ValueError("Tabla r x c, r,c>=2")
    if any(int(v)!=v or v<0 for row in observed for v in row):
        raise ValueError("Frecuencias invalidas")
    row_totals=tuple(sum(row) for row in observed)
    col_totals=tuple(sum(observed[i][j] for i in range(r)) for j in range(c))
    n=sum(row_totals)
    if not n or min(row_totals)<=0 or min(col_totals)<=0:
        raise ValueError("Margen cero: reducir categorias con sustento")
    expected=tuple(tuple(row_totals[i]*col_totals[j]/n for j in range(c))
                   for i in range(r))
    contributions=tuple(tuple((observed[i][j]-expected[i][j])**2/expected[i][j]
                              for j in range(c)) for i in range(r))
    stat=sum(sum(row) for row in contributions)
    df=(r-1)*(c-1)
    valid=min(v for row in expected for v in row)>=5
    p=D.sf("Chi2",stat,(df,)) if valid else None
    return {"rows":tuple(tuple(row) for row in observed),"expected":expected,
            "contributions":contributions,"row_totals":row_totals,
            "col_totals":col_totals,"df":df,"stat":stat,"p":p,
            "critical":D.quantile("Chi2",alpha,(df,),True) if valid else None,
            "reject":p<alpha if valid else None,"valid":valid,
            "warning":"E<5: Pearson descriptivo; Fisher si 2x2" if not valid else "",
            "kind":kind,"alpha":alpha}


def fisher_2x2(table,tail="two"):
    if len(table)!=2 or any(len(row)!=2 for row in table):
        raise ValueError("Fisher requiere 2x2")
    a,b=table[0]
    c,d=table[1]
    if min(a,b,c,d)<0 or any(int(x)!=x for x in (a,b,c,d)):
        raise ValueError("Conteos enteros no negativos")
    n=a+b+c+d
    if n==0 or min(a+b,c+d,a+c,b+d)==0:
        raise ValueError("Margen cero")
    lo=max(0,a+c-(c+d))
    hi=min(a+b,a+c)
    def mass(k):
        return combinations(a+c,k)*combinations(b+d,a+b-k)/combinations(n,a+b)
    observed=mass(a)
    if tail=="left":
        return sum(mass(k) for k in range(lo,a+1))
    if tail=="right":
        return sum(mass(k) for k in range(a,hi+1))
    return min(1.,sum(mass(k) for k in range(lo,hi+1)
                       if mass(k)<=observed*(1+1.e-12)))
