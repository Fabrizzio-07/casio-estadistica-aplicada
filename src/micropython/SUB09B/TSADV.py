import math
import TCAL
import TSCORE as S
import PC4CAL as C


def cycle(data, fit, method):
    idx = fit["idx"]
    if idx is None:
        raise ValueError("Ciclo: ajusta tendencia en Y*")
    mult = fit["cfg"][0]
    for i in range(len(idx["des"])):
        step = data.first+i
        t,e,c,irregular,relative,rebuild = S.components(data,fit,i)
        if method=="docente":
            c = irregular = rebuild = None
            if 0<i<len(idx["des"])-1:
                local = [S.components(data,fit,j)[4] for j in (i-1,i,i+1)]
                if all(value is not None for value in local):
                    c = (local[0]+2*local[1]+local[2])/4
                    if mult and c>0:
                        irregular = relative/c
                        rebuild = t*e*c*irregular
                    elif not mult:
                        irregular = relative-c
                        rebuild = t+e+c+irregular
        yield (step,S.t_at(fit,step),data.y(i),e,idx["des"][i],t,relative,c,irregular,rebuild)


def annual_rows(data, mode, values=None):
    unit = data.meta[4]
    if unit not in TCAL.MONTHS:
        raise ValueError("Se necesita calendario")
    size = TCAL.MONTHS[unit]
    if unit!="anio" and TCAL.month_key(data.meta[3],unit)%size:
        raise ValueError("Agregacion: calendario debe alinear anios")
    if mode not in ("promedio","total","nivel"):
        raise ValueError("Agregado desconocido")
    if values is not None and len(values)!=data.n:
        raise ValueError("Agregado: filas no coinciden")
    per_year = 12//size
    groups = {}
    for i in range(data.n):
        year = TCAL.month_at(data.meta,data.first+i)//12+1
        groups.setdefault(year,[]).append(data.y(i) if values is None else values[i])
    rows = []
    for year in sorted(groups):
        group = groups[year]
        total = sum(group)
        result = total if mode=="total" else (group[-1] if mode=="nivel" else total/len(group))
        rows.append((year,result,len(group),per_year))
    return rows


def annual_save(session,data,mode,idx):
    rows = annual_rows(data,mode,None if idx is None else idx["des"])
    complete = [(year,value) for year,value,n,want in rows if n==want]
    if not complete:
        raise ValueError("Sin anios completos")
    origin = complete[0][0]
    stored = session.store("SER",(0,1,1,(origin,1),"anio"),[(year-origin,value) for year,value in complete])
    session.derived[stored[0]] = (data.data[0],data.data[1],mode,"Y" if idx is None else "Y*")
    return stored


def design(data,fit):
    model = fit["model"]
    x = [S.vector(fit,data.first+i) for i in range(model["n"])]
    y = [data.y(i) for i in range(model["n"])] if fit["idx"] is None else fit["idx"]["des"]
    if fit["log"]:
        y = [math.log(v) for v in y]
    return x,y


def choose_coeffs(degree, index):
    value = 1
    for k in range(1,index+1):
        value = value*(degree-k+1)//k
    return value


def reexpress(fit,a,b,share=1):
    kind = fit["cfg"][3]
    if b<=0 or share<=0:
        raise ValueError("Unidad o reparto invalido")
    model = fit["model"]
    start = 0 if model["intercept"] else 1
    powers = range(start,start+model["p"])
    if kind=="potencia":
        if a:
            raise ValueError("Potencial: traslacion cambia forma")
        H = [[1.,math.log(b)],[0.,1.]] if start==0 else [[math.log(b)],[1.]]
    else:
        H = [[choose_coeffs(j,k)*a**(j-k)*b**k if j>=k else 0. for j in powers]
             for k in range(start+model["p"])]
    beta = C.matvec(H,model["beta"])
    if share!=1:
        if fit["log"] or kind!="polinomio" or a or abs(b-1/share)>1e-10:
            raise ValueError("Reparto: base original y a=0, b=1/m")
        beta = [v/share for v in beta]
        H = [[v/share for v in row] for row in H]
    inv = model["inv"]
    covariance = [[model["MSE"]*C.dot(left,C.matvec(inv,right)) for right in H] for left in H]
    return beta,covariance,H
