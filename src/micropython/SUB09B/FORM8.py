"""Consultas de formula por operacion. Las rutas se abren sin ejecutar datos."""
import FVIEW as V
import SUBCAP as C


# name, operation, equation, symbols/units, application, consequence/alternative
CARDS=(
 (("Leyes discretas","discrete","p(x)=P(X=x); F(x)=sum_(j<=x) p(j)",
   "x cuenta eventos; p(x) y F(x) sin unidades.","Observa soporte entero y la ley de conteo.","Binomial requiere probabilidad constante; hipergeometrica muestrea sin reemplazo."),
  ("Leyes continuas","continuous","P(a<X<=b)=F(b)-F(a); F(x)=integral f(t)dt hasta x",
   "f tiene unidad inversa a X; el area es probabilidad.","Identifica soporte, parametros y unidad antes de elegir.",
   "P(X=x)=0 bajo una ley continua."),
  ("Probabilidad total y Bayes","mix","P(A)=sum w_i p_i; P(G_i|A)=w_i p_i/P(A)",
   "w_i=P(G_i), p_i=P(A|G_i); todos adimensionales.","Usa grupos exhaustivos y disjuntos.","Si P(A)=0 la posterior no se identifica.")),
 (("Momentos y verosimilitud","estimate","MM: momentos empiricos=teoricos; MV: max sum log f(x_i|theta)",
   "theta es parametro; la unidad depende de la ley.","Exp escala=media; tasa=1/media. Normal MV divide SC entre n.",
   "Comprueba fronteras y soporte; Gamma/Beta requieren ecuaciones numericas."),
  ("Sesgo, varianza y ECM",None,"ECM(theta_hat)=Var(theta_hat)+sesgo^2",
   "Sesgo=E(theta_hat)-theta; ECM en unidades de theta al cuadrado.",
   "Compara estimadores del mismo parametro para el mismo diseno.","Sin modelo de muestreo no hay ECM inferible.")),
 (("IC de una media","icmean","IC=xbar +/- q*EE; EE=sigma/sqrt(n) o s/sqrt(n)",
   "IC en unidades de X; q: cuantil bilateral 1-alfa/2.",
   "Usa Z con sigma conocida y Normal o aproximacion; t con s y gl=n-1 bajo Normal.",
   "La cobertura es de repeticiones del procedimiento."),
  ("IC de coeficiente","coef","IC=b +/- t_crit*sqrt(MCE*cjj)",
   "EE(b) y extremos en unidades Y/X; glE=n-k-I(intercepto).",
   "Requiere mismo ajuste y modelo de errores compatible.","Puede usar Var(b) o EE(b) publicados.")),
 (("Una media Z o t","mean","T=(xbar-mu0)/EE; EE=sigma/sqrt(n) o s/sqrt(n)",
   "H0 compara media con mu0; H1 indica la cola.","Muestra independiente; exactitud normal bajo la ley correspondiente.",
   "Pareamiento: analiza diferencias. Welch: dos grupos independientes."),
  ("Dos medias","two","Welch: EE=sqrt(s1^2/n1+s2^2/n2); T=(d-d0)/EE",
   "d=xbar1-xbar2; d0 es diferencia nula en unidades originales.",
   "Grupos independientes; t agrupada exige varianza comun justificada.",
   "Si sigma es conocida usa Z. Si hay parejas usa T de diferencias."),
  ("Medias ponderadas","combination","Lhat=sum c_i xbar_i; Var(Lhat)=sum c_i^2 Var(xbar_i)",
   "c_i son pesos; la suma de varianzas exige independencia.",
   "Con varianzas desconocidas Welch-Satterthwaite es aproximado.",
   "Con dependencia necesitas covarianzas."),
  ("Categorias de una muestra","category","X_A|X_A+X_B~Bin(X_A+X_B,p_A/(p_A+p_B))",
   "X_A,X_B: conteos excluyentes en la misma muestra.",
   "H0:p_A=p_B equivale a p_cond=.5 si p_A+p_B>0.",
   "No confundir la proporcion condicional con la diferencia marginal."),
  ("Proporciones ponderadas","multi","Lhat=sum w_i p_i; EE^2=sum p_i(w_i-Lhat)^2/n",
   "p_i=x_i/n y Cov(p_i,p_j)=-p_i*p_j/n; una sola muestra.",
   "Wald aproximado al contrastar L. Categorias con conteos suficientes.",
   "Para dos categorias y nulo de igualdad existe prueba condicional exacta."),
  ("Razon de varianzas","fvar","F=(s1^2/s2^2)/razon0; gl1=n1-1, gl2=n2-1",
   "razon0 positiva; verifica el orden de las varianzas.",
   "Muestras normales e independientes. H0 fija una razon o su frontera.",
   "No demuestra homogeneidad por no rechazar.")),
 (("Kolmogorov-Smirnov","ks","D=max(max(Fn-F0),max(F0-Fn-))",
   "Fn: CDF empirica hasta x. Fn-: antes. F0: teorica.",
   "H0:F=F0; calibracion clasica con CDF continua fijada e iid.",
   "Con CDF ajustada, usar D descriptivo o calibracion especifica."),
  ("Signos","sign","B=sum I(D_i>0); B~Bin(n_sin_ceros,.5) bajo H0",
   "D_i es diferencia; B cuenta positivos entre las diferencias no nulas.",
   "Contrasta balance de signos e independencia entre unidades.",
   "Wilcoxon usa magnitudes ordenadas y exige simetria para interpretar centro."),
  ("Mann-Whitney","mann","U_1=R_1-n1(n1+1)/2; U_2=n1*n2-U_1",
   "R_1 es suma de rangos combinados del primer grupo.",
   "Grupos independientes; H0 de distribuciones iguales para calibracion.",
   "Interpretacion de ubicacion exige formas comparables."),
  ("Wilcoxon","wil","W+=sum rangos(|D|) con D>0; W- analogo",
   "D es diferencia por par. Quita ceros y corrige empates.",
   "Diferencias independientes y simetricas para interpretar centro.",
   "Signos evalua balance sin usar los rangos de magnitudes."),
  ("Rachas","runs","R=1+sum cambios de categoria; ER=1+2*n1*n2/n",
   "n cuenta los dos grupos activos; documenta empates.",
   "H0: orden aleatorio condicional a conteos. Exacta para conteos pequenos.",
   "Normal con continuidad solo si ambos conteos superan 20."),
  ("Kruskal-Wallis","kw","H=[12 sum(R_i^2/n_i)/(N(N+1))-3(N+1)]/C",
   "C corrige empates; R_i suma rangos del grupo i.",
   "Grupos independientes. H0 de distribuciones iguales.",
   "Si hay bloques, usa Friedman."),
  ("Friedman","fried","Q=[12 sum(R_j^2)/(b*k*(k+1))-3*b*(k+1)]/C",
   "b bloques; k tratamientos. R_j suma rangos dentro de bloques.",
   "Bloques independientes, tratamientos relacionados; H0 de efecto nulo.",
   "No uses esta ley para grupos independientes."),
  ("Spearman","spear","rho=corr(rangos X, rangos Y)",
   "Asociacion monotona sin unidades; promedia rangos empatados.",
   "Pares iid; permutacion condicionada a intercambiabilidad.",
   "Asintotica para n grande con cautela ante empates.")),
 (("Precision por margen","margin","n=ceil(z^2 * var/E^2) sin CPF, para una poblacion",
   "E es semiancho en unidades del estimador; var es piloto poblacional.",
   "Usa normal aproximada y N solo si hay MAS finito.","Dos grupos usan asignacion y varianzas por grupo."),
  ("Potencia y beta","power","potencia=P(rechazar H0|theta1); beta=1-potencia",
   "theta1 es alternativa puntual. Efecto=theta1-theta0.",
   "Fija n para calcular potencia; si deseas n fija beta objetivo.","Exacta binomial puede tener potencia discreta no monotona.")),
 (("GOF por distribucion","gof","p_i=P(X pertenece a C_i); E_i=n*p_i; Chi2=sum (O-E)^2/E",
   "C_i particion del soporte; O y E en conteos. H0: ley declarada.",
   "Parametros fijados y esperadas adecuadas. Ajustados necesitan calibracion.",
   "Agrupa clases contiguas si corresponde, conserva totales."),
  ("Independencia","ind","E_ij=n_i*n_j/n; df=(r-1)(c-1)",
   "A y B son categorias de dos variables de una misma muestra.",
   "H0:P(A,B)=P(A)P(B); H1: hay asociacion.",
   "Fisher 2x2 es exacta condicional con diseno apropiado."),
  ("Homogeneidad","hom","E_ij=n_i*n_j/n; Chi2=sum_j sum_i (Oij-Eij)^2/Eij",
   "Filas son poblaciones, columnas categorias de una variable.",
   "H0: igual distribucion de categorias entre grupos independientes.",
   "Fisher 2x2 se interpreta segun el diseno y margenes.")),
 (("ANOVA y R2 por resumen","anova","SST=SCR+SCE; R2=1-SCE/SST; F=(SCR/k)/MCE",
   "SC en Y^2; k omite intercepto. R2 y F sin unidades.",
   "Modelo con intercepto: SST corregida. Sin intercepto usar YY.",
   "MCE=SCE/glE; no inferir comparabilidad desde R2 no centrada."),
  ("Coeficiente y EE","coef","EE(b)=sqrt(MCE*cjj); T=(b-beta0)/EE",
   "cjj es diagonal de inversa X'X; T adimensional.",
   "gl del error y supuestos de regresion para T. H0: efecto en frontera.",
   "Puede ingresar EE o Var(b) sin matrices completas.")),
 (("Hipotesis lineal general","hlg","F=(Rb-m)'[R Cov(b) R']^-1(Rb-m)/q",
   "R: restricciones; q es su rango; m contiene referencias.",
   "H0:R beta=m. Cov(b) del mismo modelo y glE para F(q,glE).",
   "Con q=1, F=T^2 para contraste bilateral correspondiente."),
  ("Ecuaciones normales","regmat","G b=X'Y con G=X'X; Cov(b)=MCE*Inv(G)",
   "X:n por p; Y:n por 1; b:p por 1; G:p por p.",
   "Rango completo. Inv(G)=Cov(b)/MCE si MCE>0.",
   "Puedes recuperar X'Y con G*b y SCE con Y'Y-b'X'Y."),
  ("Matrices de proyeccion",None,"H=X*Inv(X'X)*X'; e=(I-H)Y",
   "H e I son n por n; e tiene las unidades de Y.",
   "Rango completo; H simetrica e idempotente, tr(H)=p.",
   "SCE=Y'(I-H)Y. La consulta evita formar H en RAM."),
  ("Producto total corregido",None,"SST=Y'Y-(sum Y)^2/n",
   "Y'Y suma cruda de cuadrados. Ambas SC en unidades Y^2.",
   "Usa definiciones del mismo conjunto y escala de respuesta.",
   "Sin intercepto las pruebas globales usan total respecto a cero.")),
 (("F parcial","partial","F=((SCE_R-SCE_C)/q)/(SCE_C/glE_C)",
   "R reducido, C completo; q=k_C-k_R para modelos anidados comparables.",
   "Misma Y, filas y escala. H0: agregados sin efecto.",
   "Si no son anidados considera prediccion o criterios penalizados."),
  ("Seleccion y VIF","select","VIF_j=1/(1-R_j^2); tolerancia=1-R_j^2",
   "R_j^2 proviene de regresar X_j sobre las otras columnas.",
   "Compara criterios solo sobre los mismos datos y escala.",
   "Preseleccion por t, F parcial, Stepwise o todos los subconjuntos.")),
 (("Codificacion y tendencia","trend","t=(paso-origen)*escala",
   "t codifica un periodo en la escala elegida; conserva el calendario.",
   "Ajusta tendencia a Y o a serie desestacionalizada segun diseno.",
   "Pronostico requiere t futuro y no garantiza ausencia de dependencia."),
  ("Medias moviles centradas","moving","MM_p=sum(Y en ventana)/p; MMC=(MM_i+MM_i+1)/2 si p par",
   "MM y MMC en unidades de Y; p es longitud de periodo.",
   "Alinea la ventana con su centro. No extrapoles extremos ausentes.",
   "Proporciona base para descomposicion aditiva o multiplicativa.")),
 (("ANOVA experimental","exp","CM=SC/gl; F=CM_efecto/CM_error",
   "SC en Y^2; H0 por termino: efecto poblacional nulo.",
   "Requiere diseno y estructura del error. Interaccion cambia la lectura marginal.",
   "Los resumenes no reconstruyen residuos. Comparaciones requieren familia."),),
 (("Vector discreto","vecd","p_X(x)=sum_y p(x,y); p(y|x)=p(x,y)/p_X(x)",
   "p_X(x) debe ser positiva para condicionar.","Usa tabla conjunta o marginal por condicional.",
   "Covarianza cero no implica independencia en general."),
  ("Vector continuo","vecc","f_X(x)=integral desde L(x) hasta U(x) f(x,y)dy",
   "L,U delimitan soporte para cada x. f_X tiene unidad inversa a X.",
   "Verifica normalizacion y soporte. Integra sobre el evento solicitado.",
   "La cuadratura es acotada y aproximada."),
  ("Momentos de suma",None,"Var(aX+bY)=a^2 Var(X)+b^2 Var(Y)+2ab Cov(X,Y)",
   "Cov en unidades X*Y; E(aX+bY)=aE(X)+bE(Y).",
   "Requiere momentos finitos. Independencia permite omitir covarianza.",
   "Suma de dos normales necesita normalidad conjunta para deducir ley general.")),
 (("Relaciones y aproximaciones","relations","Bin(n,p) -> Poi(np) si n grande y p pequena",
   "lambda=np es conteo esperado. Para Normal discreta se usa continuidad.",
   "Revisa soporte, tamanos esperados y error de aproximacion.",
   "Compara con CDF exacta cuando este disponible."),),
)


def execute(session, action):
    if action=="regmat":
        from REGMAT9 import run
        run(session)
    elif action in ("anova","coef","exp"):
        if action=="exp":
            from EXPAN8 import run
            run(session)
        else:
            from REGUI8 import anova,individual
            (anova if action=="anova" else individual)(session)
    elif action in ("gof","ind","hom","margin","power"):
        if action=="gof":
            from PEAR8 import run
            run(session)
        else:
            from SUB1BUI import execute as plan
            plan(session,{"ind":"8","hom":"9","margin":"3","power":"1"}[action])
    elif action in ("mean","icmean","two","combination","category","multi","fvar"):
        from SUBUI import design,one,two,combination,variances
        if action=="category":
            from SUBPUI import run
            run(session,design(),"category")
        elif action=="multi":
            from MULTI8 import run
            run(session)
        elif action=="fvar":
            variances(session,design(),"ratio")
        else:
            {"mean":one,"icmean":one,"two":two,"combination":combination}[action](
                session,design(),action=="icmean")
    elif action in ("ks","sign","mann","runs","wil","kw","fried","spear"):
        from SUBNUI import run
        run(session,{"ks":1,"runs":2,"sign":3,"wil":4,"mann":5,"kw":6,"fried":7,"spear":8}[action])
    elif action in ("hlg","partial","select","trend","moving"):
        from FINUI import area
        key,topic={"hlg":("1",4),"partial":("1",5),"select":("1",7),"trend":("2",4),"moving":("2",3)}[action]
        ui=area(session,key)
        if key=="1":
            ui.topic=topic
            ui.run(True)
        else:
            from TSGUIDE import run
            run(ui,topic)
    else:
        from SUBDUI import distribution,estimation,vector_discrete,vector_continuous,relations
        if action in ("discrete","continuous"):
            distribution(session,action=="discrete")
        elif action=="mix":
            from MIX8 import run
            run(session)
        elif action=="relations":
            relations()
        else:
            {"estimate":estimation,"vecd":vector_discrete,"vecc":vector_continuous}[action](session)


def browse(session,topics):
    i=C.choose("Tema del catalogo",topics)
    cards=CARDS[i]
    chosen=cards[C.choose("Concepto",tuple(card[0] for card in cards))]
    name,action,formula,symbols,conditions,alternate=chosen
    V.report(name,(formula,symbols,conditions,alternate,
                  "Consulta teorica: aplica la identidad a estas variables." if action is None else "1 abre esta operacion tras cerrar la ficha."))
    if action is not None and V.confirm("Abrir esta operacion?"):
        execute(session,action)
