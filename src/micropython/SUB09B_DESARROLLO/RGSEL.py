# Adapted from the audited PC4CAL.selection, with the same candidate order.
import math
import PC4CAL as C
import REG7CAL as S


def selection(y,columns,method,enter=.05,remove=.10,intercept=True):
    C.probability(enter)
    C.probability(remove)
    k = len(columns)
    if not 1<=k<=7 or method not in ('todos','forward','backward','stepwise','t'):
        raise ValueError('Metodo o k invalido')
    if method=='stepwise' and enter>remove:
        raise ValueError('Entrada <= salida')
    if not 2 <= len(y) <= 40 or any(len(col)!=len(y) for col in columns):
        raise ValueError('Dimensiones invalidas')
    cache = {}
    events = []
    allcols = tuple(range(k))

    def model(indices):
        if indices not in cache:
            try:
                selected = [columns[i] for i in indices]
                if not intercept and not selected:
                    yy = C.dot(y,y)
                    m = {'n':len(y),'p':0,'SSE':yy,'MSE':yy/len(y),
                         'R2':0. if yy else None,'R2aj':None,'gl':len(y)}
                else:
                    if any(min(col)==max(col) for col in selected):
                        raise ValueError('Regresor constante')
                    m = C.fit(y,selected,intercept) if len(selected)<=4 else S.fit(y,selected,intercept,7)
                cache[indices] = {key:m[key] for key in
                                  ('n','p','SSE','MSE','R2','R2aj','gl')}
            except ValueError:
                cache[indices] = None
        return cache[indices]

    def compare(smaller,larger,alpha):
        a,b = model(smaller),model(larger)
        if a is None or b is None or b['SSE']<=0:
            return None
        ss = max(a['SSE'],b['SSE'])
        return C.partial(ss,b['SSE'],b['n'],a['p'],b['p'],alpha)

    full = model(allcols)
    chosen = allcols if method=='backward' else ()
    seen = []
    if method=='todos':
        for mask in range(1<<k):
            model(tuple(i for i in allcols if mask & (1<<i)))
        chosen = None
    while chosen is not None:
        if chosen in seen:
            events.append(('ciclo',chosen,None,None,True,len(seen)+1))
            break
        seen.append(chosen)
        done = False
        if method in ('backward','stepwise') and chosen:
            candidates = []
            for i in chosen:
                small = tuple(j for j in chosen if j!=i)
                result = compare(small,chosen,remove)
                candidates.append((i,small,result))
            available = [v for v in candidates if v[2] is not None]
            pick = max(available,key=lambda v:v[2]['p']) if available else None
            for i,small,res in candidates:
                applied = pick is not None and i==pick[0] and res['p']>remove
                events.append(('sale',small,i,res,applied,len(seen)))
            if pick is not None and pick[2]['p']>remove:
                chosen = pick[1]
                done = True
        if done:
            continue
        if method=='backward':
            break
        candidates = []
        for i in allcols:
            if i in chosen:
                continue
            large = tuple(sorted(chosen+(i,)))
            res = compare(chosen,large,enter)
            if res is not None and method=='t':
                fitted = (C.fit(y,[columns[j] for j in large],intercept) if len(large)<=4
                          else S.fit(y,[columns[j] for j in large],intercept,7))
                pos = large.index(i)+int(intercept)
                b = fitted['beta'][pos]
                se = math.sqrt(fitted['cov'][pos][pos])
                res = C.ttest(b/se,fitted['gl'],enter)
                res.update({'Beta candidato':b,'EE beta':se})
            candidates.append((i,large,res))
        available = [v for v in candidates if v[2] is not None]
        pick = min(available,key=lambda v:v[2]['p']) if available else None
        for i,large,res in candidates:
            applied = pick is not None and i==pick[0] and res['p']<=enter
            events.append(('entra',large,i,res,applied,len(seen)))
        if pick is None or pick[2]['p']>enter:
            break
        chosen = pick[1]
    for m in cache.values():
        if m is not None:
            m['MSE completo'] = full['MSE'] if full else None
            m['Cp'] = m['SSE']/full['MSE']-m['n']+2*m['p'] if full and full['MSE']>0 else None
            m['s'] = math.sqrt(m['MSE'])
    return chosen,cache,events


