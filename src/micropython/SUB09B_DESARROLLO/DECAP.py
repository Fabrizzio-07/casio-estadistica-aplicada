# Structured capture uses the shared editable EXP format.
import FVIEW as V
import FDATA as D
import FEDIT


def layout(design, a, b=1, r=1, by_block=False, counts=None, treatments=None):
    if design==0:
        sizes = counts if counts is not None else [r]*a
        return ("Trat","Rep"), [(i+1,j+1) for i in range(a) for j in range(sizes[i])]
    if design==1:
        keys = ([(i+1,j+1) for j in range(b) for i in range(a)] if by_block
                else [(i+1,j+1) for i in range(a) for j in range(b)])
        return ("Trat","Bloque"),keys
    if design==2:
        return ("A","B","Rep"),[(i+1,j+1,k+1) for i in range(a) for j in range(b) for k in range(r)]
    if treatments is None or len(treatments)!=a*a:
        raise ValueError("Completa matriz de tratamientos")
    ref = set(range(1,a+1))
    for i in range(a):
        if set(treatments[i*a:(i+1)*a])!=ref or set(treatments[i::a])!=ref:
            raise ValueError("Repite tratamiento en fila/col")
    return ("Trat","Fila","Col"),[(treatments[i],i//a+1,i%a+1) for i in range(a*a)]


def take(session, design):
    temporary = getattr(session,"draft",None) is not None
    if not temporary and len(session.sets)>=D.MAX_SETS:
        raise ValueError("Maximo 6 conjuntos")
    if design==0:
        k = V.bounded("Tratamientos",2,20)
        if V.bounded("1 Iguales 2 Distintos",1,2,1)==1:
            fields, keys = layout(design,k,r=V.bounded("Replicas n",1,D.MAX_ROWS//k))
        else:
            sizes = []
            for i in range(k):
                sizes.append(V.bounded("n de Trat %d" % (i+1),1,D.MAX_ROWS-sum(sizes)-(k-i-1)))
            fields, keys = layout(design,k,counts=sizes)
    elif design==1:
        a = V.bounded("Tratamientos",2,20)
        b = V.bounded("Bloques",2,D.MAX_ROWS//a)
        order = V.bounded("1 Por trat 2 Bloque",1,2,1)
        fields, keys = layout(design,a,b,by_block=order==2)
    elif design==2:
        a = V.bounded("Niveles A",2,10)
        b = V.bounded("Niveles B",2,D.MAX_ROWS//(2*a))
        r = V.bounded("Replicas por celda",2,D.MAX_ROWS//(a*b))
        fields, keys = layout(design,a,b,r)
    else:
        size = V.bounded("Orden del cuadrado",3,6)
        labels = ["F%d C%d" % (i//size+1,i%size+1) for i in range(size*size)]
        while True:
            matrix = [(None,)]*len(labels)
            FEDIT.capture("EXP",("Trat",),matrix,0,len(matrix),labels)
            try:
                fields, keys = layout(design,size,treatments=[row[0] for row in matrix])
                break
            except ValueError as exc:
                print(exc)
                if not V.confirm("Rehacer matriz?"):
                    return None
    labels = [" ".join("%s%d"%(label,val) for label,val in zip(fields,key)) for key in keys]
    values = [(None,)]*len(keys)
    print("b atras c consulta")
    FEDIT.capture("EXP",("Y",),values,0,len(values),labels)
    raw = [value+key for value,key in zip(values,keys)]
    if V.confirm("Conoces orden real?"):
        order = [(None,)]*len(keys)
        FEDIT.capture("EXP",("Orden",),order,0,len(order),labels)
        fields += ("Orden",)
        raw = [row+pos for row,pos in zip(raw,order)]
    return FEDIT.edit(session,"EXP",fields,raw,temporary=temporary)


def summary():
    from DECAL import factorial_summary
    a = V.bounded("Niveles A",2,10)
    b = V.bounded("Niveles B",2,10)
    r = V.bounded("Replicas por celda",2,40)
    if a*b>D.MAX_ROWS:
        raise ValueError("Maximo 40 medias")
    labels = ["A%d B%d" % (i+1,j+1) for i in range(a) for j in range(b)]
    means = [(None,)]*len(labels)
    FEDIT.capture("EXP",("Y",),means,0,len(means),labels)
    mode = V.bounded("1 SSE 2 MSE 3 SST\n4 CM y F publicados",1,4)
    source = ("SSE","MSE","SST","CM/F")[mode-1]
    value = V.number("CM publicado" if mode==4 else source)
    f = V.number("F de ese CM") if mode==4 else None
    return factorial_summary(a,b,r,[y[0] for y in means],source,value,f)
