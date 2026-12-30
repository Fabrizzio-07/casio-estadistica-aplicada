import PC4CAL as C
import TSCORE as S
import TCAL


def moments(values):
    if len(values) < 2 or any(x is None for x in values):
        return None,None,None
    mean = sum(values) / len(values)
    sd = (sum((x - mean)**2 for x in values) / (len(values) - 1))**.5
    if abs(mean) <= max(sd, max(abs(x) for x in values), 1e-90) * 1e-10:
        return mean,sd,None
    return mean,sd,sd / abs(mean)


def cv(values):
    return moments(values)[2]


def scheme(data):
    y = [data.y(i) for i in range(data.n)]
    pairs = [(y[i] - y[i - data.p], y[i] / y[i - data.p] if y[i - data.p] else None)
             for i in range(data.p, data.n)]
    try:
        acf = C.periodicity(y)
    except ValueError:
        acf = []
    return pairs, cv([x[0] for x in pairs]), cv([x[1] for x in pairs]), acf, min(y) > 0


def groups(data):
    out = [[] for j in range(data.p)]
    for i in range(data.n):
        out[TCAL.phase(data.meta, data.first + i)].append(data.y(i))
    if any(not group for group in out):
        raise ValueError("Faltan fases observadas")
    return out


def dummy_row(data, step, origin):
    phase = TCAL.phase(data.meta, step)
    return [step - origin] + [int(phase == j) for j in range(1, data.p)]


def season(data, method, alpha):
    samples = groups(data)
    n, p = data.n, data.p
    sizes = [len(g) for g in samples]
    if method == "kw":
        import KRUSKAL
        return sizes, KRUSKAL.test(samples, alpha), None
    if method == "anova":
        if n <= p:
            raise ValueError("Sin gl residual")
        average = sum(sum(g) for g in samples) / n
        means = [sum(g) / len(g) for g in samples]
        ssr = sum(sizes[j] * (means[j] - average)**2 for j in range(p))
        sse = sum(sum((v - means[j])**2 for v in samples[j]) for j in range(p))
        result = C.ftest((ssr / (p - 1)) / (sse / (n - p)), p - 1, n - p, alpha) if sse > 0 else None
        return sizes, result, [("SSR", ssr), ("SSE", sse), ("SST", ssr + sse),
                                ("MSE", sse / (n - p))]
    if p > 4:
        raise ValueError("Dummy: p<=4; usa ANOVA/KW con cautela")
    y = [data.y(i) for i in range(n)]
    x = [dummy_row(data, data.first + i, data.first) for i in range(n)]
    reduced = C.fit(y, [[row[0] for row in x]])
    full = C.fit(y, [[row[j] for row in x] for j in range(p)])
    return sizes, S.nested(reduced, full, alpha), [
        ("SSE reducida", reduced["SSE"]), ("SSE completa", full["SSE"]),
        ("SST", full["SST"]), ("MSE completa", full["MSE"]), ("Fase ref", 1)]


def diagnostics(data, fitted, alpha):
    import math
    import PC4VAL
    import RACHAS
    model = fitted["model"]
    e = model["resid"]
    energy = sum(x*x for x in e)
    if energy <= 0 or model["MSE"] <= 0:
        raise ValueError("Residuos nulos")
    r1 = sum(e[i]*e[i-1] for i in range(1, len(e))) / energy
    dw = sum((e[i]-e[i-1])**2 for i in range(1, len(e))) / energy
    jb = PC4VAL.jarque_bera(e, alpha) if len(e) >= 4 else None
    try:
        runs = RACHAS.test(e, 0, 2, alpha, 1)
    except ValueError:
        runs = None
    fitted_values = model["fitted"]
    mean = sum(fitted_values) / len(e)
    var_fit = sum((x-mean)**2 for x in fitted_values)
    abs_e = [abs(x) for x in e]
    mean_e = sum(abs_e) / len(e)
    var_e = sum((x-mean_e)**2 for x in abs_e)
    spread = (sum((fitted_values[i]-mean)*(abs_e[i]-mean_e) for i in range(len(e))) /
              math.sqrt(var_fit * var_e)) if var_fit and var_e else None
    try:
        design = fitted.get("X")
        if design is None:
            design = [S.vector(fitted, data.first+i) for i in range(len(e))]
        aux_input = {"n": model["n"], "p": model["p"], "intercept": model["intercept"], "resid": e,"X":design}
        koenker = PC4VAL.heteroscedasticity(aux_input, alpha)
        koenker.pop("aux")
    except (ValueError, ZeroDivisionError):
        koenker = None
    return r1, dw, jb, runs, spread, koenker


def annual(data, use_total, values=None):
    unit = data.meta[4]
    if unit == "paso":
        raise ValueError("Se necesita calendario")
    groups = {}
    per_year = 12 // TCAL.MONTHS[unit]
    for i in range(data.n):
        year = TCAL.month_at(data.meta, data.first+i) // 12 + 1
        groups.setdefault(year, []).append(data.y(i) if values is None else values[i])
    return [(year, sum(groups[year]) if use_total else sum(groups[year])/per_year)
            for year in sorted(groups) if len(groups[year]) == per_year]


def annual_report(data, cfg, alpha):
    import FVIEW as V
    from TSREP import inference, pairs
    mode = V.bounded("1 Promedio 2 Total", 1, 2)
    source = V.bounded("1 Y original 2 Y*", 1, 2)
    values = S.indices(data, data.n, *cfg[:3])["des"] if source == 2 else None
    rows = annual(data, mode == 2, values)
    year = V.bounded("Origen anio", 1, 9999)
    month = V.bounded("Origen mes", 1, 12, 1)
    anchor = V.bounded("Mes ancla de cada Y", 1, 12, 6)
    steps = V.bounded("1 Anios 2 Sem 3 Trim 4 Mes", 1, 4)
    step_months = (12, 6, 3, 1)[steps-1]
    degree = V.bounded("1 Recta 2 Parabola", 1, 2)
    t = [((a-year)*12 + anchor-month)/step_months for a,_ in rows]
    model = C.fit([v for _,v in rows], C.trend_columns(t, degree, "polinomio"))
    _, test = C.anova(model, True, alpha)
    return (["Anual: " + ("total" if mode == 2 else "promedio"), "Solo anios completos",
             "t en pasos de %d meses" % step_months, "Ancla mensual declarada",
             "Pronostico subanual requiere modelo"] + pairs(rows)
            + pairs([("beta%d" % j, model["beta"][j]) for j in range(len(model["beta"]))])
            + inference(test, alpha))
