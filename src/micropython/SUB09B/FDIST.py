import FVIEW as V

NAMES = ("Normal","t de Student","F de Fisher","Chi cuadrado")


def parameters(kind):
    if kind==1:
        mean = V.number("Media (EXE=0)",default=0.)
        sigma = V.number("Sigma (EXE=1)",default=1.)
        if sigma<=0:
            raise ValueError("Sigma > 0")
        return mean,sigma
    first = V.bounded("gl numerador" if kind==3 else "gl",1,1000000)
    return (first,V.bounded("gl denominador",1,1000000)) if kind==3 else (first,)


def probability(kind,args,tail,x):
    import SUBDIST as D
    law = ("Normal","t","F","Chi2")[kind-1]
    if tail==3 and kind>2:
        raise ValueError("Bilateral |X| usa simetria")
    if kind==1:
        mean,scale = args
        if scale<=0:
            raise ValueError("Sigma > 0")
        x,args = (x-mean)/scale,()
    if tail==3:
        return 2*D.sf(law,abs(x),args)
    return (D.cdf if tail==1 else D.sf)(law,x,args)


def quantile(kind,args,tail,p):
    import SUBDIST as D
    law = ("Normal","t","F","Chi2")[kind-1]
    if tail==3 and kind>2:
        raise ValueError("Bilateral solo Normal/t")
    mean,scale = (0.,1.)
    if kind==1:
        mean,scale = args
        if scale<=0:
            raise ValueError("Sigma > 0")
        args = ()
    if tail==3:
        q = D.quantile(law,p/2,args)
        return mean+scale*q,mean-scale*q
    q = D.quantile(law,p,args,tail==2)
    return (mean+scale*q,)


def show():
    while True:
        item = V.menu("DISTRIBUCIONES",("1 Normal 2 t", "3 F 4 Chi cuadrado", "0 Volver")).lower()
        if item in ("0","x"):
            return
        if item not in ("1","2","3","4"):
            continue
        kind = int(item)
        try:
            a = None
            while True:
                key = V.menu(NAMES[kind-1],("1 Probabilidad 2 Cuantil", "3 Teoria", "0 Volver")).lower()
                if key in ("0","x"):
                    break
                if key=="3":
                    V.report(NAMES[kind-1],("Izq: P(X<=c)","Der: P(X>=c)","Cuantil: prob conocida",
                          "Normal/t bilateral: P(|X-centro|>=d)","F y Chi2: colas simples"))
                elif key in ("1","2"):
                    if a is None:
                        a = parameters(kind)
                    side = V.bounded("1 Izq 2 Der"+(" 3 Bilat" if kind<=2 else ""),1,3 if kind<=2 else 2,2)
                    convention = ("P(X<=c)","P(X>=c)","Dos colas")[side-1]
                    if key=="1":
                        x = V.number("Corte c observado")
                        p = probability(kind,a,side,x)
                        line = "Prob "+V.fmt(p) if p or (kind>2 and side==1 and x<=0) else "Prob bajo resol."
                        V.report(NAMES[kind-1], (convention,"c "+V.fmt(x),line))
                    else:
                        p = V.number("Prob de la cola")
                        cuts = quantile(kind,a,side,p)
                        V.report(NAMES[kind-1], (convention,"Prob "+V.fmt(p))+
                                 tuple("Corte "+V.fmt(value) for value in cuts))
        except V.Cancel:
            print("Operacion cancelada")
        except (ValueError,OverflowError,ZeroDivisionError) as error:
            print(error)
