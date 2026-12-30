import FDATA as D
import FEDIT as E
import FVIEW as V
import SUBDATA as S


def choose(title, labels):
    options = tuple(str(i+1)+" "+v for i,v in zip(range(len(labels)),labels))
    while True:
        raw = V.menu(title,options+("0 Volver",)).lower()
        if raw in ("0","x"):
            raise V.Cancel()
        try:
            index = int(raw)-1
        except ValueError:
            continue
        if 0 <= index < len(labels):
            return index


def form(fields, initial=()):
    values = list(initial)+[None]*(len(fields)-len(initial))
    pos = 0
    while pos < len(fields):
        label, kind, low, high, help_text = fields[pos]
        default = values[pos]
        for line in V.pages((label,"EXE = "+str(default) if default is not None else "")):
            if line:
                print(line)
        V._context = label
        raw = V.ask("Valor (c ayuda): ",help_text)
        if raw.lower()=="x":
            raise V.Cancel()
        if raw.lower()=="b":
            pos = max(0,pos-1)
            continue
        if raw.lower()=="c":
            V.report("Ayuda",(label,help_text))
            continue
        try:
            value = default if not raw and default is not None else V.value(raw,kind)
            if low is not None and value<low or high is not None and value>high:
                raise ValueError("Rango")
        except (ValueError, OverflowError):
            if label=="Media Bernoulli":
                print("Media Bernoulli entre 0 y 1; corrige o usa exitos/n")
            else:
                print("Dato invalido; revisa tipo y rango con h. x cancela.")
            continue
        values[pos] = value
        pos += 1
    return values


def number(label, help_text, default=None, kind="float", low=None, high=None):
    return form(((label,kind,low,high,help_text),),(default,))[0]


def text(label,default="",size=24):
    while True:
        V._context=label
        for line in V.pages((label,)):
            print(line)
        raw = V.ask("EXE conserva: ")
        if raw.lower()=="x":
            raise V.Cancel()
        if not raw:
            return default
        if len(raw)<=size:
            return raw
        print("Etiqueta muy larga")


def select(session, candidates):
    if not candidates:
        raise ValueError("No hay conjuntos")
    labels = []
    for data in candidates:
        name = data[3][1] if data[2]=="INF" else data[2]
        labels.append("#%s %s"%(data[0],name))
    return candidates[choose("Origen RAM",labels)]


def stored(session,kinds=("raw","mean"), originals=True):
    candidates = [data for _,data in sorted(session.sets.items())
                  if (data[2]=="INF" and data[3][0] in kinds) or
                  (originals and data[2] in ("REG","SER","EXP"))]
    data = select(session,candidates)
    if data[2]=="INF":
        return data,()
    names = D.columns(data[2],data[3])
    return data,(choose("Columna original",names),)


def capture(kind,old=None):
    schema, name, unit, known = old[3] if old else (kind,"Muestra","",None)
    if kind in ("count","category"):
        name = text("Etiqueta A vs B" if kind=="category" else "Nombre poblacion",name if old else "A vs B" if kind=="category" else "Muestra")
        second = "Conteo B" if kind=="category" else "Total n"
        first = "Conteo A" if kind=="category" else "Exitos x"
        rows = form(((first,"int",0,1000000,"Conteo entero de la primera categoria."),
                     (second,"int",0,1000000,"Conteo B excluyente o total n de ensayos, segun ruta.")),
                    old[4][0] if old else ())
        return S.draft(kind,name,"proporcion",(rows,))
    name = text("Nombre poblacion",name)
    unit = text("Unidad (EXE opcional)",unit,12)
    if kind=="var":
        n = number("n","Tamano de la muestra para s^2.",old[4][0][0] if old else None,"int",2,1000000)
        value = dispersion("muestral",old[4][0][1] if old else None)
        return S.draft(kind,name,unit,((n,value),))
    typ = choose("Tipo de dispersion",("Muestral / calcular","Sigma poblacional"))
    if kind in ("raw","pairs"):
        n = number("Numero de filas","Datos crudos, 1 a 40.",len(old[4]) if old else None,"int",1,D.MAX_ROWS)
        rows = list(old[4][:n]) if old else []
        names = ("X antes","Y despues") if kind=="pairs" else ("Y",)
        rows += [(None,)*len(names)]*(n-len(rows))
        if kind=="pairs":
            help_fields = ("Medicion antes de la misma unidad. D = X - Y.",
                           "Medicion despues de la misma unidad de X. D = X - Y.")
        else:
            help_fields = ("Una observacion original por fila en "+(unit or "la unidad de la muestra")+". Incluye el cero si se observo.",)
        E.capture("INF",names,rows,0,n*len(names),help_fields=help_fields)
    else:
        fields = (("n","int",1,1000000,"Tamano de la muestra."),
                  ("Media muest.","float",None,None,"Media de observaciones en su unidad."))
        n, center = form(fields,old[4][0][:2] if old else ())
        value = None
        if typ==0:
            value = dispersion("muestral",old[4][0][2] if old else None)
        rows = [(n,center,value)]
    known = dispersion("poblacional",known) if typ==1 else None
    return S.draft(schema,name,unit,rows,known)


def dispersion(kind,default=None):
    option = choose("Escala "+kind,("Desv. estandar","Varianza"))
    estimate = number("SD" if option==0 else "Varianza",
                      "Ingreso "+kind+". SD en unidad original; varianza en unidad al cuadrado.",
                      default**.5 if option==0 and default is not None else default,low=0)
    return estimate**2 if option==0 else estimate


def mean_data(session):
    key = choose("Datos para media",("Filas nuevas","Resumen nuevo","Reusar conjunto"))
    if key==2:
        return stored(session)
    return capture(("raw","mean")[key]),()



def combination_control(request, inputs, ready):
    if len(inputs)<3:
        return
    samples = tuple(S.summary(data, fields) for data,fields in inputs)
    active = tuple(i for i in range(len(inputs)) if request["weights"][i])
    eligible = tuple(i for i in active if samples[i][0]>=2 and samples[i][2] is not None and samples[i][2]>0)
    if len(eligible)<2 or all(samples[i][3] is not None for i in active):
        return
    if choose("Control F docente", ("Continuar sin previa","F previa por pares"))==0:
        return
    pairs = tuple((i,j) for i in eligible for j in eligible if i<j)
    names = request["group_names"]
    selected = set()
    if choose("Comparaciones F",("Todos los pares","Seleccion manual"))==0:
        selected.update(pairs)
    else:
        while True:
            labels = tuple(("* " if pair in selected else "- ")+
                           names[pair[0]]+"/"+names[pair[1]] for pair in pairs)
            choice = choose("Seleccion manual", ("Calcular (%d)"%len(selected),)+labels)
            if choice:
                pair = pairs[choice-1]
                if pair in selected:
                    selected.remove(pair)
                else:
                    selected.add(pair)
            elif selected:
                break
    V.report("Multiplicidad F", ("Pares elegidos: %d"%len(selected),
             "Alfa nominal por par puede aumentar falsos positivos.",
             "Bonferroni divide alfa entre los pares elegidos.",
             "Fija los pares antes de mirar los p."))
    prior = {key:request[key] for key in ("conditions","group_names")}
    prior.update(target="pairsf", parameter="var_i/var_j", method="F",
                 label=(request["label"][0],"sin unidad"), operation="test",
                 tail="two", null=1., comparisons=tuple(pair for pair in pairs if pair in selected))
    prior["adjust"] = choose("Alfa de previa F",("Nominal por par","Bonferroni familiar"))==1
    result = ready(prior,inputs)
    from SUBVIEW import pair_lines
    V.report("F previa pares",pair_lines(prior,result))
    V.report("Lectura F previa",("No rechazar F no prueba","varianzas iguales.","Elige modelo de medias."))
    request["prior"] = prior,result


def manage(session):
    data = select(session,[d for d in session.sets.values() if d[2]=="INF"])
    key = choose("Fuente SUB RAM",("Consultar","Editar","Borrar"))
    if key==0:
        V.report("Datos RAM",(S.label(data,()),str(data[4])))
    elif key==1:
        if data[3][0]=="D03":
            rows=list(data[4])
            i=number("Fila","Fila numerica de la fuente guardada.",kind="int",low=1,high=len(rows))-1
            j=number("Columna","Posicion dentro de la fila.",kind="int",low=1,high=len(rows[i]))-1
            value=number("Valor","Cambiar esta celda invalida sus calculos vinculados.",rows[i][j])
            rows[i]=rows[i][:j]+(value,)+rows[i][j+1:]
            new=S.draft("D03",data[3][1],data[3][2],rows)
        else:
            new = capture(data[3][0],data)
        if V.confirm("Confirmar edicion?"):
            session.replace(data,new)
    elif V.confirm("Borrar fuente y derivados?"):
        session.delete(data[0])
