import TSCORE as S


def request(menu):
    data = menu.data
    view = menu.graph
    real = [(data.first+i, data.y(i)) for i in range(data.n)]
    cut = None
    if view == 1:
        title, curves = "Serie original", [("Y", real)]
    elif view == 6:
        result = menu.compare()
        n = menu.split[0]
        curves = [("Y real", real[:n+menu.split[1]])]
        for name in ("Clasica", "RLM", "Dummy", "Otra tendencia"):
            item = result[name]
            if type(item) != str and len(curves) < 4:
                curves.append((name, [(step, center) for step, _, center, _, _ in item[1]]))
        cut = data.first + n - .5
        title = "Train | Test"
    elif view == 4 and menu.scenario is not None:
        _, (center, _, _, _) = menu.scenario_forecast()
        title = "Observado | X RLM"
        curves = [("Y", real), ("Escenario", [(menu.steps[0], center)])]
        cut = data.last + .5
    else:
        fit = menu.fit()
        model = fit["model"]
        if view == 5:
            title = "Residuo de tendencia"
            curves = [("Residuo", [(data.first+i, val) for i,val in zip(range(data.n),model["resid"])])]
        elif view == 4:
            title = "Observado | Futuro"
            curves = [("Y", real), ("Pronostico", [(step, S.prediction(data, fit, step)[0]) for step in menu.steps])]
            cut = data.last + .5
        else:
            terms = model["fitted"]
            if fit["log"]:
                import math
                terms = [math.exp(value) for value in terms]
            values = real
            if view == 3:
                if fit["idx"] is None:
                    raise ValueError("Ajusta sobre Y* primero")
                values = [(data.first+i, fit["idx"]["des"][i]) for i in range(data.n)]
            title = "Y y tendencia" if view == 2 else "Y* y tendencia"
            curves = [("Y" if view == 2 else "Y*", values),
                      ("T", [(data.first+i, terms[i]) for i in range(data.n)])]
    minimum = min(group[0][0] for _,group in curves if group)
    maximum = max(group[-1][0] for _,group in curves if group)
    return title, curves, (data.date(minimum), data.date(maximum)), cut
