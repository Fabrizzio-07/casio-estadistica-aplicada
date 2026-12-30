"""Detailed temporal coding and moving-window substitutions."""
def windows(data,simple,num):
    yield "MM_i=sum(Y_i..Y_(i+p-1))/p"
    yield "MMC: p impar MM central; p par promedio de dos MM vecinas"
    for i in range(len(simple)):
        window=[data.y(i+j) for j in range(data.p)]
        yield "Ventana %d..%d: %s / %d = %s"%(data.first+i,data.first+i+data.p-1,
              "+".join(num(v) for v in window),data.p,num(simple[i]))

def coding(data,fit):
    from TSOUT import coding as original
    yield "Tabla de codificacion temporal desde Tendencia"
    for block in original(data,fit):
        for line in block:
            yield line
