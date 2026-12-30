# Captura numerica y estado de datos de la sesion PC4.
import PANT
import STORE

LAST_VECTORS = {}
LAST_DATA = None


class Cancel(Exception):
    pass


def number(lines,kind='float'):
    value=PANT.number(lines,kind)
    if value is None:
        raise Cancel()
    return value


def integer(label,lo,hi):
    while True:
        n=number([label,'Entre '+str(lo)+' y '+str(hi)],'int')
        if lo<=n<=hi:
            return n
        PANT.notice(['Numero fuera de rango'])


def slots():
    available=[]
    for slot in range(1,STORE.MAX_SETS+1):
        data=STORE.list_by_slot(slot)
        if data is not None:
            available.append((slot,len(data)))
    return available


def select_slot(n=None):
    available=slots()
    if n is not None:
        available=[item for item in available if item[1]==n]
    if not available:
        PANT.notice(['Sin listas RAM','Longitud pedida: '+str(n)] if n else ['Sin listas RAM'])
        return None
    choices=dict(available)
    while True:
        action=PANT.notice(['RAM PYTHON; no STAT']+
                           [str(slot)+'  n='+str(size) for slot,size in available],True)
        if action=='CANCEL':
            raise Cancel()
        slot=integer('Numero de lista RAM',1,STORE.MAX_SETS)
        values=STORE.list_by_slot(slot)
        if slot in choices and values is not None and len(values)==choices[slot]:
            return values
        PANT.notice(['Ranura no disponible'])


def save_vector(values):
    free=[str(slot) for slot in range(1,STORE.MAX_SETS+1) if STORE.index_of_slot(slot)<0]
    action=PANT.notice(['Guardar SOLO en RAM','Libres: '+' '.join(free) if free else 'Todas ocupadas'],True)
    if action=='CANCEL':
        raise Cancel()
    slot=integer('Ranura RAM a guardar',1,STORE.MAX_SETS)
    index=STORE.index_of_slot(slot)
    if index>=0:
        if PANT.choice('Sobrescribir RAM '+str(slot)+'?',['Si reemplazar','Conservar'])!=1:
            return False
        STORE.replace(index,values)
    else:
        STORE.add('L'+str(slot),values)
    PANT.notice(['Guardada en RAM '+str(slot),'No es lista STAT'])
    return True


def read_vector(label,n=None,record=True,previous=None,lo=1,hi=STORE.MAX_N):
    if previous is None:
        previous=LAST_VECTORS.get(label)
    while True:
        source=PANT.choice(label,['Ingreso manual','Seleccionar lista RAM','Reusar ultimos datos'])
        if source==0:
            raise Cancel()
        if source==1:
            size=integer('Cantidad de datos n',lo,hi) if n is None else n
            values=[number([label,'Observacion '+str(i+1)+'/'+str(size)]) for i in range(size)]
            if record:
                action=PANT.choice('Captura completa',['Usar datos','Usar y guardar RAM'])
                if action==0 or (action==2 and not save_vector(values)):
                    raise Cancel()
        elif source==2:
            values=select_slot(n)
            if values is None:
                continue
        else:
            if previous is None:
                PANT.notice(['Sin captura previa',label])
                continue
            values=previous[:]
        if (n is not None and len(values)!=n) or not lo<=len(values)<=hi:
            PANT.notice(['Longitud incorrecta','Se esperaba n='+str(n)] if n else
                        ['Longitud fuera rango','Usa '+str(lo)+'..'+str(hi)])
            continue
        # Devuelve copias: ni una edicion ni un ajuste alteran la lista RAM.
        if record:
            LAST_VECTORS[label]=values[:]
        return values


def read_matrix(label,n,p):
    rows=[]
    for i in range(n):
        name=label+str(i+1)
        row=read_vector(name,p,False)
        rows.append(row)
    for i in range(len(rows)):
        LAST_VECTORS[label+str(i+1)]=rows[i][:]
    return rows


def column_name(j):
    return 'Y' if j==0 else 'X'+str(j)


def edit_dataset():
    global LAST_DATA
    while True:
        y,x=LAST_DATA
        action=PANT.choice('DATOS n='+str(len(y))+' X='+str(len(x)),
                           ['Ver por columna','Editar observacion','Guardar columna RAM'])
        if action==0:
            return
        try:
            j=integer('Columna 0=Y 1..k=X',0,len(x)) if x else 0
            label=column_name(j)
            column=y if j==0 else x[j-1]
            if action==1:
                PANT.notice([label+'  n='+str(len(y))]+
                            [str(i+1)+': %.8g'%column[i] for i in range(len(column))])
            elif action==2:
                i=integer('Observacion a editar',1,len(y))-1
                v=number([label+' dato '+str(i+1)+'/'+str(len(y)),
                          'Antes: %.8g'%column[i]])
                if v!=column[i]:
                    updated=column[:]
                    updated[i]=v
                    LAST_DATA=(updated,x) if j==0 else (y,x[:j-1]+[updated]+x[j:])
            else:
                save_vector(column)
        except Cancel:
            continue


def dataset(require_x=False,max_n=40,max_x=4):
    global LAST_DATA
    while True:
        ch=PANT.choice('DATOS DE REGRESION',['Nueva captura','Reusar ultimos datos','Ver editar o guardar'])
        if ch==0:
            raise Cancel()
        if ch==3:
            if LAST_DATA is not None:
                edit_dataset()
            else:
                PANT.notice(['Sin conjunto previo'])
            continue
        if ch==2:
            if LAST_DATA is None or (require_x and not LAST_DATA[1]):
                PANT.notice(['Faltan datos para X' if LAST_DATA else 'Sin conjunto previo'])
                continue
            if require_x and len(LAST_DATA[0])<=len(LAST_DATA[1])+1:
                PANT.notice(['Sin grados de libertad','Se necesita n > k+1'])
                continue
            return LAST_DATA
        n=integer('Numero observaciones',3 if require_x else 2,max_n)
        k=integer('Numero de regresores',int(require_x),min(max_x,n-1-int(require_x)))
        columns=[]
        for j in range(k+1):
            previous=None
            if LAST_DATA is not None:
                if j==0:
                    previous=LAST_DATA[0]
                elif len(LAST_DATA[1])>=j:
                    previous=LAST_DATA[1][j-1]
            columns.append(read_vector(column_name(j),n,False,previous))
        # Una captura parcial no reemplaza el conjunto anterior ni las listas RAM.
        LAST_DATA=(columns[0],columns[1:])
        return LAST_DATA
