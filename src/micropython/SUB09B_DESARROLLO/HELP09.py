"""Context from active menu labels, field identifiers and report rows."""
FIELDS={
 "MCE":("Cuadrado medio del error, MCE=SCE/glE.","Unidades Y^2; estima sigma^2 a partir del ajuste.",
        "Si tienes SCE y glE, divide. Para Var(b_j) multiplica MCE*cjj."),
 "SCE":("Suma de cuadrados del error: suma de residuos al cuadrado.","Unidades Y^2; al dividir por glE da MCE."),
 "SST":("Total corregido respecto a media Y: Y'Y-(sum Y)^2/n.","Con intercepto se descompone en SCR+SCE."),
 "YY":("Y'Y: suma de Y_i^2 en unidades Y^2.","Es el total respecto a cero. Para centrar exige sum Y y n."),
 "INTERCEPTO":("beta0 representa E(Y) cuando todas las X son cero.","Con beta0 p=k+1 y glE=n-k-1; usa SST corregida.",
               "Sin beta0 p=k y glE=n-k; total Y'Y. Sigue el modelo del enunciado."),
 "CJJ":("Entrada j,j de Inv(X'X) en el orden de los coeficientes.","EE(b_j)=sqrt(MCE*cjj)."),
 "DELTA":("Magnitud del efecto que deseas detectar en unidades de theta.","Bilateral compara theta0+Delta y theta0-Delta.",
          "Alfa es riesgo tipo I; beta es tipo II."),
 "POBLACION N":("Total de unidades del marco antes de extraer la muestra.","Para MAS sin reemplazo, N debe ser entero y mayor o igual que n."),
 "EE(B)":("Error estandar del coeficiente en unidades de Y por unidad de X.","EE=sqrt(Var(b)). Divide b-beta0 entre EE."),
 "VAR(B)":("Varianza estimada del coeficiente, igual a EE(b)^2.","Con Inv(X'X) y MCE, usa MCE*cjj."),
 "GL RESIDUALES":("glE=n-p, p incluye intercepto si se ajusta.","Es el denominador de grados de libertad de F y el de t.")
}
OPTIONS={
 "ANOVA Y SC":("Completa SC, CM, gl, F y R2 desde n, k e intercepto mas anclas.",
                "Usa H0 de coeficientes nulos para la F global. Anclas incompatibles se notifican."),
 "COEFICIENTE E IC":("Contrasta un beta individual. Ingresa b, gl y EE, Var o MCE*cjj.",
                      "Usa T para la cola elegida y obtiene el intervalo compatible."),
 "RECONSTRUCCION MATRICIAL":("Ingresa productos, inversa o covarianza con MCE segun el enunciado.",
                              "Reconstruye beta y SC identificables. Reutiliza las matrices en HLG."),
 "NUEVO INDEPENDIENTE":("Descarta el borrador activo de esta area y su configuracion.",
                         "Las fuentes y resultados guardados quedan disponibles."),
 "CONTINUAR":("Abre el ejercicio activo y sus ajustes para consultar o calcular.",),
 "MODIFICAR DATOS":("Abre el editor del conjunto. Al cambiar datos se descartan derivados obsoletos.",),
 "CAMBIAR CONFIGURACION":("Ajusta modelo o alfa. En regresion puedes cambiar el intercepto.",),
 "CONSULTAR RESULTADOS":("Abre la biblioteca de informes guardados durante la sesion.",),
 "POTENCIA":("Ingresa n y alternativa puntual. Obtiene 1-beta de la region de rechazo.",),
 "N POR POTENCIA":("Busca el menor n que alcanza 1-beta objetivo.",),
 "N POR MARGEN":("Busca el menor n para un semiancho E y un nivel de confianza.",),
 "GOF POR DISTRIBUCION":("Contrasta si las clases observadas concuerdan con una distribucion.",
                          "Requiere cortes exhaustivos, frecuencias y parametros de la CDF.")
}


def option(label,title):
    name=label.upper().strip()
    if name in OPTIONS:
        return OPTIONS[name]
    from SUBHELP import explain
    return explain(label,title)


def entries(label):
    words=label.split()
    start=None
    for i in range(len(words)):
        if words[i].isdigit() and i+1<len(words):
            if start is not None:
                yield words[start]," ".join(words[start+1:i])
            start=i
    if start is not None:
        yield words[start]," ".join(words[start+1:])


def visible(title,labels,page,wrap,width):
    first,last=page*width,(page+1)*width
    index=0
    yield title
    for label in labels:
        size=len(wrap(label.split("\n")))
        if index<last and index+size>first:
            for number,name in entries(label):
                yield number+" "+name
                for line in option(name,title):
                    yield line
        index+=size
    yield "0 vuelve al mismo menu"


def field(name,detail):
    key=name.upper().strip()
    if key in FIELDS:
        return (name,)+FIELDS[key]+((detail,) if detail else ())
    if key.startswith(("R1","R2","R3","R4","R5","R6","R7","R8")):
        return (name,"Peso de beta_j en esa fila de R.","Una fila por restriccion lineal.")
    if len(key)>1 and key[0]=="M" and key[1:].isdigit():
        return (name,"Valor de referencia de esa fila de R bajo H0.",)
    if detail:
        return (name,detail,"0 vuelve a la misma entrada.")
    from SUBHELP import explain
    return explain(name)


def result_help(title,rows):
    yield title
    for row in rows:
        upper=row.upper()
        if upper.startswith("O FILA"):
            yield "Oij: conteo observado en fila i y columna j."
        elif upper.startswith("O") and ("." in upper or "TOTAL N" in upper):
            yield "Margenes: sumas por fila/columna; n es total general."
        elif upper.startswith("TOTAL N"):
            yield "n: total general de observaciones."
        elif upper.startswith("E") and ("IJ" in upper or "=" in upper):
            yield "Eij=total fila*total columna/n bajo H0."
        elif upper.startswith("A") and ("IJ" in upper or "=" in upper):
            yield "Aij=(Oij-Eij)^2/Eij; aporte al Chi2."
        elif upper.startswith("CHI2"):
            yield "Chi2: suma de aportes; mayor valor favorece H1."
        elif upper.startswith("GL=") or upper.startswith("GL ="):
            yield "gl=(filas-1)*(columnas-1) en tabla r x c."
        elif upper.startswith("P ="):
            yield "p: cola derecha de Chi2 si la aproximacion es valida."
        elif upper.startswith("CRITICO") or upper.startswith("RECHAZO:"):
            yield "Critico: frontera de rechazo para alfa y gl."
        elif upper.startswith("RECHAZAR H0") or upper.startswith("NO RECHAZAR H0"):
            yield "Decision compara p con alfa; no rechazo no prueba H0."
    specific={
        "F=":"F compara cuadrados medios o mide una forma cuadratica / q.",
        "T=":"T divide la diferencia respecto a H0 por su error estandar.",
        "EE":"El error estandar mide dispersion del estimador, en sus unidades.",
        "P ":"p mide la probabilidad de resultado al menos tan extremo bajo H0.",
        "GL":"gl son grados de libertad de la distribucion que calibra el pivote.",
        "D ":"D es la maxima distancia entre CDF empirica y teorica.",
        "POTENCIA":"Potencia es P(rechazar H0 bajo la alternativa puntual indicada).",
        "BETA":"Beta es P(no rechazar H0 bajo la alternativa indicada).",
        "CRIT":"El critico delimita rechazo para alfa y la ley en pantalla.",
        "COV":"Cov(b) describe dispersion y dependencia de los coeficientes."
    }
    for row in rows:
        for prefix in specific:
            if row.upper().startswith(prefix):
                yield row
                yield specific[prefix]
                break
    yield "Interpreta con el diseno y los supuestos del resultado."
