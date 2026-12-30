import FVIEW as V
import TCAL

MODES = ("point", "ic", "ip", "both")
TITLES = ("Pronostico puntual", "IC media", "IP individual", "IC e IP")


def run(menu):
    action = V.menu(TITLES[MODES.index(menu.mode)], (
        "1 Pronostico puntual", "2 IC media 3 IP ind.", "4 IC e IP 5 Desarr.",
        "6 Teoria 7 Fechas", "8 Opciones 9 Alfa", "0 Volver")).lower()
    if action in ("0", "x"):
        menu.topic = 0
    elif action == "6":
        import TSTHEO
        V.view(TSTHEO.CARDS[6] + TSTHEO.ORDER)
    elif action == "7" and menu.select():
        scope(menu)
    elif action == "8":
        menu.options()
    elif action == "9":
        menu.level = V.checked_alpha(menu.level, menu.checked, 6, True)
    elif action in ("1", "2", "3", "4", "5") and menu.select():
        mode = menu.mode if action == "5" else MODES[int(action)-1]
        if mode != "point":
            menu.level = V.checked_alpha(menu.level, menu.checked, 6)
        menu.mode = mode
        V.report(TITLES[MODES.index(mode)], menu.forecast_report(action == "5", blocks=True))


def scope(menu, choose_mode=False):
    data = menu.data
    choice = V.menu("FECHA Y ALCANCE", ("1 Horizontes", "2 Fecha", "3 Anio completo",
                    "4 Escenario X RLM", "5 Modelo dummy", "0 Volver"))
    if choice not in ("1","2","3","4","5"):
        return
    if choice in ("1","4","5"):
        h = V.bounded("Primer horizonte", 1, 999, 1)
        n = V.bounded("Periodos seguidos", 1, 12, 1) if choice == "1" else 1
        steps = tuple(range(data.last+h, data.last+h+n))
    else:
        year = V.bounded("Anio futuro", 1, 9999)
        if choice == "2":
            month = V.bounded("Mes inicial fecha", 1, 12, 1)
            steps = (TCAL.step_at(data.meta, year, month),)
        else:
            origin = TCAL.month_key(data.meta[3], data.meta[4])
            if origin is None:
                raise ValueError("Configura calendario")
            months = TCAL.MONTHS[data.meta[4]]
            first_month = ((origin - (year-1)*12) % months) + 1
            steps = tuple(TCAL.step_at(data.meta, year, m) for m in range(first_month, 13, months))
        if min(steps) <= data.last:
            raise ValueError("Elige fecha futura")
    mode = menu.mode
    if choose_mode:
        mode = MODES[V.bounded("1 Punto 2 IC 3 IP\n4 IC e IP", 1, 4, MODES.index(mode)+1)-1]
    x = ()
    if choice == "4" or (choice == "5" and menu.dummy[1]):
        if not int(data.meta[0]):
            raise ValueError("Faltan X originales")
        x = tuple(V.number("X%d futura" % (i+1)) for i in range(int(data.meta[0])))
    menu.steps, menu.mode = steps, mode
    menu.scenario = (choice, x) if choice in ("4","5") else None
