"""Pearson classes (-infinity,c1],...,(ck,infinity)."""
import SUBDLAW as Law
from STORE import finite
from SUBPEAR import gof


def probabilities(name,params,cuts):
    Law.validate(name,params)
    if not cuts or any(not finite(x) for x in cuts) or any(a>=b for a,b in zip(cuts,cuts[1:])):
        raise ValueError("Cortes finitos y crecientes; ingresa cada limite una vez")
    if name in Law.DISCRETE and any(x!=int(x) for x in cuts):
        raise ValueError("Cortes enteros para clases discretas")
    points=((0.,1.),)+tuple(Law.cdf_sf(name,x,params) for x in cuts)+((1.,0.),)
    masses=tuple(b[0]-a[0] if b[0]<=.5 else a[1]-b[1] if a[0]>=.5
                 else 1.-a[0]-b[1] for a,b in zip(points,points[1:]))
    if any(p<=0 for p in masses) or abs(sum(masses)-1)>1e-8:
        raise ValueError("Clase sin masa resoluble: revisa soporte o cambia limites")
    return masses


def assess(observed,name,params,cuts,alpha=.05,groups=None,estimated=False):
    masses=probabilities(name,params,cuts)
    expected=tuple(sum(observed)*mass for mass in masses)
    result=gof(observed,expected,0,alpha,groups)
    result["probabilities"]=masses
    result["cutpoints"]=cuts
    if estimated:
        result.update({"df":None,"p":None,"critical":None,"reject":None,"valid":False,
                       "warning":"Parametros ajustados en esta muestra: sin calibracion verificada. Usa Chi2 descriptivo."})
    return result


def run(session):
    import SUBCAP as C
    import FVIEW as V
    from SUBDUI import parameters,source
    from SUB1BUI import read_counts
    from SUB1BREP import view
    from SUBMOD import fmt
    family=Law.NAMES[C.choose("Ley de H0",Law.NAMES)]
    estimated=C.choose("Origen de parametros",("Fijados antes de observar","Ajustados en esta muestra"))==1
    params=parameters(family)
    count=C.number("Numero de clases","Intervalos o categorias exhaustivas, no numero de muestras.",
                   kind="int",low=2,high=20)
    cuts=tuple(C.number("Corte "+str(i+1),"Extremo superior incluido; la ultima clase cubre la cola.")
               for i in range(count-1))
    masses=probabilities(family,params,cuts)
    observed=read_counts(count,"Observada")
    alpha=V.alpha()
    expected=tuple(sum(observed)*p for p in masses)
    V.report("Antes de Pearson",("H0: la distribucion es la ley especificada.",
             "H1: alguna probabilidad de clase difiere.","Ley "+family+" "+str(params),
             "Muestra independiente; clases exhaustivas predefinidas.",
             "Ajuste en la muestra: sin p." if estimated else "Referencia Chi2 aproximada si E>=5."))
    if not V.confirm("Calcular Pearson?"):
        raise V.Cancel()
    grouping=C.choose("Clases",("Conservar","Agrupar contiguas para E>=5"))
    from SUBPEAR import propose_groups
    result=assess(observed,family,params,cuts,alpha,
                  propose_groups(expected) if grouping==1 else None,estimated)
    trace=("X~"+family+" "+str(params),"pi=F(lim sup)-F(lim inf)","Ei=n*pi",
           "Chi2=sum (Oi-Ei)^2/Ei","n="+str(sum(observed)))
    for i,o,e,p in zip(range(count),observed,expected,masses):
        left=fmt(cuts[i-1]) if i else "-inf"
        right=fmt(cuts[i]) if i<len(cuts) else "+inf"
        trace+=("(%s,%s]: p=%s"%(left,right,fmt(p)),
                "O=%d E=%s=%d*%s"%(o,fmt(e),sum(observed),fmt(p)))
    req={"title":"Pearson por distribucion","hypothesis":"H0: ley "+family,"alpha":alpha,
         "alternative":"H1: alguna frecuencia relativa teorica difiere de la poblacional.",
         "type":"pearson","trace":trace}
    rows=((o,p) for o,p in zip(observed,masses))
    view(session,session.calculate(((source("Clases Pearson",rows),()),),req,result))


def legacy_gof():
    import SUBCAP as C
    import SUBPEAR as H
    from SUBMOD import fmt
    from SUB1BUI import level,integer,read_counts,number,preview,grouped,line_result
    alpha=level()
    model=C.choose("Esperadas GOF",("Externas E_i","Binomial ajustada","Exponencial ajustada","Probabilidades p_i"))
    lacks_calibration=False
    if model==1:
        trials=integer("Ensayos m","Categorias 0..m.",low=1,high=20)
        observed=read_counts(trials+1,"O clase")
        if C.choose("Parametro p",("Estimar por MV","Fijado"))==0:
            expected,p,estimated=H.binomial_expected(observed,trials)
        else:
            p=C.number("p fijada","Probabilidad de exito entre 0 y 1.",low=0,high=1)
            expected,_,_=H.binomial_expected(observed,trials,p)
            estimated=0
        detail="Bin(%d,%s)"%(trials,fmt(p))
    elif model==2:
        count=integer("Clases","Clases exhaustivas de [0,inf).",2,2,12)
        observed=read_counts(count,"O clase")
        edges=[0.]
        for i in range(count-1):
            edge=number("Borde superior","Bordes crecientes, ultima clase a infinito.",low=0)
            if edge<=edges[-1]:
                raise ValueError("Bordes crecientes")
            edges.append(edge)
        edges.append(float("inf"))
        scale=number("Escala estimada","Media muestral; fuente suficiente declarada.",low=0)
        expected=H.exponential_expected(sum(observed),edges,scale)
        estimated=1
        lacks_calibration=True
        detail="Exponencial escala "+fmt(scale)
    elif model==3:
        count=integer("Clases","Categorias exhaustivas.",2,2,20)
        observed=read_counts(count,"O clase")
        probs=tuple(number("p clase %d"%i,"Probabilidad teorica de H0; suma 1.",low=0)
                    for i in range(count))
        if any(p<=0 for p in probs) or abs(sum(probs)-1)>1.e-9:
            raise ValueError("p_i positivas y suma 1; corrige probabilidades")
        expected=tuple(sum(observed)*p for p in probs)
        estimated=0
        detail="Probabilidades p_i fijadas"
    else:
        count=integer("Clases","Categorias exhaustivas.",2,2,20)
        observed=read_counts(count,"O clase")
        expected=tuple(number("E clase %d"%i,"Esperada del modelo, total igual a O.",low=0)
                       for i in range(count))
        estimated=integer("Parametros ajustados","0 si modelo totalmente fijado.",0,0,count-1)
        lacks_calibration=estimated>0
        detail="E externas; origen declarado"
    preview("Bondad de ajuste","H0: frecuencias del modelo especificado",alpha)
    result=grouped(observed,expected,estimated,alpha)
    if lacks_calibration or estimated and len(result["groups"])!=len(observed):
        result.update({"p":None,"critical":None,"reject":None,"valid":False,"df":None,
                       "warning":"Ajuste de parametros sin calibracion para esta particion: solo Chi2 descriptivo"})
    req={"title":"Bondad de ajuste","hypothesis":"H0: distribucion "+detail,
         "alpha":alpha,"type":"pearson","trace":("E_i=n P(clase_i|H0)",
         "Chi2=sum (O-E)^2/E","gl=clases-1-parametros ajustados")}
    return line_result(req["title"],req,result,())


def grouped(observed,expected,estimated,alpha):
    import SUBPEAR as H
    import FVIEW as V
    import SUBCAP as C
    from SUBMOD import fmt
    from SUB1BUI import integer
    raw=H.gof(observed,expected,estimated,alpha)
    V.report("O/E originales",tuple("%d: O=%d E=%s"%(i,observed[i],fmt(expected[i]))
                     for i in range(len(observed))))
    choice=C.choose("Agrupar clases",("No agrupar","Propuesta E>=5","Manual contigua"))
    if choice==0:
        return raw
    if choice==1:
        return H.gof(observed,expected,estimated,alpha,H.propose_groups(expected))
    count=integer("Clases finales","Numero de clases tras agrupar.",2,1,len(observed))
    cuts=[]
    previous=0
    for j in range(count-1):
        boundary=integer("Fin clase %d"%(j+1),"Indice final inclusivo, desde cero.",
                         previous,previous,len(observed)-count+j)
        cuts.append(boundary+1)
        previous=boundary+1
    ends=(0,)+tuple(cuts)+(len(observed),)
    groups=tuple(tuple(range(ends[i],ends[i+1])) for i in range(count))
    return H.gof(observed,expected,estimated,alpha,groups)


