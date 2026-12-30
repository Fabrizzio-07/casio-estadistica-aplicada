# B9. Regresion multiple con intercepto y QR reortogonalizado.
# Subconjunto conservador Python/MicroPython, sin numpy.
import math
import MATRIX
import PROB

MAX_X = 4
MAX_N = 40

def design(predictors):
    """X: intercepto y k columnas. predictors=[x1,...,xk]."""
    k = len(predictors)
    if k > MAX_X:
        raise ValueError('Maximo 4 X')
    if k == 0:
        raise ValueError('Use fit con Y')
    n = len(predictors[0])
    if n < 2 or n > MAX_N:
        raise ValueError('n debe ser 2..40')
    for x in predictors:
        if len(x) != n:
            raise ValueError('Longitudes distintas')
    a = []
    for i in range(n):
        row = [1.0]
        for x in predictors:
            v = float(x[i])
            if v != v or abs(v) > 1e40:
                raise ValueError('X no finita')
            row.append(v)
        a.append(row)
    return a

def _qr(a):
    """QR de columnas escaladas con Gram-Schmidt modificado, 2 pasadas."""
    n = len(a)
    p = len(a[0])
    scales = []
    for j in range(p):
        z = math.sqrt(sum(a[i][j]*a[i][j] for i in range(n)))
        if z == 0 or z != z or z > 1e90:
            raise ValueError('X constante/cero')
        scales.append(z)
    qcols = []
    r = [[0.0]*p for _ in range(p)]
    for j in range(p):
        v = [a[i][j]/scales[j] for i in range(n)]
        for repeat in range(2):
            for h in range(j):
                z = sum(qcols[h][i]*v[i] for i in range(n))
                r[h][j] += z
                for i in range(n):
                    v[i] -= z*qcols[h][i]
        d = math.sqrt(sum(t*t for t in v))
        if d < 1e-10:
            raise ValueError('X colineal')
        r[j][j] = d
        qcols.append([t/d for t in v])
    return qcols,r,scales

def fit(y,predictors,alpha=0.05):
    """OLS: Y n datos, X lista de columnas; admite modelo solo intercepto."""
    if not (0 < alpha < 1):
        raise ValueError('Alfa invalida')
    k = len(predictors)
    if k > MAX_X:
        raise ValueError('Maximo 4 X')
    n = len(y)
    if n < 2 or n > MAX_N or n <= k+1:
        raise ValueError('n insuficiente')
    if k:
        a = design(predictors)
        if len(a) != n:
            raise ValueError('Y/X distinto n')
    else:
        a = [[1.0] for _ in range(n)]
    yy = []
    for z in y:
        v = float(z)
        if v != v or abs(v) > 1e40:
            raise ValueError('Y no finita')
        yy.append(v)
    p = k+1
    q,r,sc = _qr(a)
    qty = [sum(q[j][i]*yy[i] for i in range(n)) for j in range(p)]
    # Reutiliza solucion de sistemas y operaciones de MATRIX (B2).
    bz = MATRIX.solve(r,qty)
    beta = [bz[j]/sc[j] for j in range(p)]
    yhat = [sum(a[i][j]*beta[j] for j in range(p)) for i in range(n)]
    resid = [yy[i]-yhat[i] for i in range(n)]
    sse = sum(e*e for e in resid)
    avg = sum(yy)/n
    sst = sum((v-avg)**2 for v in yy)
    if sse <= 1e-24*max(1.0,sst):
        sse = 0.0
    dfe = n-p
    mse = sse/dfe
    ssr = max(0.0,sst-sse)
    r2 = (1-sse/sst) if sst>0 else None
    adj = (1-(sse/dfe)/(sst/(n-1))) if sst>0 else None
    tx = MATRIX.transpose(a)
    xtx = MATRIX.mul(tx,a)
    xty = [sum(a[i][j]*yy[i] for i in range(n)) for j in range(p)]
    ri = MATRIX.inverse(r)
    cov_base = MATRIX.mul(ri,MATRIX.transpose(ri))
    cov = [[mse*cov_base[i][j]/(sc[i]*sc[j]) for j in range(p)] for i in range(p)]
    se=[]; tv=[]; pv=[]; ci=[]
    crit = PROB.t_inv(1-alpha/2,dfe) if mse>0 else None
    for i in range(p):
        si = math.sqrt(max(0.0,cov[i][i]))
        se.append(si)
        if si == 0:
            tv.append(None); pv.append(None); ci.append(None)
        else:
            t = beta[i]/si
            tv.append(t)
            pv.append(min(1.0,max(0.0,2*PROB.t_cdf(-abs(t),dfe))))
            ci.append((beta[i]-crit*si,beta[i]+crit*si))
    fval=None; pf=None
    if k and mse>0:
        fval=(ssr/k)/mse
        pf=min(1.0,max(0.0,1-PROB.f_cdf(fval,k,dfe)))
    return {'n':n,'k':k,'p':p,'df_res':dfe,'df_reg':k,
            'beta':beta,'se':se,'t':tv,'p_t':pv,'ci':ci,
            'SSE':sse,'SSR':ssr,'SST':sst,'MSE':mse,
            'R2':r2,'R2_adj':adj,'F':fval,'p_F':pf,
            'fitted':yhat,'resid':resid,'cov':cov,
            'XtX':xtx,'Xty':xty,'rank':p,'QRmin':min(r[i][i] for i in range(p)),
            'alpha':alpha,
            'y':yy,'predictors':[[float(v) for v in x] for x in predictors],
            'nota':('Inferencia no valida: SSE=0' if mse==0 else
                    'OLS; revisar supuestos')}

def dummies(groups,base=None):
    """Categorias enteras; retorna (niveles, referencia, columnas)."""
    if not groups or len(groups)>MAX_N:
        raise ValueError('Categorias: n invalido')
    cats=[]
    for v in groups:
        z=float(v)
        if z != z or abs(z)>1e6 or int(z)!=z:
            raise ValueError('Cat no entera')
        cats.append(int(z))
    levels=[]
    for z in cats:
        if z not in levels:
            levels.append(z)
    levels.sort()
    if len(levels)<2 or len(levels)>MAX_X+1:
        raise ValueError('Niveles 2..5')
    if base is None:
        base=levels[0]
    if base not in levels:
        raise ValueError('Referencia ausente')
    other=[z for z in levels if z!=base]
    cols=[[1.0 if z==level else 0.0 for z in cats] for level in other]
    return levels,base,cols

def fit_dummies(y,groups,covariates=None,base=None,alpha=0.05):
    """Referencia elegida y posible(s) covariable(s) cuantitativa(s)."""
    if covariates is None:
        covariates=[]
    levels,ref,cols=dummies(groups,base)
    if len(cols)+len(covariates)>MAX_X:
        raise ValueError('Demasiadas X')
    result=fit(y,cols+covariates,alpha)
    result['levels']=levels
    result['base']=ref
    result['dummy_levels']=[x for x in levels if x!=ref]
    result['num_dummies']=len(cols)
    return result
