"""Nonparametric calculation adapters with explicit calibration status."""
import math
import SUBDIST as D
import NPEX
import RANK
import WILCOX
import MANN
import KRUSKAL
import FRIEDMAN
import SPEARMAN


def probability(lower,upper,tail):
    return min(1.,2*min(lower,upper)) if tail=="two" else lower if tail=="left" else upper


def run_count(bits):
    if len(bits)<2 or any(v not in (0,1) for v in bits):
        raise ValueError("Secuencia binaria invalida")
    return 1+sum(bits[i]!=bits[i-1] for i in range(1,len(bits)))


def runs(bits=None,n1=None,n2=None,r=None,tail="two",alpha=.05,
         values=None,cut=None,median=False):
    excluded=0
    if values is not None:
        if not values:
            raise ValueError("Sin observaciones")
        if median:
            ordered=sorted(values)
            count=len(ordered)
            cut=(ordered[(count-1)//2]+ordered[count//2])/2.
        if cut is None:
            raise ValueError("Falta corte")
        bits=[1 if value>cut else 0 for value in values if value!=cut]
        excluded=len(values)-len(bits)
    if bits is not None:
        n1=sum(bits)
        n2=len(bits)-n1
        r=run_count(bits)
    if n1 is None or n2 is None or r is None or min(n1,n2)<1:
        raise ValueError("Dos categorias requeridas")
    maximum=min(n1+n2,2*min(n1,n2)+1)
    if not 2<=r<=maximum or int(r)!=r:
        raise ValueError("R fuera de soporte")
    n=n1+n2
    if n>2000:
        raise ValueError("Rachas: maximo 2000")
    mu=1+2*n1*n2/n
    variance=2*n1*n2*(2*n1*n2-n)/(n*n*(n-1))
    sd=math.sqrt(variance)
    exact=min(n1,n2)<=20
    if exact and n>80:
        raise ValueError("Rachas exactas: maximo 80; sin p calibrada")
    if exact:
        lower=NPEX.runs_cdf(n1,n2,r)
        upper=NPEX.runs_upper(n1,n2,r)
        small=alpha/(2 if tail=="two" else 1)
        critical_low=0
        critical_high=maximum+1
        if tail in ("two","left"):
            for value in range(2,maximum+1):
                if NPEX.runs_cdf(n1,n2,value)<small:
                    critical_low=value
        if tail in ("two","right"):
            for value in range(maximum,1,-1):
                if NPEX.runs_upper(n1,n2,value)<small:
                    critical_high=value
        method="Exacta condicional en n1,n2"
        z=None
    else:
        left=(r+.5-mu)/sd
        right=(r-.5-mu)/sd
        lower=D.cdf("Normal",left)
        upper=D.sf("Normal",right)
        z=(r-mu)/sd
        small=alpha/(2 if tail=="two" else 1)
        critical_low=0
        critical_high=maximum+1
        if tail in ("two","left"):
            for value in range(2,maximum+1):
                if D.cdf("Normal",(value+.5-mu)/sd)<small:
                    critical_low=value
        if tail in ("two","right"):
            for value in range(maximum,1,-1):
                if D.sf("Normal",(value-.5-mu)/sd)<small:
                    critical_high=value
        method="Normal con continuidad"
    p=probability(lower,upper,tail)
    return {"stat":r,"p":p,"critical":(critical_low,critical_high),
            "reject":p<alpha,"method":method,"n1":n1,"n2":n2,"excluded":excluded,
            "cut":cut,"mean":mu,"variance":variance,"z":z,
            "lower":lower,"upper":upper,"alpha":alpha,"tail":tail,
            "rows":("R="+str(r),"n1="+str(n1),"n2="+str(n2))}


def signs(differences,reference=0,tail="two",alpha=.05):
    positive=sum(x>reference for x in differences)
    negative=sum(x<reference for x in differences)
    n=positive+negative
    if n<1:
        raise ValueError("Solo diferencias cero")
    lower=D.binom_cdf(positive,n,.5)
    upper=D.binom_sf(positive-1,n,.5)
    p=probability(lower,upper,tail)
    small=alpha/(2 if tail=="two" else 1)
    critical_low=None
    critical_high=None
    if tail in ("two","left"):
        for k in range(n+1):
            if D.binom_cdf(k,n,.5)<small:
                critical_low=k
    if tail in ("two","right"):
        for k in range(n,-1,-1):
            if D.binom_sf(k-1,n,.5)<small:
                critical_high=k
    return {"stat":positive,"p":p,"reject":p<alpha,
            "method":"Binomial exacta", "critical":(critical_low,critical_high),
            "positive":positive,"negative":negative,"zeros":len(differences)-n,
            "lower":lower,"upper":upper,"alpha":alpha,"tail":tail,
            "rows":tuple(differences)}


def wilcoxon(differences,reference=0,tail="two",alpha=.05):
    if len(differences)>40:
        raise ValueError("Maximo 40 diferencias")
    result=WILCOX.test(list(differences),mu=reference,alpha=alpha,
                        alt={"two":1,"right":2,"left":3}[tail])
    p=result["p"]
    critical=(None,None)
    if result["p_exacto"] is not None:
        ranks=RANK.ranks([abs(x-reference) for x in differences if x!=reference])
        maximum=int(2*sum(ranks))
        small=alpha/(2 if tail=="two" else 1)
        low=None
        high=None
        if tail in ("two","left"):
            for k in range(maximum+1):
                if NPEX.wilcoxon_tail(ranks,k/2)<small:
                    low=k/2
        if tail in ("two","right"):
            for k in range(maximum,-1,-1):
                if NPEX.wilcoxon_tail(ranks,k/2,True)<small:
                    high=k/2
        critical=(low,high)
    return {"stat":result["T+"],"p":p,"reject":p<alpha,
            "method":result["metodo"],"critical":critical,
            "wplus":result["T+"],"wminus":result["T-"],
            "zeros":result["ceros"],"ties":result["emp_t"],
            "ranks":tuple(RANK.ranks([abs(x-reference) for x in differences if x!=reference])),
            "alpha":alpha,"tail":tail,"rows":tuple(differences)}


def mann(first,second,tail="two",alpha=.05):
    result=MANN.test(list(first),list(second),alpha=alpha,
                     alt={"two":1,"left":3,"right":2}[tail])
    p=result["p"]
    n=len(first)
    m=len(second)
    if result["p_exacto"] is not None:
        ranks=RANK.ranks(list(first)+list(second))
        orientation={"two":1,"left":3,"right":2}[tail]
        cut=NPEX.rank_u_critical(ranks,n,m,alpha,orientation)
        if tail=="two":
            critical=(cut,n*m-cut)
        elif tail=="left":
            critical=(None,n*m-cut)
        else:
            critical=(cut,None)
    else:
        z=D.quantile("Normal",alpha/(2 if tail=="two" else 1),upper=True)
        center=result["muU"]
        spread=math.sqrt(result["varU0"])
        critical=(center-z*spread if tail in ("two","right") else None,
                  center+z*spread if tail in ("two","left") else None)
    return {"stat":result["U1"],"p":p,"reject":p<alpha,
            "method":result["metodo"],"critical":critical,
            "u1":result["U1"],"u2":result["U2"],"rank1":result["R1"],
            "rank2":result["R2"],"ties":result["emp_t"],"z":result["Z"],
            "zc":result["Zc"],"p_cc":result["p_cor"],"alpha":alpha,"tail":tail,
            "rows":(tuple(first),tuple(second))}


def kruskal(groups,alpha=.05):
    result=KRUSKAL.test([list(group) for group in groups],alpha=alpha)
    p=result["p"]
    return {"stat":result["H"],"p":p,"reject":p<alpha,
            "method":result["metodo"],"critical":(None,result["X2crit"]),
            "df":result["df"],"tie_factor":result["C_emp"],
            "ranks":tuple(result["R"+str(i+1)] for i in range(result["a"])),
            "alpha":alpha,"tail":"right","rows":tuple(tuple(g) for g in groups)}


def friedman(rows,alpha=.05):
    result=FRIEDMAN.test([list(row) for row in rows],alpha=alpha)
    p=result["p"]
    return {"stat":result["Fr_cor"],"p":p,"reject":p<alpha,
            "method":result["metodo"],"critical":(None,result["X2crit"]),
            "df":result["df"],"tie_factor":result["C_emp"],
            "ranks":tuple(result["R"+str(i+1)] for i in range(result["k"])),
            "alpha":alpha,"tail":"right","rows":tuple(tuple(row) for row in rows)}


def spearman(first,second,alpha=.05):
    result=SPEARMAN.test(list(first),list(second))
    rho=result["rho"]
    n=len(first)
    if n<=8:
        from SUBNPX import spearman_exact
        p,cut=spearman_exact(result["rangos_x"],result["rangos_y"],rho,alpha)
        critical=(-cut,cut) if cut is not None else (None,None)
        method="Permutacion exacta"
    elif abs(rho)==1:
        p=None
        critical=(None,None)
        method="rho extremo; p exacta fuera de limite n<=8"
    else:
        p=result["p_aprox"]
        t=D.quantile("t",alpha/2,(n-2,),True)
        cut=math.sqrt(t*t/(t*t+n-2))
        critical=(-cut,cut)
        method="t aproximada; pares intercambiables"
    return {"stat":rho,"p":p,"reject":p<alpha if p is not None else None,"method":method,
            "critical":critical,"ties":result["empates"],
            "ranks":(tuple(result["rangos_x"]),tuple(result["rangos_y"])),
            "alpha":alpha,"tail":"two","rows":(tuple(first),tuple(second))}
