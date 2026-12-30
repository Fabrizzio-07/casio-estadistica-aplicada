import FVIEW as V
import PC4CAL as C
import TSCORE as S
import TSSTAT
import TCAL

def num(value):
    return V.fmt(value) if value is not None else "ND"

def pairs(values):
    return [str(key) + " " + num(value) for key, value in values]


def inference(test, alpha, stat="F"):
    if test is None:
        return ["Contraste no definido", "Revisar gl y MSE"]
    if stat == "H":
        out = ["H " + num(test["H"])]
        out += ["gl %d" % test["df"], test["metodo"]]
        out += ["Chi2 crit " + num(test["X2crit"])]
        if test["p_exacto"] is not None:
            out += ["Critico Chi2 referencial", "RR exacta: p_perm <= alfa"]
        else:
            out += ["RR: H >= Chi2 crit"]
    else:
        out = pairs((("F", test["F"]), ("F crit", test["crit"])))
        out.append("gl %s,%s" % (test["gl1"], test["gl2"]))
        out.append("RR: F >= F crit")
    out += ["RNR: complemento", "alfa " + num(alpha), "p " + num(test["p"])]
    out.append("Rechazar H0" if test["p"] <= alpha else "No rechazar H0")
    return out


def scheme(data, detail):
    rows, cvd, cvr, acf, positive = TSSTAT.scheme(data)
    out = ["p elegido %d" % data.p, "CV diferencias " + num(cvd),
           "CV cocientes " + num(cvr), "CV orientativo; no es test",
           "Multiplicativo viable si Y>0" if positive else "Y no positiva: usar aditivo"]
    if acf:
        out.append("ACF tras quitar recta")
        out.extend(pairs(acf))
    if detail:
        out += ["D=Yt-Y(t-p); Q=Yt/Y(t-p)", "CV=s/abs(media)", "Fecha D Q; ND si divisor 0"]
        for i in range(len(rows)):
            out.append(data.date(data.first + data.p + i) + " " + " ".join(num(x) for x in rows[i]))
    return out


def season(method, sizes, test, sums, alpha, detail):
    title = {"anova": "ANOVA por fase", "kw": "Kruskal-Wallis", "dummy": "F parcial dummy"}[method]
    hypothesis = {"anova": "H0: medias de fase iguales", "kw": "H0: distribuciones iguales",
                  "dummy": "H0: efectos de fase nulos"}[method]
    out = [title, hypothesis, "H1: alguna fase difiere"]
    out.extend(inference(test, alpha, "H" if method == "kw" else "F"))
    if test is not None:
        out.append("Evidencia de diferencia por fase" if test["p"] <= alpha else "Evidencia insuficiente por fase")
    out += ["Revisar dependencia temporal", "No inferir independencia de la p"]
    if method != "dummy":
        out.append("Tendencia puede confundir")
    if detail:
        out.append("n por fase: " + " ".join(str(x) for x in sizes))
        if method == "kw":
            out += ["Muestras independientes", "Empates: corregir H",
                    "Locacion: formas similares", "Suma rangos por fase"]
            out.extend(pairs([(i+1, test["R%d" % (i+1)]) for i in range(len(sizes))]))
        else:
            out += ["Normalidad y varianza comun"]
            out.extend(pairs(sums))
            if method == "anova":
                out.append("F=(SSR/(p-1))/MSE")
            else:
                out += ["X: tendencia y p-1 dummies", "Fase 1 omitida con beta0",
                        "F=((SSEr-SSEc)/(p-1))/MSEc"]
    return out


def indices(data, idx, cfg, detail):
    out = ["IE por " + ("mediana" if cfg[1] else "media"),
           "Factores, no porcentajes" if cfg[0] else "E en unidades de Y"]
    out += pairs([(i + 1, idx["E"][i]) for i in range(data.p)])
    out += ["Suma IE " + num(sum(idx["E"]))]
    if cfg[2]:
        out += ["Pasos omitidos en IE", " ".join(str(x) for x in cfg[2])]
    if detail:
        out += ["MMC: media centrada; ND en extremos.","Dif=Y-MMC; razon=Y/MMC.","Base por fase: media o mediana; n: valores usados.",
                "IE normaliza base; Y* quita el IE de Y."]
        from TSDET5 import windows
        out.extend(windows(data,idx["simple"],num))
        out.append("Fase: base, IE, n")
        for i in range(data.p):
            out.append("%d %s %s %d" % (i+1, num(idx["raw"][i]), num(idx["E"][i]), idx["count"][i]))
        out.append("MM simples (ventanas)")
        out.extend(pairs([(data.first + i, idx["simple"][i]) for i in range(len(idx["simple"]))]))
        out.append("Fecha MMC, razon/dif, Y*")
        for i in range(data.n):
            out.append(data.date(data.first + i) + " " +
                       " ".join(num(col[i]) for col in (idx["mm"], idx["ratio"], idx["des"])))
    return out


def components(data, fit, detail):
    idx = fit["idx"]
    if idx is None:
        raise ValueError("Elige serie desestacionalizada")
    out = ["Y*=Y/IE" if fit["cfg"][0] else "Y*=Y-E", "Fecha Y* y C/I"]
    if detail:
        out.append("Orden T,E,C,I," + ("CxI" if fit["cfg"][0] else "C+I") + ",Y recomp.")
    for i in range(data.n):
        values = S.components(data, fit, i)
        values = values if detail else values[2:4]
        out.append(data.date(data.first+i) + " Y* " + num(idx["des"][i]))
        out.append(" ".join(num(v) for v in values))
    return out


def trend(data, fit, alpha, detail):
    model, cfg = fit["model"], fit["cfg"]
    origin, factor = fit["axis"]
    kind = cfg[3]
    terms = ("ln(t)" if kind == "potencia" else "t") if kind != "polinomio" else "t^j"
    fit_scale = "ln(Y*)" if fit["log"] else "Y*"
    if cfg[6]:
        fit_scale = fit_scale.replace("*","")
    out = [kind, "Ajuste sobre " + fit_scale, "Modelo: suma beta_j*" + terms,
           "t=(paso-" + num(origin) + ")*" + num(factor)]
    start = 1-int(model["intercept"])
    out += pairs([("beta%d" % (j+start), b) for j,b in zip(range(model["p"]),model["beta"])])
    from TSOUT import equation, terms
    out += list(equation(model["beta"],terms(kind,cfg[4],model["intercept"]),fit_scale+"hat"))
    rows, test = C.anova(model, model["intercept"], alpha)
    out += ["H0: pendientes cero" if model["intercept"] else "H0: todos beta cero", "H1: algun efecto no nulo"] + inference(test, alpha)
    if detail:
        out += pairs([(key, model[key]) for key in ("SSE", "SSR", "SST", "MSE", "R2", "R2aj")])
        for name, sc, gl, cm in rows:
            out += [name, "SC %s gl %s" % (num(sc), gl), "CM " + num(cm)]
        if model["MSE"] > 0:
            out += ["t individual H0: beta_j=0", "RR: abs(t)>=tcrit"]
            for j in range(model["p"]):
                t = C.ttest(model["beta"][j] / (model["inv"][j][j]*model["MSE"])**.5, model["gl"], alpha)
                out += ["b%d t %s" % (j+start,num(t["t"])), "p "+num(t["p"])]
                out.append("crit +/-%s %s" % (num(t["crit"]), "R" if t["rechaza"] else "NR"))
        out += ["Fecha ajuste residuo"]
        from TSDET5 import coding
        out.extend(coding(data,fit))
        for i in range(model["n"]):
            out.append(data.date(data.first+i) + " " + num(model["fitted"][i]) + " " + num(model["resid"][i]))
    return out


def flat(blocks):
    return [line for block in blocks for line in (block if type(block)==tuple else (block,))]


def forecast(data, fit, steps, mode, alpha, detail):
    return flat(forecast_blocks(data, fit, steps, mode, alpha, detail))


def interval_modes(mode):
    return ("ic", "ip") if mode == "both" else (mode,)


def bounds(tag, lo, hi):
    if lo is None or hi is None:
        return (tag+" ND: MSE cero",)
    for digits in (7,6,5,4,3):
        fmt = "%."+str(digits)+"g"
        span = "["+(fmt%lo)+","+(fmt%hi)+"]"
        if len(tag)+len(span)+1 <= V.WIDTH:
            return (tag+" "+span,)
        if len(tag)+len(span) <= V.WIDTH:
            return (tag+span,)
    return (tag+" Inf "+num(lo),tag+" Sup "+num(hi))


def forecast_summary(date, estimates, alpha):
    mode, (center, _, _, _) = estimates[0]
    heading = date if mode == "point" else date+"  "+num(100*(1-alpha))+"%"
    block = (heading,"Yhat = "+num(center))
    for mode, (_,lo,hi,_) in estimates:
        if mode != "point":
            block += bounds(mode.upper(),lo,hi)
    return block


def interval_details(estimates):
    for mode, (_,_,_,iv) in estimates:
        if iv is None:
            continue
        name = "IC respuesta media" if mode == "ic" else "IP Y nueva individual"
        variance = "h0" if mode == "ic" else "(1+h0)"
        yield (name,"EE=sqrt(MSE*"+variance+")","EE "+num(iv["EE"]),
               "Centro ajuste "+num(iv["centro"]))
        margin = num(iv["t crit"]*iv["EE"])
        yield ("Centro +/- tcrit*EE", num(iv["centro"])+" +/- "+margin) + bounds("Ajuste",iv["inf"],iv["sup"])


def forecast_blocks(data, fit, steps, mode, alpha, detail):
    model = fit["model"]
    critical = S.critical(model, mode, alpha)
    for step in steps:
        estimates = [(kind,S.prediction(data,fit,step,kind,alpha,critical)) for kind in interval_modes(mode)]
        yield forecast_summary(data.date(step),estimates,alpha)
        if detail:
            cfg = fit["cfg"]
            origin, factor = fit["axis"]
            phase = TCAL.phase(data.meta,step)
            yield ("Modelo "+cfg[3],"Grado "+str(cfg[4]),"Paso %s fase %s"%(step,phase+1),
                   "t=(paso-"+num(origin)+")*"+num(factor),"t = "+num(S.t_at(fit,step)))
            for j,(beta,x) in zip(range(model["p"]),zip(model["beta"],S.vector(fit,step))):
                yield ("beta%d %s"%(j+1-int(model["intercept"]),num(beta)),"x0[%d] %s"%(j,num(x)))
            iv = estimates[0][1][3]
            if iv is not None:
                yield ("MSE "+num(iv["MSE"]),"gl "+str(iv["gl"]),"tcrit "+num(iv["t crit"]),"h0 "+num(iv["h"]),
                       "h0=x0' inv(X'X) x0")
                for row in interval_details(estimates):
                    yield row
            if fit["idx"] is not None:
                effect = fit["idx"]["E"][phase]
                yield ("IE "+num(effect),"Recompone Y: T*IE" if cfg[0] else "Recompone Y: T+IE",
                       "Aplica a ambos limites")
    if mode != "point":
        yield "Cond. a modelo e IE"
        yield ("IC: respuesta media", "IP: Y nueva individual", "Intervalos por fecha")
        yield "Condicionales a modelo, IE estimados y supuestos del ajuste."
    yield "C,I futuros neutros"
    if fit["log"]:
        yield ("Exp en escala Y", "Mediana si error log simetrico; IC de media log reexpresada.")


def validation(data, result, n, count, alpha, detail):
    out = ["Test mismos Y y fechas", "Train %d test %d" % (n, count),
           "IP puntuales %s%%" % num(100*(1-alpha))]
    for name in ("Clasica", "RLM", "Dummy", "Otra tendencia"):
        if name not in result:
            continue
        item = result[name]
        out.append(name)
        if type(item) == str:
            out.append(item)
            continue
        metrics, rows, beta = item
        out += pairs([(key, metrics[key]) for key in ("MAE", "RMSE", "MSE", "Sesgo Y-Yhat")])
        if metrics["MAPE"] is not None:
            out.append("MAPE %s%%" % num(metrics["MAPE"]))
        out.append("Cobertura %s/%s" % (metrics["hits"], metrics["covered"]) if metrics["covered"] else "Cobertura ND")
        if detail:
            out.append("Beta train " + " ".join(num(b) for b in beta))
            for step, y, center, lo, hi in rows:
                out += [data.date(step), "Y %s  Yhat %s" % (num(y), num(center)),
                        "e %s abs %s" % (num(y-center), num(abs(y-center))),
                        "IP [%s,%s]" % (num(lo), num(hi))]
    return out


def configuration(data,cfg,alpha,split):
    yield ("Multiplicativo" if cfg[0] else "Aditivo","Modelo "+cfg[3],"Grado "+str(cfg[4]),
           "Ajuste en Y" if cfg[6] else "Ajuste en Y*","Alfa "+num(alpha))
    if data is not None:
        yield ("p %d; fase 0 %s"%(data.p,data.meta[2]),data.meta[4],
               "Primera "+data.date(data.first),"Ultima "+data.date(data.last))
        yield "Train %d test %d"%split[:2]


def diagnostic_report(data, fit, level, detail):
    r1, dw, jb, runs, spread, koenker = TSSTAT.diagnostics(data, fit, level)
    out = ["Alfa " + num(level), "Residuo en escala de ajuste", "ACF(1) " + num(r1), "DW descriptivo " + num(dw),
           "Corr(abs(e),Yhat) " + num(spread), "Varianza: ver e vs ajuste",
           "JB: normalidad asintotica", "gl 2; p " + num(jb["p"] if jb else None),
           "Rachas por mediana", "p " + num(runs["p"] if runs else None),
           "Rachas: signos en orden; no son test universal de independencia",
           "Koenker p " + num(koenker["p"] if koenker else None)]
    if detail:
        out += ["H0 JB: residuos normales", "H0 rachas: orden aleatorio",
                "H0 Koenker: varianza constante", "Chi2 aprox para JB y Koenker",
                "RR: p<=alfa; RNR: p>alfa"]
    return out


def scenario_report(menu,detail):
    from TSVALID import dummy_vector, rlm_vector
    estimates = []
    for mode in interval_modes(menu.mode):
        fit, result = menu.scenario_forecast(mode)
        estimates.append((mode,result))
    step = menu.steps[0]
    yield forecast_summary(menu.data.date(step),estimates,menu.level)
    choice,raw_x = menu.scenario
    yield "Modelo dummy" if choice=="5" else "Escenario X, RLM"
    if menu.mode!="point":
        yield "Condicional a modelo, supuestos y X dadas."
    if detail:
        model = fit[0]
        w = dummy_vector(menu.data,fit,step,raw_x) if choice=="5" else rlm_vector(model,fit[1],raw_x)
        for j,(beta,x) in zip(range(model["p"]),zip(model["beta"],w)):
            yield ("beta%d %s"%(j,num(beta)),"x0[%d] %s"%(j,num(x)))
        iv = estimates[0][1][3]
        if iv:
            yield ("MSE "+num(iv["MSE"]),"gl "+str(iv["gl"]),"tcrit "+num(iv["t crit"]),"h0 "+num(iv["h"]))
            for row in interval_details(estimates):
                yield row
