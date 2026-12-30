# Kruskal-Wallis; H por formula PDF, con empates (var rangos).
import RANK
import PROB
import NPEX

def _h(rs,ns,N,C):
    raw=12.0/(N*(N+1))*sum(rs[i]*rs[i]/ns[i] for i in range(len(ns)))-3*(N+1)
    return max(0.0,raw/C),max(0.0,raw)

def _assign_exact(ranks,ns,hobs,C):
    # Exhaustiva solo cuando N<=9 y particiones moderadas.
    N=len(ranks);a=len(ns);stats=[0,0]
    def rec(grp,available,rs):
        if grp==a-1:
            s=0.0
            for i in available:s+=ranks[i]
            values=rs+[s]
            h,_=_h(values,ns,N,C)
            stats[0]+=1
            if h>=hobs-1e-9:stats[1]+=1
            return
        need=ns[grp]
        def select(start,remaining,chosen,rr):
            if remaining==0:
                rest=[v for v in available if v not in chosen]
                rec(grp+1,rest,rs+[rr]);return
            for ix in range(start,len(available)-remaining+1):
                v=available[ix]
                select(ix+1,remaining-1,chosen+[v],rr+ranks[v])
        select(0,need,[],0.0)
    rec(0,list(range(N)),[])
    return stats[1]/float(stats[0]),stats[0]

def test(groups,alpha=0.05):
    a=len(groups)
    if a<2 or a>12:raise ValueError('2..12 grupos')
    if any(len(x)<1 for x in groups):raise ValueError('Grupo vacio')
    data=[]; ns=[]
    for g in groups:data+=g;ns.append(len(g))
    N=len(data)
    ranks=RANK.ranks(data)
    rs=[];pos=0
    for n in ns:
        rs.append(sum(ranks[pos:pos+n]));pos+=n
    ties=RANK.tie_sum(data);cf=1-ties/float(N*N*N-N)
    if cf<=0:raise ValueError('Todos iguales')
    h,raw=_h(rs,ns,N,cf)
    pchi=max(0.0,1-PROB.chi_cdf(h,a-1))
    exact=N<=9
    if exact:pex,num=_assign_exact(ranks,ns,h,cf)
    else:pex=None;num=0
    crit=PROB.chi_inv(1-alpha,a-1)
    res={'a':a,'N':N,'df':a-1,'H0':raw,'S2':N*(N+1)/12.0*cf,
         'emp_t':ties,'C_emp':cf,'H':h,'X2crit':crit,'p_chi':pchi,
         'p_exacto':pex,'p':pex if exact else pchi,
         'metodo':'PERM EXACTA' if exact else ('CHI2 APROX CAUT' if min(ns)<5 else 'CHI2 APROX'),
         'n_min':min(ns),'n_max':max(ns)}
    for i in range(a):
        res['n'+str(i+1)]=ns[i];res['R'+str(i+1)]=rs[i]
        res['Rm'+str(i+1)]=rs[i]/ns[i]
    # Bonferroni segun diapositivas; solo informe despues del rechazo.
    if res['p']<=alpha:
        z=PROB.norminv(1-alpha/(a*(a-1.0)))
        res['Zpost']=z
        for i in range(a):
            for j in range(i+1,a):
                diff=abs(rs[i]/ns[i]-rs[j]/ns[j])
                threshold=z*((N*(N+1)/12.0*cf)*(1.0/ns[i]+1.0/ns[j]))**0.5
                label=str(i+1)+'-'+str(j+1)
                res['D'+label]=diff
                res['Lim'+label]=threshold
                res['Sig'+label]=1 if diff>threshold else 0
    return res
