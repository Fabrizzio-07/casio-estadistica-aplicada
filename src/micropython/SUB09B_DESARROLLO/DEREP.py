import DECAL as M
import FVIEW as V

DIGITS = 4


def q(n):
    if n is None:
        return "ND"
    if n == 0:
        return "0"
    if abs(n) < 10**(-DIGITS) or abs(n)>=1e6:
        return ("%.3e" % n)
    return (("%."+str(DIGITS)+"f") % n).rstrip("0").rstrip(".")


def ptext(p, alpha=None):
    if p==0:
        return "p bajo resol."
    label = q(p)
    if alpha is not None and float(label)==alpha and p!=alpha:
        label = "%.7g" % p
    return "p "+label


def name(index):
    if type(index)==tuple:
        return "%s/%s" % index
    return str(index)


def tests(fit, alpha, detail, jumps=False):
    import DESOL as S
    design = fit["design"]
    n, df, mse = fit["n"],fit["gl"],fit["MSE"]
    yield "N %d  gl E %d" % (n,df)
    if design==2:
        yield "Lee primero AB"
    terms = fit["terms"]
    if design==2:
        terms = terms[-1:]+terms[:-1]
    rows = [(label,ss,gl,M.f_row(ss,gl,fit,alpha)) for label,ss,gl in terms]
    if detail:
        if jumps:
            yield ("Saltos en Desarrollo", "1 Modelo 2 Formulas", "3 ANOVA  4 Decision", "5 Resumen")
            yield 1
        for row in S.model(fit):
            yield row
        for label,_,_,_ in rows:
            yield (label,)+S.SOURCES[label][1:]
        if jumps:
            yield 2
        for row in S.sums(fit,q):
            yield row
        if jumps:
            yield 3
    for label,ss,gl,f in rows:
        lines = [label+" F "+q(f["F"] if f else None)]
        if f:
            lines.append("gl %d,%d"%(gl,df))
            lines.append(ptext(f["p"],alpha)+" "+("R" if f["rechaza"] else "NR"))
            lines.append("Fcrit "+q(f["crit"]))
        yield tuple(lines)
        if detail:
            yield (label+" SC "+q(ss), "gl "+str(gl), "CM "+q(ss/gl))
        if f and not detail:
            yield S.outcome(label,f["rechaza"])
    yield ("SSE "+q(fit["SSE"]), "MSE "+q(mse), "SST "+q(fit["SST"]))
    if mse is None or mse==0:
        yield "F/IC ND sin MSE > 0"
    else:
        yield "Alfa "+q(alpha)
        yield "R rechaza; NR no"
    if design==2:
        yield "AB: cambio del efecto"
    if fit["data"] is None:
        yield "Resumen sin residuos"
    if detail:
        yield ("Error SC "+q(fit["SSE"]), "gl Error "+str(df), "MSE=SSE/gl error", "MSE "+q(mse))
        yield "gl Total "+str(n-1)
        if jumps:
            yield 4
        for label,ss,gl,f in rows:
            if f:
                yield label
                for row in S.test_detail(f,ss,gl,mse,alpha,q):
                    yield row
                yield S.outcome(label,f["rechaza"])
        if design==2:
            yield ("A y B: efectos medios", "Si AB importa, compara", "un factor a B o A fijo.")
        elif design==0:
            yield "F global no indica pares."
        if jumps:
            yield 5
        yield ("Para el examen", "Diseno y unidad", "Modelo, H0 y supuestos", "SC, gl, CM, F y p", "Conclusion por fuente")
        for role,part in zip(M.ROLES[design],fit["parts"]):
            for line in group_rows(role,part,fit["mu"]):
                yield line
        if design==2:
            for line in group_rows("Celda",fit["cells"],fit["mu"]):
                yield line
            for (i,j),value in sorted(fit["cells"][2].items()):
                effect = value-fit["parts"][0][2][i]-fit["parts"][1][2][j]+fit["mu"]
                yield "AB %s %s" % (name((i,j)),q(effect))
        if fit["fit"] is not None:
            yield "Fila: Yhat y residuo"
            for i,value in zip(range(n),fit["fit"]):
                yield "%d %s %s" % (i+1,q(value),q(fit["e"][i]))


def group_rows(role, part, mean):
    yield role+" medias / totales"
    counts, totals, averages = part
    for key in sorted(counts):
        lines = ("%s n %d" % (name(key),counts[key]),
               "Ybar "+q(averages[key]),"Total "+q(totals[key]),
               "Efecto "+q(averages[key]-mean))
        yield lines if role!="Celda" else lines[:-1]+("Celda-mu "+q(averages[key]-mean),)


def interval(label, result, alpha, detail, test=True, info=None):
    estimate, ee, t, p, adjusted, crit, low, high, gl = result
    bounds = "["+q(low)+", "+q(high)+"]"
    values = (bounds,) if len(bounds)<=V.WIDTH else ("Inf "+q(low),"Sup "+q(high))
    yield (label, "Est "+q(estimate))+values
    if test:
        yield ptext(adjusted,alpha)+(" R" if adjusted<=alpha else " NR")
    if detail:
        if info:
            fit,w,role,m,prediction = info
            from DEINF import basis
            counts, _, means = basis(fit,role)
            yield ("Predice una nueva Y" if prediction else "Parametro poblacional",
                   "Estimado=sum(w*media)", "h=sum(w^2/ni)")
            for key,value in sorted(w.items()):
                if value:
                    yield ("Peso %s %s" % (name(key),q(value)), "ni "+str(counts[key]),
                           "Media "+q(means[key]), "w*media "+q(value*means[key]))
            h = sum(value**2/counts[key] for key,value in w.items())
            yield ("EE=sqrt(MSE*(1+h))" if prediction else "EE=sqrt(MSE*h)",
                   "MSE "+q(fit["MSE"]), "h "+q(h), "EE "+q(ee))
            if m>1:
                yield ("Familia m "+str(m), "Alfa familia "+q(alpha), "Alfa por IC "+q(alpha/m),
                       "t usa alfa/(2*m)", "p aj=min(1,m*p)")
            yield ("Nivel "+q(100*(1-alpha))+"%",
                   ("Nivel de familia" if m>1 else "Nivel nominal"), "gl "+str(gl), "tcrit "+q(crit))
        else:
            yield ("EE "+q(ee),"gl "+str(gl),"tcrit "+q(crit))
        yield ("Est +/- tcrit*EE", "Centro "+q(estimate), "Margen "+q(crit*ee))+values
        if test:
            yield ("H0: estimando=0","H1: distinto de 0","t "+q(t),ptext(p)+" crudo")
            yield "RR bilateral; RNR resto"
            yield ("Cero fuera del IC." if low>0 or high<0 else "Cero dentro del IC.",
                   "Se rechaza H0." if adjusted<=alpha else "No se rechaza H0.")
        elif info and info[-1]:
            yield "IP cubre un valor nuevo."
        else:
            yield "IC estima un parametro."
