# Optional literal-only examples. A missing file never affects startup.
import FDATA as D
import FVIEW as V


def load(session):
    try:
        import FDATOS
    except ImportError:
        print("FDATOS.py no disponible")
        return
    except (SyntaxError, ValueError, NameError, TypeError) as error:
        print("FDATOS: " + str(error))
        return
    if getattr(FDATOS, "VERSION", None) != 1:
        print("FDATOS: VERSION debe ser 1")
        return
    label = getattr(FDATOS, "EJEMPLO", None)
    if type(label) == str and label:
        V.view(("FDATOS", label))
    kind = V.menu("IMPORTAR FDATOS", ("1 REG", "2 SER", "3 EXP", "0 Volver"))
    kind = {"1": "REG", "2": "SER", "3": "EXP"}.get(kind)
    if kind is None:
        return
    raw = getattr(FDATOS, kind, None)
    if type(raw) not in (list, tuple) or len(raw) != 2:
        print(kind + ": falta (meta,filas)")
        return
    try:
        meta, rows = D.validated(kind, raw[0], raw[1])
        labels = D.experiment_labels(meta, getattr(FDATOS, "ETIQUETAS", {})) if kind == "EXP" else {}
        import FEDIT
        FEDIT.rows_view(D.columns(kind, meta), rows)
        if V.confirm("Copiar a RAM?"):
            copied = tuple(tuple(value for value in row) for row in rows)
            data = session.commit(kind, meta, copied)
            if labels:
                session.labels[data[0]] = labels
            print(D.tag(data))
    except (ValueError, OverflowError) as error:
        print("FDATOS: " + str(error))
