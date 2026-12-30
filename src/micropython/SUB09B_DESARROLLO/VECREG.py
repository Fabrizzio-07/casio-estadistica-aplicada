# FORMULARIO PC3: F23 F24; carpeta C=02_CASIO.
# Integracion numerica doble sobre soporte y eventos.
# Polinomio: f(x,y)=c0+c1*x+c2*y+c3*x*y+c4*x^2+c5*y^2.
# Dominio: x in [a,b], L(x)<=y<=U(x), L/U polinomio cuadratico.
# No interpreta algebra simbolica ni regiones arbitrarias.
import NUM

def polynomial(coeff):
    if len(coeff)!=6:raise ValueError('6 coeficientes')
    def f(x,y):
        return coeff[0]+coeff[1]*x+coeff[2]*y+coeff[3]*x*y+coeff[4]*x*x+coeff[5]*y*y
    return f

def polybound(c,x):return c[0]+c[1]*x+c[2]*x*x

def integral(pdf,ax,bx,lower,upper,steps=32,xmax=None,ymax=None):
    if bx<=ax or steps<4 or steps>150:raise ValueError('Limites / pasos')
    def inner(x):
        lo=polybound(lower,x);hi=polybound(upper,x)
        if xmax is not None and x>xmax:return 0
        if ymax is not None:hi=min(hi,ymax)
        if hi<=lo:return 0.0
        return NUM.integrate(lambda y:pdf(x,y),lo,hi,steps)
    return NUM.integrate(inner,ax,bx,steps)

def summary(coeff,ax,bx,lower,upper,steps=32):
    pdf=polynomial(coeff)
    # Comprobacion basica de no negatividad (no demostracion global).
    for i in range(13):
        xx=ax+(bx-ax)*i/12.0
        low=polybound(lower,xx);up=polybound(upper,xx)
        if up<low-1e-12:raise ValueError('Limites y invertidos')
        for j in range(5):
            yy=low+(up-low)*j/4.0
            if pdf(xx,yy)<-1e-8:raise ValueError('f<0 en malla')
    z=integral(pdf,ax,bx,lower,upper,steps)
    if abs(z-1)>0.02:raise ValueError('Integral f!=1')
    if z<=0:raise ValueError('Densidad invalida')
    ex=integral(lambda x,y:x*pdf(x,y),ax,bx,lower,upper,steps)
    ey=integral(lambda x,y:y*pdf(x,y),ax,bx,lower,upper,steps)
    ex2=integral(lambda x,y:x*x*pdf(x,y),ax,bx,lower,upper,steps)
    ey2=integral(lambda x,y:y*y*pdf(x,y),ax,bx,lower,upper,steps)
    exy=integral(lambda x,y:x*y*pdf(x,y),ax,bx,lower,upper,steps)
    return {'norm':z,'EX':ex,'EY':ey,'EX2':ex2,'EY2':ey2,
            'VarX':ex2-ex*ex,'VarY':ey2-ey*ey,'EXY':exy,'Cov':exy-ex*ey,
            'rho':(exy-ex*ey)/((ex2-ex*ex)*(ey2-ey*ey))**0.5 if ex2>ex*ex and ey2>ey*ey else None,
            'steps':steps,'metodo':'Simpson anidado'}

def cdf(coeff,ax,bx,lower,upper,x0,y0,steps=32):
    pdf=polynomial(coeff)
    if x0<=ax:return 0.0
    return integral(pdf,ax,min(x0,bx),lower,upper,steps,ymax=y0)

def conditional_y_cdf(coeff,x0,y0,lower,upper,steps=60):
    pdf=polynomial(coeff);lo=polybound(lower,x0);hi=polybound(upper,x0)
    if hi<=lo:raise ValueError('Fuera de soporte')
    den=NUM.integrate(lambda y:pdf(x0,y),lo,hi,steps)
    if den<=0:raise ValueError('Marginal cero')
    num=NUM.integrate(lambda y:pdf(x0,y),lo,min(hi,y0),steps) if y0>lo else 0.0
    return {'fX':den,'numerador':num,'Fy_x':num/den}

def event_xy_le(coeff,ax,bx,lower,upper,limit,steps=32):
    # P(X+Y<=limit). Interseccion de U(x) y limit-x.
    pdf=polynomial(coeff)
    def inner(x):
        lo=polybound(lower,x)
        hi=min(polybound(upper,x),limit-x)
        if hi<=lo:return 0.0
        return NUM.integrate(lambda y:pdf(x,y),lo,hi,steps)
    return NUM.integrate(inner,ax,bx,steps)
