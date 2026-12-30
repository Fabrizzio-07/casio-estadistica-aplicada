import FVIEW as V
import SUBCAP as C
import SUBDATA as D
import SUBINF as I
import SUBRAM as R
import SUBVIEW as O


def design():
    key = C.choose("Diseno de muestreo",("Aleatoria/indep.","MAS finito sin rep.","Diseno no consta","Dependencia conocida"))
    if key==1:
        return "CPF_FINITO"
    state = "indicado" if key==0 else "incumplido" if key==3 else "no comprobable"
    return ("Diseno",state, "Indep. entre unidades" if key==0 else "Independencia por revisar")


def normal(paired=False):
    key = C.choose("Normalidad de D" if paired else "Normalidad poblac.",
                   ("Indicada","No comprobable","Incumplida conocida"))
    return ("Normalidad",("indicado","no comprobable","incumplido")[key],
            ("Segun enunciado","Revisar forma/diseno","Ley de referencia invalida")[key])


def level(alpha=.05):
    while True:
        val = C.number("Alfa","Nivel del problema. EXE conserva el mostrado.",alpha)
        if 0<val<1 and val/2>0:
            return val
        print("Alfa fuera de (0,1)")


def hypotheses(request):
    if request.get("fixed_null"):
        pass
    elif request["target"]=="variance":
        if C.choose("Referencia H0",("Varianza","Desv. estandar"))==1:
            sd = C.number("Desv. nula","Se eleva al cuadrado para contrastar.",low=0)
            request["null"] = sd**2
        else:
            request["null"] = C.number("Varianza nula","Varianza poblacional en H0.",low=0)
    else:
        request["null"] = C.number("Valor nulo","Valor o frontera poblacional. Puede ser no cero.",
                                    request.get("null",0.))
    request["tail"] = ("two","left","right")[C.choose("Alternativa H1",("Diferente !=","Menor <","Mayor >"))]


def preview(request):
    if request["operation"]=="ic":
        V.report("Antes de calcular",(O.context(request),"Estimar "+request["parameter"],O.interval_name(request)))
    else:
        V.report("Antes de calcular",(O.hypotheses(request),O.interpretation(request),O.context(request)))


def prepare(request,interval=False):
    if interval:
        request["operation"] = "ic"
        request["tail"] = ("two","right","left")[C.choose("Tipo de intervalo",("Bilateral","Limite inferior","Limite superior"))]
    elif request["target"]!="pairsf":
        hypotheses(request)


def ready(request,inputs):
    while True:
        preview(request)
        label = "intervalo" if request["operation"]=="ic" else "H0/H1"
        key = C.choose("Confirmar "+label,("Usar "+label,"Editar "+label))
        if key==0:
            break
        prepare(request,request["operation"]=="ic")
    request["alpha"] = level(request.get("alpha",.05))
    V.report("Supuestos",O.conditions(request))
    if request["operation"]=="test" and request["method"] in ("Zprop","Zprop2"):
        from SUBPROP import score
        sample = tuple(D.summary(d,f) for d,f in inputs)
        _,_,counts,_ = score(sample,request["target"],request["null"])
        V.report("Esperadas bajo H0",("Minima "+O.fmt(min(counts)),
                 "Cumple 5 por celda" if min(counts)>=5 else "Sin p Z calibrada; elige exacta si aplica."))
    if not V.confirm("Confirmar calculo?"):
        raise V.Cancel()
    return I.solve(request,inputs)


def group_labels(inputs):
    labels = [D.label(data,fields) for data,fields in inputs]
    if len(set(unit for _,unit in labels if unit))>1:
        raise ValueError("Unidades de grupos distintas")
    return tuple(name for name,_ in labels), labels[0][1]


def request_for(inputs,scenario,target="mean",paired=False):
    names,unit = group_labels(inputs)
    param = {"variance":"var","ratio":"var1/var2","pairsf":"var_i/var_j"}.get(target,
            "mu_D" if paired else "mu" if len(inputs)==1 else "mu1-mu2")
    label = ("/".join(names),unit if target=="mean" else (unit+"^2" if target=="variance" and unit else "sin unidad"))
    return {"target":target,"parameter":param,"group_names":names,"label":label,"operation":"test",
            "conditions":(scenario,normal(paired)),"null":1. if target in ("ratio","pairsf") else 0.}


def select_mean(request,inputs):
    samples = [D.summary(data,fields) for data,fields in inputs]
    if request.get("linear"):
        samples = [s for s,c in zip(samples,request["weights"]) if c]
    options = []
    if all(s[3] is not None for s in samples):
        options.append("Z")
    if all(s[2] is not None for s in samples):
        options.extend(("t",) if len(samples)==1 else (("WelchG" if request.get("linear") else "Welch"),"pooled"))
    if not options:
        raise ValueError("Formas de var. incompatibles")
    request["method"] = options[0]
    if len(options)>1 or len(samples)>1:
        options_text = [O.METHODS[m][0]+" ["+O.METHODS[m][1]+"]" for m in options]
        request["method"] = options[C.choose("Metodo: inicia "+options[0],options_text)]
    if request["method"]=="pooled":
        common = V.confirm("Var. comun justificada?")
        condition = ("Varianza comun","indicado" if common else "incumplido",
                     "Modelo confirmado" if common else "F previa no la prueba")
        request["conditions"] += (condition,)


def _finite_route(session,kind,interval=False):
    """Use the existing finite-MAS motors, never the ordinary independent solver."""
    from SUBFIN import run
    result=run(session,kind,interval)
    if result is not None:
        from SUB1BREP import view as finite_view
        req,res,inputs=result
        finite_view(session,session.calculate(inputs,req,res))


def one(session,scenario,interval=False):
    if scenario=="CPF_FINITO":
        _finite_route(session,0,interval)
        return
    inputs = (C.mean_data(session),)
    request = request_for(inputs,scenario)
    request["weights"] = (1,)
    select_mean(request,inputs)
    prepare(request,interval)
    view(session,session.calculate(inputs,request,ready(request,inputs)))


def two(session,scenario,interval=False):
    if scenario=="CPF_FINITO":
        _finite_route(session,2,interval)
        return
    inputs = (C.mean_data(session),C.mean_data(session))
    req = request_for(inputs,scenario)
    req["weights"] = (1,-1)
    prepare(req,interval)
    samples = [D.summary(data,fields) for data,fields in inputs]
    if not all(s[3] is not None for s in samples) and all(s[2] is not None for s in samples):
        if V.confirm("Proponer F previa?"):
            req["alpha"] = level()
            prior = {"target":"ratio","parameter":"var1/var2","method":"F","tail":"two","null":1.,
                     "alpha":req["alpha"],"label":(req["label"][0],"sin unidad"),"operation":"test",
                     "conditions":req["conditions"],"group_names":req["group_names"]}
            check = ready(prior,inputs)
            V.report("F previa",O.steps(prior,check),True)
            V.report("Lectura F previa",("No rechazar F no prueba","varianzas iguales.",
                                       "Elige modelo de medias"))
            req["prior"] = prior,check
    select_mean(req,inputs)
    view(session,session.calculate(inputs,req,ready(req,inputs)))


def paired(session,scenario,interval=False):
    if scenario=="CPF_FINITO":
        raise ValueError("CPF no implementada para pares; revisa el diseno")
    key = C.choose("Datos pareados",("Filas X,Y por par","Resumen de D","Reusar pares o D"))
    if key==2:
        data = C.stored(session,("pairs","diff"),False)
    else:
        data = C.capture(("pairs","diff")[key]),()
    inputs = (data,)
    req = request_for(inputs,scenario,paired=True)
    req["weights"] = (1,)
    req["conditions"] += (("Orden del par","indicado","D = antes o X menos Y; confirma etiquetas"),)
    select_mean(req,inputs)
    prepare(req,interval)
    view(session,session.calculate(inputs,req,ready(req,inputs)))


def variances(session,scenario,kind,interval=False):
    if scenario=="CPF_FINITO":
        raise ValueError("Chi2/F usuales no incorporan CPF de este diseno")
    groups = 1 if kind=="variance" else 2
    if kind=="pairsf":
        groups = C.number("Grupos 3..5","Numero de poblaciones independientes.",3,"int",3,5)
        groups = int(groups)
    items = []
    for _ in range(groups):
        key = C.choose("Datos de varianza",("n y s muestral","Filas nuevas","Reusar conjunto"))
        items.append(C.stored(session,("raw","mean","var")) if key==2 else (C.capture(("var","raw")[key]),()))
    inputs = tuple(items)
    req = request_for(inputs,scenario,kind)
    req["method"] = "chi2" if kind=="variance" else "F"
    if kind=="pairsf":
        req["tail"] = "two"
        req["adjust"] = C.choose("Multiplicidad",("Nominal por par","Bonferroni familiar"))==1
    else:
        prepare(req,interval)
    view(session,session.calculate(inputs,req,ready(req,inputs)))


def combination(session,scenario,interval=False):
    if scenario=="CPF_FINITO":
        raise ValueError("CPF de combinaciones no disponible; evita t ordinaria")
    n = C.number("Medias (2..5)","Grupos independientes; orden de los pesos.",3,"int",2,5)
    inputs = tuple(C.mean_data(session) for _ in range(n))
    req = request_for(inputs,scenario)
    req["parameter"] = "sum(c_i*mu_i)"
    req["linear"] = True
    req["weights"] = tuple(C.form(tuple(("Peso c%d"%(j+1),"float",None,None,"Coeficiente de la media del grupo.")
                                        for j in range(n))))
    if not any(req["weights"]):
        raise ValueError("Al menos un peso no cero")
    C.combination_control(req,inputs,ready)
    select_mean(req,inputs)
    prepare(req,interval)
    view(session,session.calculate(inputs,req,ready(req,inputs)))


def intervals(session):
    option = C.choose("Intervalos",("Una media","Dos medias","Pares","Varianza","Razon F","Combinacion","Una proporcion","Dos proporciones"))
    scenario = design()
    if scenario=="CPF_FINITO":
        if option in (0,1,6,7):
            _finite_route(session,{0:0,1:2,6:1,7:3}[option],True)
            return
        raise ValueError("CPF disponible para medias y proporciones")
    if option in (0,1,2):
        (one,two,paired)[option](session,scenario,True)
    elif option in (3,4):
        variances(session,scenario,("variance","ratio")[option-3],True)
    elif option==5:
        combination(session,scenario,True)
    else:
        from SUBPUI import run
        run(session,scenario,("prop","diffprop")[option-6],True)


def view(session,record):
    while True:
        try:
            R.check(session,record)
            key = V.menu("Resultado SUB",("1 Rapido 2 Desarrollo","3 Interpretac. 4 Teoria",
                         "5 Modo examen","6 Solo resultado 7 Alfa","8 Previa 9 Detalle","10 IC relacionado",
                         "12 Opciones guardado","0 Volver")).lower()
            if key in ("0","x"):
                return
            if key=="6":
                if record[1].get("operation")=="ic" or "pairs" in record[1]:
                    O.show("1",record)
                else:
                    V.report("Solo resultado",(O.evidence(record[0],record[1]),
                                               O.decision(record[1]),
                                               O.conclusion(record[0],record[1])))
            elif key=="12":
                try:
                    R.offer(session,record)
                except (V.Cancel,ValueError,MemoryError) as error:
                    print(str(error) or "Guardado cancelado; resultado disponible")
            elif key=="7":
                inputs = R.check(session,record)
                request = record[0].copy()
                result = ready(request,inputs)
                record = session.calculate(inputs,request,result)
            elif key=="8" and "prior" in record[0]:
                req,res = record[0]["prior"]
                view(session,(req,res,record[2]))
            elif key=="9" and "pairs" in record[1]:
                pairs = record[1]["pairs"]
                ix = C.choose("Informe por par",tuple(req["label"][0] for req,_ in pairs))
                req,res = pairs[ix]
                a,b = req["pair"]
                view(session,(req,res,(record[2][a],record[2][b])))
            elif key in ("1","2","3","4","5","9","10"):
                O.show(key,record)
        except V.Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError,MemoryError) as error:
            for line in V.pages((str(error),)):
                print(line)


from SUBCAP import manage as data_menu


def menu(session):
    while True:
        options = ("1 Una media 2 Dos medias","3 Pares 4 Una varianza","5 Razon F 6 F por pares",
                   "7 Combinacion","8 Datos RAM 9 Ultimo","10 Intervalos","11 Una proporcion","12 Dos proporciones",
                   "13 Categorias A/B","14 Proporciones ponderadas","0 Volver")
        key = V.menu("INFERENCIA SUB 01A",options).lower()
        try:
            if key in ("0","x"):
                return
            if key=="1":
                one(session,design())
            elif key=="2":
                two(session,design())
            elif key=="3":
                paired(session,design())
            elif key in ("4","5","6"):
                variances(session,design(),{"4":"variance","5":"ratio","6":"pairsf"}[key])
            elif key=="7":
                combination(session,design())
            elif key=="10":
                intervals(session)
            elif key in ("11","12","13"):
                scenario=design()
                if scenario=="CPF_FINITO":
                    if key=="13":
                        raise ValueError("CPF para categorias A/B no implementada")
                    _finite_route(session,1 if key=="11" else 3)
                else:
                    from SUBPUI import run
                    run(session,scenario,{"11":"prop","12":"diffprop","13":"category"}[key])
            elif key=="14":
                from MULTI8 import run
                run(session)
            elif key=="8":
                data_menu(session)
            elif key=="9":
                if session.sub_last is None:
                    print("No hay resultado")
                else:
                    R.open_result(session,session.sub_last)
        except V.Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError) as error:
            for line in V.pages((str(error),)):
                print(line)

