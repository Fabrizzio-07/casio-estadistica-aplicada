"""Guided shape, K-S and nonparametric entry from FININI."""
import FVIEW as V
import FEDIT as E
import SUBCAP as C
import SUBDATA as S
import SUBSHAPE
import SUBKS
import SUBNP
from SUBNREP import view


LABELS=("Forma","Kolmogorov-Smirnov","Rachas","Signos","Wilcoxon",
        "Mann-Whitney","Kruskal-Wallis","Friedman","Spearman")
HYPOTHESES=("Diagnostico de compatibilidad con normalidad",
            "H0: F=F0 continua especificada; H1: difiere",
            "H0: orden aleatorio; H1: rachas atipicas",
            "H0: signos + y - equiprobables",
            "H0: centro de diferencias=referencia bajo simetria",
            "H0: distribuciones independientes iguales",
            "H0: distribuciones de grupos iguales",
            "H0: tratamientos iguales dentro de bloques",
            "H0: asociacion por rangos nula")
DESIGNS=("Una muestra o diferencias pareadas","Muestra iid continua",
         "Secuencia ordenada de dos categorias","Una muestra o pares",
         "Diferencias pareadas independientes","Dos grupos independientes",
         "Grupos independientes","Bloques completos independientes",
         "Pares de observaciones")
ASSUMPTIONS=("Indicador descriptivo; no prueba formal",
             "CDF fija para tabla clasica; estimacion/empates cambian ley",
             "Intercambiabilidad condicional de la secuencia",
             "Signos independientes; ceros excluidos",
             "Diferencias simetricas para centro; ceros excluidos",
             "Intercambiabilidad; localizacion requiere formas comparables",
             "Intercambiabilidad; localizacion requiere formas comparables",
             "Permutabilidad dentro de cada bloque",
             "Pares intercambiables bajo H0 de permutacion")


def raw():
    data=C.capture("raw")
    return tuple(row[0] for row in data[4]),(data,())


def pairs():
    data=C.capture("pairs")
    return tuple(row[0]-row[1] for row in data[4]),(data,())


def differences():
    choice=C.choose("Datos pareados",("Diferencias directas","Filas X,Y"))
    return raw() if choice==0 else pairs()


def alpha():
    value=C.number("Alfa","Nivel del enunciado; .05 por defecto.",.05)
    if not 0<value<1:
        raise ValueError("Alfa en (0,1)")
    return value


def tail():
    return ("two","left","right")[C.choose("Alternativa",("Bilateral","Menor","Mayor"))]


def matrix():
    blocks=int(C.number("Bloques","Filas completas, 2..8.",3,"int",2,8))
    groups=int(C.number("Tratamientos","Columnas, 3..5.",3,"int",3,5))
    names=tuple("T"+str(j+1) for j in range(groups))
    rows=[(None,)*groups for i in range(blocks)]
    E.capture("INF",names,rows,0,blocks*groups,
              help_fields=tuple("Tratamiento dentro del mismo bloque." for name in names))
    data=S.draft("raw","Bloques en orden","",tuple((value,) for row in rows for value in row))
    return tuple(rows),(data,())


def prepare(index):
    method=("shape","ks","runs","signs","wilcoxon","mann",
            "kruskal","friedman","spearman")[index]
    settings={}
    if method in ("shape","ks"):
        if method=="shape":
            option=C.choose("Rol de datos",("Observaciones","Diferencias pareadas"))
            values,source=(raw() if option==0 else pairs())
        else:
            values,source=raw()
            family=C.choose("CDF",("Normal","Exponencial","Binomial discreta","Otras familias"))
            if family==3:
                from SUBDLAW import NAMES
                settings["family"]=NAMES[C.choose("Familia de F0",NAMES)]
            else:
                settings["family"]=("normal","exponential","binomial")[family]
            status=C.choose("Origen de F0",("Parametros fijos","Estimados misma muestra",
                                            "Distribucion discreta","Redondeos/empates",
                                            "Residuos de regresion"))
            settings["estimated"]=status==1
            settings["discrete"]=status==2 or settings["family"]=="binomial"
            settings["rounded"]=status==3
            settings["residuals"]=status==4
            if family==3:
                if status!=1:
                    from SUBDUI import parameters
                    settings["parameters"]=parameters(settings["family"])
            elif settings["family"]=="binomial":
                if status==1:
                    raise ValueError("Para ajustar binomial, usa el motor de estimacion; K-S descriptivo")
                settings["parameters"]=(int(C.number("Ensayos m","Soporte 0..m.",kind="int",low=1)),
                                        C.number("p fijada","Probabilidad de exito.",low=0))
            elif status!=1:
                if settings["family"]=="normal":
                    settings["parameters"]=(C.number("Mu fijada","Media bajo H0.",0.),
                                            C.number("Sigma fijada","Desv. positiva bajo H0.",1.,low=0))
                else:
                    settings["parameters"]=(C.number("Escala fijada","Media exponencial bajo H0.",1.,low=0),)
        settings["values"]=values
    elif method=="runs":
        mode=C.choose("Entrada rachas",("Secuencia 0/1","Conteos R,n1,n2",
                                       "Observaciones y corte","Observaciones y mediana"))
        if mode==0:
            sequence=C.text("Bits en orden",size=80)
            settings["bits"]=tuple(int(c) for c in sequence)
            source=None
        elif mode==1:
            settings["r"]=int(C.number("R","Numero observado de rachas.",kind="int",low=2))
            settings["n1"]=int(C.number("n1","Total de unos.",kind="int",low=1))
            settings["n2"]=int(C.number("n2","Total de ceros.",kind="int",low=1))
            source=None
        else:
            values,source=raw()
            settings["values"]=values
            settings["median"]=mode==3
            if mode==2:
                settings["cut"]=C.number("Corte","Valores iguales se excluyen.")
    elif method in ("signs","wilcoxon"):
        values,source=differences()
        settings["differences"]=values
        settings["reference"]=C.number("D0","Diferencia nula.",0.)
    elif method in ("mann","spearman"):
        if method=="mann":
            first,a=raw()
            second,b=raw()
            settings["first"]=first
            settings["second"]=second
            source=(a,b)
        else:
            data=C.capture("pairs")
            settings["first"]=tuple(row[0] for row in data[4])
            settings["second"]=tuple(row[1] for row in data[4])
            source=(data,())
    elif method=="kruskal":
        count=int(C.number("Grupos","Grupos independientes, 2..4.",3,"int",2,4))
        groups=[]
        sources=[]
        for i in range(count):
            values,data=raw()
            groups.append(values)
            sources.append(data)
        settings["groups"]=tuple(groups)
        source=tuple(sources)
    else:
        settings["rows"],source=matrix()
    return method,settings,source


def run(session,index):
    method,settings,source=prepare(index)
    level=alpha()
    side=tail() if method in ("runs","signs","wilcoxon","mann") else "two"
    request={"target":"np","method":method,"title":LABELS[index],
             "hypothesis":HYPOTHESES[index],"design":DESIGNS[index],
             "assumptions":ASSUMPTIONS[index],"alpha":level,"source":"Originales"}
    V.report("Antes de calcular",(request["hypothesis"],request["design"],
             request["assumptions"],"Alfa "+str(level),
             "Cola "+side))
    if not V.confirm("Confirmar calculo?"):
        raise V.Cancel()
    if method=="shape":
        result=SUBSHAPE.shape(settings["values"])
    elif method=="ks":
        settings["alpha"]=level
        result=SUBKS.calculate(**settings)
    else:
        settings["alpha"]=level
        if method in ("runs","signs","wilcoxon","mann"):
            settings["tail"]=side
        result=getattr(SUBNP,method)(**settings)
    if source is None:
        sources=()
    elif source and isinstance(source[0],tuple) and len(source[0])==2 and isinstance(source[0][0],tuple):
        sources=source
    else:
        sources=(source,)
    view(session,session.calculate(sources,request,result))


def menu(session):
    while True:
        key=V.menu("NORMALIDAD Y NP 02",tuple(str(i+1)+" "+label
                                            for i,label in zip(range(len(LABELS)),LABELS))+
                   ("0 Volver",)).lower()
        if key in ("0","x"):
            return
        try:
            position=int(key)-1
            if 0<=position<len(LABELS):
                run(session,position)
        except V.Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError,MemoryError) as error:
            V.report("Revisar datos",(str(error),))
