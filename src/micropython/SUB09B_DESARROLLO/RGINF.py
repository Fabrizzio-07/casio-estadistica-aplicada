import math
import PC4CAL as C
import FVIEW as V
import RGFIT as M
import RGREP as R


def coefficient(model):
    start = 1-int(model["intercept"])
    return V.bounded("Beta %d..%d" % (start,start+model["p"]-1),start,start+model["p"]-1)-start


def weights(model,prefix):
    return [V.number(prefix+" "+M.parameter(model,j),default=0) for j in range(model["p"])]


def tail():
    return (0,-1,1)[V.bounded("1 Bilat 2 Izq 3 Der",1,3,1)-1]


def unit(p,index):
    return [float(i==index) for i in range(p)]


def hypothesis_request(model,individual):
    p = model["p"]
    if individual:
        return ([unit(p,coefficient(model))],[V.number("Valor de H0",default=0)],tail())
    key = V.menu("HIPOTESIS R*beta=m",("1 Matriz R y m","2 Igualdad de 2 beta","3 Covarianza beta","0 Volver"))
    if key=="3":
        return None
    if key=="2":
        first,second = coefficient(model),coefficient(model)
        if first==second:
            raise ValueError("Elige dos beta distintos")
        return ([[a-b for a,b in zip(unit(p,first),unit(p,second))]],[V.number("Diferencia H0",default=0)],tail())
    if key!="1":
        raise V.Cancel()
    count = V.bounded("Filas R independientes",1,p,1)
    rows,targets = [],[]
    for i in range(count):
        rows.append(weights(model,"R%d"%(i+1)))
        targets.append(V.number("m%d"%(i+1),default=0))
    return rows,targets,tail() if count==1 else 0


def hypothesis(model,request,alpha,detail,individual=False):
    cov = M.covariance(model)
    if request is None:
        yield "Cov(beta) estimada"
        for i,row in zip(range(len(cov)),cov):
            for j,v in zip(range(len(row)),row):
                if j>=i:
                    yield "%d,%d %s"%(i+1,j+1,R.q(v))
        return
    rows,targets,side = request
    result = C.hypothesis(model["beta"],cov,model["gl"],rows,targets,alpha,side)
    for item in R.test(result):
        yield item
    if len(rows)==1 and not side and not individual:
        for item in R.test(C.ftest(result["t"]**2,1,model["gl"],alpha)):
            yield item
    yield R.outcome(result,"R: evidencia contra H0","NR: evidencia insuficiente")
    yield "Restricciones q="+str(result["q"])
    if len(rows)==1:
        yield ("Rbeta "+R.q(result["estimado"][0]),"m "+R.q(targets[0]),
               "EE "+R.q(math.sqrt(result["cov_R"][0][0])))
    if detail:
        yield ("H0 R*beta=m","H1 "+({-1:"R*beta<m",0:"R*beta distinto",1:"R*beta>m"}[side]),
               "R=K' si usa K'*beta")
        if len(rows)>1:
            yield ("RR F>=crit", "RNR F<crit")
        else:
            yield ("RR "+{-1:"t<=crit",0:"abs(t)>=crit",1:"t>=crit"}[side],
                   "RNR complemento RR")
        yield "F=t^2 si q=1 bilateral" if len(rows)==1 and not side else "F=d' W^-1 d/q" if len(rows)>1 else "t unilateral: usa su cola"
        yield "beta estimado "+str(model["beta"])
        yield "Cov(b) estimada"
        for row in cov:
            yield " ".join(R.q(x) for x in row)
        for i,row in zip(range(len(rows)),rows):
            yield "Restriccion %d"%(i+1)
            for j,v in zip(range(len(row)),row):
                yield M.parameter(model,j)+" peso "+R.q(v)
            yield ("m "+R.q(targets[i]),"Rb-m "+R.q(result["dif"][i]))
        yield "W=R Cov(b) R'"
        for i,row in zip(range(len(rows)),result["cov_R"]):
            for j,v in zip(range(len(row)),row):
                yield ("W[%d,%d]"%(i+1,j+1), "Valor "+R.q(v))
        if len(rows)==1:
            w=result["cov_R"][0][0]
            ee=math.sqrt(w)
            yield ("EE=sqrt(r' Cov(b) r)", "EE=sqrt("+R.q(w)+")="+R.q(ee),
                   "t=(Rb-m)/EE", "t="+R.q(result["dif"][0])+"/"+R.q(ee)+"="+R.q(result["t"]))
            if not side and not individual:
                yield "F="+R.q(result["t"])+"^2="+R.q(result["t"]**2)
        else:
            import MATRIX
            normalized,scale=C.positive_definite(result["cov_R"])
            inverse=MATRIX.inverse(normalized)
            yield "W^-1"
            for i,row in zip(range(len(inverse)),inverse):
                yield " ".join(R.q(v/scale[i]/scale[j]) for j,v in zip(range(len(row)),row))
            yield ("d' inv(W) d / q", "Numerador "+R.q(result["F"]*result["q"]),
                   "q "+str(result["q"]),
                   "F="+R.q(result["F"]*result["q"])+"/"+str(result["q"])+"="+R.q(result["F"]))


def interval_request(model,data,config):
    key = V.menu("TIPO DE INTERVALO",("1 IC beta", "2 IC combinacion","3 IC media 4 IP Y nueva","0 Volver"))
    if key=="1":
        coef = coefficient(model)
        return "IC "+M.parameter(model,coef),unit(model["p"],coef),key
    if key=="2":
        return "IC combinacion",weights(model,"Peso"),key
    if key not in ("3","4"):
        raise V.Cancel()
    if "inv" not in model:
        raise ValueError("Se necesita X'X inversa y MSE")
    source = V.menu("X PARA PREDECIR",("1 X originales","2 Vector de diseno","0 Volver")) if data is not None else "2"
    if source not in ("1","2"):
        raise V.Cancel()
    if source=="1":
        used = set(spec[0] for spec in config[1])
        used.update(spec[2] for spec in config[1] if spec[1]=="mul")
        values = [V.number("X%d original"%i) if i in used else 0. for i in range(1,data[3][0]+1)]
        w = M.prediction_vector(config,values)
    else:
        w = ([1.] if model["intercept"] else [])+[V.number("Valor "+M.parameter(model,i))
             for i in range(int(model["intercept"]),model["p"])]
    return ("IP Y individual" if key=="4" else "IC media"),w,key


def limits(model,w,alpha,predict):
    if not any(w) and not predict:
        return {"centro":0.,"inf":0.,"sup":0.,"h":0.,"EE":0.,"t crit":None,"gl":model["gl"]}
    if "inv" in model:
        return C.interval(model,w,alpha,predict)
    from PROB import t_inv
    cov = M.covariance(model)
    ee = math.sqrt(C.dot(w,C.matvec(cov,w)))
    center = C.dot(w,model["beta"])
    t = t_inv(1-alpha/2,model["gl"])
    return {"centro":center,"inf":center-t*ee,"sup":center+t*ee,"h":None,
            "EE":ee,"t crit":t,"gl":model["gl"]}


def interval(model,config,request,alpha,detail):
    label,w,key = request
    val = limits(model,w,alpha,key=="4")
    confidence = label+" "+R.q(100*(1-alpha))+"%"
    yield (confidence,"Centro "+R.q(val["centro"]),"Inf "+R.q(val["inf"]),"Sup "+R.q(val["sup"]))
    if config[2]:
        yield "Ajuste en ln(Y)"
        if key in ("3","4"):
            yield ("Media geom./mediana*" if key=="3" else "IP en escala Y", "Centro "+R.q(math.exp(val["centro"])),
                   "Inf "+R.q(math.exp(val["inf"])),"Sup "+R.q(math.exp(val["sup"])))
            yield "*Mediana si log-error simetrico"
    yield ("EE "+R.q(val["EE"]),"gl "+str(val["gl"]),"tcrit "+R.q(val["t crit"]))
    if detail:
        for j,v in zip(range(len(w)),w):
            yield "w%d %s"%(j+1,R.q(v))
        yield "Centro=w'b; limites +/-t*EE"
        if key in ("3","4"):
            yield ("h=w'(X'X)^-1*w","h "+R.q(val["h"]),"MSE "+R.q(model["MSE"]))
            yield "EE=sqrt(MSE*"+("(1+h))" if key=="4" else "h)")
        else:
            yield "EE=sqrt(w'Cov(b)*w)"
        if val["t crit"] is not None:
            yield "Margen "+R.q(val["t crit"]*val["EE"])
        yield {"1":"Parametro beta fijo", "2":"Combinacion de beta",
               "3":"Media en x0", "4":"Una futura Y en x0"}[key]
