# FORMULARIO PC3: F26; carpeta C=02_CASIO.
# Hipergeometrica multivariante sin reemplazo, k categorias.
import math
import NUM

def logcomb(n,r):
    if r<0 or r>n:return None
    return NUM.loggamma(n+1)-NUM.loggamma(r+1)-NUM.loggamma(n-r+1)

def pmf(Ns,xs):
    if len(Ns)!=len(xs) or len(Ns)<2:raise ValueError('Categorias >=2')
    if any(v<0 or int(v)!=v for v in Ns+xs):raise ValueError('Enteros >=0')
    N=sum(Ns);n=sum(xs)
    if N<=0 or n>N:raise ValueError('0<n<=N')
    if any(xs[i]>Ns[i] for i in range(len(Ns))):return 0.0
    logs=[logcomb(Ns[i],xs[i]) for i in range(len(Ns))]
    return math.exp(sum(logs)-logcomb(N,n))

def summary(Ns,n):
    if len(Ns)<2 or any(int(x)!=x or x<0 for x in Ns):raise ValueError('Ni enteros')
    N=sum(Ns)
    if N<=1 or n<0 or int(n)!=n or n>N:raise ValueError('N>1, 0<=n<=N')
    ps=[v/N for v in Ns];C=(N-n)/(N-1)
    mu=[n*p for p in ps]
    cov=[[n*ps[i]*((1-ps[i]) if i==j else -ps[j])*C
           for j in range(len(ps))] for i in range(len(ps))]
    return {'N':N,'n':n,'p':ps,'C':C,'EX':mu,'Cov':cov,
            'Var':[cov[i][i] for i in range(len(ps))]}

def _each(Ns,n,callback):
    counts=[0]*len(Ns)
    def walk(i,left):
        if i==len(Ns)-1:
            if left<=Ns[i]:
                counts[i]=left
                callback(counts[:])
            return
        for z in range(min(Ns[i],left)+1):
            counts[i]=z
            walk(i+1,left-z)
    walk(0,n)

def marginal_pmf(Ns,n,category,j):
    # Marginal Xi~Hip(N, Ni,n). Evita enumerar todos los vectores.
    if category<0 or category>=len(Ns):raise ValueError('Categoria')
    N=sum(Ns);Ni=Ns[category]
    t=logcomb(Ni,j);u=logcomb(N-Ni,n-j)
    if t is None or u is None:return 0.0
    return math.exp(t+u-logcomb(N,n))

def event(Ns,n,category,relation,limit):
    # relation 1<=,2>=,3=; suma marginal hipergeometrica.
    if category<0 or category>=len(Ns) or relation not in (1,2,3):raise ValueError('Evento')
    a=summary(Ns,n)
    lo=max(0,n-(a['N']-Ns[category]));hi=min(n,Ns[category])
    terms=[];total=0.0
    for j in range(lo,hi+1):
        if ((relation==1 and j<=limit) or (relation==2 and j>=limit) or
           (relation==3 and j==limit)):
            v=marginal_pmf(Ns,n,category,j)
            terms.append((j,v));total+=v
    return {'p':max(0,min(1,total)),'terms':len(terms),'components':terms,
       'event':'X%d %s %g'%(category+1,['','<=','>=','='][relation],limit),
       'N':a['N'],'n':n}


def conditional_pair(Ns,n,i,xi,j,xj):
    # Dado Xi=xi, Xj se distribuye Hip(N-Ni,Nj,n-xi).
    if i==j or i<0 or j<0 or i>=len(Ns) or j>=len(Ns):raise ValueError('Categorias distintas')
    if xi<0 or int(xi)!=xi or xi>n or xi>Ns[i]:raise ValueError('Xi invalido')
    den=marginal_pmf(Ns,n,i,xi)
    if den<=0:raise ValueError('Condicion imposible')
    N=sum(Ns)-Ns[i];nr=n-xi
    if N==0:
        value=1.0 if xj==0 else 0.0
    else:
        a=logcomb(Ns[j],xj);b=logcomb(N-Ns[j],nr-xj)
        value=0.0 if a is None or b is None else math.exp(a+b-logcomb(N,nr))
    return {'Nrest':N,'nrest':nr,'Nj':Ns[j],
       'P_Xi':den,'P_cond':value,
       'formula':'P(Xj=xj|Xi=xi)=Hip(N-Ni,Nj,n-xi)'}
