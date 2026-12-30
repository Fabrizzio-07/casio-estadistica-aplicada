# Adapters for v7; each returns quick and development views.
import FDATA as D
import FVIEW as V

NAMES = {"reg": "REGRESION v7", "ser": "SERIE CLASICA v7", "exp": "REVISION DISENO"}
KINDS = {"reg": ("REG", "SER"), "ser": ("SER",), "exp": ("EXP",)}


def alpha():
    return V.alpha()


def contrast(result, meaning):
    if result is None:
        return ["F no definida", "Revisar gl y MCE"]
    return [
        "F=%s gl=(%d,%d)" % (V.fmt(result["F"]), result["gl1"], result["gl2"]),
        "Alfa " + V.fmt(result["alpha"]),
        "F crit " + V.fmt(result["crit"]),
        "p " + V.fmt(result["p"]),
        "Rechazar H0" if result["rechaza"] else "No rechazar H0",
        meaning[0 if result["rechaza"] else 1],
    ]


def regression_fit(data):
    import PC4CAL as C
    from TSCORE import compact
    rows = data[4]
    offset = int(data[2] == "SER")
    if offset:
        k = int(data[3][0])
        specs = tuple((i + 1, "x", None) for i in range(k))
        intercept = True
    else:
        _, intercept, specs = data[3]
    y = [row[offset] for row in rows]
    model = compact(C.fit(y, D.reg_columns(rows, specs, offset), intercept))
    return model, specs


def regression_views(data, model, specs, level):
    import PC4CAL as C
    intercept = model["intercept"]
    table, test = C.anova(model, intercept, level)
    quick = [D.tag(data), "R2 " + V.fmt(model["R2"])]
    for j in range(len(model["beta"])):
        quick.append("b%d %s" % (j + (0 if intercept else 1), V.fmt(model["beta"][j])))
    quick.extend(contrast(test, ("Algun coef. aporta", "Evidencia insuficiente")))
    detail = [D.tag(data), "MCO por QR", "Con intercepto" if intercept else "Sin intercepto",
              "SCT centrada" if intercept else "SCT=sum Y^2",
              "H0: pendientes=0" if intercept else "H0: coeficientes=0",
              "H1: algun coef. no cero", "gl error=n-p",
              "n=%d p=%d" % (model["n"], model["p"]),
              "SCReg=SCT-SCE", "CM=SC/gl", "F=CMReg/CME"]
    for j in range(len(specs)):
        source, op, arg = specs[j]
        detail.append("X%d %s %s" % (source, op, "" if arg is None else V.fmt(arg)))
    for name, sc, gl, cm in table:
        detail.append("%s SC %s" % (name, V.fmt(sc)))
        detail.append("gl %d CM %s" % (gl, V.fmt(cm) if cm is not None else "-"))
    if test:
        detail.append("F=%s/%s" % (V.fmt(table[0][3]), V.fmt(table[1][3])))
    detail.extend(("RR: F >= F crit", "RNR: F < F crit",
                   "Revisar independencia, normalidad y varianza comun."))
    return quick, detail + quick[1:]


def regression(data, level):
    model, specs = regression_fit(data)
    return regression_views(data, model, specs, level)


def series(data, level, mult, degree, horizon):
    # Entry retained for the REV01 regression control.
    import TSCORE as S
    import TSREP as R
    series_data = S.Data(data)
    result = S.fit(series_data, series_data.n, S.config(mult, degree=degree))
    if horizon < 1:
        raise ValueError("Horizonte >= 1")
    step = series_data.last + horizon
    point = S.prediction(series_data, result, step)[0]
    return (["Pronostico " + V.fmt(point)],
            R.forecast(series_data, result, (step,), "point", level, True))


def experiment(data):
    names = D.columns(data[2], data[3])
    quick = [D.tag(data), "Revision de captura", "ANOVA pendiente"]
    detail = quick[:] + ["Y y codigos validados"]
    for col in range(1, len(names)):
        levels = {}
        for row in data[4]:
            code = row[col]
            levels[code] = levels.get(code, 0) + 1
        detail.append(names[col])
        for code in sorted(levels):
            detail.append("%s: n=%s" % (code, levels[code]))
    return quick, detail


def compute(proc, data):
    if proc == "reg":
        level = alpha()
        model, specs = regression_fit(data)
        return {"id": data[:2], "escala": "Y", "model": model, "specs": specs, "alpha": level}
    if proc == "exp":
        return {"id": data[:2]}
    raise ValueError("Procedimiento pendiente")


def report(proc, data, stored, detail):
    views = (regression_views(data, stored["model"], stored["specs"], stored["alpha"])
             if proc == "reg" else experiment(data))
    return views[int(detail)]
