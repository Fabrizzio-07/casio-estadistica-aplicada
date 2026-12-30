# Listas L1..L15, longitud 1..50. Compatible con API del proyecto.
# Solo RAM: los datos existen mientras MENU.py este ejecutandose.
MAX_SETS=15
MAX_N=50
SETS=[]
ACTIVE=-1
REV=0

def valid_name(name):
    if type(name)!=str:return False
    if len(name)<2 or len(name)>3 or name[0]!='L':return False
    try:
        k=int(name[1:])
        return 1<=k<=MAX_SETS and str(k)==name[1:]
    except ValueError:return False

def finite(x):
    try:
        f=float(x)
        return f==f and abs(f)<=1e100
    except (TypeError,ValueError,OverflowError):return False

def check_values(v):
    if len(v)<1 or len(v)>MAX_N:raise ValueError('n debe ser 1..50')
    out=[]
    for x in v:
        if not finite(x):raise ValueError('Dato no finito')
        out.append(float(x))
    return out

def names():
    return [s[0] for s in SETS]

def index_of_slot(slot):
    if slot<1 or slot>MAX_SETS:return -1
    name='L'+str(slot)
    for i in range(len(SETS)):
        if SETS[i][0]==name:return i
    return -1

def list_by_slot(slot):
    i=index_of_slot(slot)
    return None if i<0 else SETS[i][1][:]

def _changed():
    global REV
    REV+=1
    return REV

def add(name,values):
    global ACTIVE
    if not valid_name(name):raise ValueError('Usar L1..L15')
    if name in names():raise ValueError('Lista ya existe')
    if len(SETS)>=MAX_SETS:raise ValueError('Max 15 listas')
    v=check_values(values)
    pos=0
    while pos<len(SETS) and int(SETS[pos][0][1:])<int(name[1:]):pos+=1
    SETS.insert(pos,[name,v]);ACTIVE=pos
    _changed()
    return ACTIVE

def select(index):
    global ACTIVE
    if index<0 or index>=len(SETS):raise ValueError('Indice invalido')
    ACTIVE=index
    return current()

def current():
    if ACTIVE<0 or ACTIVE>=len(SETS):return None
    return SETS[ACTIVE][0],SETS[ACTIVE][1][:]

def replace(index,v):
    if index<0 or index>=len(SETS):raise ValueError('Indice invalido')
    SETS[index][1]=check_values(v)
    _changed()

def remove(index):
    global ACTIVE
    if index<0 or index>=len(SETS):raise ValueError('Indice invalido')
    del SETS[index]
    if not SETS:ACTIVE=-1
    elif ACTIVE>=len(SETS):ACTIVE=len(SETS)-1
    _changed()

def reset():
    global ACTIVE
    del SETS[:]
    ACTIVE=-1
    _changed()

