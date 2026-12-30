# ASCII 22 char por linea, max 6 lineas antes de input.
def ask(lines,prompt='Opcion: '):
    if len(lines)>6:raise ValueError('Pantalla >6')
    for x in lines:print(str(x)[:22])
    import FVIEW as V
    V._context = " ".join(str(x) for x in lines)
    try:return V.ask(prompt)
    except V.Finish:return 'X'

def notice(lines,cancel_x=False):
    if not lines:lines=['(vacio)']
    expanded=[]
    for item in lines:
        txt=str(item)
        while len(txt)>22:
            idx=txt.rfind(' ',0,23)
            if idx<=0:idx=22
            expanded.append(txt[:idx])
            txt=txt[idx:].lstrip()
        expanded.append(txt)
    lines=expanded
    i=0
    import STORE
    initial=STORE.REV
    while True:
        more=i+4<len(lines)
        page=lines[i:i+4]
        import DATOS
        nav='8 Ya en listas' if DATOS.MANAGING else '8 Listas / 0 Fin'
        act=ask(page+['9 Sig' if more else '9 Inicio',nav])
        if act in ('0','X','x',''):
            return 'CANCEL' if cancel_x and act.upper()=='X' else None
        if act=='8':
            if DATOS.MANAGING:
                continue
            DATOS.manage()
            if STORE.REV!=initial:
                ask(['Lista modificada','Reejecute la prueba'],'0 Fin: ')
                return 'EDIT'
        if act=='9':
            if more:i+=4
            else:i=0

def number(lines,kind='float'):
    while True:
        raw=ask(lines,'Valor (X cancela): ')
        if raw.upper()=='X' or raw=='':return None
        try:
            v=int(raw) if kind=='int' else float(raw)
            if kind=='int' and str(v)!=raw and str(v)!=raw.lstrip('+'):raise ValueError('int')
            if kind=='float' and (v!=v or abs(v)>1e100):raise ValueError('finito')
            return v
        except (ValueError,OverflowError):notice(['Valor incorrecto'])

def show(title,pairs):
    out=[title]
    for k,val in pairs:
        if type(val)==float:val='%.8g'%val
        out.append(str(k)+': '+str(val))
    return notice(out)

def choice(title,labels):
    # 4 opciones max. 8 abre listas sin perder menu.
    if len(labels)>4:raise ValueError('Mas de 4 items')
    while True:
        lines=[title]
        for i in range(len(labels)):lines.append(str(i+1)+' '+labels[i])
        lines.append('0 volver')
        raw=ask(lines)
        if raw in ('0','X','x',''):return 0
        if raw=='8':
            import DATOS
            if not DATOS.MANAGING:
                DATOS.manage()
            continue
        try:
            k=int(raw)
            if 1<=k<=len(labels):return k
        except ValueError:pass
        notice(['Opcion incorrecta'])

def safe(fn):
    try:fn()
    except (ValueError,ZeroDivisionError,OverflowError,TypeError) as err:
        notice(['ERROR: '+str(err)[:18],'Datos sin cambiar'])
    except MemoryError:
        notice(['Sin memoria RAM'])
