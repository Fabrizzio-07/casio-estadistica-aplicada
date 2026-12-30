"""Guided probability, estimation and random vector menu for SUB 03."""
import FVIEW as V
import SUBCAP as C
import SUBDATA as S
import SUBDLAW as D
import SUBDTHEO as T
import SUBEST3 as E
import SUBVEC3 as W
from SUBDREP import view,text

PARAM={"Bern":("p",),"UnifD":("a entero","b entero"),"Bin":("n","p"),
       "Hip":("N poblacion","K exitos","m muestra"),"Poi":("lambda",),
       "Geo":("p",),"BN":("r exitos","p"),"Pas":("r exitos","p"),
       "BetaBin":("n","a forma","b forma"),"Skellam":("lambda1","lambda2"),
       "UnifC":("a","b"),"Normal":("mu","sigma"),"Exp":("beta escala",),
       "Gamma":("a forma","beta escala"),"Beta":("a forma","b forma"),
       "Chi2":("gl",),"t":("gl",),"F":("gl1","gl2")}
EST_FAMILIES=("Bern","Bin","Poi","Geo","BN","Pas","Normal","Exp",
              "Gamma","Beta","UnifC","UnifD","Hip","Chi2","t","F","BetaBin","Skellam")

def source(title,rows,unit=""):
    return S.draft("D03",title[:24],unit,rows)

def publish(session,title,result,data,origin="entrada",role="U"):
    request={"target":"d03","title":title,"origin":origin,"source":role}
    view(session,session.calculate(((data,()),),request,result))

def parameters(name):
    help_rows=T.CARDS[name]
    fields=[]
    for label in PARAM[name]:
        kind="int" if label in ("n","N poblacion","K exitos","m muestra","r exitos","a entero","b entero") else "float"
        fields.append((label,kind,None,None,help_rows[2]+"; "+help_rows[3]))
    p=tuple(C.form(tuple(fields)))
    return D.validate(name,p)

def distribution(session,discrete,name=None):
    families=D.DISCRETE if discrete else D.CONTINUOUS
    if name is None:
        name=families[C.choose("Distribucion",families)]
    p=parameters(name)
    operations=("Masa/densidad","CDF P(X<=x)","SF P(X>x)","Intervalo", "Cuantil","Momentos")
    op=C.choose("Consulta "+name,operations)
    args=[]
    if op in (0,1,2):args=[C.number("x","Punto de la variable X; discreta exige entero para masa.")]
    elif op==3:args=[C.number("Desde","Extremo inferior incluido en discreta."),
                      C.number("Hasta","Extremo superior incluido en discreta.")]
    elif op==4:args=[C.number("q acumulada","P(X<=q_x)>=q; 0<q<1.",low=0,high=1)]
    mean,var=D.moment(name,p)
    formulas=T.card(name)
    label=operations[op]
    if op==0:value=D.pmf(name,args[0],p) if discrete else D.pdf(name,args[0],p)
    elif op==1:value=D.cdf_sf(name,args[0],p)[0]
    elif op==2:value=D.cdf_sf(name,args[0],p)[1]
    elif op==3:value=D.event(name,p,args[0],args[1])
    elif op==4:value=D.quantile(name,p,args[0])
    else:value=(mean,var)
    warning=""
    if name=="Skellam":warning="CDF/masa por suma truncada; revisar limite"
    if name=="Geo":warning="X cuenta fracasos; ensayos=X+1"
    result={"kind":"distribution","family":name,"quick":("Parametro "+text(p),label+" = "+text(value),
             "E(X)="+text(mean),"Var(X)="+text(var)),
            "model":(formulas[0],formulas[1],formulas[2],formulas[3]),
            "formula":(formulas[4],formulas[5],"SF=P(X>x); intervalo discreto inclusivo"),
            "substitution":("Corte(s) "+text(args),"Parametros "+text(p)),
            "interpretation":("Probabilidad bajo el modelo declarado; "+label+" = "+text(value),),
            "theory":(),"warning":warning}
    publish(session,name+" "+label,result,source(name,(p,)),"Parametros directos")

def original_values(session):
    mode=C.choose("Datos estimacion",("Observaciones nuevas","Reusar datos RAM"))
    if mode==1:
        candidates=[data for data in session.sets.values()
                    if data[2] in ("REG","SER","EXP") or data[2]=="INF" and
                    data[3][0] in ("D03","raw") and all(len(row)==1 for row in data[4])]
        data=C.select(session,candidates)
        if data[2] in ("REG","SER","EXP"):
            import FDATA
            index=C.choose("Columna",FDATA.columns(data[2],data[3]))
        else:index=0
        return tuple(row[index] for row in data[4]),data,"RAM"
    n=int(C.number("n","Numero de observaciones originales; 1..40.",kind="int",low=1,high=40))
    values=tuple(C.number("X"+str(i+1),"Observacion original del modelo.") for i in range(n))
    return values,source("Datos estimacion",tuple((x,) for x in values)),"Originales"

def estimation(session,name=None):
    if name is None:
        name=EST_FAMILIES[C.choose("Familia a estimar",EST_FAMILIES)]
    known=()
    if name in ("Bin","BetaBin"):known=(C.number("m ensayos","Numero de intentos por observacion.",kind="int",low=1),)
    elif name in ("BN","Pas"):known=(C.number("r exitos","Exitos por conteo.",kind="int",low=1),)
    elif name=="Hip":known=(C.number("N","Poblacion finita.",kind="int",low=1),
                              C.number("m","Extracciones por replica.",kind="int",low=1))
    elif name=="UnifC" and C.choose("Extremos",("Ambos desconocidos","a conocido"))==1:
        known=(C.number("a","Limite inferior fijo."),)
    mode=C.choose("Tipo de entrada",("Observaciones","Resumen suficiente"))
    if mode==0:
        values,data,origin=original_values(session)
        answer=E.estimate(name,values,known)
    else:
        n=int(C.number("n","Tamano muestral.",kind="int",low=1))
        if name=="Bern":
            bern_mode=C.choose("Resumen Bernoulli",("n y media 0..1","n y exitos 0..n"))
            if bern_mode==1:
                successes=int(C.number("Exitos","Cantidad de unos; media=exitos/n.",kind="int",low=0,high=n))
                mean=successes/n
            else:
                mean=C.number("Media Bernoulli","Proporcion de unos entre 0 y 1.",low=0,high=1)
        else:
            mean=C.number("Media","Media muestral con unidades.")
        m2=C.number("m2","Varianza con divisor n, no n-1.",low=0) if name in ("Normal","Gamma","Beta") else None
        extra=()
        if name in ("Gamma","Beta"):
            extra=(C.number("Media log X","Promedio de log(Xi), no log(media)."),)
            if name=="Beta":
                extra+=(C.number("Media log(1-X)","Promedio de log(1-Xi)."),)
        answer=E.estimate_summary(name,n,mean,m2,known,extra)
        data=source("Resumen "+name,((n,mean)+( (m2,) if m2 is not None else ())+extra,))
        origin="Resumen suficiente declarado"
    result={"kind":"estimation","family":name,
            "quick":("MM="+text(answer["mm"]),"MV="+text(answer["mv"]),
                     "Insesgado="+text(answer["unbiased"])),
            "model":("n="+text(answer["n"]),"Resumen "+text(answer["stats"]),
                     "Conocidos "+text(known)),
            "formula":(answer["equation"],answer["likelihood"],answer["loglik"],answer["maximum"]),
            "substitution":("MM="+text(answer["mm"]),"MV="+text(answer["mv"])),
            "interpretation":("Estimador es funcion de datos; valor estimado es su realizacion.",
                              "Comparar MM/MV solo dentro del modelo y dominio."),
            "theory":tuple(answer["properties"])+("Sesgo "+text(answer.get("bias")),
                        "Var "+text(answer.get("variance")),"ECM "+text(answer.get("mse"))),
            "warning":answer["warning"]}
    publish(session,"Estimacion "+name,result,data,origin,"D/U")

def table_entry():
    n=int(C.number("Terminos","Puntos distintos de masa; 1..40.",kind="int",low=1,high=40))
    rows=[]
    for i in range(n):
        x,y,p=C.form((("x"+str(i+1),"float",None,None,"Valor X."),
                      ("y"+str(i+1),"float",None,None,"Valor Y."),
                      ("p"+str(i+1),"float",0,1,"P(X=x,Y=y).")))
        rows.append((x,y,p))
    return rows

def vector_discrete(session):
    mode=C.choose("Vector discreto",("Tabla conjunta","Y y X|Y binomial",
                                      "Marginal y condicional general","Multinomial","Hiper multivariante"))
    if mode in (0,1,2):
        if mode==0:rows=table_entry()
        else:
            count=int(C.number("Valores Y","Numero de valores de Y; 1..8.",kind="int",low=1,high=8))
            py={};cond={}
            for i in range(count):
                y=C.number("Y"+str(i+1),"Valor de Y; binomial condicional requiere entero.")
                if y in py:raise ValueError("Y duplicado")
                py[y]=C.number("pY"+str(i+1),"Probabilidad marginal de Y.",low=0,high=1)
                if mode==2:
                    k=int(C.number("Valores X|Y","Soporte condicional; hasta 12.",kind="int",low=1,high=12))
                    dist={}
                    for j in range(k):
                        x=C.number("X"+str(j+1),"Valor X condicionado a Y.")
                        if x in dist:raise ValueError("X duplicado en condicional")
                        dist[x]=C.number("pX|Y","Probabilidad condicional.",low=0,high=1)
                    cond[y]=dist
            if mode==1:
                q=C.number("p exito","X|Y=y ~ Bin(y,p).",low=0,high=1)
                a=W.binomial_conditional(py,q)
            else:a=W.marginal_conditional(py,cond)
            rows=tuple((x,y,p) for (x,y),p in a["joint"].items())
        a=W.table(rows)
        event=C.choose("Evento",("X=k","X+Y<=c","X+Y>=c","Y<=b | X=a","X<=a | Y=b","Solo resumen"))
        value=None;expression=""
        if event in (0,1,2):
            cut=C.number("Corte","Valor del evento.")
            value=(a["px"].get(cut,0) if event==0 else W.event(rows,"sum_le" if event==1 else "sum_ge",cut)["p"])
            expression=("P(X=k)" if event==0 else "P(X+Y<=c)" if event==1 else "P(X+Y>=c)")
        elif event in (3,4):
            x=C.number("a","Condicion o corte de X.")
            y=C.number("b","Condicion o corte de Y.")
            value=W.VECPROB.conditional_event(rows,x,y,1 if event==3 else 2)["p"]
            expression="Probabilidad condicional"
        result={"kind":"vector","quick":("Terminos "+str(len(rows)),"EX="+text(a["EX"])+" EY="+text(a["EY"]),
                 "VarX="+text(a["VarX"])+" VarY="+text(a["VarY"]),
                 "Cov="+text(a["Cov"])+" rho="+text(a["rho"]),"Independencia="+str(a["independent"]),
                 expression+"="+text(value)),
                "model":("p(x,y)>=0; sum p=1","px(x)=sum_y p(x,y); py(y)=sum_x p(x,y)"),
                "formula":("E(X)=sum x px(x); E(Y)=sum y py(y)",
                           "Cov=E(XY)-EX EY; independencia: p=px py",
                           "P(A)=sum_(x,y en A) p(x,y)"),
                "substitution":("px "+text(a["px"]),"py "+text(a["py"])),
                "interpretation":("Evento "+expression+" = "+text(value),
                                  "Cov=0 por si sola no prueba independencia."),
                "theory":("Conjunta por tabla o producto marginal x condicional.",),"warning":""}
        publish(session,"Vector discreto",result,source("Conjunta XY",rows),"Tabla/modelo D")
        return
    count=int(C.number("Categorias","Entre 2 y 8.",kind="int",low=2,high=8))
    first=tuple(int(C.number("x"+str(i+1),"Conteo observado.",kind="int",low=0)) for i in range(count))
    second=tuple(C.number(("p" if mode==3 else "N")+str(i+1),
                          "Probabilidad por categoria." if mode==3 else "Tamano de categoria.",
                          kind="float" if mode==3 else "int",low=0) for i in range(count))
    a=W.multinomial(first,second) if mode==3 else W.hypermulti(second,first)
    result={"kind":"vector","quick":("Masa conjunta="+text(a["p"]),
               "E="+text(a["mean"] if mode==3 else a["EX"]),
               "Cov="+text(a["cov"] if mode==3 else a["Cov"]),
               "p estimada="+text(tuple(x/sum(first) for x in first)) if mode==3 and sum(first)>0 else "Estimacion p no aplicable"),
            "model":("Conteos "+text(first),"Parametros "+text(second)),
            "formula":("n! prod(p_i^x_i/x_i!)" if mode==3 else "prod C(N_i,x_i)/C(N,n)",
                       "E_i=n p_i; Cov_ij=-n p_i p_j" if mode==3 else "Cov con factor (N-n)/(N-1)",
                       "p_i MV=MM=X_i/n; insesgado si n>0" if mode==3 else "N_i conocidos; estimacion no habilitada"),
            "substitution":("Suma x="+text(sum(first)),),
            "interpretation":("Probabilidad de este vector de conteos.",),
            "theory":("Con reemplazo iid" if mode==3 else "Sin reemplazo",),"warning":""}
    publish(session,"Multinomial" if mode==3 else "Hiper mult",result,
            source("Conteos mult",(first,second)),"Conteos de categorias","D/U")

def vector_continuous(session):
    mode=C.choose("Densidad continua",("Triangulo f=2","Polinomio en soporte"))
    if mode==0:
        coeff=(2.,0.,0.,0.,0.,0.);ax=0.;bx=1.;lower=(0.,0.,0.);upper=(0.,1.,0.)
    else:
        coeff=tuple(C.number("c"+str(i),"f=c0+c1x+c2y+c3xy+c4x2+c5y2") for i in range(6))
        ax=C.number("x min","Extremo inferior x.");bx=C.number("x max","Extremo superior x.")
        lower=tuple(C.number("L"+str(i),"L(x)=L0+L1x+L2x2") for i in range(3))
        upper=tuple(C.number("U"+str(i),"U(x)=U0+U1x+U2x2") for i in range(3))
    op=C.choose("Consulta continua",("Momentos","P(X+Y<=c)","P(Y<=b|X=a)",
                                     "Densidades en (a,b)","F(X<=a,Y<=b)"))
    limit=C.number("c","Region y<=c-x.") if op==1 else None
    x0=C.number("a","Condicion/corte X=a dentro del soporte.") if op in (2,3,4) else None
    y0=C.number("b","Limite o punto Y=b.") if op in (2,3,4) else None
    V.report("Antes de integrar",("Soporte x: "+text((ax,bx)),
             "y entre L(x) y U(x)","Integral acotada de f(x,y)","Confirmar modelo y limites"))
    if not V.confirm("Calcular integral?"):raise V.Cancel()
    a=W.continuous(coeff,ax,bx,lower,upper,limit,x0,y0,joint=op==4)
    quick=("Masa="+text(a["norm"]),"EX="+text(a["EX"])+" EY="+text(a["EY"]),
           "Cov="+text(a["Cov"]),"VarX="+text(a["VarX"])+" VarY="+text(a["VarY"]))
    if op==1:quick+=("P(X+Y<=c)="+text(a["event"]),"Error comparado="+text(a.get("error_abs")))
    if op==2:quick+=("P(Y<=b|X=a)="+text(a["conditional"]["Fy_x"]),)
    if op==3:quick+=("fX(a)="+text(a["fX"]),"fY(b)="+text(a["fY"]),
                      "fY|X(b|a)="+text(a["fY_given_X"]),)
    if op==4:quick+=("F(a,b)="+text(a["joint_cdf"]),)
    result={"kind":"continuous","quick":quick,
            "model":("f(x,y) polinomio "+text(coeff),"x en "+text((ax,bx)),
                     "L(x) "+text(lower)+" U(x) "+text(upper)),
            "formula":a["integrals"]+tuple(a.get(key) for key in ("event_integral","conditional_integral","joint_cdf_integral") if a.get(key)),
            "substitution":("Simpson anidado n="+str(a["steps"]),),
            "interpretation":("Integral numerica en el soporte indicado.",),
            "theory":("No hay integracion simbolica general.","Validacion por malla es local."),
            "warning":a["warning"]}
    publish(session,"Vector continuo",result,source("Densidad XY",(coeff,(ax,bx),lower,upper)),
            "Coeficientes/modelo","D/A")

def relations():
    name,condition,expression=T.RELATIONS[C.choose("Relaciones",tuple(row[0] for row in T.RELATIONS))]
    V.report(name,(condition,expression,"Exactitud indicada en expresion"))

def menu(session):
    while True:
        key=V.menu("PROB Y VECTORES 03",("1 Discretas","2 Continuas","3 Estimacion MM/MV",
                                          "4 Vector discreto","5 Vector continuo","6 Relaciones","7 Mezclas y Bayes","0 Volver")).lower()
        if key in ("0","x"):return
        try:
            if key=="1":distribution(session,True)
            elif key=="2":distribution(session,False)
            elif key=="3":estimation(session)
            elif key=="4":vector_discrete(session)
            elif key=="5":vector_continuous(session)
            elif key=="6":relations()
            elif key=="7":
                from MIX8 import run
                run(session)
        except V.Cancel:
            continue
        except (ValueError,OverflowError,ZeroDivisionError,MemoryError) as error:
            V.report("Revisar datos",(str(error),))
