import FVIEW as V
import RGFIT as M


def q(n):
    return "ND" if n is None else V.fmt(n)


def ptext(p,alpha):
    if p == 0:
        return "p bajo resol."
    return "p "+("%.10g" % p if float(q(p))==alpha and p!=alpha else q(p))


def test(result):
    if result is None:
        yield "Inferencia ND"
        return
    if "F" in result:
        head = "F "+q(result["F"])
        gl = "gl %d,%d" % (result["gl1"],result["gl2"])
    elif "t" in result:
        head,gl = "t "+q(result["t"]),"gl %d" % result["gl"]
    else:
        head,gl = "Chi2 "+q(result["stat"]),"gl %d" % result["gl"]
    yield (head,gl,"Crit "+q(result["crit"]),
           ptext(result["p"],result["alpha"])+(" R" if result["rechaza"] else " NR"),"Alfa "+q(result["alpha"]))


def outcome(result, reject, retain):
    return reject if result["rechaza"] else retain


def coefficients(model,config):
    intercept,specs,log_y = config
    yield "Con intercepto" if intercept else "Sin intercepto"
    names = [M.recipe(spec) for spec in specs] if specs else ["Z%d"%(i+1) for i in range(model["p"]-int(intercept))]
    variables = ([""] if intercept else []) + names
    terms = []
    for j,(beta,name) in zip(range(model["p"]),zip(model.get("beta",()),variables)):
        line = "%s = %s"%(M.parameter(model,j),"%.4f"%beta if not beta or .0001<=abs(beta)<1e6 else q(beta))
        if name:
            yield (line,"Regresor "+name)
        else:
            yield line
        terms.append(("-" if beta<0 else "+")+" "+q(abs(beta))+name)
    lhs = "ln(Y)hat = " if log_y else "Yhat = "
    if not terms:
        yield lhs+"0"
    else:
        term = terms[0][2:] if terms[0][0]=="+" else "-"+terms[0][2:]
        lines = [lhs+term]
        for term in terms[1:]:
            if len(lines[-1])+1+len(term)<=V.WIDTH:
                lines[-1] += " "+term
            else:
                lines.append(term)
        yield tuple(lines)
    if log_y:
        yield "Y geom.=exp(ln(Y)hat)"


def metrics(model):
    yield ("SSE "+q(model["SSE"]),"MSE "+q(model["MSE"]))
    yield ("R2 "+("centrado" if model["intercept"] else "no centrado"),q(model["R2"]),"R2aj "+q(model["R2aj"]))


def candidate(model,config,score):
    for block in coefficients(model,config):
        yield block
    for block in metrics(model if "intercept" in model else dict(model,intercept=config[0])):
        yield block
    yield "Cp "+q(score["Cp"])


def fit_report(model, config, detail):
    yield "n %d p %d gl E %d" % (model["n"],model["p"],model["gl"])
    for block in coefficients(model,config):
        yield block
    for block in metrics(model):
        yield block
    if detail:
        yield "MCO minimiza sum(e^2)"
        yield "Yhat=X*b; e=Y-Yhat"
        yield ("b=inv(X'X)*X'Y", "Supuestos para t y F", "Errores normales,", "indep. y var. comun")
        if any(spec[1]!="x" for spec in config[1]):
            yield "Interpreta la receta X."
        for key in ("XtX","XtY"):
            if key in model:
                yield key
                for j,row in zip(range(len(model[key])),model[key]):
                    yield str(j+1)+" "+" ".join(q(x) for x in (row if type(row)==list else [row]))


def anova(model,alpha,detail):
    from PC4CAL import anova as table
    rows,result = table(model,model["intercept"],alpha)
    for item in test(result):
        yield item
    if result:
        yield outcome(result,"R: algun coef. aporta","NR: aporte no concluyente")
    for name,sc,df,ms in rows:
        yield (name+" SC "+q(sc),"gl %d CM %s" % (df,q(ms)))
    if detail:
        yield ("H0: pendientes=0" if model["intercept"] else "H0: todos beta=0",
               "H1: alguno distinto","RR F>=Fcrit","RNR F<Fcrit")
        yield "SST corregida" if model["intercept"] else "SST=Y'Y"
        yield ("SSR=SST-SSE","F=CMReg/MSE","F="+q(rows[0][3])+"/"+q(rows[1][3]))
        yield ("Supuestos para F", "Errores normales,", "indep. y var. comun",
               "Regresores sin colinear.", "MSE=SSE/(n-p)")


def partial(result,detail,from_data,specs=(),keep=()):
    for item in test(result):
        yield item
    yield outcome(result,"R: aporte adicional","NR: aporte no concluyente")
    yield ("SSE red "+q(result["SSE_R"]),"SSE comp "+q(result["SSE_C"]),"MSE comp "+q(result["MSE completo"]))
    yield ("n %d" % result["n"],"p red %d comp %d"%(result["p_R"],result["p_C"]))
    if from_data:
        yield "Comp: "+", ".join(M.recipe(spec) for spec in specs)
        yield "Red: "+(", ".join(M.recipe(specs[i]) for i in keep) if keep else "sin regresores")
        yield "Misma Y, escala y convencion de intercepto"
    if detail:
        yield ("H0: extras nulos","H1: algun extra no nulo","RR F>=Fcrit")
        yield ("SC extra=SSEr-SSEc","SC extra "+q(result["SC extra"]),"F="+q(result["CM extra"])+"/"+q(result["MSE completo"]))
        if from_data:
            yield "Agrega: "+", ".join(M.recipe(specs[i]) for i in range(len(specs)) if i not in keep)
            yield "Con misma SST, SC extra=SSRc-SSRr"
        else:
            yield "Validado por usuario: mismas Y, escala y modelos anidados"


def selected(model):
    return " + ".join("Z%d"%(i+1) for i in model) if model else "Sin regresores"


def selection(result,config,method,enter,remove,detail,final=()):
    chosen,cache,events = result
    yield ("Metodo "+method,"Con intercepto" if config[0] else "Sin intercepto",
           "Escala "+("ln(Y)" if config[2] else "Y"))
    if not config[0]:
        yield "Nulo Yhat=0 p=0"
    for i,spec in zip(range(len(config[1])),config[1]):
        yield "Z%d = %s" % (i+1,M.recipe(spec))
    if chosen is not None:
        yield ("Final "+selected(chosen),"Entrada p<="+q(enter),"Salida p>"+q(remove))
        for block in final:
            yield block
        yield "Excluidas "+selected(tuple(i for i in range(len(config[1])) if i not in chosen))
    else:
        yield "Subconjuntos disponibles"
        yield "6 Modelo para consultar"
    yield "Jerarquia no impuesta"
    applied = [event for event in events if event[4]]
    if chosen is not None:
        yield "Inicio "+selected(tuple(range(len(config[1]))) if method=="backward" else ())
        for word,indices,index,r,used,iteration in (events if detail else applied):
            yield ("Paso %d %s%s" % (iteration,word," Z%d"%(index+1) if index is not None else ""),
                   selected(indices), ("Entra/Sale: si" if used else "Sin cambio"))
            if r:
                stat = "t" if "t" in r else "F"
                yield (stat+" "+q(r[stat]),ptext(r["p"],r["alpha"]))
            elif word!="ciclo":
                yield "Contraste ND"
    if chosen is None or detail:
        for subset in sorted(cache,key=lambda k:(len(k),k)):
            m = cache[subset]
            yield selected(subset)
            if m is None:
                yield "Ajuste ND"
                continue
            yield ("p %d SSE %s"%(m["p"],q(m["SSE"])),"MSE "+q(m["MSE"]),"s "+q(m["s"]))
            yield ("R2 "+q(m["R2"]),"R2aj "+q(m["R2aj"]),"Cp "+q(m["Cp"]))
        yield "Cp cerca de p: considera ajuste, sesgo y parsimonia"
    if detail:
        yield ("Entra si p<=alfa ent.", "Sale si p>alfa sal.") if chosen is not None else (
            "Compara mismos Y y n.", "Cp=SSE/MSEc-n+2p")
        yield "Valida prediccion aparte."
