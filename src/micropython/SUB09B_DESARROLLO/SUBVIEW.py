# A single result drives all five report views.
import FVIEW as V
from SUBINF import fmt


METHODS = {"Z":("Z media","D/U"),"t":("t Student","D/U"),"pooled":("t agrupada","D/U"),
           "Welch":("t Welch","D/U"),"WelchG":("Satterthwaite","A"),"chi2":("Chi2 varianza","D/U"),"F":("F de varianzas","D/U"),
           "bin":("Binomial exacta","A"),"Zprop":("Z proporcion","D/U"),"Zprop2":("Z combinada","D/U"),
           "Wilson":("Wilson","A"),"Newcombe":("Newcombe-Wilson","A")}


def parameter(request):
    return request["parameter"]


def hypotheses(request):
    term = parameter(request)
    null = fmt(request["null"])
    side = request["tail"]
    op0, op1 = {"left":(">=","<"),"right":("<=",">"),"two":("=","!=")}[side]
    return ("H0: %s %s %s"%(term,op0,null),"H1: %s %s %s"%(term,op1,null))


def context(request):
    name, unit = request["label"]
    return ("Poblacion: "+name,"Unidad: "+(unit or "no indicada"))


def interpretation(request):
    term = {"mu_D":"media de diferencias","mu1-mu2":"dif. de medias",
            "var":"varianza poblacional","var1/var2":"razon de varianzas",
            "var_i/var_j":"varianzas por pares","sum(c_i*mu_i)":"combinacion de medias","p":"proporcion poblacional","p1-p2":"dif. de proporciones","pA/(pA+pB)":"proporcion de A entre A/B"}.get(parameter(request),"media poblacional")
    side = request["tail"]
    phrases = {"left":("al menos","menor que"),"right":("a lo mas","mayor que"),"two":("igual a","distinta de")}
    h0,h1 = phrases[side]
    val = fmt(request["null"])
    return ("H0: "+term+" "+h0+" "+val,"H1: "+term+" "+h1+" "+val)


def conditions(request):
    yield method(request)
    for title,state,detail in request["conditions"]:
        yield (title,state,detail)


def method(request):
    label, source = METHODS[request["method"]]
    if request.get("linear"):
        source = "A"
    return label+" ["+source+"]"


def decision(result):
    value = result["reject"]
    if value is None:
        return "Sin decision inferencial"
    return "Se rechaza H0" if value else "No se rechaza H0"


def conclusion(request,result):
    if result["reject"] is None:
        return ("Solo calculo descriptivo","Supuesto incumplido")
    scope = "Inferencia condicionada" if result["validity"]=="condicionado" else "Bajo modelo indicado"
    action = "Hay evidencia para H1" if result["reject"] else "Evidencia insuficiente"
    return (scope,action,"alfa "+fmt(request["alpha"]))+(interpretation(request)[1],)


def law(result):
    terms = result["df"]
    if terms:
        return "%s(%s)"%(result["law"],",".join(fmt(v) for v in terms))
    return "Normal(0,1)"


def region(request,result):
    lo,hi = result["crit"]
    if lo is None and hi is None:
        if result.get("discrete") and result["p"] is not None:
            return ("Rechazo vacio","No rech.: todo soporte","Alfa alcanzado 0")
        return ("Sin region calibrada",)
    variable=stat_symbol(result)
    left = (variable+(" <= " if result.get("discrete") else " < ")+fmt(lo)) if lo is not None else ""
    right = (variable+(" >= " if result.get("discrete") else " > ")+fmt(hi)) if hi is not None else ""
    out = ["Rechazo:"]
    out.extend(x for x in (left,right) if x)
    lower = ("%d < "%lo if result.get("discrete") else fmt(lo)+" <= ") if lo is not None else ""
    upper = (" < %d"%hi if result.get("discrete") else " <= "+fmt(hi)) if hi is not None else ""
    out.extend(("No rechazo:",lower+variable+upper))
    if result.get("attained") is not None:
        out.append("Alfa alcanz. "+fmt(result["attained"]))
    return tuple(out)


def sample_rows(result):
    for i, stats in zip(range(len(result["samples"])),result["samples"]):
        if result.get("layout")=="counts":
            x,n = stats
            yield ("Grupo %d"%(i+1),"Exitos=%d, n=%d"%(x,n),"pH="+fmt(x/n))
            continue
        n, mean, variance, known = stats
        values = ["Grupo %d"%(i+1),"n = "+fmt(n)]
        if mean is not None:
            values.append("xbarra = "+fmt(mean))
        if variance is not None:
            values.append("s^2 = "+fmt(variance))
        if known is not None:
            values.append("sigma^2 = "+fmt(known))
        yield tuple(values)


def evidence(request,result):
    p = result["p"]
    symbol=stat_symbol(result)
    lines = [symbol+" = "+fmt(result["stat"])]
    if result["se"] is not None:
        lines.append("EE = "+fmt(result["se"]))
    if result.get("below_resolution"):
        msg = "p bajo resolucion"
    else:
        msg = "p = "+fmt(p) if p is not None else "p no calculable"
    return tuple(lines)+(msg,decision(result))


def stat_symbol(result):
    if result.get("discrete"):
        return "X"
    return {"Normal":"Z","F":"F","Chi2":"Chi2","t":"T"}.get(result["law"],"T")


def steps(request,result):
    yield 1
    yield "1 Hipotesis y datos"
    yield hypotheses(request)
    yield context(request)
    yield interpretation(request)
    for row in sample_rows(result):
        yield row
    yield 2
    yield ("2 Nivel","Alfa = "+fmt(request["alpha"]))
    yield 3
    pivot=result["pivot"]
    if pivot.startswith("T="):
        pivot=stat_symbol(result)+pivot[1:]
    yield ("3 Pivote bajo H0",method(request),pivot,law(result),result["fit"])
    for row in conditions(request):
        yield row
    for row in result.get("extra",()):
        yield row
    yield 4
    yield "4 Regla critica"
    yield region(request,result)
    yield 5
    yield ("5 Sustituir y decidir",)+result["trace"]
    yield result["substitution"]+" = "+fmt(result["stat"])
    yield evidence(request,result)
    yield 6
    yield "6 Conclusion"
    yield conclusion(request,result)
    if result.get("interval"):
        yield "IC relacionado: 10"


def interval_name(request):
    return {"two":"IC bilateral","right":"Limite inferior","left":"Limite superior"}[request["tail"]]


def interval_steps(request,result):
    ci = result.get("interval")
    if ci is None:
        yield "Sin intervalo valido"
        for line in conditions(request):
            yield line
        return
    lo,hi = ci["bounds"]
    a,b = ci["quantiles"]
    suf = " (abierto)" if ci.get("open_zero") else ""
    yield 1
    yield ("1 Estimando "+request["parameter"],)+context(request)
    for row in sample_rows(result):
        yield row
    yield 2
    yield (interval_name(request),"Nivel "+fmt(100*(1-ci["alpha"]))+"%")
    yield 3
    yield ("3 Pivote y ley",ci["pivot"],law(result),result["fit"])
    for line in conditions(request):
        yield line
    yield 4
    if "criterion" in ci:
        yield ("4 Criterio de IC",ci["criterion"])
        if b is not None:
            yield "z = "+fmt(b)
    else:
        yield ("4 Desigualdad pivotal","P(q_lo<=T<=q_hi)","Cobertura nominal=1-alfa",
               "q_lo="+(fmt(a) if a is not None else "-inf"),
               "q_hi="+(fmt(b) if b is not None else "inf"))
    yield 5
    yield ("5 Despeje",ci["solve"],ci["substitution"])
    for line in ci.get("arithmetic",()):
        yield line
    yield ("Inferior "+(fmt(lo)+suf if lo is not None else "-inf"),
           "Superior "+(fmt(hi) if hi is not None else "inf"))
    yield 6
    yield ("6 Lectura en muestreo","Cobertura repetida", "bajo las condiciones.",result["validity"])


def theory(request,result):
    return (method(request),result["pivot"],law(result),
            "Est: estimacion","H0: valor de frontera","EE: error estandar",
            "n: numero de datos","s^2: var. muestral","sigma^2: poblacional",
            "p: bajo H0, no P(H0)","IC: nivel de cobertura")


def pair_lines(request,result):
    yield ("F bilateral por pares","Pares: "+str(result["count"]),
           ("Bonf. alfa familia" if request["adjust"] else "Alfa nominal/par")+" "+fmt(request["alpha"]))
    for req,res in result["pairs"]:
        yield (req["label"][0],"Alfa/par "+fmt(req["alpha"]))+evidence(req,res)
    yield "Detalle individual: 9"
    yield "F no prueba igualdad"


def saved_lines(record):
    request,result,_ = record
    if request.get("target")=="d03":
        from SUBDREP import summary
        return summary(request,result)
    if request.get("target")=="np":
        from SUBNREP import summary
        return summary(request,result)
    if request.get("type") in ("power","margin","pearson"):
        from SUB1BREP import summary
        return summary(request,result)
    if "pairs" in result:
        return pair_lines(request,result)
    return interval_steps(request,result) if result.get("operation")=="ic" else steps(request,result)


def show(key,record):
    request,result,_ = record
    if "pairs" in result:
        V.report("F por pares",pair_lines(request,result))
    elif result.get("operation")=="ic" and key in ("1","3","4"):
        ci = result.get("interval")
        if ci is None:
            V.report("Intervalo",interval_steps(request,result),True)
        elif key=="1":
            lo,hi = ci["bounds"]
            V.report("IC rapido",(interval_name(request),"Nivel "+fmt(100*(1-ci["alpha"]))+"%",
                     "Inf "+(fmt(lo) if lo is not None else "-inf"),"Sup "+(fmt(hi) if hi is not None else "inf"),
                     result["validity"]))
        elif key=="3":
            V.report("Lectura IC",(context(request),ci["kind"],"Cobertura repetida bajo el modelo.",result["validity"]))
        else:
            V.report("Teoria IC",(ci["pivot"],ci["solve"],"Alfa: no cobertura nominal",ci["kind"]))
    elif key=="10" or result.get("operation")=="ic":
        V.report("Intervalo",interval_steps(request,result),True)
    elif key=="9":
        from SUBCAP import choose
        kind = choose("Criterio de prueba",("Region","p-valor","Ambos"))
        lines = region(request,result) if kind==0 else evidence(request,result)
        if kind==2:
            lines = region(request,result)+lines
        V.report("Criterio",lines)
    elif key in ("2","5"):
        V.report("Desarrollo" if key=="2" else "Modo examen",steps(request,result),True)
    elif key=="1":
        V.report("Rapido",(evidence(request,result),hypotheses(request),conclusion(request,result)))
    elif key=="3":
        V.report("Interpretacion",(context(request),hypotheses(request),decision(result),conclusion(request,result)))
    elif key=="4":
        V.report("Teoria",theory(request,result))
