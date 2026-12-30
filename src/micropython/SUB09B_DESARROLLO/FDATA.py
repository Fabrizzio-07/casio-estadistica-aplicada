# Data schemas and in-session state. Rows and specifications are immutable.
import math
from STORE import finite

MAX_ROWS = 40
MAX_SETS = 6
MAX_RESULTS = 6
EXP_FIELDS = ("Trat", "A", "B", "Bloque", "Rep", "Fila", "Col", "Orden")
UNITS = ("paso", "mes", "trimestre", "semestre", "anio")


def numeric(value):
    return type(value) in (int, float) and finite(value)


def integer(value):
    return numeric(value) and value == int(value)


def columns(kind, meta):
    if kind == "REG":
        if len(meta) != 3 or not integer(meta[0]) or not 0 <= meta[0] <= 7:
            raise ValueError("Cantidad de X: 0..7")
        return ("Y",) + tuple("X%d" % (j + 1) for j in range(int(meta[0])))
    if kind == "SER":
        if len(meta) != 5:
            raise ValueError("SER: X,p, fase, origen, unidad")
        k, period, phase, origin, unit = meta
        if (not integer(k) or not 0 <= k <= 4 or not integer(period)
                or not (2 <= period <= 12 or period==1 and unit=="anio") or not integer(phase)
                or not 1 <= phase <= period or (unit == "paso" and not numeric(origin))
                or unit not in UNITS):
            raise ValueError("Metadatos de serie")
        from TCAL import month_key
        month_key(origin, unit)
        return ("Paso", "Y") + tuple("X%d" % (j + 1) for j in range(int(k)))
    if kind != "EXP" or not meta:
        raise ValueError("Esquema invalido")
    if (any(field not in EXP_FIELDS for field in meta)
            or len(set(meta)) != len(meta)
            or ("Trat" not in meta and "A" not in meta)
            or ("B" in meta and "A" not in meta)
            or (("Fila" in meta) != ("Col" in meta))):
        raise ValueError("Campos de experimento")
    return ("Y",) + meta


def checked_cell(kind, field, value):
    if not numeric(value):
        raise ValueError("Dato no finito o vacio")
    if kind == "SER" and field == "Paso":
        if not integer(value):
            raise ValueError("Paso debe ser entero")
        return int(value)
    if kind == "EXP" and field != "Y":
        if not integer(value) or value < 1:
            raise ValueError("Codigo entero >=1")
        return int(value)
    return float(value)


def check_reg(meta):
    k, intercept, spec = meta
    if type(intercept) != bool or type(spec) not in (list, tuple) or len(spec) > 7:
        raise ValueError("Configuracion X/intercepto")
    if not intercept and not spec:
        raise ValueError("Sin intercepto: elige X")
    clean = []
    for item in spec:
        if type(item) not in (list, tuple) or len(item) != 3:
            raise ValueError("Receta X invalida")
        source, op, arg = item
        if not integer(source) or not 1 <= source <= k:
            raise ValueError("Columna fuente invalida")
        if op in ("x", "log", "exp"):
            if arg is not None:
                raise ValueError("Receta X sin argumento")
        elif op == "pot":
            if not integer(arg) or not 1 <= arg <= 6:
                raise ValueError("Potencia 1..6")
            arg = int(arg)
        elif op == "mul":
            if not integer(arg) or not 1 <= arg <= k:
                raise ValueError("Segunda X invalida")
            arg = int(arg)
        elif op != "dummy" or not numeric(arg):
            raise ValueError("Transformacion invalida")
        recipe = (int(source), op, arg)
        if recipe in clean:
            raise ValueError("Receta X duplicada")
        clean.append(recipe)
    return int(k), intercept, tuple(clean)


def reg_columns(rows, spec, offset=0):
    derived = []
    for source, op, arg in spec:
        values = []
        for row in rows:
            x = row[source + offset]
            if op == "pot":
                x = x ** arg
            elif op == "mul":
                x *= row[arg + offset]
            elif op == "log":
                x = math.log(x)
            elif op == "exp":
                x = math.exp(x)
            elif op == "dummy":
                x = float(x == arg)
            if not finite(x):
                raise ValueError("X derivada fuera rango")
            values.append(x)
        derived.append(values)
    return derived


def validated(kind, meta, rows):
    if type(meta) not in (tuple, list) or type(rows) not in (tuple, list):
        raise ValueError("Metadatos o filas invalidos")
    meta = tuple(meta)
    if kind == "SER" and len(meta) == 5 and type(meta[3]) == list:
        meta = meta[:3] + (tuple(meta[3]), meta[4])
    names = columns(kind, meta)
    if not 1 <= len(rows) <= MAX_ROWS:
        raise ValueError("Filas: 1..40")
    clean = []
    last_step = None
    order = []
    order_index = names.index("Orden") if "Orden" in names else None
    for row in rows:
        if type(row) not in (list, tuple) or len(row) != len(names):
            raise ValueError("Longitud de fila incorrecta")
        checked = tuple(checked_cell(kind, names[j], row[j]) for j in range(len(names)))
        if kind == "SER":
            if last_step is not None and checked[0] <= last_step:
                raise ValueError("Pasos deben crecer")
            last_step = checked[0]
        if order_index is not None:
            code = checked[order_index]
            if code in order:
                raise ValueError("Orden duplicado")
            order.append(code)
        same = type(row) == tuple and all(type(row[j]) == type(checked[j]) for j in range(len(row)))
        clean.append(row if same and checked == row else checked)
    if kind == "REG":
        meta = check_reg(meta)
        reg_columns(clean, meta[2])
    return meta, tuple(clean)


def experiment_labels(meta, labels):
    if type(labels) != dict:
        raise ValueError("ETIQUETAS debe ser dict")
    clean = {}
    for field, levels in labels.items():
        if field not in meta or field in ("Rep", "Orden") or type(levels) != dict:
            raise ValueError("Campo de etiqueta invalido")
        clean[field] = {}
        for code, label in levels.items():
            if not integer(code) or code < 1 or type(label) != str or not label.strip() or len(label) > 24:
                raise ValueError("Etiqueta: codigo y 1..24 caracteres")
            clean[field][code] = label.strip()
    return clean


class Session:
    def __init__(self):
        self.sets = {}
        self.results = {}
        self.time_meta = {}
        self.labels = {}
        self.reg_specs = {}
        self.derived = {}
        self.books = {}
        self.next_book = 1
        self.next_id = 1

    def store(self, kind, meta, rows, dataset_id=None):
        meta, rows = validated(kind, meta, rows)
        return self.commit(kind, meta, rows, dataset_id)

    def commit(self, kind, meta, rows, dataset_id=None):
        if dataset_id is None:
            if len(self.sets) >= MAX_SETS:
                raise ValueError("Maximo 6 conjuntos")
            dataset_id = self.next_id
            self.sets[dataset_id] = (dataset_id, 1, kind, meta, rows)
            self.next_id += 1
        else:
            previous = self.sets[dataset_id]
            if dataset_id in self.derived:
                raise ValueError("Agregado vinculado: duplica para editar")
            if kind != previous[2]:
                raise ValueError("Tipo de conjunto fijo")
            if previous[3:] != (meta, rows):
                self.sets[dataset_id] = (dataset_id, previous[1] + 1, kind, meta, rows)
                self.invalidate(dataset_id)
        return self.sets[dataset_id]

    def duplicate(self, dataset_id):
        original = self.sets[dataset_id]
        copied = self.commit(original[2], original[3], original[4])
        if dataset_id in self.labels:
            self.labels[copied[0]] = self.labels[dataset_id]
        return copied

    def invalidate(self, dataset_id):
        for item in list(self.derived):
            if item in self.derived and self.derived[item][0] == dataset_id:
                self.delete(item)
        for item in list(self.books):
            if self.books[item][2][0] == dataset_id:
                del self.books[item]
        for key in list(self.results):
            if key[1] == dataset_id:
                del self.results[key]
        self.time_meta.pop(dataset_id, None)
        self.reg_specs.pop(dataset_id, None)

    def delete(self, dataset_id):
        del self.sets[dataset_id]
        self.derived.pop(dataset_id,None)
        self.invalidate(dataset_id)
        self.labels.pop(dataset_id, None)

    def result(self, proc, data):
        if self.sets.get(data[0]) is not data:
            return None
        return self.results.get((proc, data[0], data[1]))

    def remember(self, proc, data, result):
        if self.sets.get(data[0]) is not data:
            raise ValueError("Revision de datos anterior")
        key = (proc, data[0], data[1])
        if key not in self.results and len(self.results) >= MAX_RESULTS:
            del self.results[list(self.results)[0]]
        self.results[key] = result


def tag(data):
    if data[0]<0:
        return "Temporal %s n=%s" % (data[2],len(data[4]))
    return "#%s r%s %s n=%s" % (data[0], data[1], data[2], len(data[4]))
