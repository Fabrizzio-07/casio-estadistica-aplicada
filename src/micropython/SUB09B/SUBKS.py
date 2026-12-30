"""K-S statistic with calibration only for a fully fixed continuous CDF."""
import math
import KS
import SUBDIST as D


def calculate(values,family="normal",parameters=(),estimated=False,
              discrete=False,rounded=False,residuals=False,alpha=.05):
    n=len(values)
    if n<3 or n>50 or not 0<alpha<1:
        raise ValueError("KS requiere 3..50 y alfa valido")
    law_is_discrete=False
    if family=="normal":
        if estimated:
            mu=sum(values)/n
            sigma=math.sqrt(sum((v-mu)**2 for v in values)/(n-1))
        else:
            mu,sigma=parameters
        if sigma<=0:
            raise ValueError("Sigma positiva requerida")
        cdf=lambda x:D.cdf("Normal",(x-mu)/sigma)
        parameter=(mu,sigma)
    elif family=="exponential":
        scale=sum(values)/n if estimated else parameters[0]
        if scale<=0 or min(values)<0:
            raise ValueError("Escala y tiempos positivos")
        cdf=lambda x:1-math.exp(-x/scale) if x>0 else 0.
        parameter=(scale,)
    elif family=="binomial":
        trials,probability=parameters
        if trials<0 or not 0<=probability<=1:
            raise ValueError("Binomial invalida")
        cdf=lambda x:D.binom_cdf(math.floor(x),trials,probability)
        parameter=(trials,probability)
        discrete=True
        law_is_discrete=True
    else:
        import SUBDLAW as Law
        if family not in Law.NAMES:
            raise ValueError("Elige una familia con CDF habilitada")
        if estimated:
            if family not in ("Normal","Exp","UnifC","Gamma","Beta","Poi","Geo"):
                raise ValueError("Ajuste K-S pendiente para esta ley; proporciona parametros fijados")
            if family=="Exp":
                parameter=(sum(values)/n,)
            elif family=="Normal":
                mu=sum(values)/n
                parameter=(mu,math.sqrt(sum((v-mu)**2 for v in values)/(n-1)))
            else:
                from SUBEST3 import estimate
                parameter=estimate(family,values)["mv"]
            if parameter is None:
                raise ValueError("No se obtuvo un ajuste interior con estos datos")
        else:
            parameter=parameters
        Law.validate(family,parameter)
        cdf=lambda x:Law.cdf_sf(family,x,parameter)[0]
        law_is_discrete=family in Law.DISCRETE
        discrete=discrete or law_is_discrete
    result=describe_discrete(values,cdf) if law_is_discrete else KS.one_sample(list(values),cdf,alpha,calibrated=False)
    ties=result["empates"]
    from KSTAB import ALPHA,KNOWN
    tabulated=ALPHA[0]<=alpha<=ALPHA[-1]
    allowed=not (estimated or discrete or rounded or residuals or ties) and tabulated
    if allowed:
        calibrated=KS.one_sample(list(values),cdf,alpha,calibrated=True)
        result["p"]=calibrated["p"]
        result["lim_p"]=calibrated["lim_p"]
        result["Dcrit"]=calibrated["Dcrit"]
        result["reject"]=result["D"]>calibrated["Dcrit"]
        method="KS CDF fija continua; tabla interpolada n=3..50"
    else:
        result["p"]=None
        result["Dcrit"]=None
        result["reject"]=None
        reasons=[]
        if estimated:reasons.append("parametros estimados")
        if discrete:reasons.append("discreta")
        if rounded or ties:reasons.append("empates/redondeo")
        if residuals:reasons.append("residuos")
        if not tabulated:reasons.append("alfa fuera de tabla")
        method="D descriptivo: "+", ".join(reasons)
    if estimated and tabulated and not (discrete or rounded or residuals or ties):
        critical=KS._crit(KNOWN,n,alpha)
        result["reference"]=(critical,result["D"]>critical)
    result["method"]=method
    result["parameters"]=parameter
    result["family"]=family
    result["alpha"]=alpha
    result["rows"]=tuple(result["filas"])
    result["stat"]=result["D"]
    result["critical"]=(None,result["Dcrit"])
    return result


def describe_discrete(values,cdf):
    n=len(values)
    if any(x!=int(x) for x in values):
        raise ValueError("La ley discreta requiere observaciones enteras")
    ordered=sorted(values)
    rows=[]
    plus=minus=0.
    i=0
    while i<n:
        x=ordered[i]
        j=i+1
        while j<n and ordered[j]==x:
            j+=1
        f_before,f_after=cdf(x-1),cdf(x)
        dp=max(i/n-f_before,j/n-f_after)
        dm=max(f_before-i/n,f_after-j/n)
        rows.append((x,i/n,j/n,f_after,dp,dm,f_before))
        plus,minus=max(plus,dp),max(minus,dm)
        i=j
    return {"empates":len(rows)<n,"D1":plus,"D2":minus,"D":max(plus,minus),"filas":rows}
