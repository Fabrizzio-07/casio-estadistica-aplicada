import FVIEW as V
import TCAL

UNITS = ("anio","semestre","trimestre","mes")


def unit():
    return UNITS[V.bounded("1 Anio 2 Sem 3 Trim\n4 Mes",1,4)-1]


def calendar_axis(data):
    q = V.bounded("1 Centro real\n2 Centro entero\n3 Inicio 0 4 Inicio 1\n5 Personalizado",1,5,1)
    if q!=5:
        return q
    if data is None or data.meta[4]=="paso":
        return (V.number("Origen en pasos"),V.number("Unidades t por paso"),0.)
    base = TCAL.month_key(data.meta[3],data.meta[4])
    size = TCAL.MONTHS[data.meta[4]]
    start, new_size, anchor, _ = clock(size)
    return ((start-base-anchor)/size,size/new_size,anchor)


def clock(size):
    year = V.bounded("Origen anio",1,9999)
    month = V.bounded("Origen mes",1,12,1)
    new_unit = unit()
    anchor = (0.,size/2,size)[V.bounded("Ancla observacion:\n1 Inicio 2 Mitad 3 Fin",1,3,1)-1]
    return TCAL.month_key((year,month),new_unit),TCAL.MONTHS[new_unit],anchor,(year,month,new_unit)


def configure(menu,allowed=None):
    labels = ("1 Esquema","2 Indices","3 Respuesta/escala","4 Forma","5 Eje t","6 Ciclo","7 Intercepto")
    while True:
        cfg = list(menu.cfg)
        label = ("Mult" if cfg[0] else "Adit")+" "+("Y" if cfg[6] else "Y*")+" "+cfg[3][:5]+" g"+str(cfg[4])
        choices = (tuple(name for name in labels if name[0] in allowed) if allowed else
                   ("1 Esquema 2 Indices","3 Respuesta/escala","4 Forma 5 Eje t","6 Ciclo 7 Intercepto"))
        key = V.menu(label,choices+("0 Volver",))
        if key in ("0","x","X"):
            return
        if key=="1":
            cfg[0] = V.bounded("1 Aditivo 2 Multipl.",1,2,1+int(cfg[0]))==2
        elif key=="2":
            cfg[1] = V.bounded("IE: 1 Media 2 Mediana",1,2,1+int(cfg[1]))==2
            n = V.bounded("Omitir pasos en IE",0,8,len(cfg[2]))
            cfg[2] = tuple(sorted(set(V.number("Paso a omitir","int") for _ in range(n))))
        elif key=="3":
            cfg[6] = V.bounded("1 Y* 2 Y original",1,2,1+int(cfg[6]))==2
            cfg[7] = ("auto","y","log")[V.bounded("1 Auto 2 En Y 3 Log",1,3,1)-1]
        elif key=="4":
            cfg[3] = ("polinomio","exponencial","potencia")[V.bounded("1 Poli 2 Exp 3 Pot",1,3,1)-1]
            cfg[4] = V.bounded("Grado",1,4,cfg[4]) if cfg[3]=="polinomio" else 1
        elif key=="5" and menu.select():
            cfg[5] = calendar_axis(menu.data)
        elif key=="6":
            menu.cycle_method = ("docente","mm")[V.bounded("1 Docente 2 MMC REV06",1,2,1)-1]
        elif key=="7":
            cfg[8] = V.bounded("1 Con b0 2 Sin b0",1,2,2-int(cfg[8]))==1
        menu.cfg = tuple(cfg)


def show_config(menu):
    import TSREP
    cfg = menu.cfg
    provenance = menu.session.derived.get(menu.data.data[0]) if menu.data is not None else None
    rows = list(TSREP.configuration(menu.data,cfg,menu.level,menu.split))
    rows += [("IE: "+("mediana" if cfg[1] else "media"),"Escala "+cfg[7],"Con b0" if cfg[8] else "Sin b0",
              "Ciclo "+menu.cycle_method)]
    if provenance:
        rows.append(("Anual: "+provenance[2],"Origen #%d r%d"%provenance[:2],"Respuesta "+provenance[3]))
    V.report("Configuracion ST",rows)


def annual(menu,keep_config=False):
    from TSADV import annual_rows, annual_save
    from TSOUT import num
    mode = ("promedio","total","nivel")[V.bounded("1 Promedio 2 Total\n3 Nivel ultimo",1,3)-1]
    idx = menu.indices() if menu.data.p>1 and V.bounded("1 Y original 2 Y*",1,2,1)==2 else None
    rows = annual_rows(menu.data,mode,None if idx is None else idx["des"])
    V.report("Anual "+mode,((str(year),"Y "+num(value),"n %d/%d"%(n,want),"Completo" if n==want else "Incompleto: excluido")
                            for year,value,n,want in rows))
    key = V.menu("ANUAL",("1 Guardar","2 Guardar y activar","0 Volver"))
    if key in ("1","2"):
        result = annual_save(menu.session,menu.data,mode,idx)
        if menu.data.data[0]<0:
            menu.session.derived.pop(result[0],None)
        from FDATA import tag
        print(tag(result))
        if key=="2":
            cfg = menu.cfg
            menu.reset()
            if keep_config:
                menu.cfg = cfg[:5]+(1,True)+cfg[7:]
                print("Anual: eje centrado")
                print("Ajusta Y del agregado")
            menu.use(result,result[3])


def reexpress(menu):
    from TSADV import reexpress as transform
    from TSOUT import equation, matrix, num, terms
    fit = menu.fit()
    meta = menu.data.meta
    provenance = menu.session.derived.get(menu.data.data[0])
    example_is_total = provenance is None or provenance[2]=="total"
    if meta[4]=="paso":
        a,b = V.number("a (origen)"),V.number("b (unidad)")
        origin = "Pasos sin calendario"
    else:
        size = TCAL.MONTHS[meta[4]]
        tick,span,anchor,parts = clock(size)
        old_origin,old_factor = fit["axis"]
        a = ((tick-TCAL.month_key(meta[3],meta[4])-anchor)/size-old_origin)*old_factor
        b = span/size*old_factor
        origin = "%04d-%02d %s"%parts
    share = 1
    if example_is_total and a==0 and b>0 and b<1 and not fit["log"] and fit["cfg"][3]=="polinomio":
        if V.confirm("Repartir total con supuesto proporcional?"):
            share = V.bounded("Subperiodos por total",2,365)
    beta,cov,H = transform(fit,a,b,share)
    kind,degree = fit["cfg"][3:5]
    model = fit["model"]
    lhs = "log(Yaj)" if fit["log"] else "Yaj"
    old_terms = terms(kind,degree,model["intercept"])
    new_terms = terms(kind,degree,True)
    old_size = TCAL.MONTHS.get(meta[4])
    basis = "Meses por t "+num(old_size/fit["axis"][1]) if old_size else "t en pasos"
    rows = [("t viejo = a+b*t nuevo","a "+num(a),"b "+num(b),"Nuevo "+origin),
            ("Viejo: paso "+meta[4],"Origen paso "+num(fit["axis"][0]),basis,"Cero nuevo: t ant.="+num(a)),
            equation(model["beta"],old_terms,lhs+" viejo"),
            ("Sustituye cada t por",num(a)+" + "+num(b)+"*t nuevo",
             "y expande potencias." if kind=="polinomio" else "en la ecuacion de log."),
            equation(beta,new_terms,lhs+" nuevo"),
            ("Cov nueva = H Cov H'","gl de origen "+str(model["gl"]))]
    if share>1:
        rows.append("Reparto 1/"+str(share)+" del total bajo supuesto proporcional. No agrega exactamente curvas no lineales.")
    rows.extend(matrix("Cov reexpresada",cov))
    V.report("Reexpresion",rows)
    if V.confirm("Guardar reexpresion?"):
        from FBOOK import save
        save(menu.session,"eje",menu.data.data,menu.cfg,(a,b,share,beta,cov),("Cambio t",origin))


def trend_tools(menu,key=None):
    from TSREP import inference
    from TSADV import design
    from TSOUT import coding, matrices, num
    import TSCORE as S
    if key is None:
        key = V.menu("TENDENCIA",("1 F recta/parabola","2 Reexpresar t","3 Agregar anual",
                                  "4 Tabla t 5 Matrices","6 Guardar modelo","0 Volver"))
    if key=="1":
        menu.level = V.checked_alpha(menu.level,menu.checked,5)
        result = S.compare_curvature(menu.data,menu.fit(),menu.level)
        rows = ["Mismas filas y escala","H0: beta2=0","H1: beta2 no nula"]+inference(result,menu.level)
        if result:
            rows += ["n "+str(result["n"]),"SSE recta "+num(result["SSE_R"]),"SSE parabola "+num(result["SSE_C"]),
                     "F=(SSEr-SSEc)/q/MSEc","q "+str(result["gl1"]),
                     "SC extra "+num(result["SC extra"]),"MSEc "+num(result["MSE completo"]),
                     "La curvatura aporta" if result["rechaza"] else "Aporte de t^2 incierto",
                     "Compara prediccion aparte"]
        V.view(rows)
    elif key=="2":
        reexpress(menu)
    elif key=="3":
        annual(menu)
    elif key in ("4","5"):
        fit = menu.fit()
        V.report("Tabla t" if key=="4" else "Matrices",
                 coding(menu.data,fit) if key=="4" else matrices(fit["model"],*design(menu.data,fit)))
    elif key=="6":
        from FBOOK import save
        save(menu.session,"tendencia",menu.data.data,menu.cfg,menu.fit())


def diagnostic(menu, detail):
    from TSOUT import shape_report
    from TSREP import diagnostic_report, flat
    mode = menu.diagnostic
    if mode==5:
        return ["Forma de Y original"]+flat(shape_report([menu.data.y(i) for i in range(menu.data.n)],detail))
    dummy = mode in (2,4)
    fitted = menu.seas_active if dummy else menu.fit()
    if fitted is None:
        raise ValueError("Ajusta ANOVA o dummy primero")
    header = "Residuos "+fitted["kind"] if dummy else "Residuos tendencia"
    if mode>=3:
        return [header]+flat(shape_report(fitted["model"]["resid"],detail))
    return [header]+diagnostic_report(menu.data,fitted,menu.level,detail)


def exam(menu):
    key = V.menu("SOLUCION DE EXAMEN",("1 Esquema y contraste","2 IE y tendencia", "3 Anual 4 Reexpresion",
                                      "5 Ciclo 6 Pronostico", "7 Comparar test", "0 Volver"))
    if key not in ("1","2","3","4","5","6","7") or not menu.select():
        return
    if V.confirm("Configurar antes?"):
        configure(menu)
    if key=="3":
        annual(menu)
        return
    if key=="4":
        reexpress(menu)
        return
    if key=="6":
        menu.topic = 6
        return
    if key=="5":
        from TSOUT import cycle_report
        V.report("Solucion ciclo",cycle_report(menu.data,menu.fit(),menu.cycle_method,True))
        return
    from TSREP import scheme, indices, trend, validation
    section = [("Objetivo: separar", "tendencia y fases" if key!="7" else "ajuste y pronostico")]
    if key=="1":
        import TSSTAT
        from TSDS import diagnostic_model, report, settings
        method = ("anova","kw","dummy")[V.bounded("1 ANOVA 2 KW 3 Dummy",1,3,3)-1]
        if method=="dummy" and V.confirm("Configurar dummy?"):
            menu.seas_options = settings(menu)
        level = V.alpha(menu.level)
        menu.level = level
        section += scheme(menu.data,True)
        if method=="dummy":
            section += report(diagnostic_model(menu),level,True)
        else:
            from TSREP import season
            groups,test,sums = TSSTAT.season(menu.data,method,level)
            section += season(method,groups,test,sums,level,True)
    elif key=="2":
        if not menu.cfg[6]:
            section += indices(menu.data,menu.indices(),menu.cfg,True)
        menu.level = V.alpha(menu.level)
        section += trend(menu.data,menu.fit(),menu.level,True)
    else:
        data = menu.data
        n = V.bounded("n Train",2,data.n-1,menu.split[0])
        count = V.bounded("n Test",1,data.n-n,data.n-n)
        menu.split = (n,count,False)
        menu.level = V.alpha(menu.level)
        section += ["Mismas fechas y escala", "Ajustar solo con train"]
        section += validation(data,menu.compare(),n,count,menu.level,True)
    V.report("Solucion",section)
    if key in ("1","2","7") and V.confirm("Guardar resultado RAM?"):
        from FBOOK import save
        if key=="1" and method=="dummy":
            save(menu.session,"dummy",menu.data.data,menu.cfg,menu.seas_active)
        elif key=="1":
            save(menu.session,"contraste",menu.data.data,menu.cfg,(method,groups,test,sums,level))
        elif key=="2":
            save(menu.session,"tendencia",menu.data.data,menu.cfg,menu.fit())
        else:
            save(menu.session,"test",menu.data.data,menu.cfg,menu.last_test)
