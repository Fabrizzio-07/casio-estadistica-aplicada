import FVIEW as V

def draw(graphic):
    try:
        import FGRAPH
        FGRAPH.draw(*graphic)
        return True
    except (ImportError, MemoryError, ValueError, RuntimeError, AttributeError, TypeError) as error:
        print("Grafico: " + str(error))
        print("2 Desarrollo: tabla")
        return False


def reset(session,key):
    from FINUI import prune_areas
    if getattr(session,"areas",None) is not None:
        session.areas.pop(key,None)
    session.sub_last=None
    prune_areas(session)


def menu(session):
    from FINUI import area,active_data,consult
    key=V.menu("Area del ejercicio",("1 Regresion","2 Series","3 Experimentos","0 Volver"))
    if key not in ("1","2","3"):
        return
    action=V.menu("Gestion del ejercicio",("1 Nuevo independiente","2 Continuar",
                  "3 Modificar datos","4 Cambiar configuracion","5 Consultar resultados","0 Volver"))
    if action=="1":
        reset(session,key)
        if key=="1":
            area(session,key).fresh=True
        print("Nuevo: elige el procedimiento y sus datos")
    elif action in ("2","5"):
        if action=="5":
            from FBOOK import menu as books
            books(session)
        else:
            area(session,key).run()
    elif action=="3":
        data=active_data(area(session,key),key)
        if data is None:
            print("Abre primero un procedimiento con datos")
        elif data[0]>0:
            consult(session,data)
        else:
            from FEDIT import edit
            draft=edit(session,data[2],data[3],list(data[4]),temporary=True)
            if draft is not None:
                current=area(session,key)
                old_meta=current.data.meta if key=="2" else None
                old_exp=current.active if key=="3" else None
                reset(session,key)
                current=area(session,key)
                if key=="1":
                    from RGFIT import defaults
                    current.data=draft
                    current.config=defaults(draft)
                elif key=="2":
                    current.use(draft,draft[3] if draft[2]=="SER" else old_meta)
                else:
                    current.active=current.model(draft,old_exp["design"],old_exp["fields"])
    elif action=="4":
        current=area(session,key)
        if key=="1":
            current.intercept()
        else:
            current.run()


def subset(k, title):
    while True:
        raw = V.ask(title+" (0 ninguno): ").lower()
        if raw=="x":
            raise V.Cancel()
        if raw in ("", "0"):
            return ()
        if len(raw)==len(set(raw)) and all(c in "1234567"[:k] for c in raw):
            return tuple(sorted(int(c)-1 for c in raw))
        print("Usa digitos distintos")


