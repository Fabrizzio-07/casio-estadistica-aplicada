import FVIEW as V


def identify():
    key = V.menu("FACTORES DE INTERES",("1 Un tratamiento","2 Dos factores cruzados",
                                       "3 Otro caso","0 Volver"))
    if key in ("1","2"):
        if key=="2":
            if V.confirm("Replicas por celda?"):
                return 3
            V.view(("Modelo sin replicas","AB y error mezclados",
                    "Modelo aditivo solo si el diseno lo permite."))
            return None
        blocks = V.menu("FUENTES DE BLOQUEO",("1 Ninguna","2 Una","3 Dos","0 Volver"))
        if blocks=="1":
            return 1
        if blocks=="2":
            if V.confirm("Toda trat. por bloque?"):
                return 2
            V.view(("Bloques incompletos","Consulta DBICA:","Exp 9 Teoria."))
        elif blocks=="3":
            if V.confirm("Una trat/fila y col?"):
                return 4
            V.view(("DCL requiere cada nivel","una vez por fila","y una vez por columna."))
    elif key=="3":
        from DETHEO import catalog
        catalog()
    return None


def labels(session,data):
    from DEPOST import select
    from FDATA import experiment_labels
    field = select("Campo",tuple(f for f in data[3] if f not in ("Rep","Orden")))
    col = data[3].index(field)+1
    code = select("Nivel",sorted(set(row[col] for row in data[4])))
    label = V.ask("Etiqueta (x cancela): ")
    if label.lower()!="x":
        values = {f:dict(levels) for f,levels in session.labels.get(data[0],{}).items()}
        levels = values.setdefault(field,{})
        if label:
            levels[code] = label
        else:
            levels.pop(code,None)
        session.labels[data[0]] = experiment_labels(data[3],values)


def current(menu):
    return menu.active["design"]+1 if menu.active else None


def heading(menu):
    from DEUI import TOPICS
    design = current(menu)
    if design is not None:
        print(TOPICS[design-1])
        data = menu.active["data"]
        if data is not None:
            print("#%d r%d"%data[:2])


def report(menu,topic,detail,best=False):
    from DEUI import TOPICS
    menu.topic = topic
    if topic==5 and best:
        from DEPOST import prepare
        req = menu.requests.get(5)
        if req is None or req[0]!="best":
            menu.requests[5] = prepare(menu.active,5)
    if menu.checked:
        # The guided workbench shares the last confirmed, unadjusted alfa.
        if any(type(k)==int for k in menu.checked):
            menu.checked.add(topic)
    menu.best_pairs = not best
    try:
        V.report(TOPICS[topic-1],menu.results(detail),detail and topic<=4)
    finally:
        menu.best_pairs = True


def follow(menu,choice,detail):
    design = current(menu)
    if choice=="1":
        report(menu,design,detail)
    elif choice=="2":
        req = menu.requests.get(5)
        if req and req[0]=="best":
            menu.requests.pop(5)
        report(menu,5,detail)
    elif choice=="3":
        report(menu,5,detail,True)
    elif choice=="4":
        report(menu,6,detail)
    elif choice=="5":
        report(menu,7,detail)
    elif choice=="6":
        menu.topic = 8
        if detail:
            report(menu,8,True)
        else:
            return menu.graph()
    return None


def editable(menu,route):
    if route in (1,2,3,4,9):
        menu.topic = 3 if route==9 else route
        return menu.load(route==9)
    if route==6 or menu.active is not None:
        return True
    menu.topic = 5
    return menu.load()


def worksheet(menu,scope):
    title = {5:"Pares e intervalos",6:"Eficiencia y F",7:"Validacion interna",8:"Elegir mejor"}.get(scope,"Solucion experimental")
    selected = {5:"2",6:"4",7:"5",8:"3"}.get(scope)
    while True:
        heading(menu)
        if selected:
            options = ("1 Rapido 2 Desarrollo","3 Nueva consulta","8 Alfa 9 Mas apartados","0 Volver")
        else:
            can_compare = menu.active["data"] is not None and (
                current(menu)>1 or menu.compatible(menu.active["data"]))
            options = ("1 Modelo y ANOVA","2 Pares/IC 3 Mejor",
                       ("4 Eficiencia 5 Sup." if can_compare else "5 Supuestos"),
                       "6 Graficos 7 Completa","8 Alfa 9 Otro/ajustes","0 Volver")
        key = V.menu(title,options).lower()
        try:
            if key in ("0","x"):
                return None
            if key=="8":
                menu.level = V.alpha(menu.level)
                menu.checked.add(current(menu) or 6)
            elif selected:
                if key=="3":
                    topic = {"2":5,"3":5,"4":6,"5":7}[selected]
                    menu.requests.pop(topic,None)
                    menu.checked.discard("familia")
                elif key=="9" and menu.active:
                    selected = None
                elif key in ("1","2"):
                    graphic = follow(menu,selected,key=="2")
                    if graphic is not None:
                        return graphic
            elif key=="9":
                branch = V.menu("AJUSTES EXP.",("1 Cambiar conjunto","2 Etiquetar niveles",
                                               "3 Reiniciar consultas","0 Volver"))
                if branch=="1":
                    menu.topic = 5
                    menu.load(True)
                elif branch=="2" and menu.active["data"] is not None:
                    labels(menu.session,menu.active["data"])
                elif branch=="3":
                    menu.requests.clear()
            elif key=="7":
                print("1 ANOVA 2 Pares/IC")
                print("3 Mejor 4 Eficiencia" if can_compare else "3 Mejor")
                print("5 Sup. 6 Tabla graf.")
                todo = V.ask("Digitos en orden: ").lower()
                allowed = "123456" if can_compare else "12356"
                if len(set(todo))!=len(todo) or any(c not in allowed for c in todo):
                    raise ValueError("Elige opciones distintas disponibles")
                for item in todo:
                    follow(menu,item,True)
            elif key in ("1","2","3","4","5","6") and (key!="4" or can_compare):
                if key=="1":
                    mode = V.menu("MODELO Y ANOVA",("1 Rapido 2 Desarrollo","0 Volver"))
                    if mode in ("1","2"):
                        follow(menu,key,mode=="2")
                else:
                    graphic = follow(menu,key,key!="6")
                    if graphic is not None:
                        return graphic
        except V.Cancel:
            print("Operacion cancelada")
        except (ValueError,OverflowError,ZeroDivisionError) as error:
            print(error)


def run(menu,route):
    if route==0:
        route = identify()
        if route is None:
            return None
        from DEUI import TOPICS
        if not V.confirm("Abrir "+TOPICS[route-1]+"?"):
            return None
    if not editable(menu,route):
        return None
    return worksheet(menu,route)
