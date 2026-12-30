# Inference sources retain their kind, units and variance provenance.
import FDATA as D


def draft(kind, name, unit, rows, known=None):
    if not name or len(name) > 24 or len(unit) > 12:
        raise ValueError("Etiqueta 1..24, unidad 0..12")
    if known is not None and (not D.numeric(known) or known <= 0):
        raise ValueError("Var. poblacional > 0")
    data = (None, 0, "INF", (kind, name, unit, known), tuple(tuple(row) for row in rows))
    summary(data)
    return data


def label(data, fields):
    if data[2] == "INF":
        return data[3][1], data[3][2]
    names = D.columns(data[2], data[3])
    return names[fields[0]], ""


def moments(values):
    if not 1 <= len(values) <= D.MAX_ROWS or not all(D.numeric(x) for x in values):
        raise ValueError("Observaciones finitas: 1..40")
    origin = values[0]
    center = sum(x-origin for x in values)/len(values)
    variance = sum((x-origin-center)**2 for x in values)/(len(values)-1) if len(values)>1 else None
    return len(values), origin+center, variance


def summary(data, fields=()):
    rows = data[4]
    if data[2] != "INF":
        n, mean, variance = moments([row[fields[0]] for row in rows])
        return n, mean, variance, None
    kind, _, _, known = data[3]
    if kind=="D03":
        if not 1<=len(rows)<=200 or any(not 1<=len(row)<=8 or
                not all(D.numeric(value) for value in row) for row in rows):
            raise ValueError("Datos 03: 1..200 filas numericas, hasta 8 columnas")
        return len(rows),None,None,None
    if kind in ("count","category"):
        if len(rows)!=1 or len(rows[0])!=2 or not all(D.integer(x) and 0<=x<=1000000 for x in rows[0]):
            raise ValueError("Conteos enteros validos")
        x,n = (int(v) for v in rows[0])
        if kind=="category":
            n += x
        if not 0<=x<=n or not 1<=n<=1000000:
            raise ValueError("Requiere 0<=x<=n, n>0")
        return x,n
    if kind=="var":
        n,var = rows[0]
        if not D.integer(n) or not 2<=n<=1000000 or not D.numeric(var) or var<0:
            raise ValueError("Datos de varianza invalidos")
        return int(n),None,var,None
    if kind == "raw":
        n, mean, variance = moments([row[0] for row in rows])
    elif kind == "pairs":
        if any(len(row)!=2 or not all(D.numeric(v) for v in row) for row in rows):
            raise ValueError("Pares completos X,Y")
        n,mean,variance = moments([x-y for x,y in rows])
    elif kind in ("mean","diff") and len(rows) == 1 and len(rows[0]) == 3:
        n, mean, variance = rows[0]
        if not D.integer(n) or not 1 <= n <= 1000000 or not D.numeric(mean):
            raise ValueError("Resumen n, media")
        if variance is not None and (n < 2 or not D.numeric(variance) or variance < 0):
            raise ValueError("Var. muestral invalida")
        if variance is None and known is None:
            raise ValueError("Falta la varianza")
    else:
        raise ValueError("Fuente incompatible")
    return int(n), mean, variance, known
