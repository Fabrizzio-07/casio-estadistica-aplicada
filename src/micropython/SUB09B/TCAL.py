# Calendar months are integer keys. Statistical time is a separate coordinate.
MONTHS = {"mes": 1, "trimestre": 3, "semestre": 6, "anio": 12}


def month_key(origin, unit):
    if unit == "paso":
        if type(origin) not in (int, float):
            raise ValueError("Origen numerico para paso")
        return None
    if unit not in MONTHS:
        raise ValueError("Unidad invalida")
    if type(origin) in (tuple, list) and len(origin) == 2:
        year, month = origin
    else:
        year, month = origin, 1
    if (type(year) not in (int, float) or type(month) not in (int, float)
            or not 1 <= year <= 9999 or not 1 <= month <= 12
            or int(year) != year or int(month) != month):
        raise ValueError("Origen: anio y mes enteros")
    return (int(year) - 1) * 12 + int(month) - 1


def month_at(meta, step):
    start = month_key(meta[3], meta[4])
    key = start + step * MONTHS[meta[4]]
    if not 0 <= key < 9999 * 12:
        raise ValueError("Fecha fuera de rango")
    return key


def label(meta, step):
    unit = meta[4]
    if unit == "paso":
        return "paso %d" % step
    key = month_at(meta, step)
    year, month = key // 12 + 1, key % 12
    if unit == "trimestre" and month % 3 == 0:
        return "%04d-T%d" % (year, month // 3 + 1)
    if unit == "semestre" and month % 6 == 0:
        return "%04d-S%d" % (year, month // 6 + 1)
    if unit == "anio" and month == 0:
        return "%04d" % year
    return "%04d-%02d" % (year, month + 1)


def step_at(meta, year, month):
    origin = month_key(meta[3], meta[4])
    if origin is None:
        raise ValueError("Calendario sin frecuencia")
    offset = month_key((year, month), meta[4]) - origin
    size = MONTHS[meta[4]]
    if offset % size:
        raise ValueError("Fecha fuera de malla")
    return offset // size


def phase(meta, step):
    return (int(meta[2]) - 1 + step) % int(meta[1])


def axis(first, n, coding):
    if type(coding)==tuple:
        if len(coding)!=3 or coding[1]<=0:
            raise ValueError("Eje personalizado invalido")
        return coding[:2]
    if coding == 1:
        return first + (n - 1) / 2, 1
    if coding == 2:
        return first + (n - 1) / 2, 2 if n % 2 == 0 else 1
    if coding == 3 or coding == 4:
        return first - (coding == 4), 1
    raise ValueError("Codificacion invalida")


def affine(beta, a, b):
    if not 1 <= len(beta) <= 3 or b <= 0:
        raise ValueError("Cambio: recta o parabola")
    c = beta[2] if len(beta) == 3 else 0
    m = beta[1] if len(beta) >= 2 else 0
    return (beta[0] + m * a + c * a * a, b * (m + 2 * c * a), c * b * b)[:len(beta)]


def recode(meta, origin, factor, year, month, unit):
    old_size = MONTHS[meta[4]]
    new_size = MONTHS[unit]
    offset = month_key((year, month), unit) - month_key(meta[3], meta[4])
    return (offset / old_size - origin) * factor, new_size / old_size * factor
