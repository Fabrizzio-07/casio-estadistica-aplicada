# Numeric capture and transactional editing.
import FDATA as D
import FVIEW as V


def rows_view(names, rows):
    def lines():
        yield " | ".join(names)
        for i in range(len(rows)):
            yield "%d: %s" % (i + 1, " ".join(V.fmt(x) if x is not None else "_" for x in rows[i]))
    V.view(lines())


def capture(kind, names, rows, start, stop, labels=None, help_fields=None):
    if help_fields is not None:
        print("a ayuda  c consulta")
    width = len(names)
    pos = start
    while pos < stop:
        i = pos // width
        j = pos % width
        old = rows[i][j]
        field = names[j]
        print("Fila %d/%d %s" % (i + 1, len(rows), field))
        if labels is not None:
            print(labels[i])
        if old is not None:
            print("Antes " + V.fmt(old))
        V._context = "Fila %d %s" % (i+1, field)
        raw = V.ask("Valor: " if help_fields is None else "Valor (a/c): ",
                    help_fields[j] if help_fields is not None else None)
        cmd = raw.upper()
        if cmd == "A" and help_fields is not None:
            V.report("Ayuda de fila", (field, help_fields[j], "c consulta las filas", "b atras, x cancela"))
            continue
        if cmd == "X":
            raise V.Cancel()
        if cmd == "B":
            pos = max(0, pos - 1)
            continue
        if cmd == "C":
            if labels is None:
                rows_view(names, rows)
            else:
                V.view("%s %s" % (labels[k], " ".join("_" if v is None else V.fmt(v) for v in rows[k]))
                       for k in range(len(rows)))
            continue
        if not raw and old is not None:
            pos += 1
            continue
        try:
            new = D.checked_cell(kind, field, V.value(raw, "float"))
        except (ValueError, OverflowError):
            print("Valor invalido")
            continue
        if new != old:
            row = list(rows[i])
            row[j] = new
            rows[i] = tuple(row)
        pos += 1


def shift(rows, col, source, target):
    start, end = min(source, target), max(source, target)
    values = [rows[i][col] for i in range(start, end + 1)]
    moved = values.pop(source - start)
    values.insert(target - start, moved)
    for i in range(start, end + 1):
        row = list(rows[i])
        row[col] = values[i - start]
        rows[i] = tuple(row)


def metadata(kind, old=None):
    if kind == "REG":
        if old is None:
            k = V.bounded("Regresores 0..7", 0, 7)
            return k, True, tuple((i + 1, "x", None) for i in range(k))
        return regression_config(old[0])
    if kind == "SER":
        k = old[0] if old else V.bounded("X extra 0..4\n0 si solo tienes Y", 0, 4)
        p = V.bounded("Periodo 2..12\nDatos por ciclo", 2, 12, old[1] if old and old[1]>=2 else None)
        phase = V.bounded("Fase en paso 0\nEj. enero=1", 1, p)
        unit = V.bounded("1 Paso 2 Mes 3 Trim\n4 Sem 5 Anio", 1, 5)
        origin = time_origin(D.UNITS[unit - 1])
        return k, 1 if unit==5 else p, 1 if unit==5 else phase, origin, D.UNITS[unit - 1]
    print("Codigos de campos:")
    print("1 Trat 2 A 3 B")
    print("4 Bloque 5 Rep")
    print("6 Fila 7 Col 8 Orden")
    raw = V.ask("Ej 245, x canc: ").upper()
    if raw == "X":
        raise V.Cancel()
    if not raw or any(digit not in "12345678" for digit in raw):
        raise ValueError("Usa codigos 1..8")
    return tuple(D.EXP_FIELDS[int(digit) - 1] for digit in raw)


def time_origin(unit):
    if unit == "paso":
        return V.number("Origen numerico", default=0)
    year = V.bounded("Anio de paso 0", 1, 9999)
    if unit == "anio":
        return (year, 1)
    if unit == "trimestre":
        return (year, 1 + 3 * (V.bounded("Trimestre 1..4", 1, 4, 1) - 1))
    if unit == "semestre":
        return (year, 1 + 6 * (V.bounded("Semestre 1..2", 1, 2, 1) - 1))
    return (year, V.bounded("Mes 1..12", 1, 12, 1))


def regression_config(k):
    intercept = V.bounded("Intercepto 1 si 0 no", 0, 1) == 1
    count = V.bounded("X a usar: 0..7", 0, 7 if k else 0)
    recipes = []
    for i in range(count):
        print("Regresor del modelo %d" % (i + 1))
        source = V.bounded("X original 1..%d" % k, 1, k)
        op = V.bounded("1 Original 2 Potencia\n3 Ln 4 Exp 5 Dummy\n6 Interaccion", 1, 6)
        arg = None
        if op == 2:
            arg = V.bounded("Exponente", 1, 6)
        elif op == 5:
            arg = V.number("Nivel de referencia")
        elif op == 6:
            arg = V.bounded("Segunda X 1..%d" % k, 1, k)
        recipes.append((source, ("x", "pot", "log", "exp", "dummy", "mul")[op - 1], arg))
    return k, intercept, tuple(recipes)


def create(session, kind, temporary=False):
    if not temporary and len(session.sets) >= D.MAX_SETS:
        raise ValueError("Maximo 6 conjuntos")
    meta = metadata(kind)
    names = D.columns(kind, meta)
    size = V.bounded("Filas 1..40", 1, D.MAX_ROWS)
    rows = [(None,) * len(names)] * size
    print("b atras c consulta")
    print("x cancela captura")
    if kind == "SER" and V.bounded("1 Pasos seguidos\n2 Paso por fila",1,2,1)==1:
        first = V.number("Primer paso", "int", 0)
        labels = ["Paso %d" % (first+i) for i in range(size)]
        values = [(None,) * (len(names)-1)] * size
        capture(kind,names[1:],values,0,size*(len(names)-1),labels)
        rows = [(first+i,)+values[i] for i in range(size)]
    else:
        capture(kind, names, rows, 0, len(rows) * len(names))
    return edit(session, kind, meta, rows, temporary=temporary)


def info(kind, meta, names, rows):
    if kind == "REG":
        notes = ["Intercepto " + ("si" if meta[1] else "no")]
        for i in range(len(meta[2])):
            source, op, arg = meta[2][i]
            notes.append("Diseno %d: X%d %s %s" % (i + 1, source, op, "" if arg is None else V.fmt(arg)))
        if meta[2]:
            derived = D.reg_columns(rows, meta[2])
            for i in range(len(rows)):
                notes.append("Fila %d: %s" % (i + 1, " ".join(V.fmt(col[i]) for col in derived)))
        V.view(notes)
    elif kind == "SER":
        V.view(("Periodo %s" % meta[1], "Fase paso 0: %s" % meta[2],
                "Origen %s" % V.fmt(meta[3]), "Unidad " + meta[4]))
    else:
        V.view(("Campos", " ".join(names), "Codigos enteros >=1"))


def replace_column(kind, names, rows, col):
    draft = [(row[col],) for row in rows]
    capture(kind, (names[col],), draft, 0, len(draft))
    for i in range(len(rows)):
        row = list(rows[i])
        row[col] = draft[i][0]
        rows[i] = tuple(row)


def edit(session, kind, meta, rows, original=None, temporary=False):
    while True:
        names = D.columns(kind, meta)
        width = len(names)
        action = V.menu("BORRADOR " + kind, ("1 Ver / editar", "2 Insertar / borrar",
                        "3 Alinear / config", "4 Revisar / usar" if temporary else "4 Revisar / guardar", "0 Volver"))
        if action in ("0", "X", "x"):
            if V.confirm("Descartar borrador?"):
                return None
        elif action == "1":
            action = V.menu("DATOS", ("1 Ver filas", "2 Celda", "3 Fila", "4 Columna", "0 Volver"))
            if action == "1":
                rows_view(names, rows)
            elif action in ("2", "3"):
                row = V.bounded("Fila 1..%d" % len(rows), 1, len(rows)) - 1
                first = row * width
                if action == "2":
                    first += choose_field(names)
                capture(kind, names, rows, first, first + (1 if action == "2" else width))
            elif action == "4":
                replace_column(kind, names, rows, choose_field(names))
        elif action == "2":
            action = V.menu("FILAS", ("1 Insertar", "2 Borrar", "0 Volver"))
            if action == "1":
                if len(rows) == D.MAX_ROWS:
                    print("Maximo 40 filas")
                    continue
                row = V.bounded("Posicion nueva fila", 1, len(rows) + 1) - 1
                rows.insert(row, (None,) * width)
                capture(kind, names, rows, row * width, (row + 1) * width)
            elif action == "2":
                if len(rows) == 1:
                    print("Debe quedar una fila")
                    continue
                row = V.bounded("Fila a borrar", 1, len(rows)) - 1
                if V.confirm("Borrar fila %d?" % (row + 1)):
                    del rows[row]
        elif action == "3":
            action = V.menu("EDICION", ("1 Mover valor", "2 Configurar", "3 Ver metadatos", "0 Volver"))
            if action == "1":
                col = choose_field(names)
                if names[col] != "Y" and not names[col].startswith("X"):
                    print("Edita esa clave directo")
                    continue
                source = V.bounded("Fila fuente", 1, len(rows)) - 1
                target = V.bounded("Fila destino", 1, len(rows)) - 1
                if V.confirm("Mover solo " + names[col] + "?"):
                    shift(rows, col, source, target)
                    rows_view(names, rows)
            elif action == "2" and kind != "EXP":
                meta = metadata(kind, meta)
            elif action == "2":
                print("Campos fijos del EXP")
            elif action == "3":
                try:
                    info(kind, meta, names, rows)
                except (ValueError, OverflowError) as error:
                    print(error)
        elif action == "4":
            try:
                checked_meta, checked_rows = D.validated(kind, meta, rows)
            except (ValueError, OverflowError) as error:
                print(error)
                continue
            rows_view(names, checked_rows)
            if V.confirm("Confirmar conjunto?"):
                if temporary:
                    return session.draft(kind,checked_meta,checked_rows)
                stored = session.commit(kind, checked_meta, checked_rows, original[0] if original else None)
                if original is not None and stored is not original:
                    print("Resultados invalidados")
                print(D.tag(stored))
                return stored


def choose_field(names):
    for i in range(len(names)):
        print("%d %s" % (i + 1, names[i]))
    return V.bounded("Numero de columna", 1, len(names)) - 1
