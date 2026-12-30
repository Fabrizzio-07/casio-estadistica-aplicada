import FVIEW as V

TOPIC = (1,2,3,5,5,4,6,7,8)
TITLES = ("Esquema","Estacionalidad","Indices y Y*","Tendencia","Agregado y eje",
          "Ciclo e irregular","Pronostico","Validar en test","Supuestos del modelo")


def scheme(menu,detail):
    from TSSTAT import moments, scheme as fit_scheme
    from TSREP import num
    rows,cd,cq,_,positive = fit_scheme(menu.data)
    yield ("p "+str(menu.data.p),"CV(D) "+num(cd),"CV(Q) "+num(cq),
           "CV menor orienta", "No es un contraste")
    if not positive:
        yield "Mult requiere Y>0."
    if cd is None or cq is None:
        yield ("CV ND con media casi", "cero, n<2 o razon ND")
    if detail:
        yield ("D=Yt-Y(t-p)", "Q=Yt/Y(t-p)", "CV=s/abs(media)")
        for i,label in ((0,"Diferencias"),(1,"Cocientes")):
            mean,sd,_ = moments([row[i] for row in rows])
            yield (label,"Media "+num(mean),"s muestral "+num(sd))
        for i,(diff,ratio) in zip(range(len(rows)),rows):
            yield (menu.data.date(menu.data.first+menu.data.p+i),"D "+num(diff),"Q "+num(ratio))


def seasonal_choice(menu):
    key = V.menu("METODO ESTACIONAL",("1 ANOVA por fase","2 Kruskal-Wallis","3 Dummy y configur.",
                                      "4 Comparar metodos","0 Volver")).lower()
    if key=="3" and V.confirm("Configurar dummy?"):
        from TSDS import settings
        menu.seas_options = settings(menu)
        menu.seas_active = None
    if key in ("1","2","3"):
        menu.method = ("anova","kw","dummy")[int(key)-1]
        menu.guided_season = "uno"
        if key=="2":
            menu.seas_active = None
    elif key=="4":
        menu.guided_season = "todos"
    return key in ("1","2","3","4")


def season(menu,detail):
    if menu.guided_season!="todos":
        for row in menu.report(detail):
            yield row
        return
    yield ("H0 distintas:", "ANOVA: medias", "KW: distribuciones", "Dummy: aporte dada X", "KW no corrige orden")
    previous,active = menu.method,menu.seas_active
    try:
        for key in ("anova","kw","dummy"):
            menu.method = key
            try:
                for row in menu.report(detail):
                    yield row
            except (ValueError,OverflowError,ZeroDivisionError) as error:
                yield (key,"ND: "+str(error))
    finally:
        menu.method,menu.seas_active = previous,active


def test_options(menu):
    from TSVALID import KINDS
    n,count,_ = menu.split
    n = V.bounded("n Train",2,menu.data.n-1,n)
    count = V.bounded("n Test",1,menu.data.n-n,min(count,menu.data.n-n))
    prompt = ("1 Clasica 2 RLM","3 Dummy 4 Otra tend.","Digitos (EXE actual)")
    raw = V.menu("CANDIDATOS TEST",prompt).lower()
    if raw=="x":
        raise V.Cancel()
    if len(set(raw))!=len(raw) or any(x not in "1234" for x in raw):
        raise ValueError("Usa digitos distintos 1..4")
    candidates = tuple(KINDS[int(x)-1][0] for x in raw) if raw else menu.candidates
    if (candidates is None or "Dummy" in candidates) and V.confirm("Configurar dummy?"):
        menu.dummy_options()
    menu.split = n,count,False
    menu.candidates = candidates


def diagnostic_choice(menu):
    key = V.menu("RESIDUOS DE",("1 Tendencia actual","2 ANOVA de fases","3 Dummy configurada",
                               "0 Volver")).lower()
    if key not in ("1","2","3"):
        return
    if key=="2":
        from TSDS import anova_model
        menu.seas_active = anova_model(menu.data)
    elif key=="3":
        from TSDS import diagnostic_model
        diagnostic_model(menu)
    shape = V.confirm("Solo forma AS y K?")
    menu.diagnostic = (3 if key=="1" else 4) if shape else (1 if key=="1" else 2)


def details(menu,route,detail):
    from TSREP import num
    header = ("#%d r%d"%menu.data.data[:2], "Aditivo" if not menu.cfg[0] else "Multiplicativo",
              ("Ajusta Y" if menu.cfg[6] else "Ajusta Y*") if route in (4,5,6,8) else
              "Fases %d"%menu.data.p)
    yield header
    if route==1:
        rows = scheme(menu,detail)
    elif route==2:
        rows = season(menu,detail)
    elif route==6:
        from TSOUT import cycle_report
        rows = cycle_report(menu.data,menu.fit(),menu.cycle_method,detail)
    else:
        rows = menu.report(detail)
    for row in rows:
        yield row
    if route==3:
        factors = menu.indices()["E"]
        for i,value in zip(range(len(factors)),factors):
            effect = 100*(value-1) if menu.cfg[0] else value
            yield ("Fase "+str(i+1),("Desvio "+num(effect)+"%" if menu.cfg[0] else
                                    "Desvio "+num(effect)+" de Y"))
    elif route==4:
        yield ("Lee pendiente segun t.", "Comparar: mismas filas", "y escala de Y.")
    elif route==8:
        rows = menu.last_test[-1]
        scored = [(v[0]["RMSE"],name) for name,v in rows.items() if type(v)!=str]
        if len(scored)>1:
            best = min(x[0] for x in scored)
            yield "RMSE minimo en test"
            for rmse,name in scored:
                if rmse==best:
                    yield name+" "+num(rmse)
            yield "Solo para este corte."
    elif route==9:
        yield "NR: evidencia limitada."


def tools(menu,route):
    from TSXUI import annual, trend_tools
    if route==3:
        from FBOOK import save
        save(menu.session,"indices",menu.data.data,menu.cfg,menu.indices())
    elif route in (4,5):
        key = V.menu("TENDENCIA Y EJE",("1 F recta/parabola","2 Tabla t 3 Matrices",
                                      "4 Guardar ajuste","5 Agregar anual 6 Eje",
                                      "7 Guardar recta/parab.","0 Volver"))
        codes = {"1":"1","2":"4","3":"5","4":"6","6":"2"}
        if key=="5":
            annual(menu,True)
        elif key=="7":
            save_pair(menu)
        elif key in codes:
            trend_tools(menu,codes[key])
    elif route==8 and menu.last_test is not None:
        from FBOOK import save
        save(menu.session,"test",menu.data.data,menu.cfg,menu.last_test)
    elif route==2:
        from FBOOK import save
        if menu.method=="dummy":
            from TSDS import diagnostic_model
            save(menu.session,"dummy",menu.data.data,menu.cfg,diagnostic_model(menu))
        else:
            from TSSTAT import season as test
            sizes,results,sums = test(menu.data,menu.method,menu.level)
            save(menu.session,"contraste",menu.data.data,menu.cfg,(menu.method,sizes,results,sums,menu.level))


def save_pair(menu):
    from FBOOK import MAX_BOOKS, put
    cfg = menu.cfg
    if cfg[3]!="polinomio":
        raise ValueError("Elige familia polinomica")
    if len(menu.session.books)+2>MAX_BOOKS:
        raise ValueError("Se necesitan 2 lugares RAM")
    fitted = []
    try:
        for degree in (1,2):
            menu.cfg = cfg[:4]+(degree,)+cfg[5:]
            fitted.append((menu.cfg,menu.fit()))
    finally:
        menu.cfg = cfg
    session=menu.session
    data=menu.data.data
    if data[0]<0:
        if not V.confirm("Guardar fuente y dos modelos?"):
            return
        stored=session.commit(data[2],data[3],data[4])
        session.time_meta[stored[0]]=menu.data.meta
    else:
        stored=data
    first=session.next_book
    try:
        for name,(settings,model) in zip(("Recta","Parabola"),fitted):
            number=put(session,"tendencia",stored,settings,model,name)
            print("Guardado #%d %s"%(number,name))
    except (ValueError,MemoryError):
        for number in range(first,session.next_book):
            session.books.pop(number,None)
        session.next_book=first
        if stored is not data:
            session.delete(stored[0])
            session.next_id=stored[0]
        raise


def options(menu,route):
    if route==2:
        seasonal_choice(menu)
    elif route==8:
        test_options(menu)
    elif route==9:
        diagnostic_choice(menu)
    else:
        from TSXUI import configure
        configure(menu,{1:"1",3:"12",4:"3457",5:"3457",6:"146"}[route])


def run(menu,route):
    if not menu.select():
        return None
    menu.topic = TOPIC[route-1]
    if route==7:
        print("IC: respuesta media")
        print("IP: una futura Y")
        from TSFCUI import run as forecast
        while menu.topic==6:
            try:
                forecast(menu)
            except V.Cancel:
                print("Operacion cancelada")
            except (ValueError,OverflowError,ZeroDivisionError) as error:
                print(error)
        return None
    extra = {2:"4 Guardar contraste",3:"4 Guardar IE y Y*",4:"4 F / tablas / anual",
             5:"4 Agregar / cambiar t",8:"4 Guardar test",9:"4 Grafico residual"}.get(route)
    infer = route in (2,4,5,8,9)
    while True:
        print("#%d r%d"%menu.data.data[:2])
        labels = ("1 Rapido 2 Desarrollo","3 Configurar")
        if extra:
            labels += (extra,)
        labels += ("5 Ver config. 9 Otro",)
        key = V.menu(TITLES[route-1],labels+(("8 Alfa 0 Volver",) if infer else ("0 Volver",))).lower()
        try:
            if key in ("0","x"):
                return None
            if key=="3":
                options(menu,route)
            elif key=="4" and route==9:
                if menu.diagnostic in (2,4):
                    from TSDS import graphic
                    return graphic(menu,V.confirm("QQ estacional?"))
                menu.graph = 5
                return menu.graph_data()
            elif key=="4" and extra:
                tools(menu,route)
            elif key=="5":
                from TSXUI import show_config
                show_config(menu)
            elif key=="8" and infer:
                menu.level = V.checked_alpha(menu.level,menu.checked,menu.topic,True)
            elif key=="9":
                previous = menu.data
                saved = menu.steps,menu.split
                menu.data = None
                try:
                    if menu.select():
                        if menu.data.data is not previous.data:
                            chosen = menu.data
                            menu.reset()
                            menu.use(chosen.data,chosen.meta)
                        else:
                            menu.steps,menu.split = saved
                    else:
                        menu.data = previous
                except (V.Cancel,ValueError):
                    menu.data = previous
                    raise
            elif key in ("1","2"):
                if route==2 and menu.guided_season is None and not seasonal_choice(menu):
                    continue
                if infer and (route!=9 or menu.diagnostic<=2):
                    menu.level = V.checked_alpha(menu.level,menu.checked,menu.topic)
                V.report(TITLES[route-1],details(menu,route,key=="2"))
        except V.Cancel:
            print("Operacion cancelada")
        except (ValueError,OverflowError,ZeroDivisionError) as error:
            print(error)
