# B2: rangos promedios con empates; no modifica datos.
def ranks(x):
    indexed=sorted([(x[i],i) for i in range(len(x))])
    result=[0.0]*len(x)
    j=0
    while j<len(x):
        k=j+1
        while k<len(x) and indexed[k][0]==indexed[j][0]:k+=1
        r=(j+1+k)/2.0
        for h in range(j,k):result[indexed[h][1]]=r
        j=k
    return result


def ties(x):
    data=sorted(x); out=[]; i=0
    while i<len(data):
        j=i+1
        while j<len(data) and data[j]==data[i]:j+=1
        if j-i>1:out.append(j-i)
        i=j
    return out


def tie_sum(x):
    return sum(t*t*t-t for t in ties(x))
