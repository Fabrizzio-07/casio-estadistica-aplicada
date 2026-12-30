import FVIEW as V
import TCAL
import TSCORE as S


def num(value):
    return "ND" if value is None else V.fmt(value)


def terms(kind, degree, intercept):
    columns = ["t" if j==1 else "t^%d"%j for j in range(1,degree+1)]
    if kind=="potencia":
        columns[0] = "ln(t)"
    return ([""] if intercept else [])+columns


def equation(beta, labels, lhs):
    out = [lhs+" ="]
    for i,(v,label) in zip(range(len(beta)),zip(beta,labels)):
        sign = "-" if v<0 else ("+" if i else "")
        out.append(sign+num(abs(v))+("*"+label if label else ""))
    return tuple(out)


def neighbors(rows):
    previous = None
    current = None
    for following in rows:
        if current is not None:
            yield previous,current,following
        previous,current = current,following
    if current is not None:
        yield previous,current,None


def cycle_report(data,fit,method,detail):
    from TSADV import cycle
    mult = fit["cfg"][0]
    yield ("1-2-1 / 4" if method=="docente" else "Media movil REV06", "R=C*I" if mult else "R=C+I")
    if detail:
        yield ("R=Y*/T" if mult else "R=Y*-T", "C=(Rprev+2R+Rsig)/4" if method=="docente" else
               ("C=MMC/T" if mult else "C=MMC-T"), "I=R/C" if mult else "I=R-C")
        yield "Y=T*IE*C*I" if mult else "Y=T+IE+C+I"
        yield "C historico, futuro neutro"
    for previous,row,following in neighbors(cycle(data,fit,method)):
        step,t,y,ie,des,trend,r,c,irregular,rebuild = row
        yield (data.date(step)+" t "+num(t),"R "+num(r),"C "+num(c),"I "+num(irregular),"Y recomp. "+num(rebuild))
        if detail:
            yield ("Y "+num(y),"IE "+num(ie),"Y* "+num(des),"T "+num(trend))
            if method=="docente" and c is not None:
                yield ("R previo "+num(previous[6]), "2*R "+num(2*r),
                       "R sig. "+num(following[6]), "Suma/4 = "+num(c))


def coding(data,fit):
    from TSADV import design
    x,y = design(data,fit)
    origin,factor = fit["axis"]
    cfg = fit["cfg"]
    names = terms(cfg[3],cfg[4],fit["model"]["intercept"])
    yield ("Fecha, paso, t", "Periodo "+data.meta[4],"t=(paso-"+num(origin)+")*"+num(factor))
    for i,row in zip(range(len(x)),x):
        step = data.first+i
        yield (data.date(step),"Paso %d fase %d"%(step,TCAL.phase(data.meta,step)+1),"t "+num(S.t_at(fit,step)))
        yield tuple(label+" "+num(v) for label,v in zip(names,row) if label)+("Y ajuste "+num(y[i]),)
    yield ("Suma Y "+num(sum(y)),"Suma Y^2 "+num(sum(v*v for v in y)))
    for j,label in zip(range(len(names)),names):
        if label:
            yield ("Suma "+label,"Valor "+num(sum(row[j] for row in x)),"Suma Y*col "+num(sum(row[j]*v for row,v in zip(x,y))))


def matrix(label,mat):
    yield label
    for i,row in zip(range(len(mat)),mat):
        for j,value in zip(range(len(row)),row):
            yield ("Fila %d col %d"%(i+1,j+1),"Valor "+num(value))


def matrices(model,x,y):
    import MATRIX
    import PC4CAL as C
    from PC4VAL import regressor_matrices
    tx = MATRIX.transpose(x)
    yield ("X'X: sum(x_i*x_j)","X'Y: sum(x_i*Y)","Cov=MSE*inv(X'X)")
    for label,values in (("X'X",MATRIX.mul(tx,x)), ("X'Y",[[v] for v in C.matvec(tx,y)]),
                         ("Inversa X'X",model["inv"]),("Beta",[[v] for v in model["beta"]]),
                         ("Cov(beta)",[[model["MSE"]*v for v in row] for row in model["inv"]])):
        for item in matrix(label,values):
            yield item
    predictors = tx[int(model["intercept"]):]
    if predictors:
        stats = regressor_matrices(predictors)
        for item in matrix("Rxx centrada",stats[5]):
            yield item
        from PC4VAL import multicollinearity
        result = multicollinearity(predictors)
        yield ("VIF=1/(1-R2aux)","Tol=1-R2aux","Auxiliares con b0")
        for j,row in zip(range(len(predictors)),result["aux"]):
            yield ("X%d"%(j+1),"VIF "+num(row.get("VIF")),"Tol "+num(row.get("tol")))


def shape(values):
    n = len(values)
    if n<3:
        raise ValueError("Forma requiere n>=3")
    avg = sum(values)/n
    z = [v-avg for v in values]
    sd = (sum(v*v for v in z)/(n-1))**.5
    if not sd:
        raise ValueError("Forma ND: varianza cero")
    z = [v/sd for v in z]
    return (sum(v**3 for v in z)/n,sum(v**4 for v in z)/n,(6/n)**.5,(24/n)**.5)


def shape_report(values,detail=True):
    g,k,e3,e4 = shape(values)
    yield ("n %d"%len(values),"AS "+num(g),"Curtosis "+num(k),"Exceso "+num(k-3))
    for title,value,ee in (("Asimetria",g,e3),("Exceso",k-3,e4)):
        yield (title,"EE "+num(ee),"Inf "+num(value-2*ee),"Sup "+num(value+2*ee),
               "Cero incluido" if abs(value)<=2*ee else "Cero excluido")
    if detail:
        yield ("Asi_Kur: z=(e-media)/s", "s con divisor n-1", "AS=promedio(z^3)","K=promedio(z^4)","Exceso=K-3")
        yield ("EE=sqrt(6/n),sqrt(24/n)", "Referencia +/-2 EE", "Sesgo y cautela n chico")
        yield ("AS positiva: cola der.", "AS negativa: cola izq.", "Exceso respecto de 3")
    yield "Diagnostico aprox.; no prueba exacta."
