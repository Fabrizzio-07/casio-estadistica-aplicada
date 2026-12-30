# Pantallas de validacion del modelo PC4.
import KS
import PANT
import PC4CAL as CAL
import PC4PY as UI
import PC4VAL as VAL

TOPICS=('Linealidad','Homogeneidad','Homocedasticidad','Independencia','Normalidad','Multicolinealidad')


def remember(model,topic,method,a,stat,p,decision,meaning,limit):
    if 'validacion' not in model:
        model['validacion']={}
    model['validacion'][(topic,method)]=(a,stat,p,decision,meaning,limit)


def decision(r):
    return 'Rechazar H0' if r['rechaza'] else 'No rechazar H0'


def summary(model):
    data=model.get('validacion',{})
    lines=['RESUMEN DE SUPUESTOS']
    for topic in TOPICS:
        lines.append(topic)
        methods=sorted(key[1] for key in data if key[0]==topic)
        if not methods:
            lines.append('Pendiente')
        for method in methods:
            a,stat,p,out,meaning,limit=data[(topic,method)]
            lines += [method,'Alfa '+UI.fmt(a),'Estad. '+UI.fmt(stat),
                      'P-valor '+UI.fmt(p),out,meaning,limit]
    PANT.notice(lines)


def feature(model):
    cols=VAL.predictors(model)
    j=UI.enum('0 Ajustados, 1..k X',0,len(cols))
    return ('Ajustados',model['fitted']) if j==0 else ('X'+str(j),cols[j-1])


def plot_residuals(x,errors,label):
    try:
        import casioplot
    except ImportError:
        raise ValueError('Sin casioplot')
    left,right=min(x),max(x)
    bottom,top=min(min(errors),0),max(max(errors),0)
    sx,sy=right-left or 1,top-bottom or 1
    ink=(20,20,20)
    casioplot.clear_screen()
    casioplot.draw_string(10,2,'Residuos vs '+label,ink,'small')
    zero=170-int(140*(0-bottom)/sy)
    for px in range(18,366):
        casioplot.set_pixel(px,zero,(135,135,135))
    for i in range(len(x)):
        px=18+int(345*(x[i]-left)/sx)
        py=170-int(140*(errors[i]-bottom)/sy)
        casioplot.set_pixel(px,py,ink)
        casioplot.set_pixel(px+1,py,ink)
    casioplot.show_screen()


def linearity(model):
    ch=PANT.choice('LINEALIDAD',['Falta de ajuste','Grafico de residuos'])
    if ch==0:
        return
    topic=TOPICS[0]
    if ch==2:
        label,x=feature(model)
        plot_residuals(x,model['resid'],label)
        remember(model,topic,'Grafico '+label,None,None,None,'Descriptivo',
                 'Revisar curvatura y patrones','Un grafico no prueba el supuesto')
        return
    a=UI.alpha()
    try:
        r=CAL.lack_of_fit(model,a)
    except ValueError as err:
        g=len({tuple(row):1 for row in model['X']})
        PANT.notice(['F sin estimar','n '+str(model['n']),'g '+str(g),'p '+str(model['p']),str(err)])
        remember(model,topic,'Falta de ajuste',a,None,None,'No estimable',str(err),'Revisar replicas de filas X')
        return
    detail=['n '+str(r['n']),'g '+str(r['g']),'g: configuraciones X','Fuente: SC, gl, CM, F']
    detail+=UI.table_row('Falta de ajuste',r['SSLF'],r['glLF'],r['MSLF'],r['F'],
                         ('SSLF (SC)','glLF','MSLF (CM)'))
    detail+=UI.table_row('Error puro',r['SSPE'],r['glPE'],r['MSPE'],None,
                         ('SSPE (SC)','glPE','MSPE (CM)'))
    detail+=['Error residual','SSE (SC) '+UI.fmt(r['SSE']),'glE '+str(r['glE'])]
    meanings=('Evidencia de falta de ajuste.','Evidencia insuficiente de falta de ajuste.')
    remember(model,topic,'Falta de ajuste',a,r['F'],r['p'],decision(r),meanings[0 if r['rechaza'] else 1],
             'Replicas con la misma fila X; errores normales, independientes y de varianza comun')
    UI.contrast('ANOVA falta de ajuste',r,['H0: forma adecuada','H1: falta de ajuste'],detail,meanings)


def homogeneity(model):
    e=model['resid']
    lines=['Curso: media del error','Supuesto E(error|X)=0',
           'Media(e) '+UI.fmt(sum(e)/len(e)),
           'Con intercepto sum(e)=0 por MCO' if model['intercept'] else
           'Sin intercepto MCO no fuerza sum(e)=0',
           'X diseno transpuesta por e es 0 por MCO']
    lines+=UI.indexed_values("X'e", [sum(model['X'][i][j]*e[i] for i in range(len(e)))
                                     for j in range(model['p'])])
    lines+=['e=(I-H)Y=(I-H)error','E(e|X)=(I-H)E(error|X)',
            'Estas identidades son algebraicas','No prueban media condicional del error',
            'Revisar diseno, variables omitidas y simultaneidad','Sin contraste del curso verificado']
    remember(model,TOPICS[1],'Propiedades MCO',None,None,None,'Sin contraste',
             'Media del error y de los residuos son objetos distintos',
             'La ortogonalidad se obtiene por construccion')
    PANT.notice(lines)


def chi_report(model,topic,title,r,detail,hypotheses,meaning,limit):
    out=decision(r)
    interpretation=meaning[0 if r['rechaza'] else 1]
    quick=['Chi2 '+UI.fmt(r['stat']),'P-valor aprox '+UI.fmt(r['p']),out]
    lines=detail+hypotheses+['Chi2 gl '+str(r['gl']),'Alfa '+UI.fmt(r['alpha'])]+quick[:1]
    lines+=['RR: Chi2_calc >= crit','Critico '+UI.fmt(r['crit'])]+quick[1:]+[interpretation,limit]
    remember(model,topic,title,r['alpha'],r['stat'],r['p'],out,interpretation,limit)
    UI.report(title,lines,quick)


def spearman(model):
    choice=PANT.choice('MAGNITUD RESIDUAL',['Absoluto (cuaderno)','Cuadrado (opcional)'])
    if choice==0:
        return
    label,x=feature(model)
    tail=UI.enum('Cola -1 izq 0bi 1der',-1,1)
    a=UI.alpha()
    method=('Abs(e) vs ' if choice==1 else 'e2 vs ')+label
    try:
        r=VAL.spearman(x,model['resid'],a,tail,choice==2,label=='Ajustados')
    except ValueError as err:
        remember(model,TOPICS[2],method,a,None,None,'No estimable',str(err),'Ambas series deben variar')
        raise
    detail=[method,'Rangos medios en empate','Empates: '+('si' if r['empates'] else 'no'),
            'rho '+UI.fmt(r['rho']),'Suma d^2 '+UI.fmt(r['sum_d2']),
            'Tolerancia numerica en e y ajustados: 1e-12 de su escala']
    for i in range(len(x)):
        detail+=['Observacion '+str(i+1),label+' '+UI.fmt(x[i]),
                 'Residuo '+UI.fmt(model['resid'][i]),'Magnitud e '+UI.fmt(r['magnitud'][i]),'Rango X '+UI.fmt(r['rangos_x'][i]),
                 'Rango e '+UI.fmt(r['rangos_y'][i]),'d '+UI.fmt(r['d'][i])]
    limit='t aproximada; muestras cortas, empates y dependencia de residuos limitan p'
    if r['t'] is None:
        remember(model,TOPICS[2],method,a,r['rho'],None,'Sin p calibrado','Asociacion de rangos perfecta',limit)
        UI.report('Spearman',detail+['Alfa '+UI.fmt(a),'rho = +1 o -1; t sin denominador',limit],
                  ['rho '+UI.fmt(r['rho']),'Sin p calibrado'])
        return
    meanings=('Evidencia orientativa de asociacion monotona con la magnitud residual.',
              'Evidencia insuficiente de asociacion; no prueba varianza constante.')
    alt={-1:'H1: rho < 0',0:'H1: rho != 0',1:'H1: rho > 0'}
    remember(model,TOPICS[2],method,a,r['rho'],r['p'],decision(r),meanings[0 if r['rechaza'] else 1],limit)
    UI.contrast('Spearman: magnitud',r,['H0: rho = 0',alt[tail]],detail,meanings,
                assumptions=[limit,'Pruebas por predictor: cautela por comparaciones multiples'])


def variance(model):
    ch=PANT.choice('HOMOCEDASTICIDAD',['Spearman por rangos','Koenker n R2','Breusch-Pagan'])
    if ch==0:
        return
    if ch==1:
        spearman(model)
        return
    classic=ch==3
    a=UI.alpha()
    title='Breusch-Pagan' if classic else 'Koenker'
    try:
        r=VAL.heteroscedasticity(model,a,classic)
    except ValueError as err:
        remember(model,TOPICS[2],title,a,None,None,'No estimable',str(err),'Requiere un auxiliar estimable')
        raise
    aux=r['aux']
    detail=['Auxiliar e2 sobre X','n '+str(aux['n']),'R2 auxiliar '+UI.fmt(aux['R2']),
            'SSR auxiliar '+UI.fmt(aux['SSR']),'SSE auxiliar '+UI.fmt(aux['SSE']),
            'SSE/n original '+UI.fmt(r['var_ml'])]
    detail+=UI.indexed_values('Beta auxiliar',aux['beta'])
    limit='Chi2 asintotica; BP supone errores normales' if classic else 'Chi2 asintotica; requiere independencia'
    chi_report(model,TOPICS[2],title,r,detail,['H0: varianza comun','H1: varianza depende de X'],
               ('Evidencia de dispersion variable asociada a X.','Evidencia insuficiente de varianza variable.'),limit)


def independence(model):
    ch=PANT.choice('CORTE DE RACHAS',['Cero','Mediana'])
    if ch==0:
        return
    a=UI.alpha()
    alt=PANT.choice('ALTERNATIVA RACHAS',['Bilateral','Pocas rachas','Muchas rachas'])
    if not alt:
        return
    errors=model['resid']
    try:
        r=VAL.runs(errors,a,alt,3 if ch==1 else 2)
    except ValueError as err:
        remember(model,TOPICS[3],'Rachas',a,None,None,'No estimable',str(err),'Se requieren dos clases')
        raise
    criterion='Corte '+('cero' if ch==1 else 'mediana')+' '+UI.fmt(r['corte'])
    detail=['Orden original',criterion,'Empates con corte: se omiten','Col: i, signo, residuo']
    detail+=['%d %s %s'%(i+1,r['signos'][i],UI.fmt(errors[i])) for i in range(len(errors))]
    detail+=['N+ '+str(r['N1']),'N- '+str(r['N2']),
             'Omitidos '+str(r['ceros']),'Rachas + '+str(r['R1']),'Rachas - '+str(r['R2']),
             'E(R) '+UI.fmt(r['muR']),'Var(R) '+UI.fmt(r['varR']),r['metodo']]
    if r['Zc'] is not None and r['metodo']=='NORMAL CC':
        detail+=['Z corregida '+UI.fmt(r['Zc'])]
    regions=[]
    if r['RI']>=2:
        regions+=['R <= '+str(r['RI'])]
    if r['RS']<=min(r['n'],2*min(r['N1'],r['N2'])+1):
        regions+=['R >= '+str(r['RS'])]
    limit='Rachas evalua el orden de signos; residuos ajustados pueden ser dependientes'
    meaning='Patron de signos contrario al orden aleatorio.' if r['rechaza'] else 'Evidencia insuficiente de un orden no aleatorio.'
    brief=['R '+str(r['R']),'P-valor '+UI.fmt(r['p']),decision(r),'DW descriptivo '+UI.fmt(r['DW'])]
    detail+=['H0: orden de signos aleatorio',('H1: orden no aleatorio','H1: pocas rachas','H1: muchas rachas')[alt-1],
             'Alfa '+UI.fmt(a),'RR: Region de rechazo']+(regions or ['Sin valores alcanzables'])
    remember(model,TOPICS[3],'Rachas',a,r['R'],r['p'],decision(r),meaning,limit)
    remember(model,TOPICS[3],'Durbin-Watson',None,r['DW'],None,'Descriptivo',
             'Cambios entre residuos vecinos','Depende del orden; sin contraste de DW')
    UI.report('Rachas y DW',detail+brief+[meaning,limit],brief)


def ks_report(model,errors,context,estimated):
    a=UI.alpha()
    location,scale=None,None
    if not estimated:
        location=UI.num('Media especificada')
        scale=UI.num('Desviacion fijada')
    residual=context=='Residuos ajustados'
    tied=len({v:1 for v in errors})<len(errors)
    supported=KS.KSTAB.ALPHA[0]<=a<=KS.KSTAB.ALPHA[-1]
    calibrated=not (residual or tied or not supported)
    r=KS.normal(errors,location,scale,a,estimated,calibrated)
    lines=[context,'n '+str(r['n']),'Media '+UI.fmt(r['mu']),'Desviacion '+UI.fmt(r['sigma']),
           'H0: distribucion normal','H1: discrepancia']
    for i in range(r['n']):
        raw,left,right,theory,plus,minus=r['filas'][i]
        lines+=['Orden '+str(i+1),'Dato '+UI.fmt(raw),'Z '+UI.fmt((raw-r['mu'])/r['sigma']),
                'Fn izquierda '+UI.fmt(left),'Fn derecha '+UI.fmt(right),'F0 '+UI.fmt(theory),
                'D+ local '+UI.fmt(plus),'D- local '+UI.fmt(minus)]
    brief=['D+ '+UI.fmt(r['D1']),'D- '+UI.fmt(r['D2']),'D '+UI.fmt(r['D'])]
    lines+=brief+['Alfa '+UI.fmt(a)]
    if calibrated:
        reject=r['D']>=r['Dcrit']
        out='Rechazar H0' if reject else 'No rechazar H0'
        limit='Tabla para muestra continua iid externa al ajuste'
        p_label=r['lim_p'] if r['lim_p']!='TAB INTERP' else UI.fmt(r['p'])
        meaning='Discrepancia con el modelo normal.' if reject else 'Evidencia insuficiente contra la normalidad.'
        lines+=[r['metodo'],'RR: D_calc >= D_crit','Critico '+UI.fmt(r['Dcrit']),
                'P-valor '+p_label,out,meaning,limit]
        brief+=['P-valor '+p_label,out]
        p=r['p'] if r['lim_p']=='TAB INTERP' else p_label
    else:
        limit=('K-S orientativo en residuos: dependencia y ajuste de parametros' if residual else
               ('Empates: tabla continua inaplicable' if tied else 'Alfa fuera del rango tabulado'))
        out,meaning,p='Sin decision calibrada','D describe la discrepancia',None
        lines+=[limit,out]
        brief+=[out]
    method='K-S residuos' if residual else ('Lilliefors iid' if estimated else 'K-S especificada iid')
    remember(model,TOPICS[4],method,a if not residual else None,r['D'],p,out,meaning,limit)
    UI.report('Normalidad K-S',lines,brief)


def normality(model):
    ch=PANT.choice('NORMALIDAD',['K-S residuos','Jarque-Bera','K-S muestra iid','Grafico Q-Q'])
    if ch==1:
        ks_report(model,model['resid'],'Residuos ajustados',True)
    elif ch==2:
        r=VAL.jarque_bera(model['resid'],UI.alpha())
        data=[key+' '+UI.fmt(r[key]) for key in ('n','media','m2','asimetria','curtosis','exceso')]
        chi_report(model,TOPICS[4],'Jarque-Bera',r,data,['H0: normalidad','H1: no normalidad'],
                   ('Asimetria o curtosis incompatibles con normalidad.',
                    'Evidencia insuficiente contra normalidad.'),
                   'Chi2 asintotica; diagnostico de residuos y cautela con n pequeno')
    elif ch==3:
        mode=PANT.choice('NORMAL CONTINUA IID',['Media y sigma fijadas','Estimar: Lilliefors'])
        if mode:
            values=UI.vector('Muestra independiente',lo=4 if mode==2 else 3)
            ks_report(model,values,'Muestra externa iid',mode==2)
    elif ch==4:
        KS.plot_qq(model['resid'])
        remember(model,TOPICS[4],'Grafico Q-Q',None,None,None,'Descriptivo',
                 'Comparar residuos con cuantiles normales','Grafico sin p ni decision automatica')


def show_collinearity(columns,model=None):
    r=VAL.multicollinearity(columns)
    lines=['n '+str(r['n']),'Filas y columnas: X1...Xk','Sin columna de unos']
    lines+=UI.indexed_values('Sxx centrada',r['Sxx'])
    lines+=UI.indexed_values('Cov muestral X',r['cov'])
    lines+=UI.indexed_values('Rxx Pearson',r['Rxx'])
    lines+=['Auxiliares con intercepto','VIF centrado; sin umbral universal']
    quick=[]
    for j in range(len(r['aux'])):
        item=r['aux'][j]
        name='X'+str(j+1)
        lines+=['Auxiliar '+name,item['estado']]
        if 'tol' not in item:
            quick += [name,item['estado']]
            continue
        vif='infinito' if item['tol']==0 else UI.fmt(item['VIF'])
        quick += [name+' VIF '+vif]
        lines+=['Intercepto '+UI.fmt(item['beta'][0])]
        for i in range(len(item['indices'])):
            lines+=['Beta X'+str(item['indices'][i]+1)+' '+UI.fmt(item['beta'][i+1])]
        lines+=['SSE auxiliar '+UI.fmt(item['SSE']),'R2 auxiliar '+UI.fmt(item['R2']),
                'Tolerancia '+UI.fmt(item['tol']),'VIF '+vif]
    if model is not None:
        remember(model,TOPICS[5],'Rxx y VIF',None,None,None,'Descriptivo','; '.join(quick),
                 'Auxiliares centradas; una correlacion pequena no descarta colinealidad multiple')
    UI.report('Multicolinealidad',lines,quick)


def collinearity(model):
    ch=PANT.choice('MULTICOLINEALIDAD',['Matrices y VIF','Pearson: par de X'])
    if not ch:
        return
    cols=VAL.predictors(model)
    if ch==1:
        show_collinearity(cols,model)
        return
    if len(cols)<2:
        raise ValueError('Se requieren dos X')
    i=UI.enum('Primera X',1,len(cols))-1
    j=UI.enum('Segunda X distinta',1,len(cols))-1
    if i==j:
        raise ValueError('Elige otra columna X')
    a=UI.alpha()
    r=VAL.pearson_test(cols[i],cols[j],a)
    label='Pearson X'+str(i+1)+' X'+str(j+1)
    limit='t requiere pares iid normales bivariados; para diseno fijo usar Rxx descriptiva'
    lines=['n '+str(r['n']),'Sxy '+UI.fmt(r['Sxy']),'r '+UI.fmt(r['rho'])]
    if r['t'] is None:
        remember(model,TOPICS[5],label,a,r['rho'],None,'Descriptivo','Correlacion perfecta',limit)
        UI.report(label,lines+['r perfecto; t indefinida',limit],lines)
        return
    meanings=('Asociacion lineal entre los dos regresores.',
              'Evidencia insuficiente de asociacion lineal entre el par.')
    remember(model,TOPICS[5],label,a,r['rho'],r['p'],decision(r),meanings[0 if r['rechaza'] else 1],limit)
    UI.contrast(label,r,['H0: rho = 0','H1: rho != 0'],lines,meanings,assumptions=[limit])


def influence(model):
    rows,vif=CAL.diagnostics(model)
    lines=[]
    quick=[]
    if vif is not None:
        for i in range(len(vif)):
            v,tol=vif[i]
            name='X'+str(i+1)
            quick+=[name+' VIF '+UI.fmt(v)]
            lines+=['Regresor '+name,'VIF '+UI.fmt(v),'Tolerancia '+UI.fmt(tol)]
    if model['SSE']>0:
        lines+=['Aporte extra por X','SSE completo '+UI.fmt(model['SSE'])]
        start=int(model['intercept'])
        for i in range(start,model['p']):
            extra=model['beta'][i]**2/model['inv'][i][i]
            lines+=['Regresor X'+str(i+1-start),'SC extra '+UI.fmt(extra),
                    'R2 parcial '+UI.fmt(extra/(extra+model['SSE']))]
    for i in range(len(rows)):
        h,internal,cook=rows[i]
        lines+=['Observacion '+str(i+1),'Palanca h '+UI.fmt(h),
                'Residuo interno '+UI.fmt(internal),'Cook D '+UI.fmt(cook)]
    UI.report('Influencia y aporte',lines,quick or ['Ver diagnosticos'])


def more(model):
    ch=PANT.choice('MAS SUPUESTOS',['Independencia','Normalidad','Multicolinealidad','Resumen / influencia'])
    if ch==1:
        independence(model)
    elif ch==2:
        normality(model)
    elif ch==3:
        collinearity(model)
    elif ch==4:
        action=PANT.choice('CONSULTAR',['Resumen de supuestos','Influencia y aporte'])
        if action==1:
            summary(model)
        elif action==2:
            influence(model)


def menu(model):
    if 'X' not in model:
        PANT.notice(['Se necesitan datos','El ajuste resumido no conserva residuos'])
        return
    actions=(linearity,homogeneity,variance,more)
    while True:
        ch=PANT.choice('VALIDAR SUPUESTOS',['Linealidad','Homogeneidad','Homocedasticidad','Mas supuestos'])
        if not ch:
            return
        try:
            actions[ch-1](model)
        except UI.Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError) as err:
            PANT.notice(['Diagnostico sin valor',str(err)])
