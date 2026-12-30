import DECAL as M
import DEINF as I
import DEREP as R
import FVIEW as V


def residuals(fit):
    if fit["e"] is None:
        raise ValueError("Resumen: sin Y individuales")
    return fit["e"]


def ordered(fit):
    y = residuals(fit)
    fields = fit["data"][3]
    if "Orden" not in fields:
        raise ValueError("Registra orden experimental real")
    ix = fields.index("Orden")+1
    order = [row[ix] for row in fit["data"][4]]
    if len(set(order))!=len(order):
        raise ValueError("Orden real duplicado")
    return sorted(zip(order,y))


def homogeneity(fit, alpha):
    kind = fit["design"]
    if kind not in (0,2):
        raise ValueError("Bloques: residuos dependientes; Bartlett no automatico")
    residuals(fit)
    fields, rows = fit["data"][3:]
    keys = [fields.index(field)+1 for field in fit["fields"]]
    groups = {}
    for row in rows:
        code = tuple(row[j] for j in keys)
        if code not in groups:
            groups[code] = []
        groups[code].append(row[0])
    codes = sorted(groups)
    return codes,I.bartlett([groups[key] for key in codes],alpha)


def chi_rows(test):
    yield ("Chi2 "+R.q(test["stat"]), "gl "+str(test["gl"]), R.ptext(test["p"]))
    yield "Critico "+R.q(test["crit"])
    yield "R: rechaza H0" if test["rechaza"] else "NR: evidencia limitada"


def report(fit, mode, alpha, detail):
    if mode==1:
        from math import log
        groups,test = homogeneity(fit,alpha)
        yield "Bartlett (Y por grupo)"
        for line in chi_rows(test):
            yield line
        yield "Sensible a no normalidad"
        yield ("Evidencia de varianzas", "distintas.") if test["rechaza"] else (
            "Evidencia insuficiente", "de varianzas distintas.")
        if detail:
            counts = I.basis(fit)[0]
            df = fit["n"]-len(groups)
            yield ("H0 varianzas iguales","H1 alguna difiere","Y normales e indep.",
                   "RR Chi2>=crit", "RNR Chi2<crit")
            yield ("d_i=ni-1; D=sum(d_i)", "sp2=sum(d_i*s_i2)/D",
                   "Numerador "+R.q(test["pool"]*df), "D "+str(df), "sp2 "+R.q(test["pool"]))
            log_terms = 0.
            for key,var in zip(groups,test["var"]):
                code = key if len(key)==2 else key[0]
                d = counts[code]-1
                log_terms += d*log(var)
                yield ("%s s2 %s" % (R.name(code),R.q(var)), "d_i "+str(d))
            inv = sum(1/(v-1) for v in counts.values())
            yield ("C=1+(sum(1/d_i)-1/D)", "/[3*(k-1)]", "sum(1/d_i) "+R.q(inv),
                   "k "+str(len(groups)), "Correccion "+R.q(test["factor"]))
            yield ("Chi2=[D*ln(sp2)-S]/C", "S=sum(d_i*ln(s_i2))", "D*ln(sp2) "+R.q(df*log(test["pool"])),
                   "S "+R.q(log_terms), "Chi2 "+R.q(test["stat"]))
    elif mode==2:
        from PC4VAL import jarque_bera
        test = jarque_bera(residuals(fit),alpha)
        yield "JB residuos, aprox."
        for line in chi_rows(test):
            yield line
        if detail:
            yield ("H0: normalidad","H1: no normal","Critico "+R.q(test["crit"]))
            yield ("Chi2 aprox gl=2", "RR JB>=crit", "RNR JB<crit", "Mira Q-Q.", "Muestra chica: cautela")
    elif mode==3:
        import RACHAS
        points = ordered(fit)
        test = RACHAS.test([y for _,y in points],0,2,alpha,1)
        yield ("Rachas por mediana","R "+R.q(test["R"]),R.ptext(test["p"]))
        yield "Sobre e: orientativo"
        yield "R: rechaza H0" if test["p"]<=alpha else "NR: evidencia limitada"
        if detail:
            yield ("H0: signos aleatorios","H1: patron en el orden","RR p<=alfa; RNR resto")
            yield ("Mediana "+R.q(test["corte"]),"N1,N2 %s,%s" % (test["N1"],test["N2"]),
                   "RI %s RS %s" % (test["RI"],test["RS"]))
            yield "Ajuste induce dependencia en e"
            yield ("Signos frente al corte.", "Iguales al corte se omiten.", "R cuenta grupos de", "signos consecutivos.")
    else:
        from TSOUT import shape_report
        for line in shape_report(residuals(fit),detail):
            yield line
        return
    yield ("Alfa "+R.q(alpha),"Confirma el protocolo")


def graph(fit, chosen):
    if chosen==1:
        if fit["design"]!=2:
            raise ValueError("Perfil requiere factorial")
        a = sorted(fit["parts"][0][0])
        b = sorted(fit["parts"][1][0])
        means = fit["cells"][2]
        if len(a)>4:
            page = V.bounded("Panel A (4 niveles)",1,(len(a)+3)//4)-1
            a = a[4*page:4*page+4]
        curves = [("A "+str(i),[(j+1,means[(i,key)]) for j,key in zip(range(len(b)),b)]) for i in a]
        return ("Perfil interaccion",curves,("B "+str(b[0]),"B "+str(b[-1])),True)
    if chosen==2 or chosen==6:
        if chosen==6:
            if fit["design"]!=2:
                raise ValueError("Celdas requiere factorial")
            means = fit["cells"][2]
            label = "Media celda"
        else:
            role = 0
            if len(fit["parts"])>1:
                from DEPOST import select
                names = M.ROLES[fit["design"]]
                role = names.index(select("Factor",names))
            means = fit["parts"][role][2]
            label = "Media "+M.ROLES[fit["design"]][role]
        keys = sorted(means)
        points = ([(i+1,means[k]) for i,k in zip(range(len(keys)),keys)] if chosen==6
                  else [(k,means[k]) for k in keys])
        return (label,[(label,points)],
                (R.name(keys[0]),R.name(keys[-1])),False)
    e = residuals(fit)
    if chosen==3:
        return ("Residuo vs ajustado",[("e",list(zip(fit["fit"],e)))],("Yhat min","Yhat max"),False)
    if chosen==4:
        data = ordered(fit)
        return ("Residuo vs orden",[("e",data)],(str(data[0][0]),str(data[-1][0])),True)
    if chosen==5:
        from KS import qq_normal
        points = qq_normal(e)
        low, high = points[0], points[-1]
        return ("Q-Q orientativo",[("e",points),("Refer.",[low,high])],("Cuantil Z","Cuantil Z"),(False,True))
    fields, rows = fit["data"][3:]
    meta = tuple(fields.index(field)+1 for field in fit["fields"][:2 if fit["design"]==2 else 1])
    keys = [tuple(row[j] for j in meta) for row in rows]
    levels = sorted(set(keys))
    plotted = [(levels.index(key)+1,value) for key,value in zip(keys,e)]
    return ("Residuo por grupo",[("e",plotted)],(str(levels[0]),str(levels[-1])),False)
