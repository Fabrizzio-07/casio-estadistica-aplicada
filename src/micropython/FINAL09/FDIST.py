import FVIEW as V
import PROB as P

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
    if tail==3 and kind>2:
        raise ValueError("Bilateral |X| usa simetria")
    if kind<=2:
        if kind==1:
            mean,scale = args
            z = (x-mean)/scale
            cdf = P.normcdf
        else:
            z = x
            cdf = lambda t:P.t_cdf(t,args[0])
        if tail==1:
            return cdf(z)
        return 2*cdf(-abs(z)) if tail==3 else cdf(-z)
    if kind==3:
        if tail==2 and x>0:
            from NUM import betacdf
            a,b = args
            return betacdf(b/2,a/2,b/(b+a*x))
        p = P.f_cdf(x,*args)
    else:
        p = P.chi_cdf(x,*args)
    return 1-p if tail==2 else p


def quantile(kind,args,tail,p):
    if not (0<p<1 and 0<1-p<1):
        raise ValueError("Probabilidad fuera de precision")
    if tail==3 and kind>2:
        raise ValueError("Bilateral solo Normal/t")
    if kind<=2:
        mean,scale = args if kind==1 else (0.,1.)
        small = p/2 if tail==3 else p
        q = P.norminv(small) if kind==1 else P.t_inv(small,args[0])
        if tail==3:
            return mean+scale*q,mean-scale*q
        return (mean+scale*(q if tail==1 else -q),)
    cdf_p = p if tail==1 else 1-p
    return ((P.f_inv if kind==3 else P.chi_inv)(cdf_p,*args),)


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
