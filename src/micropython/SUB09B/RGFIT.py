import math
import FDATA as D


def defaults(data):
    k = data[3][0]
    if data[2]=="REG":
        intercept, specs = data[3][1:]
    else:
        intercept = True
        specs = tuple((j+1,"x",None) for j in range(k))
    return intercept,specs,False


def yx(data, config):
    intercept,specs,log_y = config
    offset = int(data[2]=="SER")
    _,_,specs = D.check_reg((data[3][0],intercept,specs))
    y = [row[offset] for row in data[4]]
    if log_y:
        if min(y)<=0:
            raise ValueError("Ln(Y) requiere Y > 0")
        y = [math.log(value) for value in y]
    return y,D.reg_columns(data[4],specs,offset)


def fit(session, data, config):
    import REG7CAL as C
    key = ("reg04",config)
    model = session.result(key,data)
    if model is None:
        y,columns = yx(data,config)
        if any(min(col)==max(col) for col in columns):
            raise ValueError("Regresor constante")
        if len(columns)<=4:
            import PC4CAL
            model = PC4CAL.fit(y,columns,config[0])
        else:
            model = C.fit(y,columns,config[0],7)
        for name in ("X","Y","XtX","XtY","cov"):
            del model[name]
        session.remember(key,data,model)
    return model


def rows_model(model, data, config):
    if data is None:
        raise ValueError("Se requieren filas X e Y")
    y,columns = yx(data,config)
    full = model.copy()
    full["Y"] = y
    full["X"] = [[1.] * int(config[0])+[col[i] for col in columns] for i in range(len(y))]
    return full


def covariance(model):
    if "cov" in model:
        return model["cov"]
    if not model.get("inv") or model["MSE"]<=0:
        raise ValueError("Covarianza no disponible")
    return [[model["MSE"]*v for v in row] for row in model["inv"]]


def recipe(spec):
    source,op,arg = spec
    x = "X%d" % source
    if op == "x":
        return x
    if op == "pot":
        return x+"^"+str(arg)
    if op == "mul":
        return x+"*X%d" % arg
    if op == "dummy":
        return "I("+x+"=%g)" % arg
    return op+"("+x+")"


def parameter(model, index):
    return "b%d" % (index+1-int(model["intercept"]))


def reduced(session, data, config, model, keep, alpha):
    from PC4CAL import partial
    intercept,specs,log_y = config
    if data is None or len(keep)>=len(specs) or len(set(keep))!=len(keep):
        raise ValueError("Elige un subconjunto propio")
    reduced_specs = tuple(specs[i] for i in keep)
    if not intercept and not keep:
        sse = model["YtY"]
    else:
        sse = fit(session,data,(intercept,reduced_specs,log_y))["SSE"]
    p = len(keep)+int(intercept)
    if sse<model["SSE"] and model["SSE"]-sse<=1e-10*max(model["SSE"],model["SST"],1e-30):
        sse = model["SSE"]
    return partial(sse,model["SSE"],model["n"],p,model["p"],alpha)


def prediction_vector(config, values):
    intercept,specs,_ = config
    derived = D.reg_columns([(0.,)+tuple(values)],specs)
    return [1.] * int(intercept)+[col[0] for col in derived]


def sums(n,p,intercept,sst,sse):
    # In a centered ANOVA only the corrected total was supplied.
    from PC4CAL import metrics
    out = metrics(n,p-int(intercept),intercept,sse,sst,sst if intercept else None)
    if intercept:
        out["YtY"] = None
    return out
