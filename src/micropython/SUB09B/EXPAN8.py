"""Recover a balanced/orthogonal ANOVA from sufficient row summaries."""
from REGRES8 import propagate


def complete(n, labels, anchors, tolerance=1e-7):
    if not 0<tolerance<=.01:
        raise ValueError("Tolerancia relativa entre 0 y .01")
    all_labels=tuple(labels)+("E",)
    keys={"SST","glT"}
    for label in all_labels:
        keys.update((label+"SC",label+"CM",label+"gl"))
        if label!="E":
            keys.add(label+"F")
    if not labels or any(key not in keys for key in anchors):
        raise ValueError("Usa una ancla de una fuente de la tabla")
    if any(value<0 or ("gl" in key and (value!=int(value) or value<1))
           for key,value in anchors.items()):
        raise ValueError("SC/CM/F no negativas y gl enteros positivos")
    if n is not None and (n<3 or n!=int(n)):
        raise ValueError("n total entero, al menos 3")
    initial=anchors.copy()
    if n is not None:
        if "glT" in anchors and anchors["glT"]!=n-1:
            raise ValueError("glT no coincide con n-1")
        initial["glT"]=n-1
    rules=[]
    for label in all_labels:
        sc,cm,df=(label+s for s in ("SC","CM","gl"))
        rules.extend(((sc,(cm,df),lambda m,d:m*d),(cm,(sc,df),lambda s,d:s/d),
                      (df,(sc,cm),lambda s,m:s/m)))
        if label!="E":
            f=label+"F"
            rules.extend(((f,(cm,"ECM"),lambda m,e:m/e),
                          (cm,(f,"ECM"),lambda f,e:f*e),("ECM",(cm,f),lambda m,f:m/f)))
    for suffix,total in (("SC","SST"),("gl","glT")):
        fields=tuple(label+suffix for label in all_labels)
        rules.append((total,fields,lambda *values:sum(values)))
        for field in fields:
            rules.append((field,(total,)+tuple(other for other in fields if other!=field),
                          lambda total,*others:total-sum(others)))
    result=propagate(initial,rules,tolerance)
    for key,value in result.items():
        if value<0 or "gl" in key and (value<1 or abs(value-round(value))>1e-6):
            raise ValueError("Anclas producen SC negativas o gl incompatibles")
        if "gl" in key:
            result[key]=int(round(value))
    if result.get("ECM")==0 and any(key.endswith("F") for key in anchors):
        raise ValueError("F publicada no es compatible con CM error cero")
    return result


def run(session):
    import FVIEW as V
    import SUBCAP as C
    from SUBMOD import fmt
    from REGUI8 import report,assumption
    import SUBDIST as D
    names=("DCA","DBCA","DCL","Factorial balanceado")
    mode=C.choose("Diseno experimental",names)
    labels=(("Trat",),("Trat","Bloq"),("Trat","Fila","Col"),("A","B","AB"))[mode]
    n=C.number("n total; 0 si falta","Cantidad de observaciones. glT=n-1.",0,"int",0)
    fields=[]
    for label in labels+("E",):
        fields.extend(label+suffix for suffix in ("SC","CM","gl"))
        if label!="E":
            fields.append(label+"F")
    fields.extend(("SST","glT"))
    anchors={}
    while True:
        key=V.menu("Datos ANOVA",tuple("%d %s%s"%(i+1,field," *" if field in anchors else "")
                  for i,field in zip(range(len(fields)),fields))+("99 Reconstruir","0 Volver"))
        if key in ("0","x"):
            return
        if key=="99":
            break
        if key.isdigit() and 1<=int(key)<=len(fields):
            field=fields[int(key)-1]
            anchors[field]=C.number(field,"Termino de la tabla. E corresponde al error.",anchors.get(field),low=0)
    tolerance=C.number("Tolerancia relativa","EXE para 1e-7. Ajusta por redondeo publicado.",1e-7)
    result=complete(n or None,labels,anchors,tolerance)
    quick=tuple(field+"="+fmt(result[field]) for field in fields if field in result)
    subs=tuple(field+"="+fmt(anchors[field]) for field in fields if field in anchors)
    formula=("CM=SC/gl","F=CM de la fuente/CM del error","SST=sum SC de fuentes y error")
    notes=("Sin filas: no hay residuos para diagnosticar.",)
    if result.get("ECM",0)>0 and "Egl" in result:
        alpha=V.alpha()
        valid,state=assumption()
        notes+=(state,)
        for label in labels:
            if not valid or label+"F" not in result or label+"gl" not in result:
                continue
            f=result[label+"F"]
            df=(result[label+"gl"],result["Egl"])
            p=D.sf("F",f,df)
            critical=D.quantile("F",alpha,df,True)
            subs+=("%s F=%s/%s=%s"%(label,fmt(result[label+"CM"]),fmt(result["ECM"]),fmt(f)),)
            quick+=("%s F(%d,%d) p=%s"%(label,df[0],df[1],fmt(p)),
                    "Rechazo si F > "+fmt(critical),
                    "Evidencia de efecto" if p<alpha else "Evidencia insuficiente")
    missing=tuple(field for field in fields if field not in result)
    if missing:
        notes+=("Faltan "+", ".join(missing),)
    notes+=("H0 por fuente: efecto nulo; H1: al menos un contraste de efecto no nulo.",)
    report(session,"ANOVA experimental",("Diseno "+names[mode],),formula,subs,quick,notes,
           tuple((anchors[x],) for x in fields if x in anchors) or ((n,),))
