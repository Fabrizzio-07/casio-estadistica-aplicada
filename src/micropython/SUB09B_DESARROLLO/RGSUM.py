import FVIEW as V
import REG7CAL as C
import RGFIT as M


def symmetric(p,name):
    a = [[0.]*p for i in range(p)]
    for i in range(p):
        for j in range(i,p):
            a[i][j] = a[j][i] = V.number("%s %d,%d" % (name,i+1,j+1))
    return a


def products():
    n = V.bounded("n observaciones",2,999999)
    p = V.bounded("p parametros",1,min(8,n-1))
    intercept = bool(V.bounded("Intercepto 1 si 0 no",0,1,1))
    g = symmetric(p,"X'X")
    b = [V.number("X'Y %d" % (i+1)) for i in range(p)]
    yy = V.number("Y'Y")
    return C.from_products(n,p-int(intercept),intercept,g,b,yy)


def inverse_products():
    n = V.bounded("n observaciones",2,999999)
    p = V.bounded("p parametros",1,min(8,n-1))
    intercept = bool(V.bounded("Intercepto 1 si 0 no",0,1,1))
    inverse = symmetric(p,"Inv X'X")
    b = [V.number("X'Y %d"%(i+1)) for i in range(p)]
    yy = V.number("Y'Y")
    return C.from_inverse(n,p-int(intercept),intercept,inverse,b,yy)


def covariance():
    p = V.bounded("p parametros",1,8)
    gl = V.bounded("gl residuales",1,999999)
    intercept = bool(V.bounded("Beta0 1 si 0 no",0,1,1))
    beta = [V.number("beta %d"%(i+1-int(intercept))) for i in range(p)]
    cov = symmetric(p,"Cov estimada")
    C.positive_definite(cov)
    return {"p":p,"gl":gl,"beta":beta,"cov":cov,"intercept":intercept}


def anova():
    n = V.bounded("n observaciones",2,999999)
    p = V.bounded("p parametros",1,n-1)
    intercept = bool(V.bounded("1 SST centrada 0 Y'Y",0,1,1))
    key = V.menu("SUMAS DISPONIBLES",("1 SST y SSE","2 SSR y SSE","3 SST y SSR","4 MSE y R2","0 Volver"))
    if key=="1":
        sst,sse = V.number("SST"),V.number("SSE")
    elif key=="2":
        ssr,sse = V.number("SSR"),V.number("SSE")
        if ssr<0:
            raise ValueError("SSR debe ser >=0")
        sst = ssr+sse
    elif key=="3":
        sst,ssr = V.number("SST"),V.number("SSR")
        if not 0<=ssr<=sst:
            raise ValueError("SSR debe estar en [0,SST]")
        sse = sst-ssr
    elif key=="4":
        mse,r2 = V.number("MSE"),V.number("R2 como proporcion")
        if mse<=0 or not 0<=r2<1:
            raise ValueError("Requiere MSE>0 y 0<=R2<1")
        sse = mse*(n-p)
        sst = sse/(1-r2)
    else:
        raise V.Cancel()
    return M.sums(n,p,intercept,sst,sse)


def partial():
    if not V.confirm("Misma Y, filas, escala\ny modelos anidados?"):
        raise V.Cancel()
    n = V.bounded("n observaciones",2,999999)
    p_full = V.bounded("p completo",1,n-1)
    p_small = V.bounded("p restringido",0,p_full-1)
    sse_small = V.number("SSE restringido")
    sse_full = V.number("SSE completo")
    return sse_small,sse_full,n,p_small,p_full


def request(topic):
    if topic==5:
        return partial(),(5,)
    if topic not in (1,2,3,4,6):
        return None,()
    options = ("1 Productos X'X X'Y","4 Inversa y X'Y")
    if topic==2:
        options += ("2 Sumas de cuadrados",)
    if topic in (3,4,6):
        options += ("3 Beta y Cov(beta)",)
    key = V.menu("ORIGEN RESUMIDO",options+("0 Volver",))
    if key=="1":
        return products(),(1,2,3,4,6)
    if key=="4":
        return inverse_products(),(1,2,3,4,6)
    if key=="2" and topic==2:
        return anova(),(2,)
    if key=="3" and topic in (3,4,6):
        return covariance(),(3,4,6)
    return None,()
