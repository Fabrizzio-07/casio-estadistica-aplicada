# FORMULARIO PC3: F23 F24; carpeta C=02_CASIO.
# B5: conjunto finito de puntos discretos y probabilidades conjuntas.
def joint(rows):
    if not rows:raise ValueError('Tabla vacia')
    if any(len(z)!=3 for z in rows):raise ValueError('Punto invalido')
    total=sum(z[2] for z in rows)
    if any(z[2]<0 for z in rows) or abs(total-1)>1e-8:
        raise ValueError('Probabilidades no suman 1')
    keys=[];d={}
    for x,y,p in rows:
        if (x,y) in d:raise ValueError('Punto duplicado')
        d[(x,y)]=p;keys.append((x,y))
    mx={};my={}
    ex=0.0;ey=0.0;exy=0.0
    for x,y in keys:
        p=d[(x,y)]
        mx[x]=mx.get(x,0)+p;my[y]=my.get(y,0)+p
        ex+=x*p;ey+=y*p;exy+=x*y*p
    vx=sum((x-ex)**2*mx[x] for x in mx)
    vy=sum((y-ey)**2*my[y] for y in my)
    cov=exy-ex*ey
    return {'px':mx,'py':my,'EX':ex,'EY':ey,'VarX':vx,'VarY':vy,'Cov':cov,'joint':d}


def cond_y_given_x(rows,x):
    a=joint(rows)
    p=a['px'].get(x,0)
    if p<=0:raise ValueError('Evento prob cero')
    return {y:prob/p for (xx,y),prob in a['joint'].items() if xx==x}


def independent(rows,tol=1e-9):
    a=joint(rows)
    for x in a['px']:
        for y in a['py']:
            if abs(a['joint'].get((x,y),0)-a['px'][x]*a['py'][y])>tol:return False
    return True
