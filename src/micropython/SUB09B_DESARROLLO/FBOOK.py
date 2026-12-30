import FVIEW as V

MAX_BOOKS = 4


def check_space(session,name):
    if len(session.books)>=MAX_BOOKS:
        raise ValueError("Biblioteca llena: maximo 4; borra un resultado o sigue sin guardar")
    if len(name)>18:
        raise ValueError("Nombre maximo 18 letras; escribe uno mas corto")


def put(session,kind,data,cfg,payload,name="",info=()):
    if data is not None and data[0]<0:
        raise ValueError("Origen temporal: usa Guardar datos y resultado")
    if data is not None and session.sets.get(data[0]) is not data:
        raise ValueError("Origen modificado")
    if data is None and kind not in ("Inferencia","Informe"):
        raise ValueError("Este resultado requiere origen RAM")
    check_space(session,name)
    key = session.next_book
    session.books[key] = (kind,name,data[:2] if data is not None else (0,0),cfg,payload,info)
    session.next_book += 1
    return key


def save(session,kind,data,cfg,payload,info=()):
    if data[0]<0:
        return save_draft(session,kind,data,cfg,payload,info)
    name = V.ask("Nombre opcional: ")
    if name.lower()=="x":
        raise V.Cancel()
    i = put(session,kind,data,cfg,payload,name,info)
    print("Guardado #"+str(i))
    return i


def save_draft(session,kind,data,cfg,payload,info):
    key=V.menu("GUARDADO VOLUNTARIO",("1 Guardar resultado","2 Guardar datos y resultado",
                                      "0 Continuar sin guardar"))
    if key not in ("1","2"):
        return
    name=V.ask("Nombre opcional: ")
    if name.lower()=="x":
        raise V.Cancel()
    check_space(session,name)
    if key=="1":
        entry=(kind,name,(0,0),cfg,payload,info)
        lines=[]
        for row in consult(session,entry,draft=data):
            if len(lines)==60:
                raise ValueError("Informe supera 60 bloques; guarda datos y resultado para consultarlo")
            lines.append(row)
        i=put(session,"Informe",None,(),tuple(lines),name)
    else:
        stored=session.commit(data[2],data[3],data[4])
        number=stored[0]
        try:
            if data[0] in session.time_meta:
                session.time_meta[number]=session.time_meta[data[0]]
            i=put(session,kind,stored,cfg,payload,name,info)
        except (ValueError,MemoryError):
            session.delete(number)
            session.next_id=number
            raise
    print("Guardado #"+str(i))
    return i


def save_pages(session,title,pages,data=None):
    key=V.menu("GUARDADO VOLUNTARIO",("1 Guardar resultado","2 Guardar datos y resultado",
                                      "0 Continuar sin guardar") if data is not None and data[0]<0 else
                                     ("1 Guardar resultado","0 Continuar sin guardar"))
    if key not in ("1","2") or key=="2" and (data is None or data[0]>=0):
        return
    name=V.ask("Nombre opcional: ")
    if name.lower()=="x":
        raise V.Cancel()
    check_space(session,name)
    if len(pages)>40:
        raise ValueError("Informe mayor a 40 paginas; guarda un resultado mas corto")
    lines=tuple(line for page in pages for line in page)
    saved_data=data if data is not None and data[0]>0 else None
    if key=="2":
        saved_data=session.commit(data[2],data[3],data[4])
    try:
        i=put(session,"Informe",saved_data,(),(title,)+lines,name)
    except (ValueError,MemoryError):
        if key=="2":
            session.delete(saved_data[0])
            session.next_id=saved_data[0]
        raise
    print("Guardado #"+str(i))


def reporter(session,title,data=None):
    return lambda pages:save_pages(session,title,pages,data)


def select(session):
    if not session.books:
        raise ValueError("Biblioteca vacia")
    def labels():
        for i in sorted(session.books):
            kind,name,origin,_,_,_ = session.books[i]
            yield ("#%d %s"%(i,kind),name or "Sin nombre",
                   "Calculo independiente" if origin==(0,0) else "Origen #%d r%d"%origin)
    V.report("Objetos RAM",labels())
    raw = V.ask("ID (0 vuelve): ")
    if raw.lower() in ("x","0"):
        raise V.Cancel()
    i = int(raw)
    if i not in session.books:
        raise ValueError("ID inexistente")
    return i


def data_for(session, entry):
    number,rev = entry[2]
    data = session.sets.get(number)
    if data is None or data[1]!=rev:
        raise ValueError("Origen modificado")
    return data


def consult(session,entry,alpha=.05,draft=None):
    kind,name,origin,cfg,value,info = entry
    if kind=="Inferencia":
        from SUBRAM import check
        from SUBVIEW import saved_lines
        check(session,value)
        for row in saved_lines(value):
            yield row
        return
    if kind=="Informe":
        for row in value:
            yield row
        return
    data = draft if draft is not None else data_for(session,entry)
    import TSREP as R
    import TSOUT as O
    from TSCORE import Data
    yield (kind+" "+name,"Calculo independiente" if draft is not None else "Origen #%d r%d"%origin)
    if kind in ("tendencia","indices","dummy","test","contraste","pronostico"):
        series = Data(data,session.time_meta.get(data[0]))
        yield "Calendario "+series.meta[4]
        yield "Ajuste "+("Y" if cfg[6] else "Y*")+" / "+cfg[7]
    if kind=="tendencia":
        for row in R.trend(series,value,alpha,True):
            yield row
    elif kind=="indices":
        for row in R.indices(series,value,cfg,True):
            yield row
    elif kind=="dummy":
        from TSDS import report
        for row in report(value,alpha,True):
            yield row
    elif kind=="test":
        n,count,level,result = value
        for row in R.validation(series,result,n,count,level,True):
            yield row
    elif kind=="contraste":
        method,sizes,test,sums,level = value
        for row in R.season(method,sizes,test,sums,level,True):
            yield row
    elif kind=="pronostico":
        level, records = value
        for step, estimates in records:
            yield R.forecast_summary(series.date(step),estimates,level)
    elif kind=="eje":
        a,b,share,beta,cov = value
        yield ("t ant. = a+b*t nuevo","a "+O.num(a),"b "+O.num(b), "Reparto 1/"+O.num(share))
        yield O.equation(beta,O.terms(cfg[3],cfg[4],True),"Ajuste nuevo")
        for row in O.matrix("Cov nueva",cov):
            yield row
    elif kind=="regresion":
        from RGREP import fit_report
        for row in fit_report(value,cfg,True):
            yield row


def apply(session, series, entry):
    kind,_,_,cfg,value,_ = entry
    data = data_for(session,entry)
    if kind=="regresion":
        session.reg_specs[data[0]] = cfg
        session.remember(("reg04",cfg),data,value)
        print("Activo en Regresion")
        return
    if kind=="eje":
        from TSOUT import num
        import math
        t = V.number("t nuevo")
        beta = value[3]
        if cfg[3]=="potencia" and t<=0:
            raise ValueError("Potencial requiere t>0")
        w = [1.,math.log(t)] if cfg[3]=="potencia" else [t**i for i in range(len(beta))]
        fitted = sum(b*x for b,x in zip(beta,w))
        V.report("Modelo reexpresado",("t nuevo "+num(t),"Valor en ajuste "+num(fitted)))
        return
    if series is None or kind not in ("tendencia","indices","dummy"):
        raise ValueError("Abre Series para activar ajustes; otros objetos se consultan")
    series.reset()
    series.use(data,session.time_meta.get(data[0],data[3]))
    series.cfg = cfg
    if kind=="tendencia":
        series.selected_fit = value
    elif kind=="indices":
        session.remember(("ie",cfg[:3]),data,value)
    else:
        series.seas_active = value
        series.seas_options = value["options"]
        session.remember(("est-dummy",series.seas_options),data,value)
    print("Activado #"+str(data[0]))


def compare(first,second,alpha):
    import TSCORE as S
    if (first[0]!="tendencia" or second[0]!="tendencia" or first[2]!=second[2] or
            first[3][3]!="polinomio" or second[3][3]!="polinomio" or
            first[3][:4]+first[3][5:]!=second[3][:4]+second[3][5:]):
        raise ValueError("Solo polinomios anidados de misma base")
    a,b = sorted((first[4]["model"],second[4]["model"]),key=lambda m:m["p"])
    return S.nested(a,b,alpha)


def save_active(session, series):
    if series is None or not series.select():
        raise ValueError("Abre un procedimiento de Series")
    data = series.data.data
    cfg = series.cfg
    if series.topic==3:
        save(session,"indices",data,cfg,series.indices())
    elif series.topic==2 and series.seas_active is not None and series.seas_active["kind"]=="dummy":
        save(session,"dummy",data,cfg,series.seas_active)
    elif series.topic==7 and series.last_test is not None:
        save(session,"test",data,cfg,series.last_test)
    elif series.topic==6:
        from TSREP import interval_modes
        from TSCORE import critical, prediction
        modes = interval_modes(series.mode)
        if series.scenario:
            rows = [(series.steps[0],[(m,series.scenario_forecast(m)[1][:3]+(None,)) for m in modes])]
        else:
            fit = series.fit()
            t = critical(fit["model"],series.mode,series.level)
            rows = [(step,[(m,prediction(series.data,fit,step,m,series.level,t)[:3]+(None,)) for m in modes])
                    for step in series.steps]
        save(session,"pronostico",data,cfg,(series.level,rows))
    else:
        save(session,"tendencia",data,cfg,series.fit())


def menu(session,series=None):
    while True:
        key = V.menu("BIBLIOTECA RAM",("1 Guardar 2 Consultar","3 Aplicar 4 Comparar","5 Renombrar 6 Borrar","0 Volver")).lower()
        if key in ("0","x"):
            return
        try:
            if key=="1":
                save_active(session,series)
            elif key in ("2","3","4","5","6"):
                i = select(session)
                entry = session.books[i]
                if key=="2" and entry[0]=="Inferencia":
                    from SUBRAM import open_result
                    open_result(session,entry[4])
                elif key=="2":
                    V.report("Consulta RAM",consult(session,entry,series.level if series else .05))
                elif key=="3":
                    apply(session,series,entry)
                elif key=="4":
                    from TSREP import inference
                    other = session.books[select(session)]
                    alpha = V.alpha(series.level if series else .05)
                    V.report("F parcial",inference(compare(entry,other,alpha),alpha))
                elif key=="5":
                    name = V.ask("Nombre (x cancela): ")
                    if name.lower()!="x" and len(name)<=18:
                        session.books[i] = (entry[0],name)+entry[2:]
                elif V.confirm("Borrar #%d?"%i):
                    del session.books[i]
        except V.Cancel:
            continue
        except (ValueError,ZeroDivisionError,OverflowError) as error:
            print(error)
