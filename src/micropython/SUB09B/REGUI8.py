"""Guided regression summaries and reports."""
import SUBCAP as C
import FVIEW as V
from REGRES8 import ANCHORS, coefficient, table
from SUBMOD import fmt


def report(session,title,model,formula,substitution,quick,interpretation,rows,exam=()):
    from SUBDUI import publish,source
    payload={"kind":"summary08","model":model,"formula":formula,"substitution":substitution,
             "quick":quick,"interpretation":interpretation,"exam":exam}
    publish(session,title,payload,source(title,rows))


def assumption():
    key=C.choose("Supuestos de errores",("Declarados compatibles","No comprobados","Incumplidos"))
    return key<2,("Declarados por usuario","No comprobados: inferencia condicionada",
                   "Incumplidos: sin p ni IC")[key]


def individual(session):
    b=C.number("b estimado","Coeficiente observado de una columna, en unidades Y/X.")
    mode=C.choose("Informacion de EE",("EE(b)","Var(b)","MCE y cjj","SCE, n, k y cjj","T publicado"))
    n=k=None
    if mode==3:
        n=C.number("n","Cantidad de filas del ajuste.",kind="int",low=2)
        k=C.number("k","Cantidad de regresores sin intercepto.",kind="int",low=0,high=7)
        intercept=C.choose("Intercepto",("Incluido","Sin intercepto"))==0
        df=n-k-int(intercept)
    else:
        df=C.number("gl residuales","gl=n-k-I(intercepto).",kind="int",low=1)
    first=C.number(("EE(b)","Var(b)","MCE","SCE","T publicado")[mode],
                   "Usa la cantidad publicada en el enunciado.")
    if mode in (2,3):
        values=(first,C.number("cjj","Diagonal j de la inversa de X'X.",low=0))
    elif mode==4:
        values=(first,C.number("Nulo de T publicado","Referencia que uso el T publicado.",0.))
    else:
        values=(first,)
    null=C.number("Referencia beta0","Coeficiente poblacional en frontera de H0.",0.)
    tail=("two","left","right")[C.choose("Alternativa",("Distinta","Menor","Mayor"))]
    alpha=V.alpha()
    calibrate,state=assumption()
    op0,op1={"two":("=","!="),"left":(">=","<"),"right":("<=",">")}[tail]
    hypotheses=("H0: beta_j %s %s"%(op0,fmt(null)),"H1: beta_j %s %s"%(op1,fmt(null)),
                "beta_j: cambio medio en Y por unidad de X_j, manteniendo las demas X.",
                "H0: el efecto %s %s; H1: el efecto %s %s."%(op0,fmt(null),op1,fmt(null)))
    V.report("Antes de calcular",hypotheses+(state,"Alfa "+fmt(alpha)))
    if not V.confirm("Calcular T e intervalo?"):
        raise V.Cancel()
    ee,t,p,critical,bounds,formula=coefficient(b,null,df,("EE","Var","MCE","SCE","T")[mode],
                                              values,tail,alpha,calibrate)
    pivot=("T=(b-beta0)/EE","b: estimacion; beta0: referencia; EE: error estandar.",
           "T~t(glE) en frontera de H0, bajo el modelo normal con errores iid.")
    subst=(formula+"="+fmt(ee),"T=(%s-%s)/%s=%s"%(fmt(b),fmt(null),fmt(ee),fmt(t)))
    summary=("T="+fmt(t),"glE="+str(df),state)
    rule=("Sin region calibrada",)
    if p is not None:
        cut=fmt(critical)
        rule=({"two":"|T| > "+cut,"left":"T < -"+cut,"right":"T > "+cut}[tail],)
        summary+=("p="+fmt(p),"IC (extremos) "+str(bounds))
    conclusion=("Sin decision inferencial",) if p is None else (
        "Se rechaza H0: hay evidencia de la alternativa." if p<alpha else
        "No se rechaza H0: evidencia insuficiente para H1.",hypotheses[1],state)
    exam=(1,"1 Hipotesis y datos",hypotheses,2,"2 Alfa "+fmt(alpha),3,
          "3 Modelo y pivote",pivot,state,4,"4 Region critica",rule,5,
          "5 Sustitucion",subst,summary,6,"6 Conclusion",conclusion)
    report(session,"T coeficiente resumido",hypotheses+(state,),pivot,subst,summary,
           conclusion,((b,null,df),values),exam)


def anova(session):
    n=C.number("n","Filas del modelo.",kind="int",low=2)
    k=C.number("k","Regresores sin contar intercepto.",kind="int",low=0,high=7)
    intercept=C.choose("Modelo",("Con intercepto: corregida","Sin intercepto: no corregida"))==0
    anchors={}
    while True:
        key=V.menu("Informacion disponible",tuple("%d %s%s"%(i+1,name," *" if name in anchors else "")
                   for i,name in zip(range(len(ANCHORS)),ANCHORS))+("99 Reconstruir","0 Cancelar"))
        if key in ("0","x"):
            raise V.Cancel()
        if key=="99":
            break
        if key.isdigit() and 1<=int(key)<=len(ANCHORS):
            name=ANCHORS[int(key)-1]
            anchors[name]=C.number(name,"Ancla del enunciado; revisa definicion con h.",anchors.get(name))
    tolerance=C.number("Tolerancia relativa","EXE exactitud 1e-7. Amplia solo por redondeo documentado.",1e-7)
    values=table(n,k,intercept,intercept,anchors,tolerance)
    total="SST" if intercept else "YY"
    model=("n=%s k=%s"%(n,k),"Tabla corregida" if intercept else "Tabla no corregida, respecto a cero")
    formula=(total+"=SCR+SCE","MCE=SCE/glE","CMR=SCR/k","F=CMR/MCE",
             "R2=1-SCE/"+total,"SST=YY-SUMY^2/n")
    substitution=tuple("%s ingresado=%s"%(name,fmt(anchors[name])) for name in ANCHORS if name in anchors)
    quick=tuple(name+"="+fmt(values[name]) for name in ANCHORS if name in values)
    missing=tuple(name for name in (total,"SCR","SCE","MCE","F") if name not in values)
    if missing:
        quick+=("Faltan: "+", ".join(missing),)
    interpretation=("Sin filas: sin diagnostico de residuos.",)
    if k and values.get("MCE",0)>0 and "F" in values:
        alpha=V.alpha()
        calibrate,state=assumption()
        interpretation+=("H0: coeficientes de las X todos cero. H1: alguno no nulo.",state)
        if calibrate:
            import SUBDIST as D
            df=(k,values["glE"])
            p=D.sf("F",values["F"],df)
            cv=D.quantile("F",alpha,df,True)
            quick+=("F(%d,%d), alfa=%s"% (df[0],df[1],fmt(alpha)),
                    "Rechazo F > "+fmt(cv),"p="+fmt(p))
            interpretation+=("Se rechaza H0" if p<alpha else "Evidencia insuficiente para H1",)
    report(session,"ANOVA regresion",model,formula,substitution,quick,interpretation,
           ((n,k,int(intercept)),tuple(anchors[name] for name in ANCHORS if name in anchors) or (0,)))


def menu(session):
    while True:
        key=V.menu("REGRESION RESUMIDA",("1 ANOVA y SC","2 Coeficiente e IC","3 Reconstruccion matricial","0 Volver"))
        if key in ("0","x"):
            return
        try:
            if key=="1":
                anova(session)
            elif key=="2":
                individual(session)
            elif key=="3":
                from REGMAT9 import run
                run(session)
        except V.Cancel:
            continue
        except (ValueError,OverflowError,ZeroDivisionError) as error:
            V.report("Revisar anclas",(str(error),"0 vuelve a elegir la modalidad"))
