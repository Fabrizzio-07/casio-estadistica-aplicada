# Calculos para diagnosticos de un ajuste PC4, sin interfaz.
import math
import NUM
import PC4CAL as CAL
import PROB
import RACHAS
import SPEARMAN


def predictors(model):
    start=int(model['intercept'])
    return [[row[j] for row in model['X']] for j in range(start,model['p'])]


def numeric_ties(values):
    # Evita deshacer empates matematicos por el redondeo del ajuste.
    pairs=sorted((values[i],i) for i in range(len(values)))
    tolerance=1e-12*max(abs(v) for v in values)
    anchor=pairs[0][0]
    result=list(values)
    for value,i in pairs:
        if value-anchor>tolerance:
            anchor=value
        result[i]=anchor
    return result


def spearman(x,residuals,alpha=.05,tail=0,squared=False,fitted=False):
    if len(x)!=len(residuals) or len(x)<3:
        raise ValueError('n>=3 pares')
    errors=[e*e if squared else abs(e) for e in residuals]
    x_rank=numeric_ties(x) if fitted else x
    r=SPEARMAN.test(x_rank,numeric_ties(errors))
    rho=r['rho']
    delta=[a-b for a,b in zip(r['rangos_x'],r['rangos_y'])]
    r.update({'magnitud':errors,'d':delta,'sum_d2':sum(v*v for v in delta)})
    if abs(rho)<1:
        t=rho*math.sqrt(r['df']/(1-rho*rho))
        r.update(CAL.ttest(t,r['df'],alpha,tail))
    else:
        # Un p=0 por el limite de la formula no es una calibracion.
        r.update({'t':None,'crit':None,'p':None,'rechaza':None,'alpha':alpha,'cola':tail})
    return r


def chi_test(stat,gl,alpha):
    CAL.probability(alpha)
    p=max(0.0,1-NUM.gammacdf(gl/2,stat/2)) if stat else 1.0
    return {'stat':stat,'gl':gl,'alpha':alpha,'crit':PROB.chi_inv(1-alpha,gl),
            'p':p,'rechaza':p<=alpha}


def heteroscedasticity(model,alpha=.05,classic=False):
    cols=predictors(model)
    if not cols:
        raise ValueError('Sin regresores para BP')
    e2=[e*e for e in model['resid']]
    variance=sum(e2)/len(e2)
    if min(e2)==max(e2):
        raise ValueError('Residuos cuadrados constantes')
    aux=CAL.fit(e2,cols)
    if aux['R2'] is None or variance<=0:
        raise ValueError('Residuos cuadrados constantes')
    stat=aux['SSR']/(2*variance*variance) if classic else aux['n']*aux['SSR']/aux['SST']
    r=chi_test(stat,len(cols),alpha)
    r.update({'aux':aux,'var_ml':variance})
    return r


def jarque_bera(errors,alpha=.05):
    n=len(errors)
    if n<3 or min(errors)==max(errors):
        raise ValueError('Residuos constantes o n<3')
    avg=sum(errors)/n
    z=[v-avg for v in errors]
    m2=sum(v*v for v in z)/n
    if m2<=0:
        raise ValueError('Residuos constantes')
    g1=(sum(v**3 for v in z)/n)/m2**1.5
    excess=(sum(v**4 for v in z)/n)/m2**2-3
    r=chi_test(n*(g1*g1/6+excess*excess/24),2,alpha)
    r.update({'n':n,'media':avg,'m2':m2,'asimetria':g1,'curtosis':excess+3,'exceso':excess})
    return r


def runs(errors,alpha=.05,alt=1,mode=3,cut=0):
    r=RACHAS.test(errors,cut,mode,alpha,alt)
    cut=r['corte']
    r['signos']=['+' if e>cut else ('-' if e<cut else '0') for e in errors]
    squares=sum(e*e for e in errors)
    r['DW']=sum((errors[i]-errors[i-1])**2 for i in range(1,len(errors)))/squares if squares else None
    r['rechaza']=r['p']<=alpha
    return r


def regressor_matrices(columns):
    k=len(columns)
    if not k:
        raise ValueError('Sin regresores')
    n=len(columns[0])
    if n<2 or any(len(v)!=n for v in columns):
        raise ValueError('Dimensiones invalidas')
    avg=[sum(v)/n for v in columns]
    centered=[([v-avg[j] for v in columns[j]] if min(columns[j])<max(columns[j]) else [0.0]*n)
              for j in range(k)]
    sxx=[[CAL.dot(x,y) for y in centered] for x in centered]
    cov=[[v/(n-1) for v in row] for row in sxx]
    scale=[math.sqrt(sxx[j][j]) for j in range(k)]
    corr=[[max(-1.0,min(1.0,sxx[i][j]/(scale[i]*scale[j]))) if scale[i] and scale[j] else None
           for j in range(k)] for i in range(k)]
    return n,avg,centered,sxx,cov,corr,scale


def pearson_test(x,y,alpha=.05):
    n,_,_,sxx,_,corr,_=regressor_matrices([x,y])
    r=corr[0][1]
    if n<3 or r is None:
        raise ValueError('Pearson: datos constantes o n<3')
    if abs(r)==1:
        return {'rho':r,'t':None,'n':n,'Sxy':sxx[0][1]}
    result=CAL.ttest(r*math.sqrt((n-2)/(1-r*r)),n-2,alpha)
    result.update({'rho':r,'n':n,'Sxy':sxx[0][1]})
    return result


def multicollinearity(columns):
    n,avg,centered,sxx,cov,corr,scale=regressor_matrices(columns)
    k=len(columns)
    auxiliary=[]
    for j in range(k):
        if scale[j]==0:
            auxiliary.append({'estado':'Constante: sin VIF'})
            continue
        others=[i for i in range(k) if i!=j and scale[i]>0]
        chosen=others
        try:
            fit=CAL.fit(centered[j],[centered[i] for i in chosen])
        except ValueError:
            # Las columnas redundantes se omiten conservando el espacio ajustado.
            chosen=[]
            fit=CAL.fit(centered[j],[])
            for i in others:
                try:
                    candidate=CAL.fit(centered[j],[centered[q] for q in chosen+[i]])
                except ValueError:
                    continue
                chosen.append(i)
                fit=candidate
        tol=min(1.0,fit['SSE']/sxx[j][j])
        slope=fit['beta'][1:]
        beta=[fit['beta'][0]+avg[j]-CAL.dot(slope,[avg[i] for i in chosen])]+slope
        auxiliary.append({'indices':chosen,'beta':beta,'SSE':fit['SSE'],
                          'R2':1-tol,'VIF':1/tol if tol else None,'tol':tol,
                          'estado':'Colinealidad perfecta' if tol==0 else 'Auxiliar estimada'})
    return {'n':n,'Sxx':sxx,'cov':cov,'Rxx':corr,'aux':auxiliary}
