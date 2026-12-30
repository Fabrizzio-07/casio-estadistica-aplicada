import math
import FVIEW as V
import TCAL
import TSCORE as S
import PC4CAL as C


def default():
    return S.config(raw=True,coding=3),1,()


def settings(menu):
    from TSXUI import calendar_axis
    data = menu.data
    if data.p<2:
        raise ValueError("Anual sin fases subanuales")
    ref = V.bounded("Fase referencia",1,data.p,1)
    intercept = V.bounded("1 Con b0 2 Sin b0",1,2,1)==1
    kind = ("polinomio","exponencial","potencia")[V.bounded("1 Poli 2 Exp 3 Pot",1,3,1)-1]
    degree = V.bounded("Grado tendencia",1,4,1) if kind=="polinomio" else 1
    scale = ("auto","y","log")[V.bounded("1 Auto 2 Y 3 Log",1,3,1)-1]
    coding = calendar_axis(data)
    raw = V.ask("X extra: ej 12 o EXE: ").lower() if data.meta[0] else ""
    if raw=="x":
        raise V.Cancel()
    if any(v not in "1234"[:data.meta[0]] for v in raw) or len(raw)!=len(set(raw)):
        raise ValueError("Columnas X distintas")
    return S.config(raw=True,kind=kind,degree=degree,coding=coding,scale=scale,intercept=intercept),ref,tuple(int(v) for v in raw)


def fit(data, options):
    from TSOUT import terms
    cfg,ref,extra = options
    kind,degree,coding = cfg[3:6]
    intercept = cfg[8]
    logged = S.log_scale(kind,cfg[7])
    p = data.p
    if not 1<=ref<=p or p<2 or degree+p-1+len(extra)>4:
        raise ValueError("Dummy: hasta 4 X totales")
    origin,factor = TCAL.axis(data.first,data.n,coding)
    steps = list(range(data.first,data.last+1))
    t = [(step-origin)*factor for step in steps]
    cols = C.trend_columns(t,degree,kind)
    cols += [[row[j+int(data.native)] for row in data.rows] for j in extra]
    y = [data.y(i) for i in range(data.n)]
    if logged:
        if min(y)<=0:
            raise ValueError("Log Y requiere Y>0")
        y = [math.log(v) for v in y]
    phases = [TCAL.phase(data.meta,step)+1 for step in steps]
    if len(set(phases))!=p:
        raise ValueError("Faltan fases")
    levels = [j for j in range(1,p+1) if j!=ref]
    extra_cols = [[float(v==j) for v in phases] for j in levels]
    reduced = S.compact(C.fit(y,cols,intercept))
    complete = C.fit(y,cols+extra_cols,intercept)
    labels = terms(kind,degree,intercept)+["X%d"%j for j in extra]
    return {"model":S.compact(complete), "small":reduced, "X":complete["X"], "Y":complete["Y"],
            "axis":(origin,factor),"labels":labels,"dummies":["D%d"%j for j in levels],"logged":logged,
            "options":options,"kind":"dummy"}


def anova_model(data):
    from TSSTAT import groups
    samples = groups(data)
    means = [sum(g)/len(g) for g in samples]
    phases = [TCAL.phase(data.meta,data.first+i) for i in range(data.n)]
    yhat = [means[j] for j in phases]
    e = [data.y(i)-yhat[i] for i in range(data.n)]
    gl = data.n-data.p
    if gl<=0:
        raise ValueError("ANOVA sin gl residual")
    return {"kind":"anova","model":{"n":data.n,"p":data.p,"intercept":True, "MSE":sum(v*v for v in e)/gl,
                                    "resid":e,"fitted":yhat},
            "X":[[1.]+[int(phase==i) for i in range(1,data.p)] for phase in phases]}


def report(fitted,alpha,detail):
    from TSOUT import equation, num
    from TSREP import inference
    big,small = fitted["model"],fitted["small"]
    test = S.nested(small,big,alpha)
    title = "ln(Y)" if fitted["logged"] else "Y"
    _,ref,_ = fitted["options"]
    rows = ["F parcial estacional","Escala "+title,"Fase ref %d"%ref,
            "Con b0" if big["intercept"] else "Sin b0; base fija",
            "SSE reducida "+num(small["SSE"]),"SSE completa "+num(big["SSE"])]
    rows += inference(test,alpha)
    if test:
        rows += ["Las fases aportan al ajuste" if test["rechaza"] else "Evidencia insuficiente por fase",
                 "Dadas la tendencia y las X"]
    if detail:
        origin,factor = fitted["axis"]
        rows += ["t=(paso-"+num(origin)+")*"+num(factor),"H0: todos los D=0","H1: algun efecto D",
                 "Supuestos MCO clasico", "F=((SSEr-SSEc)/q)/MSEc", "MSEc "+num(big["MSE"]),
                 "glm r/c %d/%d"%(small["gl"],big["gl"]), "Reducido"]
        rows += list(equation(small["beta"],fitted["labels"],title+"hat"))
        rows += ["Completo"]+list(equation(big["beta"],fitted["labels"]+fitted["dummies"],title+"hat"))
        if test:
            rows += ["q "+num(test["gl1"]), "SSEr-SSEc "+num(small["SSE"]-big["SSE"]),
                     "CM extra "+num((small["SSE"]-big["SSE"])/test["gl1"])]
        rows += ["D: diferencia respecto a base, dadas t y X.",
                 "Con log, exp(gamma) es razon en escala original.",
                 "Revisa independencia temporal. KW no la corrige."]
    return rows


def diagnostic_model(menu):
    options = menu.seas_options or default()
    key = ("est-dummy",options)
    fitted = menu.session.result(key,menu.data.data)
    if fitted is None:
        fitted = fit(menu.data,options)
        menu.session.remember(key,menu.data.data,fitted)
    menu.seas_active = fitted
    return fitted


def graphic(menu, qq):
    fitted = menu.seas_active
    if fitted is None:
        raise ValueError("Ajusta ANOVA o dummy primero")
    errors = fitted["model"]["resid"]
    if qq:
        from KS import qq_normal
        points = qq_normal(errors)
        curves = [("Ref.",[points[0],points[-1]]),("Residuo",points)]
        labels = V.fmt(points[0][0]),V.fmt(points[-1][0])
        return "QQ "+fitted["kind"],curves,labels,None,(True,False),None,("Cuantil normal","Residuo",False,(0,2))
    data = menu.data
    points = [(data.first+i,e) for i,e in zip(range(len(errors)),errors)]
    return "Residuos "+fitted["kind"],[("Residuo",points)],(data.date(data.first),data.date(data.last)),None,False,None,("Tiempo","Residuo",True,(2,))
