import FDATA as D
import FVIEW as V

_session = None
_paused = None


def pick(session, kinds, create=False):
    while True:
        matches = [session.sets[i] for i in sorted(session.sets) if session.sets[i][2] in kinds]
        if matches:
            V.view(D.tag(data) for data in matches)
        else:
            print("Sin conjuntos")
        if create:
            print("00 Nuevo (n)" if matches else "1 Nuevo")
        raw = V.ask("ID o 0: ").upper()
        if raw in ("0", "X"):
            return None
        if create and (raw in ("N","00") or (raw == "1" and not matches)):
            return new_data(session, kinds, temporary=getattr(session,"draft",None) is not None)
        try:
            dataset_id = int(raw)
        except ValueError:
            print("ID invalido")
            continue
        for data in matches:
            if data[0] == dataset_id:
                return data
        print("ID no disponible")


def new_data(session, kinds, temporary=False):
    import FEDIT
    if len(kinds) == 1:
        return FEDIT.create(session, kinds[0], temporary)
    labels = ("1 Regresion", "2 Serie")
    if "EXP" in kinds:
        labels += ("3 Experimento",)
    kind = V.menu("TIPO DE CONJUNTO", labels + ("0 Volver",))
    kind = {"1": "REG", "2": "SER", "3": "EXP"}.get(kind)
    return FEDIT.create(session, kind, temporary) if kind in kinds else None


def manage(session):
    kinds = ("REG", "SER", "EXP")
    while True:
        action = V.menu("GESTOR RAM", ("1 Nuevo", "2 Ver / editar",
                        "3 Duplicar", "4 Importar FDATOS", "5 Eliminar ID",
                        "6 Fuentes de inferencia","0 Volver"))
        if action == "0":
            return
        try:
            if action == "1":
                new_data(session, kinds)
            elif action in ("2", "3", "5"):
                data = pick(session, kinds)
                if data is None:
                    continue
                if action == "3":
                    duplicate = session.duplicate(data[0])
                    print(D.tag(duplicate))
                elif action == "2":
                    consult(session, data)
                elif V.confirm("Eliminar #" + str(data[0]) + "?"):
                    session.delete(data[0])
                    print("Conjunto eliminado")
            elif action == "4":
                import FIMPORT
                FIMPORT.load(session)
            elif action == "6":
                from SUBUI import data_menu
                data_menu(session)
        except V.Cancel:
            print("Captura cancelada")
        except (ValueError, OverflowError) as error:
            print(error)


def consult(session, data):
    import FEDIT
    while True:
        options = ("1 Ver filas", "2 Editar", "3 Ver metadatos")
        if data[2]=="EXP":
            options += ("4 Etiquetas de niveles",)
        action = V.menu(D.tag(data),options+("0 Volver",))
        if action == "0":
            return
        if action == "1":
            FEDIT.rows_view(D.columns(data[2], data[3]), data[4])
        elif action == "2":
            updated = FEDIT.edit(session, data[2], data[3], list(data[4]), data)
            if updated is not None:
                data = updated
        elif action == "3":
            FEDIT.info(data[2], data[3], D.columns(data[2], data[3]), data[4])
        elif action == "4" and data[2]=="EXP":
            from DEGUIDE import labels
            labels(session,data)


def procedure(session, proc):
    import FPROC
    data = None
    while True:
        title = FPROC.NAMES[proc]
        options = ["1 Rapido", "2 Desarrollo", "3 Teoria", "0 Volver"]
        if data is not None:
            options.append("8 Otro 9 Alfa" if proc == "reg" else "8 Otro")
        action = V.menu(title, options)
        if action == "0":
            return
        if action == "3":
            import FTHEORY
            FTHEORY.show(proc)
        elif action == "8":
            data = None
        elif action in ("1", "2") or (action == "9" and data is not None):
            try:
                if data is None:
                    data = pick(session, FPROC.KINDS[proc], True)
                if data is None:
                    continue
                result = session.result(proc, data)
                if result is None:
                    result = FPROC.compute(proc, data)
                    session.remember(proc, data, result)
                elif action == "9" and proc == "reg":
                    result["alpha"] = FPROC.alpha()
                V.view(FPROC.report(proc, data, result, action == "2"))
            except V.Cancel:
                print("Operacion cancelada")
            except (ValueError, OverflowError, ZeroDivisionError) as error:
                print(error)


def active_data(menu,key):
    if key=="3":
        return menu.active["data"] if menu.active else None
    if key=="2":
        return menu.data.data if menu.data else None
    return menu.data


def prune_areas(session):
    areas = getattr(session,"areas",{})
    for key in tuple(areas):
        data = active_data(areas[key],key)
        if data is not None and data[0]>=0 and session.sets.get(data[0]) is not data:
            del areas[key]
    from SUBRAM import prune_temporary
    prune_temporary(session,(active_data(areas[key],key) for key in areas))


def area(session,key):
    if getattr(session,"areas",None) is None:
        session.areas = {}
    prune_areas(session)
    if key not in session.areas:
        if key=="1":
            from RGUI import Menu
        elif key=="2":
            from TSUI import Menu
        else:
            from DEUI import Menu
        session.areas[key] = Menu(session,pick)
    menu = session.areas[key]
    if key=="1" and menu.data is not None:
        config = session.reg_specs.get(menu.data[0])
        if config is not None and config!=menu.config:
            menu.set_config(config)
    return menu


from EXER09 import draw


def procedures(session, resume=None):
    global _paused
    while True:
        key = resume[0] if resume else V.menu("PROCEDIMIENTOS", ("1 Regresion", "2 Series de tiempo",
                                         "3 Experimentos","4 Gestionar ejercicio", "0 Volver"))
        if key == "0":
            return
        if key=="4":
            from EXER09 import menu as exercise
            exercise(session)
            continue
        if key in ("1", "2", "3"):
            menu = resume[1] if resume else area(session,key)
            if not resume:
                menu.topic = 0
            resume = None
            while True:
                graphic = menu.run()
                if graphic is None:
                    break
                if draw(graphic):
                    _paused = (key, menu)
                    return True


def exam(session,resume=None):
    global _paused
    from FEXAM import menu
    while True:
        result = menu(lambda key:area(session,key),resume)
        if result is None:
            return False
        resume,graphic = result
        if draw(graphic):
            _paused = ("exam",resume)
            return True


def main():
    global _session, _paused
    if _session is None:
        from SUBRAM import Session
        _session = Session()
    session = _session
    while True:
        try:
            if _paused is not None:
                resume = _paused
                _paused = None
                if (exam(session,resume[1]) if resume[0]=="exam" else procedures(session,resume)):
                    return
            import FBOOK
            print("RAM %d/%d; libros %d/%d" % (len(session.sets), D.MAX_SETS,
                                               len(session.books), FBOOK.MAX_BOOKS))
            if len(session.sets)>=D.MAX_SETS-1:
                print("RAM casi llena; 1 Datos para liberar")
            key = V.menu("FB405 SUB REV09B", ("1 Datos 2 Procedim.", "3 Catalogo PC4",
                                         "4 Teclas 5 Distrib.", "6 Biblioteca",
                                         "7 Resolver 0 Salir","8 Inferencia","9 Plan y Pearson",
                                         "10 Normalidad y NP","11 Prob y vectores",
                                         "12 Formulario","13 Regresion resumida"))
            if key == "0":
                print("Puedes perder datos")
                print("y resultados RAM")
                if V.confirm("Terminar ejecucion?"):
                    _session = None
                    return
            elif key == "1":
                manage(session)
                prune_areas(session)
            elif key == "2":
                if procedures(session):
                    return
            elif key == "3":
                import FTHEORY
                FTHEORY.catalog()
            elif key == "4":
                V.view(("COMANDOS DE TECLAS", "Visor: a anterior", "Visor: f siguiente",
                        "Captura: b atras", "Captura: c consulta", "x cancela", "0 vuelve",
                        "EXE confirma", "Grafico: EXIT y f()+EXE"))
            elif key == "5":
                import FDIST
                FDIST.show()
            elif key == "6":
                from FBOOK import menu
                menu(session)
            elif key == "7":
                if exam(session):
                    return
            elif key == "8":
                from SUBUI import menu
                menu(session)
            elif key == "9":
                from SUB1BUI import menu
                menu(session)
            elif key == "10":
                from SUBNUI import menu
                menu(session)
            elif key == "11":
                from SUBDUI import menu
                menu(session)
            elif key == "12":
                from SUBFORM import menu
                menu(session)
            elif key == "13":
                from REGUI8 import menu
                menu(session)
        except V.Finish:
            print("Salir puede perder RAM")
            try:
                if V.confirm("Terminar ejecucion?"):
                    _session = None
                    return
            except V.Finish:
                _session = None
                return
        except MemoryError:
            print("RAM insuficiente")
