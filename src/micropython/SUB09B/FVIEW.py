# Common input and report viewer for the FX-CG50 shell.
WIDTH = 21
PAGE = 5
_context = ""
_help_open = False


class Cancel(Exception):
    pass


class Finish(Exception):
    pass


def ask(prompt, detail=None):
    global _help_open, _context
    while True:
        try:
            raw = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            raise Finish()
        if raw.lower() in ("h", "?") and not _help_open:
            _help_open = True
            previous = _context
            try:
                from HELP09 import field
                lines = detail() if type(detail) is type(ask) else field(previous or prompt,detail)
                report("AYUDA", lines)
            finally:
                _context = previous
                _help_open = False
            continue
        return raw


def menu(title, labels):
    global _context
    _context = title
    rows = []
    from HELP09 import entries,option,visible
    for label in labels:
        rows.extend(pages(label.split("\n")))
    def selection_help(key):
        if key.lower().startswith("h") and key[1:].isdigit():
            for label in labels:
                for number,name in entries(label):
                    if number==key[1:]:
                        report("AYUDA",option(name,title))
                        return True
            report("AYUDA",("Ese numero no figura en este menu.","Pulsa 0 y revisa las opciones con a/f."))
            return True
        return False
    if len(rows)<=6:
        print(title[:WIDTH])
        for line in rows:
            print(line)
        while True:
            key = ask("Opcion: ",lambda:visible(title,labels,0,pages,6))
            if selection_help(key):
                _context = title
                continue
            return key
    page = 0
    total = (len(rows)+PAGE-1)//PAGE
    while True:
        heading(title,page,total)
        for line in rows[page*PAGE:(page+1)*PAGE]:
            print(line)
        key = ask("a/f u Opcion: ",lambda:visible(title,labels,page,pages,PAGE))
        if key.lower()=="a":
            page = max(0,page-1)
        elif key.lower()=="f":
            page = min(total-1,page+1)
        elif selection_help(key):
            _context = title
        else:
            return key


def number(label, kind="float", default=None):
    global _context
    while True:
        _context = label
        print(label)
        raw = ask("x cancela: ")
        if raw.upper() == "X":
            raise Cancel()
        if not raw and default is not None:
            return default
        try:
            return value(raw, kind)
        except (ValueError, OverflowError):
            print("Valor invalido")


def value(raw, kind):
    from STORE import finite
    value = int(raw) if kind == "int" else float(raw)
    if not finite(value):
        raise ValueError("Dato no finito")
    return value


def bounded(label, low, high, default=None):
    while True:
        value = number(label, "int", default)
        if low <= value <= high:
            return value
        print("Rango %s..%s" % (low, high))


def confirm(text):
    return menu(text, ("1 Si", "0 No")) == "1"


def alpha(current=.05,label="Alfa",multiplicity=1):
    global _context
    while True:
        _context = label
        raw = ask("%s [%s]: " % (label,fmt(current))).lower()
        if raw == "x":
            raise Cancel()
        try:
            a = value(raw,"float") if raw else current
            if 0 < a < 1 and 0 < 1-a < 1 and 1-a/(2*multiplicity) < 1:
                return a
        except (ValueError,OverflowError):
            pass
        print("Alfa fuera de precision")


def checked_alpha(current, checked, key, force=False, label="Alfa", multiplicity=1):
    if not force and key in checked and 1-current/(2*multiplicity)<1:
        return current
    current = alpha(current,label,multiplicity)
    checked.add(key)
    return current


def fmt(value):
    return "%.7g" % value if type(value) == float else str(value)


def wrap_at(line):
    cut = line.rfind(" ",0,WIDTH+1)
    # Keep a complete scientific number or bracket endpoint when wrapping.
    for i in range(WIDTH-1,max(cut,0)-1,-1):
        ch = line[i]
        signed = ch in "+-" and line[i+1] in "0123456789." and (i==0 or line[i-1] in "Ee (=[,")
        if ch in ",;=/" or ch in "+-" and not signed and i>0 and line[i-1] not in "Ee":
            return i+1
    return cut if cut>0 else WIDTH


def pages(lines):
    display = []
    for line in lines:
        line = str(line)
        while len(line) > WIDTH:
            cut = wrap_at(line)
            display.append(line[:cut])
            line = line[cut:].lstrip()
        display.append(line)
    return display


def view(lines):
    global _context
    _context = "Resultado"
    display = pages(lines)
    total = max(1, (len(display) + PAGE - 1) // PAGE)
    page = 0
    while True:
        print("Pagina %d/%d" % (page + 1, total))
        for line in display[page * PAGE:(page + 1) * PAGE]:
            print(line)
        _context = display[page*PAGE] if display else "Resultado"
        key = ask("").lower()
        if key == "0":
            return
        if key in ("a", "7") and page > 0:
            page -= 1
        if key in ("f", "9") and page + 1 < total:
            page += 1


def report(title, blocks, jumps=False, store=None):
    global _context
    _context = title
    packed = [[]]
    sections = {}
    for item in blocks:
        if jumps and type(item)==int:
            if packed[-1]:
                packed.append([])
            sections[str(item)] = len(packed)-1
            continue
        lines = pages(item if type(item) in (list,tuple) else (item,))
        if len(lines) <= PAGE and len(packed[-1])+len(lines)>PAGE:
            packed.append([])
        for line in lines:
            if len(packed[-1])>=PAGE:
                packed.append([])
            packed[-1].append(line)
    page = 0
    while True:
        _context = title
        heading(title,page,len(packed))
        for line in packed[page]:
            print(line)
        from HELP09 import result_help
        key = ask("g guardar: " if store is not None else "",
                  lambda:result_help(title,packed[page])).lower()
        if key in ("0","x"):
            return
        if key=="g" and store is not None:
            try:
                store(packed)
            except (Cancel,ValueError,MemoryError) as error:
                print(str(error) or "Guardado cancelado; puedes seguir consultando")
        if key in sections:
            page = sections[key]
        if key in ("a","7") and page>0:
            page -= 1
        if key in ("f","9") and page+1<len(packed):
            page += 1


def heading(title,page,total):
    counter = "%d/%d" % (page+1,total)
    print(title[:WIDTH-len(counter)-1]+" "+counter)
