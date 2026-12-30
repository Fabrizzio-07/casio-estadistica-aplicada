import FVIEW as V

GLOSSARY = (
    ("ANOVA y contrastes", "SC suma de cuadrados", "CM cuadrado medio", "SST SC total",
     "SSE SC del error", "MSE cuadrado medio", "del error", "EE error estandar", "gl grados de libertad",
     "FC factor correccion", "RR region de rechazo", "RNR region de no", "rechazo", "R: rechazar H0",
     "NR: no rechazar H0"),
    ("Series de tiempo", "IE indice estacional", "MMC media movil", "centrada",
     "Y* desestacionalizada", "T tendencia", "C ciclo", "I irregular", "R relativo C*I o C+I",
     "CV coef. de variacion"),
    ("Regresion e intervalos", "R matriz restricciones", "h0 palanca de x0",
     "IC intervalo de", "confianza", "IP intervalo de", "prediccion",
     "Cp criterio de Mallows", "VIF inflacion de", "varianza"),
)


def choose(title,cards):
    numbers = tuple(str(i+1) for i in range(len(cards)))
    labels = tuple(number+" "+card[0] for number,card in zip(numbers,cards))
    key = V.menu(title,labels+("0 Volver",)).lower()
    if key in ("0","x"):
        return -1
    return numbers.index(key) if key in numbers else None


def notes(area,card):
    if area=="1":
        from TSTHEO import CARDS
    elif area=="2":
        from DETHEO import CARDS
    else:
        from RGTHEO import CARDS
    V.report(card[0],CARDS[card[2]])


def execute(area,card,open_area):
    menu = open_area({"1":"2","2":"3","3":"1"}[area])
    if area=="1":
        from TSGUIDE import run
        return run(menu,card[1])
    if area=="2":
        from DEGUIDE import run
        return run(menu,card[1])
    menu.topic = card[1]
    return menu.run(True)


def question(area,card,open_area,resuming=False):
    while True:
        if resuming:
            key = "1"
            resuming = False
        else:
            key = V.menu(card[0],("1 Ejecutar","2 Como reconocer","3 Que escribir",
                                  "4 Teoria","0 Volver")).lower()
        if key in ("0","x"):
            return None
        if key=="1":
            graphic = execute(area,card,open_area)
            if graphic is not None:
                return graphic
        elif key=="2":
            V.report("Como reconocer",(card[3],card[4]))
        elif key=="3":
            V.report("Que escribir",(card[5],))
        elif key=="4":
            notes(area,card)


def menu(open_area,resume=None):
    from EXCARDS import SERIES, EXPERIMENT, REGRESSION
    areas = (("SERIES",SERIES),("EXPERIMENTOS",EXPERIMENT),("REGRESION",REGRESSION),("GLOSARIO",GLOSSARY))
    while True:
        key = resume[0] if resume else V.menu("RESOLVER EXAMEN",(
            "1 Series de tiempo","2 Experimentos","3 Regresion","4 Glosario","0 Volver")).lower()
        if key in ("0","x"):
            return None
        if key not in ("1","2","3","4"):
            continue
        title,cards = areas[int(key)-1]
        while True:
            index = resume[1] if resume else choose(title,cards)
            resuming = resume is not None
            resume = None
            if index==-1:
                break
            if index is None:
                continue
            if key=="4":
                V.report(cards[index][0],cards[index][1:])
                continue
            try:
                graphic = question(key,cards[index],open_area,resuming)
                if graphic is not None:
                    return (key,index),graphic
            except V.Cancel:
                print("Operacion cancelada")
            except (ValueError,OverflowError,ZeroDivisionError) as error:
                print(error)

