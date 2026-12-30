import PC4CAL as C
import FDATA
import TSCORE as S
import TCAL


def regression_spec(data):
    if data.native:
        return True, tuple((i + 1, "x", None) for i in range(int(data.meta[0])))
    _, intercept, spec = data.data[3]
    return intercept, spec


def rlm(data, n):
    intercept, spec = regression_spec(data)
    if not spec:
        raise ValueError("Regresion requiere X")
    x = FDATA.reg_columns(data.rows[:n], spec, int(data.native))
    model = S.compact(C.fit([data.y(i) for i in range(n)], x, intercept))
    return model, spec


def rlm_vector(model, spec, raw_x):
    cols = FDATA.reg_columns([(0.,) + tuple(raw_x)], spec)
    return ([1.] if model["intercept"] else []) + [col[0] for col in cols]


def point(model, w, mode, alpha, critical=None):
    center = C.dot(model["beta"], w)
    if mode == "point" or model["MSE"] <= 0:
        return center, None, None, None
    iv = S.limits(model, w, alpha, mode, critical)
    return center, iv["inf"], iv["sup"], iv


def future_reg(data, cached, raw_x, mode, alpha):
    if len(raw_x) != int(data.meta[0]):
        raise ValueError("Faltan X futuras")
    model, spec = cached
    return point(model, rlm_vector(model, spec, raw_x), mode, alpha)


def dummy_fit(data, n, phases=(), include_x=False):
    if not phases:
        if data.p > 4:
            raise ValueError("Dummy completo limitado a 4 fases")
        phases = tuple(range(2, data.p+1))
    spec = regression_spec(data)[1] if include_x else ()
    if include_x and not spec:
        raise ValueError("RLM con dummy requiere X")
    if len(set(phases)) != len(phases) or any(not 1 <= j <= data.p for j in phases):
        raise ValueError("Fases dummy invalidas")
    if len(phases)+len(spec)+int(not include_x) > 4 or len(phases) >= data.p:
        raise ValueError("Usa hasta 4 X total y deja fase base")
    columns = FDATA.reg_columns(data.rows[:n], spec, int(data.native))
    if not include_x:
        columns = [list(range(n))]
    for phase in phases:
        columns.append([int(TCAL.phase(data.meta,data.first+i)+1 == phase) for i in range(n)])
    return S.compact(C.fit([data.y(i) for i in range(n)], columns)), spec, phases, include_x


def dummy_vector(data, fitted, step, raw_x=()):
    model, specs, phases, include_x = fitted
    w = rlm_vector(model, specs, raw_x) if include_x else [1., step-data.first]
    phase = TCAL.phase(data.meta, step)+1
    return w + [int(phase == j) for j in phases]


def metrics(rows, positive_scale=False):
    n = len(rows)
    errors = [row[1] - row[2] for row in rows]
    mse = sum(e*e for e in errors) / n
    intervals = [row for row in rows if row[3] is not None and row[4] is not None]
    hits = sum(row[3] <= row[1] <= row[4] for row in intervals)
    mape = (100 * sum(abs(errors[i] / rows[i][1]) for i in range(n)) / n
            if positive_scale and all(row[1] > 0 for row in rows) else None)
    return {"MAE": sum(abs(e) for e in errors)/n, "MSE": mse, "RMSE": mse**.5,
            "Sesgo Y-Yhat": sum(errors)/n, "hits": hits, "covered": len(intervals), "MAPE": mape}


KINDS = (("Clasica", "clasica"), ("RLM", "rlm"), ("Dummy", "dummy"),
         ("Otra tendencia", "alternativa"))


def validate(data, n, test, cfg, alpha, positive_scale=False, dummy=((),False), candidates=None):
    if not 2 <= n < data.n or not 1 <= test <= data.n - n:
        raise ValueError("Corte train/test invalido")
    # All candidates train on the same prefix. Failures remain visible.
    def predict(kind):
        if kind == "rlm":
            model, spec = rlm(data, n)
            critical = S.critical(model, "ip", alpha)
            def evaluate(i):
                raw_x = data.rows[i][1 + int(data.native):]
                return point(model, rlm_vector(model, spec, raw_x), "ip", alpha, critical)
            return model["beta"], evaluate
        if kind == "dummy":
            fitted = dummy_fit(data,n,*dummy)
            model = fitted[0]
            critical = S.critical(model, "ip", alpha)
            def evaluate(i):
                w = dummy_vector(data,fitted,data.first+i,data.rows[i][1+int(data.native):])
                return point(model, w, "ip", alpha, critical)
            return model["beta"], evaluate
        settings = list(cfg)
        if kind == "alternativa":
            settings[3], settings[4] = "polinomio", 2 if (cfg[3] == "polinomio" and cfg[4] == 1) else 1
        if any(step >= data.first + n for step in settings[2]):
            raise ValueError("Omisiones fuera de train")
        fit = S.fit(data, n, tuple(settings))
        critical = S.critical(fit["model"], "ip", alpha)
        def evaluate(i):
            return S.prediction(data, fit, data.first + i, "ip", alpha, critical)
        return fit["model"]["beta"], evaluate

    result = {}
    for name,key in KINDS:
        if candidates is not None and name not in candidates:
            continue
        try:
            beta, evaluate = predict(key)
            evaluated = []
            for i in range(n, n + test):
                center, low, high, _ = evaluate(i)
                evaluated.append((data.first + i, data.y(i), center, low, high))
            result[name] = (metrics(evaluated, positive_scale), evaluated, beta)
        except (ValueError, OverflowError, ZeroDivisionError) as error:
            result[name] = str(error)
    return result
