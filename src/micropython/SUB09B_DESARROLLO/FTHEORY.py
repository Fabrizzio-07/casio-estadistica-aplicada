import FVIEW as V

CARDS = {
    "reg": (
        "Regresion lineal",
        "Usar Y y X cuantitativas o codificadas.",
        "E(Y|X)=X beta. MCO minimiza SCE.",
        "Con intercepto: H0 pendientes=0.",
        "Sin intercepto: H0 todos beta=0.",
        "H1: al menos uno distinto.",
        "Errores indep., varianza comun y normalidad para F.",
        "gl error=n-p; F=CMReg/CME.",
        "RR F>=Fcrit; RNR F<Fcrit.",
        "p<=alfa: evidencia contra H0.",
        "Alternativas: PC4REG o STAT.",
    ),
    "ser": (
        "Serie clasica v7",
        "Serie regular, dos ciclos o mas.",
        "Y=T+E+C+I o T*E*C*I.",
        "MM centrada aproxima tendencia-ciclo.",
        "E de Y-MM o Y/MM por fase.",
        "Centrar E a media 0 o 1.",
        "T sobre Y desestacionalizada.",
        "H0: pendientes de T=0.",
        "H1: alguna pendiente distinta.",
        "F con gl (grado,n-grado-1).",
        "RR F>=Fcrit; RNR F<Fcrit.",
        "Revisar residuos y orden.",
        "Pronostico puntual T+E o T*E.",
        "Alternativa: PC4SER lineal.",
    ),
    "exp": (
        "Datos de experimento",
        "DCA: Y=mu+trat+error.",
        "DBCA: agrega un bloque.",
        "DCL: agrega fila y columna.",
        "Factorial: efectos y eventual interaccion.",
        "Registrar niveles, replicacion y orden real.",
        "H0: igualdad de medias o efecto nulo, segun el diseno.",
        "Independencia, normalidad y varianza comun.",
        "Para ANOVA clasico: F=CM efecto/CME.",
        "RR F>=Fcrit con gl del diseno.",
        "RNR F<Fcrit.",
        "STAT admite ANOVA de 1 o 2 vias.",
        "FINAL: Experimental 1 a 4 ajusta ANOVA. Usa 3 Teoria en cada diseno.",
    ),
}


def show(proc):
    V.view(CARDS[proc])


def catalog():
    from PC4FORM import ROWS
    while True:
        print("CATALOGO PC4")
        print("F14 F29 F32 F34")
        print("F36 F40 F44")
        print("PC401 a PC409")
        key = V.ask("Codigo o 0: ").upper()
        if key == "0":
            return
        if key in ROWS:
            V.view(ROWS[key])
        else:
            print("Codigo no disponible")
