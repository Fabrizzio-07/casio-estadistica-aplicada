# Exactas discretas sin scipy ni itertools. Rangos x2 permiten empates .5.
import math

def comb(n,k):
    if k<0 or k>n:return 0
    if k>n-k:k=n-k
    a=1
    for i in range(1,k+1):a=(a*(n-i+1))//i
    return a

def runs_joint(n1,n2,y1,y2):
    if y1<1 or y2<1 or abs(y1-y2)>1:return 0.0
    mul=2 if y1==y2 else 1
    return mul*comb(n1-1,y1-1)*comb(n2-1,y2-1)/float(comb(n1+n2,n1))

def runs_prob(n1,n2,r):
    p=0.0
    for j in range(1,n1+1):p+=runs_joint(n1,n2,j,r-j)
    return p

def runs_cdf(n1,n2,r):
    return min(1.0,sum(runs_prob(n1,n2,j) for j in range(2,min(r,n1+n2)+1)))

def runs_upper(n1,n2,r):
    return min(1.0,sum(runs_prob(n1,n2,j) for j in range(max(2,r),n1+n2+1)))

def runs_bounds(n1,n2,alpha,alt):
    # alt 1: 2 colas; 2: pocas; 3: muchas
    lo=0;hi=n1+n2+1
    a=alpha/2.0 if alt==1 else alpha
    if alt in (1,2):
        for r in range(2,n1+n2+1):
            if runs_cdf(n1,n2,r)<=a:lo=r
            else:break
    if alt in (1,3):
        for r in range(n1+n2,1,-1):
            if runs_upper(n1,n2,r)<=a:hi=r
            else:break
    return lo,hi

def subdist(weights,maxchoose):
    # Distribution subset total for selecting exactly m elements.
    dp=[{} for unused in range(maxchoose+1)]
    dp[0][0]=1
    used=0
    for w in weights:
        used+=1
        for j in range(min(used,maxchoose),0,-1):
            old=dp[j-1];new=dp[j]
            for s in old:new[s+w]=new.get(s+w,0)+old[s]
    return dp[maxchoose]

def rank_u_cdf(ranks,n1,n2,observed):
    # Exact permutation conditional on pooled observations, including ties.
    weight=[int(2*r+0.5) for r in ranks]
    dp=subdist(weight,n1)
    total=float(comb(n1+n2,n1))
    muadd=n1*n2+n1*(n1+1)/2.0
    lower=0;upper=0
    for rs2,count in dp.items():
        u=muadd-rs2/2.0
        if u<=observed+1e-9:lower+=count
        if u>=observed-1e-9:upper+=count
    return min(1.0,lower/total),min(1.0,upper/total)

def wilcoxon_tail(ranks,observed,upper=False):
    # Each sign combination equally likely; exact even with avg ranks.
    dp={0:1}
    for r in ranks:
        w=int(2*r+0.5)
        new={}
        for s,c in dp.items():
            new[s]=new.get(s,0)+c
            new[s+w]=new.get(s+w,0)+c
        dp=new
    t=int(2*observed+0.5)
    count=0
    for s,c in dp.items():
        if (s>=t if upper else s<=t):count+=c
    return min(1.0,count/float(2**len(ranks)))

def binom_tail(k,n,upper=False):
    from PROB import binom_cdf
    return max(0.0,1.0-binom_cdf(k-1,n,0.5)) if upper else binom_cdf(k,n,0.5)

def rank_u_critical(ranks,n1,n2,alpha,alt):
    # Un unico DP; admite valores medios 0.5 por empate.
    weights=[int(2*r+0.5) for r in ranks]
    dp=subdist(weights,n1)
    total=float(comb(n1+n2,n1))
    pairs=[]
    full=n1*n2
    for rs2,count in dp.items():
        u=full+n1*(n1+1)/2.0-rs2/2.0
        v=min(u,full-u) if alt==1 else (u if alt==2 else full-u)
        pairs.append((v,count))
    pairs.sort()
    limit=alpha if alt==1 else alpha
    cumulative=0.0
    bound=-0.5
    for value,count in pairs:
        cumulative+=count/total
        if cumulative<=limit+1e-12:bound=value
        else:break
    return bound
