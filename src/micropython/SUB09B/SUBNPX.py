"""Bounded permutation reference for Spearman."""
import math


def spearman_exact(x,y,observed,alpha):
    n=len(x)
    centered=[v-(n+1)/2 for v in x]
    target=[v-(n+1)/2 for v in y]
    norm=math.sqrt(sum(v*v for v in centered)*sum(v*v for v in target))
    if norm==0:
        raise ValueError("Rangos constantes")
    used=[False]*n
    state=[0,0]
    histogram={}
    def visit(position,score):
        if position==n:
            state[0]+=1
            value=round(abs(score/norm),12)
            histogram[value]=histogram.get(value,0)+1
            if value>=abs(observed)-1.e-12:
                state[1]+=1
            return
        for i in range(n):
            if not used[i]:
                used[i]=True
                visit(position+1,score+centered[position]*target[i])
                used[i]=False
    visit(0,0.)
    critical=None
    for value in sorted(histogram):
        tail=sum(count for candidate,count in histogram.items()
                 if candidate>=value-1.e-12)/state[0]
        if tail<alpha:
            critical=value
            break
    return state[1]/state[0],critical
