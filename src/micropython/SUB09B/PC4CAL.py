# Complemento PC4. Python y MicroPython; sin dependencias externas.
import math
import MATRIX
import PROB
import REGMATR


def number(value):
    value = float(value)
    if value != value or abs(value) > 1e40:
        raise ValueError('Dato no finito')
    return value


def probability(alpha):
    if not 0 < alpha < 1:
        raise ValueError('Alfa fuera de (0,1)')
    return alpha


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def matvec(a, x):
    return [dot(row,x) for row in a]


def ftest(value, q, gl, alpha):
    probability(alpha)
    if q < 1 or gl < 1 or value < 0:
        raise ValueError('F o gl invalidos')
    # Usar beta incompleta en la cola derecha para evitar resta de CDF.
    import NUM
    p = NUM.betacdf(gl/2.0,q/2.0,gl/(gl+q*value)) if value else 1.0
    return {'F':value,'gl1':q,'gl2':gl,'p':p,'alpha':alpha,
            'crit':PROB.f_inv(1-alpha,q,gl),'rechaza':p<=alpha}


def ttest(value, gl, alpha, tail=0):
    probability(alpha)
    if tail not in (-1,0,1) or gl < 1:
        raise ValueError('Cola o gl invalido')
    if tail == 0:
        p = min(1.0,2*PROB.t_cdf(-abs(value),gl))
        crit = PROB.t_inv(1-alpha/2,gl)
    else:
        p = PROB.t_cdf(-tail*value,gl)
        crit = tail*PROB.t_inv(1-alpha,gl)
    return {'t':value,'gl':gl,'p':p,'alpha':alpha,'crit':crit,
            'cola':tail,'rechaza':p<=alpha}


def metrics(n,k,intercept,sse,yty,sst):
    d = k+int(intercept)
    if d < 1 or n <= d or sse < 0 or yty < 0:
        raise ValueError('gl o SC invalidos')
    if intercept and sst is None:
        raise ValueError('Falta suma de Y')
    sc = sst if intercept else yty
    tol = 1e-8*max(abs(sc),abs(sse),1e-30)
    if sse > sc+tol:
        raise ValueError('SSE mayor al total')
    gl = n-d
    return {'n':n,'k':k,'p':d,'intercept':intercept,'gl':gl,
            'SSE':sse,'MSE':sse/gl,'SST':sc,'SSR':max(0.0,sc-sse),
            'YtY':yty,'SSTc':sst,'R2':1-sse/sc if sc else None,
            'R2aj':1-(sse/gl)/(sc/(n-1)) if intercept and sc else None}


def fit(y, columns, intercept=True):
    n,k = len(y),len(columns)
    p = k+int(intercept)
    if not (1 <= p < n <= REGMATR.MAX_N) or k > REGMATR.MAX_X:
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


def positive_definite(a):
    # Factor de Cholesky tras equilibrar la diagonal.
    n,m = MATRIX.shape(a)
    if n != m or any(a[i][i] <= 0 for i in range(n)):
        raise ValueError('Matriz sin rango')
    scale = [math.sqrt(a[i][i]) for i in range(n)]
    z = [[a[i][j]/(scale[i]*scale[j]) for j in range(n)] for i in range(n)]
    l = [[0.0]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1):
            if abs(z[i][j]-z[j][i]) > 1e-9:
                raise ValueError('Matriz no simetrica')
            v = z[i][j]-dot(l[i][:j],l[j][:j])
            if i == j:
                if v <= 1e-11:
                    raise ValueError('Matriz sin rango')
                l[i][i] = math.sqrt(v)
            else:
                l[i][j] = v/l[j][j]
    return z,scale


def from_products(n,k,intercept,g,b,yy,sy=None):
    g = [[number(v) for v in row] for row in g]
    b = [number(v) for v in b]
    yy = number(yy)
    p = k+int(intercept)
    if not (1<=p<=5 and n>p) or MATRIX.shape(g)!=(p,p) or len(b)!=p:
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


def with_covariance(result):
    mse = result['MSE']
    result['cov'] = [[mse*v for v in row] for row in result['inv']]
    return result


def partial(sse_r,sse_c,n,p_r,p_c,alpha=.05):
    if not 0 <= p_r < p_c < n or not 0 < sse_c <= sse_r:
        raise ValueError('SC o modelos invalidos')
    q,gl = p_c-p_r,n-p_c
    extra, mse = sse_r-sse_c,sse_c/gl
    result = ftest(extra/q/mse,q,gl,alpha)
    result.update({'SSE_R':sse_r,'SSE_C':sse_c,'SC extra':extra,
                   'CM extra':extra/q,'MSE completo':mse,'p_R':p_r,'p_C':p_c,'n':n})
    return result


def anova(model, centered,alpha=.05):
    if centered and not model['intercept']:
        raise ValueError('Centrada: intercepto')
    df = model['p']-int(centered)
    total = model['SSTc'] if centered else model['YtY']
    if total is None:
        raise ValueError('Falta SST para ANOVA')
    ssr = max(0.0,total-model['SSE'])
    rows = [('Reg',ssr,df,ssr/df if df else None),
            ('Error',model['SSE'],model['gl'],model['MSE']),
            ('Total',total,model['n']-int(centered),None)]
    test = ftest(ssr/df/model['MSE'],df,model['gl'],alpha) if df and model['MSE']>0 else None
    return rows,test


def hypothesis(beta,cov,gl,rows,targets,alpha=.05,tail=0):
    beta = [number(v) for v in beta]
    rows = [[number(v) for v in row] for row in rows]
    targets = [number(v) for v in targets]
    cov = [[number(v) for v in row] for row in cov]
    q,p = MATRIX.shape(rows)
    if p!=len(beta) or q>p or len(targets)!=q or MATRIX.shape(cov)!=(p,p):
        raise ValueError('Dimensiones de R o m')
    for i in range(p):
        if cov[i][i] < 0 or any(abs(cov[i][j]-cov[j][i]) >
              1e-9*max(abs(cov[i][j]),abs(cov[j][i]),1e-30) for j in range(i)):
            raise ValueError('Covarianza invalida')
    estimate = matvec(rows,beta)
    w = [v-m for v,m in zip(estimate,targets)]
    gram = MATRIX.mul(MATRIX.mul(rows,cov),MATRIX.transpose(rows))
    z,sc = positive_definite(gram)
    u = [v/s for v,s in zip(w,sc)]
    if q == 1:
        result = ttest(u[0],gl,alpha,tail)
    elif tail == 0:
        result = ftest(dot(u,MATRIX.solve(z,u))/q,q,gl,alpha)
    else:
        raise ValueError('F: solo cola derecha')
    result.update({'dif':w,'cov_R':gram,'estimado':estimate,'referencia':targets,'q':q})
    return result


def interval(model,w,alpha=.05,predict=False):
    probability(alpha)
    w = [number(v) for v in w]
    if len(w)!=model['p'] or model['MSE']<=0:
        raise ValueError('Vector o MCE invalido')
    center = dot(w,model['beta'])
    h = dot(w,matvec(model['inv'],w))
    if h < 0:
        raise ValueError('Leverage invalido')
    se = math.sqrt(model['MSE']*(h+int(predict)))
    t = PROB.t_inv(1-alpha/2,model['gl'])
    return {'centro':center,'h':h,'EE':se,'t crit':t,
            'inf':center-t*se,'sup':center+t*se,
            'alfa':alpha,'gl':model['gl'],'MSE':model['MSE'],'margen':t*se}


def lack_of_fit(model,alpha=.05):
    groups = {}
    for row,y in zip(model['X'],model['Y']):
        key = tuple(row)
        if key not in groups:
            groups[key] = []
        groups[key].append(y)
    g = len(groups)
    pe = sum(sum((v-sum(group)/len(group))**2 for v in group) for group in groups.values())
    gl_pe,gl_lof = model['n']-g,g-model['p']
    if gl_pe<1:
        raise ValueError('Sin replicas: n=g='+str(g))
    if gl_lof<1:
        raise ValueError('Falta ajuste sin gl: g='+str(g)+' p='+str(model['p']))
    if pe<=0:
        raise ValueError('Error puro cero; F indefinida')
    lof = model['SSE']-pe
    if lof < -1e-8*max(model['SSE'],pe,1e-30):
        raise ValueError('SSPE supera SSE')
    lof = max(0.0,lof)
    mspe, mslf = pe/gl_pe,lof/gl_lof
    result = ftest(mslf/mspe,gl_lof,gl_pe,alpha)
    result.update({'n':model['n'],'g':g,'SSPE':pe,'SSLF':lof,'SSE':model['SSE'],
                   'glPE':gl_pe,'glLF':gl_lof,'glE':model['gl'],'MSPE':mspe,'MSLF':mslf})
    return result


def diagnostics(model):
    if 'X' not in model:
        raise ValueError('Se necesitan datos')
    rows = []
    mse = model['MSE']
    for x,e in zip(model['X'],model['resid']):
        h = dot(x,matvec(model['inv'],x))
        a = None
        cook = None
        if mse>0 and 0<=h<1-1e-12:
            a = e/math.sqrt(mse*(1-h))
            cook = a*a*h/(model['p']*(1-h))
        rows.append((h,a,cook))
    vif = None
    if model['intercept']:
        vif = []
        for j in range(1,model['p']):
            col = [x[j] for x in model['X']]
            mean = sum(col)/len(col)
            v = model['inv'][j][j]*sum((x-mean)**2 for x in col)
            vif.append((max(1.0,v),1/max(1.0,v)))
    return rows,vif


def selection(y,columns,method,enter=.05,remove=.10):
    probability(enter)
    probability(remove)
    k = len(columns)
    if not 1<=k<=4 or method not in ('todos','forward','backward','stepwise','t'):
        raise ValueError('Metodo o k invalido')
    if method=='stepwise' and enter>remove:
        raise ValueError('Entrada <= salida')
    cache = {}
    events = []
    allcols = tuple(range(k))

    def model(indices):
        if indices not in cache:
            try:
                m = fit(y,[columns[i] for i in indices])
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
        return partial(ss,b['SSE'],b['n'],a['p'],b['p'],alpha)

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
                fitted = fit(y,[columns[j] for j in large])
                pos = large.index(i)+1
                b = fitted['beta'][pos]
                se = math.sqrt(fitted['cov'][pos][pos])
                res = ttest(b/se,fitted['gl'],enter)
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


def time_codes(n,start=None):
    if n<1 or start not in (None,0,1):
        raise ValueError('Codificacion invalida')
    return [i-(n-1)/2 if start is None else i+start for i in range(n)]


def periodicity(y):
    if not 6<=len(y)<=40:
        raise ValueError('Periodicidad: n 6..40')
    model=fit(y,[time_codes(len(y))])
    r=model['resid']
    energy=dot(r,r)
    if energy<=0 or model['SSE']==0:
        return []
    return [(p,dot(r[p:],r[:-p])/energy) for p in range(2,min(12,len(r)//2)+1)]


def trend_columns(t,degree,kind):
    if kind in ('log','potencia'):
        if min(t)<=0:
            raise ValueError('log(t) exige t>0')
        return [[math.log(v) for v in t]]
    return [[v**j for v in t] for j in range(1,degree+1)]


def series(y,period,multiplicative,degree=1,alpha=.05,kind='polinomio',start=None):
    y=[number(v) for v in y]
    n=len(y)
    if not 2<=period<=12 or n<2*period or n>40 or not 1<=degree<=4:
        raise ValueError('Dos ciclos, n <= 40')
    if kind not in ('polinomio','exponencial','potencia','log'):
        raise ValueError('Tendencia invalida')
    if multiplicative and min(y)<=0:
        raise ValueError('Multiplicativo: Y>0')
    # Media movil centrada de periodo p para estimar T*C.
    centered=[None]*n
    h=period//2
    for i in range(h,n-h):
        if period%2:
            centered[i]=sum(y[i-h:i+h+1])/period
        else:
            centered[i]=(sum(y[i-h+1:i+h])+(y[i-h]+y[i+h])/2)/period
    phases=[[] for _ in range(period)]
    for i in range(n):
        m=centered[i]
        if m is not None:
            phases[i%period].append(y[i]/m if multiplicative else y[i]-m)
    if any(not phase for phase in phases):
        raise ValueError('Faltan fases completas')
    raw=[sum(phase)/len(phase) for phase in phases]
    adj=sum(raw)/period
    season=[v/adj if multiplicative else v-adj for v in raw]
    des=[y[i]/season[i%period] if multiplicative else y[i]-season[i%period]
         for i in range(n)]
    t=time_codes(n,start)
    log_y=kind in ('exponencial','potencia')
    if log_y and min(des)<=0:
        raise ValueError('log(Y des) exige Y>0')
    model=fit([math.log(v) for v in des] if log_y else des,trend_columns(t,degree,kind))
    trend=[math.exp(v) for v in model['fitted']] if log_y else model['fitted']
    cycle=[None]*n
    irregular=[None]*n
    for i in range(n):
        m=centered[i]
        if m is None or (multiplicative and trend[i]<=0):
            continue
        cycle[i]=m/trend[i] if multiplicative else m-trend[i]
        irregular[i]=des[i]/m if multiplicative else des[i]-m
    dif=[y[i]-y[i-period] for i in range(period,n)]
    rat=[y[i]/y[i-period] for i in range(period,n)] if all(v>0 for v in y) else None
    def cv(values):
        if not values or len(values)<2:
            return None
        mean=sum(values)/len(values)
        sd=math.sqrt(sum((v-mean)**2 for v in values)/(len(values)-1))
        return sd/abs(mean) if abs(mean)>1e-10*max(sd,1e-30) else None
    return {'t':t,'E':season,'des':des,'T':trend,'C':cycle,'I':irregular,
            'dif':dif,'razon':rat,'cv_d':cv(dif),'cv_r':cv(rat),'modelo':model,
            'anova_t':anova(model,True,alpha)[1],'multiplicativo':multiplicative,
            'periodo':period,'grado':degree,'tipo_t':kind,'log_y':log_y,
            'conteos':[len(phase) for phase in phases]}


def forecast(result,horizon):
    if horizon<1:
        raise ValueError('Horizonte >= 1')
    t=result['t'][-1]+horizon
    beta=result['modelo']['beta']
    trend=dot(beta,[1.0]+[row[0] for row in trend_columns([t],result['grado'],result['tipo_t'])])
    if result['log_y']:
        trend=math.exp(trend)
    index=(len(result['t'])+horizon-1)%result['periodo']
    effect=result['E'][index]
    if result['multiplicativo'] and trend<=0:
        raise ValueError('T futura no positiva')
    return trend*effect if result['multiplicativo'] else trend+effect
