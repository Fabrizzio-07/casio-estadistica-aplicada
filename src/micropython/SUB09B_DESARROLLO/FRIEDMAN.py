# Friedman: bloques=filas, tratamientos=columnas.
import RANK
import PROB

def _stat(tot,b,k):
    return max(0.0,12.0/(b*k*(k+1))*sum(v*v for v in tot)-3*b*(k+1))

def _perms(values):
    out=[]
    def go(prefix,unused):
        if not unused:out.append(prefix);return
        for ix in range(len(unused)):
            go(prefix+[unused[ix]],unused[:ix]+unused[ix+1:])
    go([],values)
    return out

def _exact(rows,obs):
    b=len(rows);k=len(rows[0]);ss=[0.0]*k;stats=[0,0]
    per=[_perms(row) for row in rows]
    def go(i):
        if i==b:
            stats[0]+=1
            if _stat(ss,b,k)>=obs-1e-9:stats[1]+=1
            return
        for row in per[i]:
            for j in range(k):ss[j]+=row[j]
            go(i+1)
            for j in range(k):ss[j]-=row[j]
    go(0)
    return stats[1]/float(stats[0]),stats[0]

def test(rows,alpha=0.05):
    b=len(rows)
    if b<2:raise ValueError('Min 2 bloques')
    k=len(rows[0]);
    if k<3 or k>5:raise ValueError('3..5 tratamientos')
    if any(len(x)!=k for x in rows):raise ValueError('Tabla incompleta')
    rr=[RANK.ranks(row) for row in rows]
    totals=[sum(rr[i][j] for i in range(b)) for j in range(k)]
    raw=_stat(totals,b,k)
    tie=sum(RANK.tie_sum(row) for row in rows)
    C=1-tie/float(b*k*(k*k-1))
    if C<=0:raise ValueError('Todos iguales')
    adj=raw/C
    pchi=max(0.0,1-PROB.chi_cdf(raw,k-1))
    pcor=max(0.0,1-PROB.chi_cdf(adj,k-1))
    ways=1
    for i in range(b):
        fac=1
        for j in range(2,k+1):fac*=j
        ways*=fac
    if ways<=12000:
        pex,cnt=_exact(rr,raw)
        p=pex;method='PERM EXACTA'
    else:pex=None;cnt=0;p=pcor;method='CHI2 CORR EMP'
    out={'b':b,'k':k,'df':k-1,'Fr':raw,'C_emp':C,'Fr_cor':adj,
         'X2crit':PROB.chi_inv(1-alpha,k-1),'p_chi':pchi,
         'p_cor':pcor,'p_exacto':pex,'p':p,'metodo':method,'emp_t':tie}
    for j in range(k):out['R'+str(j+1)]=totals[j];out['Rm'+str(j+1)]=totals[j]/b
    return out
