"""Identities for regression summaries. Missing anchors stay missing."""
import math
from STORE import finite
import SUBDIST as D


def propagate(initial, rules, tolerance):
    values = initial.copy()
    for key in values:
        if not finite(values[key]):
            raise ValueError("Ancla no finita: "+key)
    for _ in range(len(rules)+1):
        changed = False
        for key, fields, function in rules:
            if not all(field in values for field in fields):
                continue
            try:
                estimate = function(*(values[field] for field in fields))
            except ZeroDivisionError:
                continue
            if not finite(estimate):
                raise ValueError("Ancla fuera de precision: "+key)
            if key in values:
                actual = values[key]
                if abs(actual-estimate) > tolerance*max(abs(actual),abs(estimate),1e-12):
                    raise ValueError("Contradiccion en "+key+"; revisa escala o redondeo")
            else:
                values[key] = estimate
                changed = True
        if not changed:
            break
    return values


ANCHORS = ("SST","YY","SUMY","SCR","SCE","R2","R2a","MCE","CMR","F","glE")


def table(n,k,intercept,corrected,anchors,tolerance=1e-7):
    if not 0<=k<=7 or n<=k+int(intercept) or n!=int(n) or k!=int(k):
        raise ValueError("n entero debe superar k mas intercepto; k entre 0 y 7")
    if corrected and not intercept:
        raise ValueError("Tabla corregida con este pivote requiere intercepto")
    if not corrected and intercept:
        raise ValueError("Para este modelo usa la tabla corregida con intercepto")
    if any(key not in ANCHORS for key in anchors):
        raise ValueError("Usa unicamente las anclas de la tabla")
    if not 0<tolerance<=.01:
        raise ValueError("Tolerancia relativa entre 0 y .01")
    df=n-k-int(intercept)
    total="SST" if corrected else "YY"
    if any(anchors.get(key,0)<0 for key in ("SST","YY","SCR","SCE","MCE","CMR","F","R2")) or anchors.get("R2",0)>1:
        raise ValueError("SC, CM y F no negativas; R2 entre 0 y 1")
    if "glE" in anchors and anchors["glE"]!=df:
        raise ValueError("glE incompatible con n, k e intercepto")
    rules=[
        (total,("SCR","SCE"),lambda r,e:r+e),
        ("SCR",(total,"SCE"),lambda t,e:t-e),
        ("SCE",(total,"SCR"),lambda t,r:t-r),
        ("SCE",("MCE",),lambda e:e*df),
        ("MCE",("SCE",),lambda e:e/df),
        ("R2",("SCR",total),lambda r,t:r/t),
        ("SCR",("R2",total),lambda r,t:r*t),
        (total,("SCR","R2"),lambda r,q:r/q),
        (total,("SCE","R2"),lambda e,q:e/(1-q)),
        ("R2a",("R2",),lambda r:1-(1-r)*(n-int(intercept))/df),
        ("R2",("R2a",),lambda r:1-(1-r)*df/(n-int(intercept))),
        ("SST",("YY","SUMY"),lambda yy,sy:yy-sy*sy/n),
        ("YY",("SST","SUMY"),lambda t,sy:t+sy*sy/n)]
    if k:
        rules += [("CMR",("SCR",),lambda r:r/k),("SCR",("CMR",),lambda r:r*k),
                  ("F",("CMR","MCE"),lambda r,e:r/e),
                  ("CMR",("F","MCE"),lambda f,e:f*e),
                  ("MCE",("CMR","F"),lambda r,f:r/f)]
    elif any(key in anchors for key in ("F","CMR")):
        raise ValueError("F global requiere al menos un regresor")
    initial=anchors.copy()
    initial["glE"]=df
    if not k:
        initial["SCR"]=0.
    values=propagate(initial,rules,tolerance)
    if any(values.get(key,0)<0 for key in ("SST","YY","SCR","SCE","CMR","MCE","F","R2")) or values.get("R2",0)>1:
        raise ValueError("La reconstruccion produce SC/CM negativas o R2 fuera de rango")
    if values.get("MCE")==0 and "F" in anchors:
        raise ValueError("F finita incompatible con MCE cero")
    return values


def coefficient(b,null,df,mode,values,tail,alpha,calibrate):
    if df<1 or df!=int(df) or not 0<alpha<1 or tail not in ("two","left","right"):
        raise ValueError("Indica gl positivos, alfa entre 0 y 1 y cola valida")
    if mode=="EE":
        ee=values[0]
        formula="EE(b) suministrado = %s" % ee
    elif mode=="Var":
        if values[0]<=0:
            raise ValueError("Var(b) positiva; revisa si ingresaste EE")
        ee=math.sqrt(values[0])
        formula="EE=sqrt(Var(b))=sqrt(%s)" % values[0]
    elif mode in ("MCE","SCE"):
        scale,cjj=values
        if scale<=0 or cjj<=0:
            raise ValueError("MCE/SCE y cjj deben ser positivos")
        mse=scale if mode=="MCE" else scale/df
        ee=math.sqrt(mse*cjj)
        formula="EE=sqrt(%s*%s)" % (("(%s/%d)" % (scale,df)) if mode=="SCE" else mse,cjj)
    elif mode=="T":
        observed,reference=values
        if observed==0:
            raise ValueError("T publicado cero: ingresa EE, Var o MCE y cjj")
        ee=(b-reference)/observed
        formula="EE=(%s-%s)/%s" % (b,reference,observed)
    else:
        raise ValueError("Selecciona EE, Var, MCE, SCE o T publicado")
    if not finite(ee) or ee<=0:
        raise ValueError("EE no positivo: revisa signo, referencia y ancla")
    stat=(b-null)/ee
    if not finite(stat):
        raise ValueError("T fuera de precision; revisa escaIa del EE")
    if not calibrate:
        return ee,stat,None,None,None,formula
    critical=D.quantile("t",alpha/2 if tail=="two" else alpha,(df,),True)
    p=(2*D.sf("t",abs(stat),(df,)) if tail=="two" else
       D.cdf("t",stat,(df,)) if tail=="left" else D.sf("t",stat,(df,)))
    bounds=(b-critical*ee if tail!="left" else None,b+critical*ee if tail!="right" else None)
    return ee,stat,p,critical,bounds,formula
