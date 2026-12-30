# Operaciones discretas generales por tabla P(X=x,Y=y).
import VECDISC

def cdf(rows,x,y):
    a=VECDISC.joint(rows)
    return sum(p for (u,v),p in a['joint'].items() if u<=x and v<=y)

def event(rows,a,b,rel=1):
    # rel:1 X+Y<=a, 2 X>=a,Y<=b, 3 X<=a,Y<=b, 4 X+Y>=a
    p=0.0;terms=[]
    for x,y,pr in rows:
        ok=(rel==1 and x+y<=a) or (rel==2 and x>=a and y<=b) or (rel==3 and x<=a and y<=b) or (rel==4 and x+y>=a)
        if ok:p+=pr;terms.append((x,y,pr))
    return {'p':p,'terms':terms,'nterms':len(terms)}

def cond_x_given_y(rows,y):
    a=VECDISC.joint(rows)
    p=a['py'].get(y,0)
    if p<=0:raise ValueError('Marginal Y=0')
    return {x:v/p for (x,yy),v in a['joint'].items() if yy==y}

def conditional_event(rows,x0,y0,relation):
    # P(Y<=y0 | X=x0) if relation==1, otherwise P(X<=x0 | Y=y0).
    a=VECDISC.joint(rows)
    if relation==1:
        den=a['px'].get(x0,0)
        num=sum(p for (x,y),p in a['joint'].items() if x==x0 and y<=y0)
    else:
        den=a['py'].get(y0,0)
        num=sum(p for (x,y),p in a['joint'].items() if y==y0 and x<=x0)
    if den<=0:raise ValueError('P condicion cero')
    return {'numerador':num,'denominador':den,'p':num/den}
