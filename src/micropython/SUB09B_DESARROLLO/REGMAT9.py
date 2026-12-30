"""Reconstruction from sufficient cross-products and coefficient summaries."""
import math
import MATRIX
import PC4CAL as P
from REGRES8 import table


def reconstruct(n,k,intercept,inputs):
    p=k+int(intercept)
    if not 1<=p<=8 or n<=p:
        raise ValueError("Requiere 1..8 parametros y n mayor que p")
    scalars={key:inputs[key] for key in inputs if key not in ("G","I","B","beta","V")}
    df=n-p
    gram,inv,cov=(inputs.get(key) for key in ("G","I","V"))
    b,beta=inputs.get("B"),inputs.get("beta")
    if any(vec is not None and len(vec)!=p for vec in (b,beta)):
        raise ValueError("El vector debe tener p elementos")
    for matrix in (gram,inv,cov):
        if matrix is not None:
            if MATRIX.shape(matrix)!=(p,p):
                raise ValueError("Matriz debe ser p por p")
            P.positive_definite(matrix)
    def compatible(x,y,label):
        if abs(x-y)>1e-7*max(abs(x),abs(y),1e-12):
            raise ValueError("Datos incompatibles: "+label)
    def compare(a,b,label):
        for row,other in zip(a,b):
            for x,y in zip(row,other):
                compatible(x,y,label)
    def inverse(matrix):
        corr,scale=P.positive_definite(matrix)
        z=MATRIX.inverse(corr)
        return [[z[i][j]/scale[i]/scale[j] for j in range(p)] for i in range(p)]
    initial=table(n,k,intercept,intercept,scalars)
    mse=initial.get("MCE")
    if cov is not None and mse is not None and mse>0:
        from_cov=[[x/mse for x in row] for row in cov]
        if inv is not None:
            compare(inv,from_cov,"Cov/MCE")
        else:
            inv=from_cov
    if gram is not None:
        computed=inverse(gram)
        if inv is not None:
            compare(inv,computed,"G e inversa")
        else:
            inv=computed
    elif inv is not None:
        gram=inverse(inv)
    if gram is not None and intercept:
        compatible(gram[0][0],n,"entrada (1,1) de G y n")
    if inv is not None and b is not None:
        computed=P.matvec(inv,b)
        if beta is not None:
            compare((beta,),(computed,),"beta e inv(G) X'Y")
        else:
            beta=computed
    if gram is not None and b is None and beta is not None:
        b=P.matvec(gram,beta)
    if intercept and b is not None:
        if "SUMY" in scalars:
            compatible(b[0],scalars["SUMY"],"sum Y y primer X'Y")
        scalars["SUMY"]=b[0]
    if b is not None and beta is not None:
        fit=P.dot(beta,b)
        if "YY" in scalars:
            sse=scalars["YY"]-fit
            if sse<0 and abs(sse)<=1e-10*max(abs(fit),1e-12):
                sse=0.
            if "SCE" in scalars:
                compatible(sse,scalars["SCE"],"SCE y Y'Y-beta'X'Y")
            scalars["SCE"]=sse
        elif "SCE" in initial:
            scalars["YY"]=initial["SCE"]+fit
    values=table(n,k,intercept,intercept,scalars)
    mse=values.get("MCE")
    if mse is not None and inv is not None:
        computed=[[mse*x for x in row] for row in inv]
        if cov is not None:
            compare(cov,computed,"Cov y MCE inversa")
        else:
            cov=computed
    return {"p":p,"gl":df,"intercept":intercept,"beta":beta,"cov":cov,"XtX":gram,"XtY":b,"inv":inv,
            "MSE":mse,"anova":values,"ee":None if cov is None else tuple(math.sqrt(cov[i][i]) for i in range(p))}


def render(model):
    from SUBMOD import fmt
    for key,title in (("XtX","X'X"),("inv","Inv(X'X)"),("cov","Cov(b)")):
        yield title
        matrix=model[key]
        if matrix is None:
            yield "Falta ancla suficiente"
        else:
            for i,row in zip(range(len(matrix)),matrix):
                yield "Fila "+str(i+1)
                yield " ".join(fmt(v) for v in row)
    for key in ("XtY","beta","ee"):
        yield key+" "+("sin identificar" if model[key] is None else " ".join(fmt(v) for v in model[key]))
    for key in sorted(model["anova"]):
        yield key+"="+fmt(model["anova"][key])


def run(session):
    import SUBCAP as C
    import FVIEW as V
    from REGUI8 import assumption
    from REGRES8 import ANCHORS
    from RGINF import hypothesis_request,hypothesis
    from FBOOK import reporter
    n=C.number("n","Filas del modelo.",kind="int",low=2)
    k=C.number("k","Regresores sin intercepto.",kind="int",low=0,high=7)
    intercept=C.choose("Intercepto",("Con beta0","Sin beta0"))==0
    p=k+int(intercept)
    if p==0 or n<=p:
        raise ValueError("Requiere p>=1 y n>p")
    names=("X'X","Inv(X'X)","X'Y","beta estimado","Cov(b)")+ANCHORS
    keys=("G","I","B","beta","V")+ANCHORS
    inputs={}
    while True:
        index=C.choose("Anclas de regresion",names+("Calcular con las anclas",))
        if index==len(names):
            break
        field=names[index]
        if index in (0,1,4):
            inputs[keys[index]]=[[V.number("%s [%d,%d]"%(field,i+1,j+1)) for j in range(p)] for i in range(p)]
        elif index in (2,3):
            inputs[keys[index]]=[V.number(field+" "+str(i+1)) for i in range(p)]
        else:
            inputs[keys[index]]=V.number(field)
    model=reconstruct(n,k,intercept,inputs)
    while True:
        key=V.menu("Modelo matricial",("1 Matrices y ANOVA","2 HLG reutilizar modelo",
                                      "3 t individual","0 Volver"))
        if key in ("0","x"):
            return
        if key=="1":
            V.report("Matrices reconstruidas",("b=Inv(X'X)*X'Y","Cov(b)=MCE*Inv(X'X)",
                     "SCE=Y'Y-b'X'Y","glE=n-p")+tuple(render(model)),
                     store=reporter(session,"Regresion matricial"))
        elif key in ("2","3"):
            if model["beta"] is None or model["cov"] is None:
                print("Falta beta o Cov: revisa productos y MCE")
                continue
            valid,state=assumption()
            if not valid:
                print(state)
                continue
            req=hypothesis_request(model,key=="3")
            V.report("Contraste condicionado" if "No comprobados" in state else "Contraste matricial",
                     hypothesis(model,req,V.alpha(),True,key=="3"),
                     store=reporter(session,"Contraste matricial"))
