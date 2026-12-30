"""Formulario sin datos y guia de seleccion, bajo consumo de RAM."""
import FVIEW as V
import SUBCAP as C

TOPICS = (
 "Probabilidad y distribuciones", "Estimacion MM/MV", "Intervalos de confianza",
 "Contrastes parametricos", "Contrastes no parametricos", "Muestreo y potencia",
 "Pearson y contingencia", "Regresion simple/multiple", "Matrices e HLG",
 "Seleccion y diagnostico", "Series temporales", "Diseno experimental",
 "Vectores aleatorios", "Relaciones y aproximaciones")
CARDS = (
 ("P(X<=x)=F(x); P(X>x)=1-F(x)","E(X)=sum x p(x) o integral x f(x)dx", "Normal, Bin, Poi: revisa soporte y parametros."),
 ("MM: m_k=momento teorico; MV: argmax L(theta)","Normal: mu_MV=xbar, sigma2_MV=sum(x-xbar)^2/n", "Exp escala beta_MV=xbar; tasa lambda=1/beta.", "Gamma/Beta MV: ecuaciones numericas, no cierre inventado."),
 ("IC media sigma conocida: xbar +/- z_(1-a/2)*sigma/sqrt(n)","Sigma desconocida: t con s y gl=n-1.","MAS finito: EE por sqrt((N-n)/(N-1))."),
 ("Z=(xbar-mu0)/(sigma/sqrt(n))", "t=(xbar-mu0)/(s/sqrt(n)); Welch usa EE de dos s.","F=s1^2/s2^2; Chi2=(n-1)s2/sigma0^2.","H0/H1 y cola se fijan antes de calcular."),
 ("Signos: X+~Bin(n*,1/2) bajo H0.","Wilcoxon: suma de rangos con signo; MW: U por rangos.","KW H, Friedman Q, Spearman rho; las H0 difieren.","K-S D=max(D+,D-); rachas R cuenta cambios+1."),
 ("Potencia=P(rechazar H0|H1); beta=1-potencia.","n por margen: techo(z^2 sigma2/E^2), o p(1-p).", "CPF solo en MAS sin reemplazo con N conocida."),
 ("GOF: E_i=n*p_i; Chi2=sum (O-E)^2/E.","Tabla: E_ij=(fila_i*col_j)/n.","gl=(r-1)(c-1) o k-1-parametros estimados.","Fisher 2x2 es alternativa con margenes fijados."),
 ("b=(X'X)^-1 X'Y si rango completo.","Cov(b)=MCE*(X'X)^-1; t_j=(b_j-m_j)/EE_j.","VIF_j=1/(1-R_j^2); maximo siete X."),
 ("H0: Rb=m; H1: al menos una restriccion falla.","F=((Rb-m)'[R Cov(b) R']^-1(Rb-m))/q.","Exige matriz compatible, rango q y MCE/gl."),
 ("F parcial compara modelos anidados con mismo Y y filas.","Stepwise/forward/backward y todos: criterios distintos.","No comparar R2 sin penalizacion entre dimensiones."),
 ("t=(periodo-origen)*escala; MM_p=promedio de ventana.","MMC centra MM pares; indices requieren periodo.","Pronostico e IC/IP dependen del modelo y residuos."),
 ("ANOVA: F=CM_trat/CM_error; CM=SC/gl.","DCA/DBCA/DCL/factorial requieren diseno y grados de libertad.","Interaccion cambia interpretacion de efectos principales.","LSD/Bonferroni: explicitar familia de comparaciones."),
 ("p_X(x)=sum_y p(x,y); f_X(x)=integral f(x,y)dy.","f(Y|X)=f(X,Y)/f_X cuando f_X>0.","Cov=E(XY)-EX EY; soporte define L(x),U(x)."),
 ("Bin->Normal: np y n(1-p) suficientes; continuidad.","Bin->Poi: n grande, p pequeno, lambda=np.","Hip->Bin: fraccion muestreada pequena.","Chi2=sum Z_i^2; t=Z/sqrt(V/gl); F=(U/gl1)/(V/gl2)."),
)
ROUTES = ("11>1/2", "11>3", "8>10", "8", "10", "9>1/2/3",
          "9>4/5", "2>1", "2>1>4", "2>1>7/8", "2>2", "2>3", "11>4/5", "11>6")
AREA = ("11","11","8","8","10","9","9","2","2","2","2","2","11","11")

def launch(session, area):
    if area=="8":
        from SUBUI import menu
        menu(session)
    elif area=="9":
        from SUB1BUI import menu
        menu(session)
    elif area=="10":
        from SUBNUI import menu
        menu(session)
    elif area=="11":
        from SUBDUI import menu
        menu(session)
    else:
        from FINUI import procedures
        procedures(session)

def guide():
    goal=C.choose("Que pide el problema?",("Probabilidad/ley","Estimar/IC","Contrastar", "Modelo/prediccion"))
    design=C.choose("Datos o diseno",("Una muestra","Dos independientes","Pares/bloques","Tabla/conteos","Serie/experimento"))
    if goal==0:
        choices=("Distribucion exacta: 11", "Aproximacion: Formulario 14")
    elif goal==1:
        choices=("MM/MV: 11>3", "IC de parametro: 8>10", "n por margen: 9>3")
    elif goal==2 and design==1:
        choices=("Z/t pooled/Welch: 8>2", "Mann-Whitney: 10>6", "F varianzas: 8>5")
    elif goal==2 and design==2:
        choices=("t pareada: 8>3", "Signos/Wilcoxon: 10>4/5", "Friedman: 10>8")
    elif goal==2 and design==3:
        choices=("Pearson: 9>4/5", "Fisher 2x2 si corresponde: 9>5")
    elif goal==2:
        choices=("Z/t/varianza: 8", "K-S/rachas/rangos: 10", "ANOVA: 2>3")
    else:
        choices=("Regresion: 2>1", "Series: 2>2", "Experimentos: 2>3")
    V.report("Candidatos",choices+("Revisa supuestos y H0 antes de elegir.","0 vuelve; ninguna ruta se calcula sola."))


def guided_profile():
    goal=C.choose("Que solicita?",("Contrastar o IC","ANOVA o reconstruir","Diseno muestral",
                                   "Probabilidad","Pronosticar"))
    if goal==0:
        target=C.choose("Parametro",("Medias","Varianzas","Proporciones","Ley o asociacion"))
        if target<3:
            design=C.choose("Diseno",("Una muestra","Independientes","Pareadas o una muestra cruzada"))
            if target==0 and design!=2:
                known=C.choose("Dispersion poblacional",("Sigma conocida","Solo dispersion muestral",
                                                         "No consta dispersion"))
                candidates=(("8>1 Z: exige sigma conocida","8>1 t: s y normalidad para exactitud") if design==0 else
                            ("8>2 Z: ambas sigma conocidas","8>2 Welch: dos SD, n y medias",
                             "8>2 agrupada: varianza comun justificada","10>6 MW: distribuciones, no medias"))
                if known==2:
                    candidates+=("Falta dispersion o filas para estimarla.",)
                elif known==1:
                    candidates+=("Usa el camino que estima la dispersion.",)
            elif target==0:
                candidates=("8>3 t pareada: requiere SD de diferencias o pares completos.",
                            "10>4 signos: balance de signos.","10>5 Wilcoxon: simetria para centro.")
            elif target==1:
                candidates=("8>4 Chi2: varianza nula y normalidad." if design==0 else
                            "8>5 F: dos muestras normales independientes.",
                            "8>6 F por pares: multiplica control para la familia.",
                            "Si hay dependencia, F de muestras independientes no corresponde.")
            else:
                candidates=("8>11 Binomial o Z: n y exitos, revisa aproximacion." if design==0 else
                            "8>12 Z de diferencia: dos muestras independientes." if design==1 else
                            "8>13 exacta: dos categorias excluyentes de una muestra.",
                            "8>14 Wald ponderada para categorias de una misma muestra.",
                            "10>4 signos: puede servir para diferencias pareadas binarias, segun H0.")
        else:
            candidates=("9>7 ajuste a ley: conteos y cortes; parametros fijados o diagnostico.",
                        "9>8 independencia: dos variables de una muestra.",
                        "9>9 homogeneidad: distribuciones entre grupos independientes.",
                        "10>2 KS: datos originales y CDF continua fijada.")
    elif goal==1:
        target=C.choose("Diseno",("Regresion","Tratamientos o bloques"))
        inputs=C.choose("Informacion disponible",("Filas originales","SC/CM/F/gl","Coeficientes o matrices"))
        if target==0:
            candidates=(("2>1 QR con filas completas","2>1>7 comparar modelos y seleccionar") if inputs==0 else
                        ("13>1 ANOVA; n,k,intercepto y anclas","2>1>5 F parcial: modelos anidados") if inputs==1 else
                        ("13>2 coeficiente: b, EE/Var y gl","2>1>4 HLG: beta, Cov, restricciones y gl"))
        else:
            candidates=("2>3 DCA/DBCA/DCL/factorial con diseno y filas." if inputs==0 else
                        "2>3>11 SC/CM/F/gl; sin residuos desde resumen.",
                        "2>3>5 comparaciones: revisa familia e interaccion.")
    elif goal==2:
        finite=C.choose("Poblacion",("MAS y N conocida","Sin correccion finita","Diseno desconocido"))
        candidates=("9>3 precision absoluta, alfa y error","9>10 precision porcentual y referencia",
                    "9>2 potencia: alfa, beta objetivo y efecto detectable",
                    ("CPF solo con N y MAS sin reemplazo." if finite==0 else
                     "Usa aproximacion sin CPF cuando el diseno lo justifique."))
    elif goal==3:
        candidates=("11>1/2 Ley individual: identifica soporte y parametros.",
                    "11>7 Mezcla: pesos y ley por grupo; posterior por Bayes.",
                    "11>4/5 Vector: conjunta y soporte.")
    else:
        ordered=C.choose("Estructura",("Orden temporal","Regresores de prediccion"))
        candidates=("2>2>6 serie: calendario, tendencia y fase.","2>2>3 MM y descomposicion.") if ordered==0 else (
                    "2>1>6 media o prediccion: x0, beta, Cov y MCE para IP.",
                    "13>1 solo reconstruye el ANOVA identificable.")
    V.report("Caminos posibles",candidates+("Formulario 12>3: filtra por problema.","Confirma H1, nivel y supuestos antes de calcular."))


def menu(session):
    while True:
        key=V.menu("FORMULARIO",("1 Buscar metodo", "2 Resumen de temas","3 Catalogo por operacion",
                                 "4 Ley y estimador","5 Guiar por datos","0 Volver"))
        if key in ("0","x"):return
        if key=="1":
            try:guide()
            except V.Cancel:pass
        elif key=="5":
            try:guided_profile()
            except V.Cancel:pass
        elif key=="3":
            try:
                from FORM8 import browse
                browse(session,TOPICS)
            except V.Cancel:
                pass
            except (ValueError,OverflowError,ZeroDivisionError) as error:
                V.report("Revisar entrada",(str(error),"0 vuelve al Formulario"))
        elif key=="4":
            try:
                from SUBDLAW import NAMES,DISCRETE
                from SUBDUI import estimation,distribution
                from SUBDTHEO import card,MOMENTS,ESTIMATION
                family=NAMES[C.choose("Familia estadistica",NAMES)]
                mode=C.choose("Consulta "+family,("Ley y momentos","Estimadores MM y MV"))
                V.report(family,card(family)+(MOMENTS[family],) if mode==0 else ESTIMATION[family])
                if V.confirm("Abrir esta familia?"):
                    if mode==0:
                        distribution(session,family in DISCRETE,family)
                    else:
                        estimation(session,family)
            except V.Cancel:
                pass
            except (ValueError,OverflowError,ZeroDivisionError) as error:
                V.report("Revisar parametro",(str(error),"0 vuelve al Formulario"))
        elif key=="2":
            try:
                i=C.choose("Tema",TOPICS)
                V.report(TOPICS[i],CARDS[i]+("Ruta: FININI "+ROUTES[i],
                         "Problema: "+TOPICS[i],"H0/H1 solo si es contraste.",
                         "Supuestos: ver ayuda del metodo."))
                if V.confirm("Abrir area de calculo?"):
                    launch(session,AREA[i])
            except V.Cancel:pass
