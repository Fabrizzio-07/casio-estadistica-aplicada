# Entrada del complemento PC4 de FX-CG50.
import math
import PROB
import PANT
import PC4DATA as DATA
import PC4CAL as CAL
from PC4DATA import Cancel, read_vector as vector, read_matrix as matrix

MODE = 2
DIGITS = 4
SLOTS = [None,None,None]
SUMMARIES = []
SELECTION_DATA = None
SELECTION_RESULTS = {}
METHODS = ('todos','stepwise','forward','backward','t')
METHOD_NAMES = ('Todos','Stepwise F','Forward','Backward','Progresivo t')
SELECTION_FIELDS = ('n','p','gl','SSE','MSE','s','R2','R2aj','MSE completo','Cp')


def num(label,kind='float'):
    return DATA.number([label],kind)


def yes(title):
    choice=PANT.choice(title,['Si','No'])
    if choice==0:
        raise Cancel()
    return choice==1


def model_action(title,labels,actions):
    while True:
        choice=PANT.choice(title,labels)
        if choice==0:
            return
        try:
            actions[choice-1]()
        except Cancel:
            continue
        return


def enum(label,lo,hi):
    return DATA.integer(label,lo,hi)


def alpha():
    v=PANT.ask(['Alfa (EXE=0.05)'],'Alfa o x: ')
    if v.lower()=='x':
        raise Cancel()
    return CAL.probability(float(v) if v else .05)


def fmt(x):
    if isinstance(x,float):
        if 0<abs(x)<10**(-DIGITS) or abs(x)>=1e8:
            return '%.3e'%x
        return ('%.'+str(DIGITS)+'f')%x
    if isinstance(x,(list,tuple)):
        return ' '.join(fmt(v) for v in x)
    return '-' if x is None else str(x)


def values(title,d):
    PANT.notice([title]+[key+' '+fmt(value) for key,value in d.items()])


def report(title,detail,quick):
    if MODE==1:
        PANT.notice([title]+quick)
        if PANT.choice(title,['Ver desarrollo'])!=1:
            return
    PANT.notice([title]+detail)


def contrast(title,result,alternative,detail=None,interpretation=None,heading='CONTRASTE',assumptions=None):
    detail=list(detail or [])
    if result is None:
        report(title,detail+['Prueba indefinida'],['Prueba indefinida'])
        return
    if 'F' in result:
        distribution='F(%s,%s)'%(result['gl1'],result['gl2'])
        rule='RR: F_calc >= F_crit'
        statistic='F calculada '+fmt(result['F'])
    else:
        distribution='t(%s)'%result['gl']
        rule={-1:'RR: t_calc <= t_crit',0:'RR: |t_calc|>=t_crit',1:'RR: t_calc >= t_crit'}[result['cola']]
        statistic='t calculada '+fmt(result['t'])
    decision='Rechazar H0' if result['rechaza'] else 'No rechazar H0'
    if interpretation is None:
        interpretation=('Evidencia contra H0','Evidencia insuficiente contra H0')
    conclusion=interpretation[0 if result['rechaza'] else 1]
    pvalue='P-valor '+fmt(result['p'])
    if assumptions is None:
        assumptions=['Errores independientes','Varianza constante','Normalidad del error','Revisar diseno y rango']
    lines=detail+[heading]+alternative+[distribution,'Alfa '+fmt(result['alpha']),
           statistic,'Valor critico '+fmt(result['crit']),rule,pvalue,decision,conclusion,
           'Supuestos y alcance:']+assumptions
    if MODE==3:
        lines+=['Rechazo: evidencia','contra H0. La falta','de rechazo no prueba H0.']
    report(title,lines,[statistic,distribution,pvalue,decision])


def table_row(name,sc,gl,cm=None,f=None,labels=('SC','gl','CM')):
    return [name,labels[0]+' '+fmt(sc),labels[1]+' '+str(gl),
            labels[2]+' '+fmt(cm),'F '+fmt(f)]


def indexed_values(label,items):
    if items and isinstance(items[0],list):
        lines=[label+' (fila,col.)']
        for i in range(len(items)):
            row=items[i]
            for j in range(len(row)):
                lines.append('(%d,%d) %s'%(i+1,j+1,fmt(row[j])))
        return lines
    return [label]+['[%d] %s'%(i+1,fmt(items[i])) for i in range(len(items))]


def transform(y,columns):
    response=y[:]
    derived=[x[:] for x in columns]
    while True:
        ch=PANT.choice('TRANSFORMACIONES',['Log Y','Derivar columna X','Interaccion X1*X2','Aceptar diseno'])
        if ch==0:
            raise Cancel()
        if ch==4:
            return response,derived
        if ch==1:
            if min(response)<=0:
                raise ValueError('Log: Y debe ser >0')
            response=[math.log(v) for v in response]
        elif ch==2:
            if not derived:
                raise ValueError('Sin regresores')
            j=enum('Columna fuente',1,len(derived))-1
            x=derived[j]
            op=PANT.choice('CREAR COLUMNA',['Potencia entera','Log X','Exp X','Dummy X=valor'])
            if op==0:
                continue
            if op==1:
                power=enum('Potencia 1..6',1,6)
                col=[v**power for v in x]
            elif op==2:
                if min(x)<=0:
                    raise ValueError('Log: X debe ser >0')
                col=[math.log(v) for v in x]
            elif op==3:
                col=[math.exp(v) for v in x]
            else:
                level=num('Nivel indicador')
                col=[float(v==level) for v in x]
            try:
                replace=yes('Reemplazar X derivada?')
            except Cancel:
                continue
            if replace:
                derived[j]=col
            elif len(derived)<4:
                derived.append(col)
            else:
                raise ValueError('Max 4 X derivadas')
        else:
            if len(derived)<2 or len(derived)>=4:
                raise ValueError('2 a 3 X requeridas')
            a=enum('Primera X',1,len(derived))-1
            b=enum('Segunda X',1,len(derived))-1
            derived.append([x*y for x,y in zip(derived[a],derived[b])])


def raw():
    y,columns=DATA.dataset()
    if yes('Crear transformadas?'):
        response,design=transform(y,columns)
    else:
        response,design=y,columns
    mode=PANT.choice('INTERCEPTO',['Agregar','Sin intercepto','Primera X ya es 1'])
    if mode==0:
        raise Cancel()
    if mode==3:
        if not design or any(value!=1 for value in design[0]):
            raise ValueError('Primera X debe ser 1')
        design=design[1:]
    try:
        model=CAL.fit(response,design,mode!=2)
    except ValueError as error:
        if str(error) in ('X colineal','X constante/cero'):
            import PC4SUP
            if PANT.choice('Diseno sin rango',['Revisar colinealidad'])==1:
                PC4SUP.show_collinearity(design)
            raise Cancel()
        raise
    model['origen_y']=y
    model['origen_x']=columns
    return model


def products():
    n=enum('Numero observaciones',2,9999)
    k=enum('Numero de regresores',0,4)
    intercept=yes('Incluye intercepto?')
    p=k+int(intercept)
    if p==0:
        raise ValueError('Sin parametros')
    g=matrix('Fila Xtx ',p,p)
    b=vector('Vector Xty',p)
    yy=num('Yty')
    return CAL.from_products(n,k,intercept,g,b,yy)


def save(model):
    ch=PANT.choice('GUARDAR',['Modelo completo','Resumen del modelo'])
    if ch==0:
        return
    if ch==2:
        if len(SUMMARIES)>=12:
            raise ValueError('Max 12 resumenes')
        SUMMARIES.append({key:model[key] for key in ('n','p','SSE','MSE','R2','R2aj')})
        PANT.notice(['Resumen RAM '+str(len(SUMMARIES))])
        return
    slot=enum('Guardar modelo 1..3',1,3)-1
    if SLOTS[slot] is not None and not yes('Sobrescribir modelo?'):
        return
    SLOTS[slot]=model
    PANT.notice(['Modelo RAM '+str(slot+1)])


def show_anova(model,centered,a):
    rows,test=CAL.anova(model,centered,a)
    f=test['F'] if test else None
    _,ssr,glr,msr=rows[0]
    _,sse,gle,mse=rows[1]
    detail=['Fuente: SC, gl, CM, F']
    detail+=table_row('Regresion',ssr,glr,msr,f,('SSR (SC)','glR','MSR (CM)'))
    detail+=table_row('Error',sse,gle,mse,None,('SSE (SC)','glE','MSE (CM)'))
    total=rows[2][1]
    detail+=['Total','SST (SC) '+fmt(total),'glT '+str(rows[2][2]),
             'R2 '+fmt(1-model['SSE']/total if total else None)]
    if centered:
        detail+=['R2 ajustado '+fmt(model['R2aj'])]
    contrast('ANOVA centrada' if centered else 'ANOVA no centrada',test,
             ['H0: pendientes=0' if centered else 'H0: todo beta=0','H1: al menos uno !=0'],
             detail,('Al menos un coeficiente contrastado aporta al modelo.',
                     'Evidencia insuficiente de aporte conjunto.'),'CONTRASTE GLOBAL')


def anova(model):
    centered=model['intercept'] and yes('ANOVA centrada?')
    if (model['SSTc'] if centered else model['YtY']) is None:
        PANT.notice(['SST no disponible'])
        return
    show_anova(model,centered,alpha())


def hypothesis(model=None):
    if model is None:
        p=enum('Parametros p',1,5)
        b=vector('Beta estimado',p)
        cov=matrix('Fila Cov ',p,p)
        gl=enum('gl residuales',1,9999)
    else:
        p,b,cov,gl=model['p'],model['beta'],model['cov'],model['gl']
    q=enum('Restricciones (q)',1,p)
    rows=matrix('Fila R ',q,p)
    targets=vector('Vector m',q)
    tail=enum('Cola -1 izq 0bi 1der',-1,1) if q==1 else 0
    result=CAL.hypothesis(b,cov,gl,rows,targets,alpha(),tail)
    alt={-1:'H1: R beta < m',0:'H1: R beta != m',1:'H1: R beta > m'}
    detail=['Restricciones q '+str(q)]
    detail+=indexed_values('R beta estimado',result['estimado'])
    detail+=indexed_values('m bajo H0',result['referencia'])
    detail+=indexed_values('R beta - m',result['dif'])
    detail+=indexed_values('Cov(R beta)',result['cov_R'])
    contrast('Hipotesis general',result,['H0: R beta = m',alt[tail]],detail)


def results(model):
    while True:
        ch=PANT.choice('MATRICES Y AJUSTE',['Datos y productos','Beta y covarianza','Ajustados y residuos','Origen de datos'])
        if ch==0:
            return
        names=(('X','Y','XtX','XtY','YtY'),('beta','inv','cov'),
               ('fitted','resid'),('origen_y','origen_x'))[ch-1]
        lines=[]
        for key in names:
            if key not in model:
                continue
            item=model[key]
            if isinstance(item,list):
                lines.extend(indexed_values(key,item))
            else:
                lines.append(key+' '+fmt(item))
        PANT.notice(lines or ['No hay datos crudos'])


def residual_tests(model):
    import PC4SUP
    PC4SUP.menu(model)


def individual_t(model):
    a=alpha()
    lines=['H0: beta_j=0','H1: beta_j !=0','gl '+str(model['gl']),'Alfa '+fmt(a)]
    quick=[]
    shift=int(model['intercept'])
    coefficients=model['beta']
    for j in range(len(coefficients)):
        b=coefficients[j]
        variance=model['cov'][j][j]
        label='Beta '+str(j+1-shift)
        lines.append(label+' = '+fmt(b))
        if variance>0:
            ee=math.sqrt(variance)
            r=CAL.ttest(b/ee,model['gl'],a)
            decision='Rechazar H0' if r['rechaza'] else 'No rechazar H0'
            quick+=[label,'P-valor '+fmt(r['p']),decision]
            lines+=['EE '+fmt(ee),'t calculada '+fmt(r['t']),
                    'P-valor '+fmt(r['p']),'RR: |t_calc|>=t_crit','t_crit '+fmt(r['crit']),decision]
        else:
            lines.append('Sin EE positivo')
            quick+=[label,'Sin EE positivo']
    report('t individuales',lines,quick)


def show_interval(model,action):
    w=vector('Vector x0 o c',model['p'])
    if action!=3 and model['intercept'] and w[0]!=1:
        raise ValueError('x0 inicia con 1')
    r=CAL.interval(model,w,alpha(),action==2)
    title=['IC media','IP futuro','IC linear de beta'][action-1]
    quick=['Centro '+fmt(r['centro']),'Inferior '+fmt(r['inf']),'Superior '+fmt(r['sup'])]
    detail=quick+[key+' '+fmt(r[key]) for key in ('alfa','gl','MSE','h','EE','t crit','margen')]
    detail+=indexed_values('c' if action==3 else 'x0',w)
    report(title,detail,quick)


def model_menu(model):
    lines=[key+' '+fmt(model[key]) for key in ('n','k','SSE','MSE','R2','R2aj')]
    shift=int(model['intercept'])
    coefficients=model['beta']
    beta=['Beta '+str(j+1-shift)+' = '+fmt(coefficients[j]) for j in range(len(coefficients))]
    routes=['Al cerrar: MODELO PC4','ANOVA / F global: 1>1','Intervalos: 2>1,2,3',
            'Supuestos: 2>4','Falta ajuste: 2>4>1>1','Matrices: 3>1']
    report('Ajuste PC4',lines+beta+routes,['SSE '+fmt(model['SSE'])]+beta+routes)
    while True:
        ch=PANT.choice('MODELO PC4',['ANOVA / H general','IC e IP / residuos','Matrices / guardar','Configurar'])
        if ch==0:
            return
        if ch==1:
            model_action('CONTRASTES',['ANOVA','R beta = m','t individuales'],
                         (lambda:anova(model),lambda:hypothesis(model),lambda:individual_t(model)))
        elif ch==2:
            model_action('INTERVALOS / DIAG',['IC media','IP futuro','IC linear de beta','Residuos'],
                         (lambda:show_interval(model,1),lambda:show_interval(model,2),
                          lambda:show_interval(model,3),lambda:residual_tests(model)))
        elif ch==3:
            model_action('DATOS DEL MODELO',['Consultar matrices','Guardar en ranura'],
                         (lambda:results(model),lambda:save(model)))
        else:
            settings()


def compare_summary():
    n=enum('Misma n y misma Y',2,9999)
    if not yes('Mismos datos/anidados?'):
        return
    pr=enum('p restringido',0,n-1)
    pc=enum('p completo',pr+1,n-1)
    sr=num('SSE restringido')
    sc=num('SSE completo')
    r=CAL.partial(sr,sc,n,pr,pc,alpha())
    detail=[key+' '+fmt(r[key]) for key in
            ('n','p_R','p_C','SSE_R','SSE_C','SC extra','CM extra','MSE completo')]
    contrast('F parcial anidados',r,['H0: restric. validas','H1: no todas validas'],detail)


def summary():
    model_action('RESUMENES PC4',['Productos Xtx Xty Yty','Beta y Cov para R',
                                 'SSE de anidados','Reconstruir ANOVA'],
                 (lambda:model_menu(products()),hypothesis,compare_summary,summary_anova))


def summary_anova():
    n=enum('Numero de datos',2,9999)
    k=enum('Numero de regresores',0,4)
    intercept=yes('Incluye intercepto?')
    centered=intercept and yes('SST es centrada?')
    source=PANT.choice('DATOS DISPONIBLES',['SST y otro dato','MSE y R2'])
    if source==0:
        return
    df=n-k-int(intercept)
    if df<=0:
        raise ValueError('gl residuales <=0')
    if source==2:
        mse=num('MSE')
        r2=num('R2 proporcion')
        if mse<=0 or not 0<=r2<1:
            raise ValueError('Requiere MSE>0/R2<1')
        sse=mse*df
        sc=sse/(1-r2)
    else:
        sc=num('SST reportada')
        if sc<0:
            raise ValueError('SST negativa')
        ch=PANT.choice('SEGUNDO DATO',['SSE','SSR','MSE','R2'])
        if ch==0:
            return
        v=num('R2 proporcion' if ch==4 else 'Segundo dato')
        sse=(v,sc-v,v*df,sc*(1-v))[ch-1]
    rawtotal=sc if not centered else None
    if intercept and not centered:
        sy=num('Suma Y')
        sst=sc-sy*sy/n
        if sst<0:
            raise ValueError('SCT centrada negativa')
    else:
        sst=sc if centered else None
    m=CAL.metrics(n,k,intercept,sse,sc,sst)
    m['YtY']=rawtotal
    for centered in (False,True):
        if (centered and m['SSTc'] is not None) or (not centered and rawtotal is not None):
            show_anova(m,centered,alpha())


def model_label(indices):
    return ' '.join('X'+str(i+1) for i in indices) or 'Solo intercepto'


def selection_metrics(m):
    if m is None:
        return ['Sin ajuste estimable']
    return [key+' '+fmt(m[key]) for key in SELECTION_FIELDS]


def compare_selections():
    if not SELECTION_RESULTS:
        PANT.notice(['Sin resultados aun'])
        return
    lines=['Misma Y y mismas filas','Comparar R2aj y Cp',
           'Menor Cp: orientativo']
    quick=[]
    for method,name in zip(METHODS,METHOD_NAMES):
        if method not in SELECTION_RESULTS:
            continue
        chosen,models,enter,remove=SELECTION_RESULTS[method]
        lines.append(name)
        if method in ('stepwise','forward','t'):
            lines.append('Alfa entra '+fmt(enter))
        if method in ('stepwise','backward'):
            lines.append('Alfa sale '+fmt(remove))
        if method=='todos':
            # Todos evalua candidatos; no elige un modelo automaticamente.
            for idx in sorted(models):
                lines.append(model_label(idx))
                lines.extend(selection_metrics(models[idx]))
            quick+=['Subconjuntos '+str(len(models))]
        else:
            label=model_label(chosen) if chosen is not None else 'Sin ganador'
            m=models.get(chosen)
            quick+=[name,label,'Cp '+fmt(m['Cp']) if m else 'Sin ajuste estimable']
            lines.append(label)
            lines.extend(selection_metrics(m))
    report('Comparar resultados',lines,quick)


def run_selection(y,cols,method):
    enter=.05
    remove=.10
    if method in ('forward','stepwise','t'):
        enter=CAL.probability(num('Alfa entra (0=.05)') or enter)
    if method in ('backward','stepwise'):
        remove=CAL.probability(num('Alfa sale (0=.10)') or remove)
    chosen,models,events=CAL.selection(y,cols,method,enter,remove)
    compared=models if method=='todos' else {chosen:models.get(chosen)}
    summary={idx:{key:m[key] for key in SELECTION_FIELDS} if m else None for idx,m in compared.items()}
    SELECTION_RESULTS[method]=(chosen,summary,enter,remove)
    lines=['Mismos Y y filas','n = '+str(len(y))]
    if events:
        if method in ('stepwise','forward','t'):
            lines+=['Entrada: p <= alfa','Alfa entrada '+fmt(enter)]
        if method in ('stepwise','backward'):
            lines+=['Salida: p > alfa','Alfa salida '+fmt(remove)]
        last_step=0
        for action,idx,i,res,pick,step in events:
            if step!=last_step:
                lines.append('Iteracion '+str(step))
                last_step=step
            lines.append(action+' X'+str(i+1) if i is not None else action)
            lines.append('Modelo '+model_label(idx))
            if res:
                s='F' if 'F' in res else 't'
                lines+=[s+' calculada '+fmt(res[s]),'P-valor '+fmt(res['p']),
                        'Valor critico '+fmt(res['crit'])]
                if 'F' in res:
                    lines+=['gl num '+str(res['gl1']),'gl den '+str(res['gl2'])]
                    lines.extend(key+' '+fmt(res[key]) for key in
                                 ('SSE_R','SSE_C','SC extra','CM extra','MSE completo'))
                else:
                    lines+=['gl '+str(res['gl']),'Beta '+fmt(res['Beta candidato']),
                            'EE beta '+fmt(res['EE beta'])]
                lines.append('Aplicado' if pick else 'No aplicado')
            else:
                lines.append('Sin prueba o ciclo')
    lines+=['Modelos evaluados','Cp usa MSE completo']
    for idx in sorted(models):
        lines.append(model_label(idx))
        lines.extend(selection_metrics(models[idx]))
    if chosen is not None:
        quick=['Modelo resultante',model_label(chosen)]
        m=models.get(chosen)
        quick+=['Cp '+fmt(m['Cp'])] if m else ['Sin ajuste estimable']
    else:
        quick=['Modelos evaluados '+str(len(models)),'Comparar Cp y R2aj']
    report(METHOD_NAMES[METHODS.index(method)],lines+quick,quick)
    if chosen is not None and models.get(chosen) and yes('Abrir modelo final?'):
        model_menu(CAL.fit(y,[cols[i] for i in chosen]))


def select_models():
    global SELECTION_DATA
    data=DATA.dataset(require_x=True)
    while True:
        if data is not SELECTION_DATA:
            SELECTION_DATA=data
            SELECTION_RESULTS.clear()
        y,cols=data
        ch=PANT.choice('SELECCION n='+str(len(y))+' X='+str(len(cols)),
                       ['Todos los subconj.','Stepwise F','Forward / Backward','Mas opciones'])
        if ch==0:
            return
        try:
            if ch==3:
                a=PANT.choice('F PARCIAL',['Forward','Backward'])
                if a:
                    run_selection(y,cols,('forward','backward')[a-1])
            elif ch==4:
                a=PANT.choice('SELECCION PC4',['Progresivo t','Comparar resultados','Cambiar datos'])
                if a==1:
                    run_selection(y,cols,'t')
                elif a==2:
                    compare_selections()
                elif a==3:
                    data=DATA.dataset(require_x=True)
            else:
                run_selection(y,cols,('todos','stepwise')[ch-1])
        except Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError) as err:
            PANT.notice(['Entrada o calculo',str(err)])


def time_series():
    y=vector('Serie de tiempo',lo=4,hi=40)
    if yes('Comparar rezagos?'):
        candidates=CAL.periodicity(y)
        PANT.notice(['ACF de residuos','Tras tendencia lineal','Rezago / autocorr']
                    +[fmt(pair) for pair in candidates])
    period=enum('Periodo candidato',2,12)
    mode=PANT.choice('ESQUEMA',['Aditivo','Multiplicativo'])
    if mode==0:
        return
    spec=PANT.choice('TENDENCIA',['Polinomica','Exponencial','Potencia','Y vs log(t)'])
    if spec==0:
        return
    kind=('polinomio','exponencial','potencia','log')[spec-1]
    degree=enum('Grado tendencia',1,4) if spec==1 else 1
    start=None
    if spec==2:
        start=enum('Inicio t: 0 o 1',0,1)
    elif spec>=3:
        start=1
    a=alpha()
    s=CAL.series(y,period,mode==2,degree,a,kind,start)
    lines=['p='+str(period),'CV diferencias '+fmt(s['cv_d']),
           'CV razones '+fmt(s['cv_r']),'Factores normalizados']
    lines.extend(str(i+1)+' '+fmt(s['E'][i]) for i in range(len(s['E'])))
    PANT.notice(lines)
    contrast('F tendencia',s['anova_t'],['H0: pendientes=0','H1: alguna !=0',
                 'Escala log(Y des)' if s['log_y'] else 'Escala Y des'])
    while True:
        ch=PANT.choice('SERIES PC4',['Componentes','Pronostico','Estacionalidad','Grafico / tendencia'])
        if ch==0:
            return
        if ch==1:
            lines=['t Y E T C I Y des']
            for i in range(len(s['t'])):
                lines.append(fmt([s['t'][i],y[i],s['E'][i%period],s['T'][i],s['C'][i],s['I'][i],s['des'][i]]))
            PANT.notice(lines)
        elif ch==2:
            h=enum('Horizonte',1,99)
            d={'h':h,'Y futura':CAL.forecast(s,h)}
            if s['log_y']:
                d['Escala']='Mediana si simetria log'
            values('Pronostico puntual',d)
        elif ch==3:
            season_tests(y,period)
        else:
            action=PANT.choice('SERIE Y TENDENCIA',['Grafico dispersion','Abrir ajuste','Otra X sobre Y des','Cajas por fase'])
            if action==1:
                scatter(y)
            elif action==2:
                model_menu(s['modelo'])
            elif action==3:
                amount=enum('Regresores extra',1,3)
                t=CAL.time_codes(len(y))
                columns=[t]+[vector('X extra '+str(j+1),len(y)) for j in range(amount)]
                model_menu(CAL.fit(s['des'],columns))
            elif action==4:
                boxplot([y[j::period] for j in range(period)])


def scatter(y):
    import casioplot
    lo,hi=min(y),max(y)
    span=hi-lo or 1
    casioplot.clear_screen()
    for i in range(len(y)):
        v=y[i]
        x=15+int(340*i/(len(y)-1))
        z=160-int(140*(v-lo)/span)
        casioplot.set_pixel(x,z,(0,0,0))
        casioplot.set_pixel(x+1,z,(0,0,0))
        casioplot.set_pixel(x,z+1,(0,0,0))
    casioplot.draw_string(10,1,'Y observada vs tiempo',(0,0,0),'small')
    casioplot.show_screen()


def boxplot(groups):
    import casioplot
    low=min(min(g) for g in groups)
    high=max(max(g) for g in groups)
    span=high-low or 1
    casioplot.clear_screen()
    casioplot.draw_string(10,1,'Cajas por fase (min-max)',(0,0,0),'small')
    for i in range(len(groups)):
        v=sorted(groups[i])
        def quantile(p):
            position=(len(v)-1)*p
            j=int(position)
            return v[j]+(v[min(j+1,len(v)-1)]-v[j])*(position-j)
        limits=[v[0],quantile(.25),quantile(.5),quantile(.75),v[-1]]
        a,b,m,c,d=[160-int(135*(item-low)/span) for item in limits]
        x=16+int(340*(i+.5)/len(groups))
        ink=(0,0,0)
        for z in range(d,a+1):
            casioplot.set_pixel(x,z,ink)
        for z in range(c,b+1):
            casioplot.set_pixel(x-6,z,ink)
            casioplot.set_pixel(x+6,z,ink)
        for z in (a,b,m,c,d):
            for j in range(x-6,x+7):
                casioplot.set_pixel(j,z,ink)
        casioplot.draw_string(x-3,166,str(i+1),ink,'small')
    casioplot.show_screen()


def season_tests(y,period):
    ch=PANT.choice('FASE ESTACIONAL',['ANOVA de fases','Kruskal-Wallis','Dummy + tendencia'])
    if ch==0:
        return
    a=alpha()
    groups=[y[j::period] for j in range(period)]
    if ch==3:
        if period>4:
            PANT.notice(['Dummy + tendencia','maximo 4 fases'])
            return
        t=CAL.time_codes(len(y))
        columns=[t]+[[float(i%period==j) for i in range(len(y))] for j in range(1,period)]
        full=CAL.fit(y,columns)
        red=CAL.fit(y,[t])
        r=CAL.partial(max(red['SSE'],full['SSE']),full['SSE'],len(y),red['p'],full['p'],a)
        contrast('Dummy por fase',r,['H0: efecto fase=0','H1: alguna fase !=0',
                 'Control: tendencia','Revise dependencia'])
    elif ch==2:
        import KRUSKAL
        r=KRUSKAL.test(groups,a)
        p=r['p']
        gl=period-1
        lines=['H0: distrib. iguales','H1: alguna distinta','Grupos independientes',
               r['metodo'],'H '+fmt(r['H']),'alfa '+fmt(a)]
        if r['p_exacto'] is None:
            lines+=['Chi2 gl '+str(gl),'RR: H_calc >= H_crit','H_crit '+fmt(PROB.chi_inv(1-a,gl))]
        else:
            lines+=['Permutacion exacta','RR: p <= alfa']
        PANT.notice(lines+['p '+fmt(p),'Rechazar H0' if p<=a else 'No rechazar H0'])
    else:
        mean=sum(y)/len(y)
        group_means=[sum(g)/len(g) for g in groups]
        sb=sum(len(g)*(m-mean)**2 for g,m in zip(groups,group_means))
        sw=sum(sum((v-m)**2 for v in g) for g,m in zip(groups,group_means))
        r=CAL.partial(sw+sb,sw,len(y),1,period,a)
        contrast('ANOVA por fase',r,['H0: medias iguales','H1: alguna distinta',
                 'Indep., normal, var','comun; vigile tendencia'])


def settings():
    global MODE,DIGITS
    ch=PANT.choice('MODO DE RESULTADOS',['Rapido','Desarrollo','Teoria'])
    if ch:
        try:
            digits=enum('Decimales (0..8)',0,8)
        except Cancel:
            return
        MODE,DIGITS=ch,digits


def regression():
    model_action('REGRESION PC4',['Datos de regresion','Resumidos / ANOVA','Modelos RAM','Listas RAM'],
                 (lambda:model_menu(raw()),summary,stored_models,manage_lists))


def stored_models():
    action=PANT.choice('MODELOS RAM',['Abrir ranura','Ver resumenes'])
    if action==1:
        i=enum('Ranura 1..3',1,3)-1
        if SLOTS[i] is None:
            raise ValueError('Ranura vacia')
        model_menu(SLOTS[i])
    elif action==2:
        for i in range(len(SUMMARIES)):
            values('Resumen '+str(i+1),SUMMARIES[i])


def manage_lists():
    import DATOS
    DATOS.manage()


def main():
    while True:
        ch=PANT.choice('PC4 COMPLEMENTO',['Regresion','Seleccion','Series','Modo / catalogo'])
        if ch==0:
            return
        try:
            if ch==1:
                regression()
            elif ch==2:
                select_models()
            elif ch==3:
                time_series()
            else:
                action=PANT.choice('PC4 CONSULTA',['Modo y decimales','Buscar formula'])
                if action==1:
                    settings()
                elif action==2:
                    try:
                        import PC4FORM
                    except ImportError:
                        PANT.notice(['Catalogo no instalado'])
                    else:
                        route=PC4FORM.main()
                        if route=='regresion':
                            regression()
                        elif route=='seleccion':
                            select_models()
                        elif route=='series':
                            time_series()
        except Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError,TypeError,ImportError) as err:
            PANT.notice(['Entrada o calculo',str(err)])
        except MemoryError:
            PANT.notice(['Sin memoria RAM'])


if __name__=='__main__':
    main()
