"""Regression-only 7X adapter; PC4CAL remains byte-identical for other areas."""
import math
import MATRIX
import REGMATR
import PC4CAL as C
number=C.number
dot=C.dot
matvec=C.matvec
metrics=C.metrics
positive_definite=C.positive_definite
with_covariance=C.with_covariance

def fit(y, columns, intercept=True, max_x=None):
    n,k = len(y),len(columns)
    p = k+int(intercept)
    if max_x is None:
        max_x = REGMATR.MAX_X
    if not (1 <= p < n <= REGMATR.MAX_N) or k > max_x or max_x>7:
        raise ValueError('n, p fuera de rango')
    if any(len(col)!=n for col in columns):
        raise ValueError('Longitudes distintas')
    y = [number(v) for v in y]
    x = [([1.0] if intercept else [])+[number(col[i]) for col in columns]
         for i in range(n)]
    q,r,sc = REGMATR._qr(x)
    beta = [v/s for v,s in zip(MATRIX.solve(r,[dot(c,y) for c in q]),sc)]
    yhat = matvec(x,beta)
    residuals = [v-w for v,w in zip(y,yhat)]
    yy = dot(y,y)
    sse = dot(residuals,residuals)
    # Comparar con una escala invariante a cambios de unidad.
    if sse <= 1e-24*yy:
        sse = 0.0
    avg = sum(y)/n
    out = metrics(n,k,intercept,sse,yy,sum((v-avg)**2 for v in y))
    ri = MATRIX.inverse(r)
    inverse = [[dot(ri[i],ri[j])/(sc[i]*sc[j]) for j in range(p)] for i in range(p)]
    tx = MATRIX.transpose(x)
    out.update({'X':x,'Y':y,'XtX':MATRIX.mul(tx,x),'XtY':matvec(tx,y),
                'beta':beta,'inv':inverse,'fitted':yhat,'resid':residuals})
    return with_covariance(out)


def from_products(n,k,intercept,g,b,yy,sy=None):
    g = [[number(v) for v in row] for row in g]
    b = [number(v) for v in b]
    yy = number(yy)
    p = k+int(intercept)
    if not (1<=p<=8 and n>p) or MATRIX.shape(g)!=(p,p) or len(b)!=p:
        raise ValueError('Dimensiones invalidas')
    if intercept:
        if abs(g[0][0]-n)>1e-9*n:
            raise ValueError('X inicial debe ser 1')
        sy = b[0]
    if sy is not None:
        sy = number(sy)
    z,sc = positive_definite(g)
    beta = [v/s for v,s in zip(MATRIX.solve(z,[v/s for v,s in zip(b,sc)]),sc)]
    iz = MATRIX.inverse(z)
    inverse = [[iz[i][j]/(sc[i]*sc[j]) for j in range(p)] for i in range(p)]
    sse = yy-dot(beta,b)
    sst = None if sy is None else yy-sy*sy/n
    tol = 1e-9*max(abs(yy),abs(dot(beta,b)),1e-30)
    if sse < -tol or (sst is not None and sst < -tol):
        raise ValueError('Productos incoherentes')
    if sst is not None:
        sst = max(0.0,sst)
    out = metrics(n,k,intercept,max(0.0,sse),yy,sst)
    out.update({'XtX':g,'XtY':b,'beta':beta,'inv':inverse})
    return with_covariance(out)


def from_inverse(n,k,intercept,inverse,b,yy):
    """Reconstruct from a declared (X'X)^-1, checking its implied Gram matrix."""
    a = [[number(v) for v in row] for row in inverse]
    p = k+int(intercept)
    if MATRIX.shape(a)!=(p,p) or p>8:
        raise ValueError('Dimension inversa invalida')
    positive_definite(a)
    g = MATRIX.inverse(a)
    result = from_products(n,k,intercept,g,b,yy)
    for i in range(p):
        for j in range(p):
            if abs(result['inv'][i][j]-a[i][j])>1e-7*max(1.,abs(a[i][j])):
                raise ValueError('Inversa incompatible')
    return result


