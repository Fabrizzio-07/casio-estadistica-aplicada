# Series estimates; linear algebra and distributions from audited PC4.
import math
import PC4CAL as C
import TCAL

MODEL_KEYS = ("n", "p", "k", "gl", "intercept", "SSE", "MSE", "SST", "SSTc",
              "YtY", "SSR", "R2", "R2aj", "beta", "inv", "resid", "fitted")


class Data:
    def __init__(self, data, meta=None):
        self.data = data
        self.rows = data[4]
        self.native = data[2] == "SER"
        self.meta = data[3] if self.native else meta
        self.p = int(self.meta[1])
        self.first = self.rows[0][0] if self.native else 0
        self.n = len(self.rows)
        self.last = self.first + self.n - 1
        if self.native and any(self.rows[i][0] != self.first + i for i in range(self.n)):
            raise ValueError("Serie exige pasos seguidos")

    def y(self, i):
        return self.rows[i][int(self.native)]

    def date(self, step):
        return TCAL.label(self.meta, step)


def compact(model):
    return {key: model[key] for key in MODEL_KEYS}


def moving(y, p):
    simple = [sum(y[i:i + p]) / p for i in range(len(y) - p + 1)]
    centered = [None] * len(y)
    for i in range(len(simple) - int(p % 2 == 0)):
        centered[i + p // 2] = simple[i] if p % 2 else (simple[i] + simple[i + 1]) / 2
    return simple, centered


def summary(values, median):
    if not median:
        return sum(values) / len(values)
    ordered = sorted(values)
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def indices(data, n, mult, median=False, omit=()):
    if data.p < 2:
        raise ValueError("Serie anual sin IE subanual")
    if n < 2 * data.p:
        raise ValueError("Se requieren dos ciclos")
    y = [data.y(i) for i in range(n)]
    if mult and min(y) <= 0:
        raise ValueError("Multiplicativo: Y > 0")
    simple, centered = moving(y, data.p)
    groups = [[] for i in range(data.p)]
    ratios = [None] * n
    for i in range(n):
        m = centered[i]
        if m is not None:
            ratios[i] = y[i] / m if mult else y[i] - m
            if data.first + i not in omit:
                groups[TCAL.phase(data.meta, data.first + i)].append(ratios[i])
    if any(not group for group in groups):
        raise ValueError("Fase sin valores para IE")
    raw = [summary(group, median) for group in groups]
    mean = sum(raw) / data.p
    season = [value / mean if mult else value - mean for value in raw]
    adjusted = []
    for i in range(n):
        effect = season[TCAL.phase(data.meta, data.first + i)]
        adjusted.append(y[i] / effect if mult else y[i] - effect)
    return {"simple": simple, "mm": centered, "ratio": ratios, "raw": raw,
            "E": season, "count": [len(group) for group in groups], "des": adjusted}


def config(mult=False, median=False, omit=(), kind="polinomio", degree=1, coding=1, raw=False,
           scale="auto", intercept=True):
    return (mult, median, tuple(omit), kind, degree, coding, raw, scale, intercept)


def log_scale(kind, scale):
    if scale not in ("auto","y","log") or scale=="y" and kind!="polinomio":
        raise ValueError("Exponencial/potencial requiere log Y")
    return scale=="log" or kind!="polinomio"


def fit(data, n, settings, estimated=None):
    if len(settings)==7:
        settings = tuple(settings)+("auto",True)
    mult, median, omit, kind, degree, coding, raw, scale, intercept = settings
    if not 2 <= n <= data.n:
        raise ValueError("Tamano de ajuste invalido")
    if kind != "polinomio" and degree != 1:
        raise ValueError("El modelo usa una X")
    if raw:
        estimated = None
    elif estimated is None:
        estimated = indices(data, n, mult, median, omit)
    y = [data.y(i) for i in range(n)] if raw else estimated["des"]
    log_y = log_scale(kind,scale)
    if log_y and min(y) <= 0:
        raise ValueError("Log de respuesta requiere valor > 0")
    origin, factor = TCAL.axis(data.first, n, coding)
    t = [(data.first + i - origin) * factor for i in range(n)]
    x = C.trend_columns(t, degree, kind)
    model = compact(C.fit([math.log(v) for v in y] if log_y else y, x, intercept))
    return {"id": data.data[:2], "idx": estimated, "model": model, "cfg": settings,
            "axis": (origin, factor), "log": log_y, "last": data.first + n - 1}


def t_at(fit, step):
    origin, factor = fit["axis"]
    return (step - origin) * factor


def vector(fit, step):
    t = t_at(fit, step)
    return [1.] * int(fit["model"]["intercept"]) + [column[0] for column in C.trend_columns([t], fit["cfg"][4], fit["cfg"][3])]


def original(data, fit, step, value):
    if fit["log"]:
        value = math.exp(value)
    if fit["idx"] is None:
        return value
    effect = fit["idx"]["E"][TCAL.phase(data.meta, step)]
    if fit["cfg"][0]:
        return value * effect
    return value + effect


def critical(model, mode, alpha):
    if mode == "point" or model["MSE"] <= 0:
        return None
    C.probability(alpha)
    if 1 - alpha/2 >= 1:
        raise ValueError("Alfa fuera de precision")
    from PROB import t_inv
    return t_inv(1-alpha/2, model["gl"])


def limits(model, w, alpha, mode, t):
    if t is None:
        return C.interval(model, w, alpha, mode == "ip")
    h = C.dot(w, C.matvec(model["inv"], w))
    if h < 0:
        raise ValueError("Leverage invalido")
    center = C.dot(model["beta"], w)
    ee = math.sqrt(model["MSE"] * (h + int(mode == "ip")))
    return {"centro": center, "h": h, "EE": ee, "t crit": t, "gl": model["gl"],
            "MSE": model["MSE"], "inf": center - t*ee, "sup": center + t*ee}


def prediction(data, fit, step, mode="point", alpha=.05, t=None):
    model = fit["model"]
    w = vector(fit, step)
    center = original(data, fit, step, C.dot(model["beta"], w))
    if fit["idx"] is not None and fit["cfg"][0] and center <= 0:
        raise ValueError("T no positiva")
    if mode == "point":
        return center, None, None, None
    if model["MSE"] <= 0:
        return center, None, None, None
    interval = limits(model, w, alpha, mode, t)
    lo = original(data, fit, step, interval["inf"])
    hi = original(data, fit, step, interval["sup"])
    return center, lo, hi, interval


def components(data, fit, i):
    idx = fit["idx"]
    if idx is None:
        raise ValueError("Elige descomposicion")
    t = fit["model"]["fitted"][i]
    t = math.exp(t) if fit["log"] else t
    m, des = idx["mm"][i], idx["des"][i]
    phase = TCAL.phase(data.meta, data.first + i)
    e = idx["E"][phase]
    if fit["cfg"][0]:
        relative = des / t if t > 0 else None
        if m is None or t <= 0:
            return t, e, None, None, relative, None
        c, irr = m / t, des / m
        return t, e, c, irr, relative, t * e * c * irr
    if m is None:
        return t, e, None, None, des - t, None
    c, irr = m - t, des - m
    return t, e, c, irr, des - t, t + e + c + irr


def nested(reduced, full, alpha):
    if reduced["n"]!=full["n"] or reduced["intercept"]!=full["intercept"] or reduced["p"]>=full["p"]:
        raise ValueError("Modelos no anidados")
    if reduced["SSE"] + 1e-10 * max(1e-30, reduced["SSE"], full["SSE"]) < full["SSE"]:
        raise ValueError("Modelos no comparables")
    if full["MSE"] <= 0:
        return None
    return C.partial(max(reduced["SSE"], full["SSE"]), full["SSE"],
                     full["n"], reduced["p"], full["p"], alpha)


def compare_curvature(data, fit_result, alpha):
    cfg = fit_result["cfg"]
    if cfg[3] != "polinomio":
        raise ValueError("Elige familia polinomica")
    n = fit_result["model"]["n"]
    items = list(cfg)
    items[4] = 1
    line = fit_result if cfg[4] == 1 else fit(data, n, tuple(items), fit_result["idx"])
    items[4] = 2
    quad = fit_result if cfg[4] == 2 else fit(data, n, tuple(items), fit_result["idx"])
    return nested(line["model"], quad["model"], alpha)
