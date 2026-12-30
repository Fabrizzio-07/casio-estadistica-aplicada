"""Power, sample size and Pearson menu for the 01B release."""
import FVIEW as V
import SUBCAP as C
import SUBPLAN as P
import SUBPEAR as H
import SUBRAM as R
import SUBDATA as S
import SUBDIST as D
from SUBMOD import fmt


def number(name,help_text,default=None,low=None):
    return C.number(name,help_text,default,low=low)


def integer(name,help_text,default=None,low=1,high=None):
    return int(C.number(name,help_text,default,"int",low,high))


def level():
    alpha=number("Alfa","P(rechazar H0 | H0).",.05,0)
    if not 0<alpha<1:
        raise ValueError("Alfa en (0,1)")
    return alpha


def beta():
    value=number("Beta objetivo","P(no rechazar H0 | H1); potencia=1-beta.",.15,0)
    if not 0<value<1:
        raise ValueError("Beta en (0,1)")
    return value


def finite():
    if C.choose("Muestreo",("Con reemplazo / grande","MAS sin reemplazo"))==0:
        return None
    return integer("Poblacion N","CPF para todo n<=N; censo sin error.",low=2)


def tail():
    return ("two","left","right")[C.choose("H1 / cola",("Distinta","Menor","Mayor"))]


def line_result(title,req,res,rows):
    return req,res,rows


def preview(title,hypothesis,alpha):
    V.report("Antes de calcular",(title,hypothesis,"Alfa "+fmt(alpha)))
    if not V.confirm("Confirmar metodo?"):
        raise V.Cancel()


def power(kind):
    model=C.choose("Modelo de potencia",("Media Normal","Binomial exacta",
                                          "Dos medias Normal","Dos proporciones Normal",
                                          "Una proporcion Normal","Media t (s piloto)"))
    alpha=level()
    wanted=beta() if kind=="size" else None
    side=tail()
    theta0=number("Valor H0","Media o proporcion de referencia.")
    if model in (1,4) and not 0<=theta0<=1:
        raise ValueError("p0 fuera de [0,1]")
    alternative=C.choose("Alternativa",("Proponer 5%","Ingresar theta1","Ingresar Delta"))
    if alternative==0:
        theta1,delta=P.proposal(theta0,side,"proportion" if model in (1,4) else None)
        V.report("Propuesta estudiante",("Theta1 "+fmt(theta1),"Delta "+fmt(delta)))
        if not V.confirm("Usar propuesta?"):
            raise V.Cancel()
    elif alternative==1:
        theta1=number("Theta1","Alternativa puntual; distinta de H0.")
        theta1,delta=P.proposal(theta0,side,"proportion" if model in (1,4) else None,theta1=theta1)
    else:
        delta=number("Delta","Magnitud positiva de diferencia.",low=0)
        theta1,delta=P.proposal(theta0,side,"proportion" if model in (1,4) else None,delta=delta)
    mirror=2*theta0-theta1 if side=="two" and alternative!=1 else None
    if mirror is not None and ((model in (1,4) and not 0<=mirror<=1) or
                              (model==3 and not -1<=mirror<=1)):
        raise ValueError("Un desplazamiento bilateral sale del soporte; ingresa theta1 puntual")
    hypothesis="H0: theta="+fmt(theta0)+"; H1: theta "+{"two":"!=","left":"<","right":">"}[side]+fmt(theta0)

    if model==3 and not -1<=theta1<=1:
        raise ValueError("Diferencia fuera de [-1,1]")
    preview("Potencia / n",hypothesis,alpha)
    if model==1:
        at=lambda t,n:P.binomial_power(n,theta0,t,alpha,side)
        sizer=lambda t:P.binomial_size(theta0,t,alpha,wanted,side)
        if kind=="size":
            res=sizer(theta1)
        else:
            n=integer("Ensayos n","Binomial no aleatorizada.",low=0)
            res=P.binomial_power(n,theta0,theta1,alpha,side)
        trace=("H0: X~Bin(n,p0)","H1: X~Bin(n,p1)",
               "Region inclusiva X<=%s o X>=%s"%(res["lower"],res["upper"]),
               "Alfa alcanzado "+fmt(res["attained"]))
    elif model in (2,3):
        if model==3:
            p1=number("p1 piloto","Proporcion del primer grupo.",low=0)
            p2=number("p2 piloto","Proporcion del segundo grupo.",low=0)
            if not 0<=p1<=1 or not 0<=p2<=1:
                raise ValueError("Proporciones piloto invalidas")
            variance1,variance2=p1*(1-p1),p2*(1-p2)
        else:
            variance1=number("Varianza 1","Varianza del primer grupo.",low=0)
            variance2=number("Varianza 2","Varianza del segundo grupo.",low=0)
        N1=finite()
        N2=finite()
        if kind=="size":
            ratio=number("Razon n2/n1","Asignacion del segundo grupo.",1.,0)
            res=P.pair_size(theta0,theta1,variance1,variance2,ratio,alpha,wanted,side,N1,N2)
        else:
            n1=integer("n1","Tamano del primer grupo.",low=2)
            n2=integer("n2","Tamano del segundo grupo.",low=2)
            res=P.pair_power(theta0,theta1,variance1,variance2,n1,n2,alpha,side,N1,N2)
        at=lambda t,n:P.pair_power(theta0,t,variance1,variance2,n,res["n2"],alpha,side,N1,N2)
        trace=("H0: diferencia="+fmt(theta0),"H1: diferencia="+fmt(theta1),
               "EE^2=var1/n1*CPF1+var2/n2*CPF2",
               "Region bajo H0 "+str(res["cuts"]))
    elif model==4:
        population=finite()
        at=lambda t,n:P.proportion_power(theta0,t,n,alpha,side,population)
        sizer=lambda t:P.proportion_size(theta0,t,alpha,wanted,side,population)
        if kind=="size":
            res=P.proportion_size(theta0,theta1,alpha,wanted,side,population)
        else:
            n=integer("Muestra n","Ensayos y aproximacion Normal.",low=2)
            res=P.proportion_power(theta0,theta1,n,alpha,side,population)
        trace=("H0: p="+fmt(theta0),"H1: p="+fmt(theta1),
               "EE0 y EE1 usan su p propia","Region fijada bajo H0")
    else:
        t_mode=model==5
        variance=number("s^2 piloto" if t_mode else "Varianza piloto",
                        "Varianza muestral de planificacion" if t_mode else
                        "Varianza poblacional conocida o piloto.",low=0)
        population=finite()
        if kind=="size":
            res=(P.student_size if t_mode else P.power_size)(
                theta0,theta1,variance,alpha,wanted,side,population)
        else:
            n=integer("Muestra n","Numero de observaciones, n>=2.",low=2)
            res=(P.student_power if t_mode else P.normal_power)(
                theta0,theta1,variance,n,alpha,side,population)
        at=lambda t,n:(P.student_power if t_mode else P.normal_power)(
            theta0,t,variance,n,alpha,side,population)
        if t_mode:
            trace=("t=(Xbar-mu0)/(S/sqrt(n)*sqrt(CPF))",
                   "CPF=(N-n)/N si MAS; sin CPF=1",
                   "gl=n-1; delta_nct=(mu1-mu0)/EE_piloto",
                   "T|H0 t central; T|H1 t NO central",
                   "Criticos t bajo H0: "+str(res["cuts"]),
                   "Potencia=colas de t no central, beta=1-potencia",
                   "Con CPF: aproximacion, NO calibracion exacta")
        else:
            trace=("H0: media Normal "+fmt(theta0),"H1: media Normal "+fmt(theta1),
                   "EE=sqrt(var/n * CPF)","Region bajo H0 "+str(res["cuts"]),
                   "P(rechazo|H1) "+fmt(res["power"]))
    trace+=("Alternativa de calculo "+fmt(theta1),)
    if mirror is not None:
        if kind=="size" and model==1:
            for n in range(res["n"],501):
                first,other=at(theta1,n),at(mirror,n)
                if min(first["power"],other["power"])>=1-wanted:
                    res=first
                    break
            else:
                raise ValueError("Busqueda exacta conjunta acotada a n=500")
        elif kind=="size" and model==4:
            n=max(res["n"],sizer(mirror)["n"])
            res=at(theta1,n)
            other=at(mirror,n)
        else:
            other=at(mirror,res.get("n1",res["n"])) if res.get("se",1)>0 else res
        res["mirror"]=(mirror,other["power"])
        trace+=("Ambas colas: theta1 opuesta "+fmt(mirror),)
    if kind=="size":
        trace+=("Beta objetivo "+fmt(wanted),)
    req={"title":"Potencia / n","hypothesis":hypothesis,"alpha":alpha,
         "trace":trace,"beta_target":wanted,"type":"power"}
    if kind=="size" and C.choose("Costo",("No indicado","Costo por muestra"))==1:
        fixed=number("Costo fijo","Costo fijo del estudio.",0.,0)
        per=number("Costo por unidad","Costo por unidad medida.",0.,0)
        res["cost"]=fixed+per*(res["n1"]+res["n2"] if "n1" in res else res["n"])
    res["delta"]=delta
    return line_result(req["title"],req,res,())


def margin(relative=False):
    alpha=level()
    model=C.choose("Parametro",("Proporcion","Media","Dos medias","Dos proporciones"))
    population=finite() if model<2 else None
    if relative:
        percent=number("Margen porcentual","Escribe 5 para 5 por ciento.",low=0)
        reference=number("Referencia","Magnitud en la escala original del estimador.")
        error=abs(reference)*percent/100
        if error<=0:
            raise ValueError("El porcentaje y la magnitud de referencia deben ser positivos")
    else:
        error=number("Margen E","Semiancho maximo del IC.",low=0)
    if model>=2:
        if model==3:
            p1=number("p1 piloto","Proporcion piloto 1.",low=0)
            p2=number("p2 piloto","Proporcion piloto 2.",low=0)
            if not 0<=p1<=1 or not 0<=p2<=1:
                raise ValueError("Pilotos fuera de [0,1]")
            first,second=p1*(1-p1),p2*(1-p2)
        else:
            first=number("Varianza 1","Varianza piloto 1.",low=0)
            second=number("Varianza 2","Varianza piloto 2.",low=0)
        N1=finite()
        N2=finite()
        ratio=number("Razon n2/n1","Asignacion del segundo grupo.",1.,0)
        preview("Margen de diferencia","IC de diferencia con nivel 1-alfa",alpha)
        n1,n2,achieved=P.pair_margin_size(first,second,error,ratio,alpha,N1,N2)
        req={"title":"Margen dos grupos","hypothesis":"IC de diferencia con nivel 1-alfa",
             "alpha":alpha,"type":"margin","trace":("EE^2=var1/n1*CPF1+var2/n2*CPF2",
             "n2=ceil(razon*n1)","Margen=z*EE")}
        if n1>2:
            import math
            prior=int(math.ceil((n1-1)*ratio))
            previous=D.quantile("Normal",alpha/2,upper=True)*math.sqrt(
                P.se(first,n1-1,N1)**2+P.se(second,prior,N2)**2)
            req["trace"]+=("Margen previo n1=%d: %s"%(n1-1,fmt(previous)),)
        return line_result(req["title"],req,
                           {"n1":n1,"n2":n2,"margin":achieved,"requested":error},())
    if model==0:
        source=C.choose("p piloto",("Desconocida: .5","Ingresar p"))
        value=.5 if source==0 else number("p piloto","Estimacion previa.",low=0)
        if not 0<=value<=1:
            raise ValueError("p fuera de [0,1]")
        variance=value*(1-value)
    else:
        variance=number("Varianza","Sigma cuadrado o piloto.",low=0)
    preview("Tamano por margen","P(|estimador-theta|<=E) >= 1-alfa",alpha)
    n=P.margin_size(variance,error,alpha,population)
    z=D.quantile("Normal",alpha/2,upper=True)
    achieved=z*P.se(variance,n,population)
    req={"title":"Tamano por margen","hypothesis":"P(|estimador-theta|<=E) >= 1-alfa",
         "alpha":alpha,"type":"margin","trace":("EE=sqrt(var/n * CPF)",
         "N-1 en CPF; varianza piloto declarada","n minimo entero "+str(n))}
    res={"n":n,"margin":achieved,"requested":error,"model":"Normal aproximada"}
    return line_result(req["title"],req,res,())


def read_counts(count,tag):
    return tuple(integer("%s %d"%(tag,i),"Frecuencia entera no negativa.",0,0,1000000)
                 for i in range(count))


from PEAR8 import legacy_gof as gof, grouped


def table(design=None):
    alpha=level()
    kind=design or ("independencia","homogeneidad")[C.choose("Diseno tabla",("Una muestra cruzada","Grupos independientes"))]
    r=integer("Categorias A" if kind=="independencia" else "Grupos o poblaciones","Representadas por filas.",2,2,10)
    c=integer("Categorias B" if kind=="independencia" else "Categorias de variable","Representadas por columnas.",2,2,10)
    values=tuple(read_counts(c,"Fila %d col"%i) for i in range(r))
    preview("Tabla "+kind,"H0: "+("independencia" if kind=="independencia" else "homogeneidad"),alpha)
    result=H.contingency(values,alpha,kind)
    if r==2 and c==2 and not result["valid"]:
        if V.confirm("Fisher 2x2 [A]?"):
            result["fisher"]=H.fisher_2x2(values)
    req={"title":"Tabla "+kind,"hypothesis":"H0: "+("variables independientes" if kind=="independencia" else "proporciones iguales"),
         "alpha":alpha,"type":"pearson","trace":("E_ij=total fila*total col/n",
         "Chi2=sum (O-E)^2/E","gl=(r-1)(c-1)")}
    req["alternative"]="H1: hay asociacion entre A y B" if kind=="independencia" else "H1: alguna poblacion tiene distinta distribucion de categorias"
    return line_result(req["title"],req,result,())


from SUB1BREP import view


def execute(session,key):
    if key=="7":
        from PEAR8 import run
        run(session)
        return
    from SUBFIN import run
    routes={"1":lambda:power("power"),"2":lambda:power("size"),
            "3":margin,"4":gof,"5":table,"6":lambda:run(session),
            "8":lambda:table("independencia"),"9":lambda:table("homogeneidad"),
            "10":lambda:margin(True)}
    if key in routes:
        answer=routes[key]()
        if answer is None:
            return
        req,res,rows=answer
        view(session,session.calculate(rows,req,res))


def menu(session):
    while True:
        key=V.menu("PLAN Y PEARSON 01B",("1 Potencia","2 n por potencia","3 n por margen",
                                    "4 GOF Pearson","5 Tabla r x c",
                                    "6 Contraste MAS finito","7 GOF por distribucion","8 Independencia",
                                    "9 Homogeneidad","10 Margen porcentual","0 Volver")).lower()
        if key in ("0","x"):
            return
        try:
            execute(session,key)
        except V.Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError) as error:
            V.report("Revisar entrada",(str(error),))
