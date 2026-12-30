# Gestion numerica L1..L15. El n se define antes de introducir elementos.
import STORE
import PANT

# Impide abrir la gestion de listas dentro de si misma.
MANAGING=False

def slot(prompt='Lista 1..15',existing=False):
    while True:
        n=PANT.number([prompt,'1..15; X cancela'],'int')
        if n is None:return None
        if n<1 or n>15:
            PANT.notice(['Solo L1..L15']);continue
        if existing and STORE.index_of_slot(n)<0:
            PANT.notice(['L'+str(n)+' vacia']);continue
        return n

def create():
    k=slot('Nueva L(1..15)')
    if k is None:return
    i=STORE.index_of_slot(k)
    if i>=0:
        c=PANT.choice('L'+str(k)+' ya existe',['Reemplazar','Cancelar'])
        if c!=1:return
    n=PANT.number(['L'+str(k),'Cantidad n=1..50'],'int')
    if n is None:return
    if n<1 or n>50:raise ValueError('n: 1..50')
    v=[]
    for j in range(n):
        x=PANT.number(['L'+str(k)+'  n='+str(n),'Dato '+str(j+1)+'/'+str(n)])
        if x is None:return
        v.append(x)
    if i<0:STORE.add('L'+str(k),v)
    else:STORE.replace(i,v);STORE.select(i)
    PANT.notice(['L'+str(k)+' n='+str(n),'SOLO RAM'])

def choose():
    k=slot('Seleccionar L1..L15',True)
    if k is None:return
    STORE.select(STORE.index_of_slot(k))
    PANT.notice(['Actual L'+str(k),'n='+str(len(STORE.current()[1]))])

def show():
    k=slot('Ver L1..L15',True)
    if k is None:return
    vals=STORE.list_by_slot(k)
    PANT.notice(['L'+str(k)+' n='+str(len(vals))]+[str(i+1)+': '+str(vals[i]) for i in range(len(vals))])

def edit():
    k=slot('Editar L1..L15',True)
    if k is None:return
    i=STORE.index_of_slot(k); vals=STORE.list_by_slot(k)
    idx=PANT.number(['L'+str(k)+' n='+str(len(vals)),'Indice 1..'+str(len(vals))],'int')
    if idx is None:return
    if idx<1 or idx>len(vals):raise ValueError('Indice invalido')
    x=PANT.number(['L'+str(k)+' dato '+str(idx),'Antes: %.8g'%vals[idx-1]])
    if x is None:return
    vals[idx-1]=x;STORE.replace(i,vals)
    PANT.notice(['Dato actualizado','SOLO RAM','Reejecuta prueba'])

def delete():
    k=slot('Borrar L1..L15',True)
    if k is None:return
    c=PANT.choice('Borrar L'+str(k)+'?',['SI borrar','NO'])
    if c==1:
        STORE.remove(STORE.index_of_slot(k))
        PANT.notice(['L'+str(k)+' borrada','SOLO RAM'])

def manage():
    global MANAGING
    if MANAGING:
        return
    MANAGING=True
    try:
        while True:
            c=PANT.choice('GESTION LISTAS',['Ver lista','Editar un dato','Crear / reemplazar','Mas opciones'])
            if c==0:return
            if c==1:show()
            elif c==2:edit()
            elif c==3:create()
            else:
                d=PANT.choice('LISTAS EXTRA',['Seleccionar','Eliminar','Estado RAM'])
                if d==1:choose()
                elif d==2:delete()
                elif d==3:status()
    finally:
        MANAGING=False

def status():
    n=len(STORE.SETS)
    total=0
    for s in STORE.SETS:total+=len(s[1])
    PANT.notice(['LISTAS EN RAM', 'Creadas: '+str(n)+'/15', 'Datos: '+str(total), 'No guarda al salir'])
