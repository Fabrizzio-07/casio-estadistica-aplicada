# Shared session with transactional publication of inference sources.
import FDATA as D


def reference(data, fields=()):
    return data[0], data[1], fields


def source(session, ref):
    if ref[0] is None:
        return ref[1]
    data = session.sets.get(ref[0])
    if data is None or data[1] != ref[1]:
        raise ValueError("Origen modificado")
    return data


def check(session, record):
    return tuple((source(session, ref), ref[2]) for ref in record[2])


def save(session, record, name, include_data=False):
    import FBOOK
    inputs = check(session, record)
    FBOOK.check_space(session, name)
    if not include_data:
        refs = tuple(ref for ref in record[2] if ref[0] is not None)
        primary = source(session, refs[0]) if refs else None
        return FBOOK.put(session, "Inferencia", primary, (), record[:2]+(refs,), name,
                         tuple(ref[:2] for ref in refs))
    before = session.sets, session.next_id, session.sub_last
    try:
        saved = session.publish(inputs, record[0], record[1])
        return save(session, saved, name)
    except (ValueError, MemoryError):
        session.sets, session.next_id, session.sub_last = before
        raise


def offer(session, record):
    import FVIEW as V
    from SUBCAP import text
    options=("1 Guardar resultado",)
    if any(ref[0] is None for ref in record[2]):
        options+=("2 Guardar datos y resultado",)
    key = V.menu("GUARDADO VOLUNTARIO", options+("0 Continuar sin guardar",))
    if key=="1" or key=="2" and len(options)==2:
        name = text("Nombre opcional",size=18)
        print("Guardado #%d" % save(session,record,name,key=="2"))


def open_result(session, record):
    request=record[0]
    if request.get("target")=="np":
        from SUBNREP import view
    elif request.get("target")=="d03":
        from SUBDREP import view
    elif request.get("type") in ("power","margin","pearson","finite"):
        from SUB1BREP import view
    else:
        from SUBUI import view
    view(session,record)


class Session(D.Session):
    def __init__(self):
        D.Session.__init__(self)
        self.sub_last = None
        self.next_temp = -1

    def draft(self, kind, meta, rows):
        number = self.next_temp
        self.next_temp -= 1
        return number, 0, kind, meta, rows

    def result(self, proc, data):
        if data[0] >= 0:
            return D.Session.result(self,proc,data)
        return self.results.get((proc,data[0],data[1]))

    def remember(self, proc, data, result):
        if data[0] >= 0:
            D.Session.remember(self,proc,data,result)
            return
        key=(proc,data[0],data[1])
        if key not in self.results and len(self.results)>=D.MAX_RESULTS:
            del self.results[list(self.results)[0]]
        self.results[key]=result

    def calculate(self, inputs, request, result):
        refs = []
        for data, fields in inputs:
            if data[0] is None or data[0]<0:
                refs.append((None, data if data[0] is None else (None,0)+data[2:], fields))
            elif self.sets.get(data[0]) is data:
                refs.append(reference(data,fields))
            else:
                raise ValueError("Origen modificado: vuelve a seleccionarlo")
        self.sub_last = (request,result,tuple(refs))
        return self.sub_last

    def publish(self, inputs, request, result, temporary=False):
        if temporary:
            for data, fields in inputs:
                if data[0] is not None:
                    raise ValueError("Origen RAM: requiere referencia persistente")
            record = (request, result, ())
            self.sub_last = record
            return record
        sets = self.sets.copy()
        number = self.next_id
        refs = []
        for data, fields in inputs:
            if data[0] is None:
                if len(sets) >= D.MAX_SETS:
                    raise ValueError("RAM llena: maximo 6 conjuntos; borra uno o usa calculo temporal")
                data = (number, 1) + data[2:]
                sets[number] = data
                number += 1
            elif sets.get(data[0]) is not data:
                raise ValueError("Origen modificado")
            refs.append(reference(data, fields))
        record = (request, result, tuple(refs))
        self.sets = sets
        self.next_id = number
        self.sub_last = record
        return record

    def replace(self, old, new):
        if self.sets.get(old[0]) is not old or old[2:] == new[2:]:
            return
        if old[2] != "INF" or new[2] != "INF" or old[3][0] != new[3][0]:
            raise ValueError("Tipo de conjunto fijo")
        self.commit("INF", new[3], new[4], old[0])

    def invalidate(self, dataset_id):
        D.Session.invalidate(self, dataset_id)
        for key in list(self.books):
            item = self.books[key]
            if item[0] == "Inferencia" and any(ref[0] == dataset_id for ref in item[5]):
                del self.books[key]
        if self.sub_last and any(ref[0] == dataset_id for ref in self.sub_last[2]):
            self.sub_last = None


def prune_temporary(session,data_sources):
    active = {data[0] for data in data_sources if data is not None and data[0]<0}
    for mapping in (session.time_meta, session.labels, session.reg_specs):
        for number in tuple(mapping):
            if number<0 and number not in active:
                del mapping[number]
    for result in tuple(session.results):
        if result[1]<0 and result[1] not in active:
            del session.results[result]
