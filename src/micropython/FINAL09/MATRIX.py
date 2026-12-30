# B2: algebra matricial con pivoteo parcial.
def shape(a):
    if not a or not a[0]:raise ValueError('Matriz vacia')
    n=len(a[0])
    for row in a:
        if len(row)!=n:raise ValueError('Filas desiguales')
    return len(a),n


def transpose(a):
    m,n=shape(a)
    return [[a[i][j] for i in range(m)] for j in range(n)]


def mul(a,b):
    m,n=shape(a); p,q=shape(b)
    if n!=p:raise ValueError('Dim incompatibles')
    return [[sum(a[i][k]*b[k][j] for k in range(n)) for j in range(q)] for i in range(m)]


def solve(a,b):
    n,m=shape(a)
    if n!=m or len(b)!=n:raise ValueError('Sistema no cuadrado')
    c=[a[i][:]+[float(b[i])] for i in range(n)]
    for j in range(n):
        piv=j
        for i in range(j+1,n):
            if abs(c[i][j])>abs(c[piv][j]):piv=i
        if abs(c[piv][j])<1e-12:raise ValueError('Matriz singular')
        c[j],c[piv]=c[piv],c[j]
        v=c[j][j]
        for k in range(j,n+1):c[j][k]/=v
        for i in range(n):
            if i!=j:
                v=c[i][j]
                for k in range(j,n+1):c[i][k]-=v*c[j][k]
    return [c[i][n] for i in range(n)]


def det(a):
    n,m=shape(a)
    if n!=m:raise ValueError('No cuadrada')
    c=[row[:] for row in a]; out=1.0
    for j in range(n):
        piv=j
        for i in range(j+1,n):
            if abs(c[i][j])>abs(c[piv][j]):piv=i
        if abs(c[piv][j])<1e-12:return 0.0
        if piv!=j:
            c[j],c[piv]=c[piv],c[j];out=-out
        v=c[j][j];out*=v
        for i in range(j+1,n):
            q=c[i][j]/v
            for k in range(j+1,n):c[i][k]-=q*c[j][k]
    return out


def inverse(a):
    n,m=shape(a)
    if n!=m:raise ValueError('No cuadrada')
    cols=[]
    for j in range(n):
        cols.append(solve(a,[1.0 if i==j else 0.0 for i in range(n)]))
    return transpose(cols)
