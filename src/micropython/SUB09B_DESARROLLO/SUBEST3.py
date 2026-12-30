"""Point estimation with explicit model, boundaries and method provenance."""
import math
import NUM
import SUBMLE3

def statistics(values):
    if not values or not all(NUM.finite(x) for x in values):raise ValueError("Datos finitos requeridos")
    n=len(values);base=values[0]
    mean=base+sum(x-base for x in values)/n
    m2=sum((x-mean)**2 for x in values)/n
    if not NUM.finite(m2):raise ValueError("Momentos fuera de rango")
    return {"n":n,"mean":mean,"m2":m2,"s2":m2*n/(n-1) if n>1 else None,
            "sum":sum(values),"min":min(values),"max":max(values)}

def estimate(name,values,known=()):
    from SUBDLAW import integer
    a=statistics(values);n=a["n"];m=a["mean"];v=a["m2"]
    answer={"family":name,"n":n,"stats":a,"mm":None,"mv":None,
            "unbiased":None,"equation":"","likelihood":"","loglik":"",
            "maximum":"","properties":(),"warning":""}
    def set_both(value,formula,loglik,maximum,properties=()):
        answer["mm"]=value;answer["mv"]=value
        answer["equation"]=formula;answer["loglik"]=loglik
        answer["maximum"]=maximum;answer["properties"]=properties
    if name=="Bern":
        if any(x not in (0,1) for x in values):raise ValueError("Bern requiere ceros y unos")
        set_both((m,),"E(X)=p=media","ell=Y log p+(n-Y) log(1-p)",
                 "Concava interior; Y=0/n son maximos de frontera",("insesgado","consistente","Var=p(1-p)/n"))
        answer["unbiased"]=(m,);answer["likelihood"]="L=p^Y(1-p)^(n-Y)"
        answer["variance"]=(m*(1-m)/n,);answer["bias"]=(0.,);answer["mse"]=answer["variance"]
    elif name=="Bin":
        if len(known)!=1 or not integer(known[0]) or known[0]<1:raise ValueError("m ensayos conocido")
        trials=int(known[0])
        if any(not integer(x) or not 0<=x<=trials for x in values):raise ValueError("Conteos Bin 0..m")
        q=m/trials
        set_both((q,),"E(X)=m p; p=media/m","ell=C+Y log p+(nm-Y) log(1-p)",
                 "Concava interior; 0 y 1 fronteras",("insesgado","consistente","Var=p(1-p)/(nm)"))
        answer["unbiased"]=(q,);answer["likelihood"]="L=C prod p^Xi(1-p)^(m-Xi)"
        answer["variance"]=(q*(1-q)/(n*trials),);answer["bias"]=(0.,);answer["mse"]=answer["variance"]
    elif name=="Poi":
        if any(not integer(x) or x<0 for x in values):raise ValueError("Conteos Poi enteros >=0")
        set_both((m,),"E(X)=lambda=media","ell=-n lambda+Y log lambda-C",
                 "ell''=-Y/lambda^2<0; todos cero: frontera lambda=0",("insesgado","consistente","Var=lambda/n"))
        answer["unbiased"]=(m,);answer["likelihood"]="L=exp(-n lambda) lambda^Y/prod Xi!"
        answer["variance"]=(m/n,);answer["bias"]=(0.,);answer["mse"]=answer["variance"]
        if m==0:answer["warning"]="lambda=0 es frontera; ley Poi positiva tiene supremo"
    elif name in ("Geo","BN","Pas"):
        r=1 if name=="Geo" else (known[0] if len(known)==1 else None)
        if r is None or not integer(r) or r<1:raise ValueError("r exitos conocido entero")
        offset=r if name=="Pas" else 0
        if any(not integer(x) or x<offset for x in values):raise ValueError("Conteos incompatibles")
        p=r/(r+m-offset)
        set_both((p,),"E(X)=%s; despejar p"%("r/p" if name=="Pas" else "r(1-p)/p"),
                 "ell=C+nr log p+(Y-noffset) log(1-p)",
                 "Concava en p si ambos conteos positivos; p=1 frontera",("consistente","p no insesgado en general"))
        answer["likelihood"]="L=C p^(nr)(1-p)^fallos"
    elif name=="Normal":
        set_both((m,v),"E(X)=mu; Var(X)=sigma2=m2",
                 "ell=-n log(2pi sigma2)/2-SC(mu)/(2sigma2)",
                 "mu=media minimiza SC; sigma2=m2 maximiza si m2>0",
                 ("media insesgada y consistente","sigma2 MV sesgada"))
        answer["unbiased"]=(m,a["s2"])
        answer["likelihood"]="L=(2pi sigma2)^(-n/2) exp[-SC(mu)/(2sigma2)]"
        answer["bias"]=(0.,"-sigma2/n")
        answer["variance"]=("sigma2/n","2(n-1)sigma2^2/n^2")
        answer["mse"]=("sigma2/n","(2n-1)sigma2^2/n^2")
        if v==0:
            answer["mv"]=None
            answer["warning"]="Muestra constante: sin maximo finito con sigma2>0"
    elif name=="Exp":
        if any(x<0 for x in values):raise ValueError("Tiempos Exp >=0")
        set_both((m,1/m if m>0 else None),"E(X)=beta; lambda=1/beta",
                 "ell=-n log beta-Y/beta = n log lambda-lambda Y",
                 "beta=media interior; todos cero: frontera beta=0",
                 ("beta insesgada y consistente","lambda MV sesgada; E(lambdaMV)=n lambda/(n-1) si n>1"))
        answer["likelihood"]="L=beta^-n exp(-Y/beta)"
        answer["unbiased"]=(m,(n-1)/(n*m) if n>1 and m>0 else None)
        answer["bias"]=(0.,"lambda/(n-1) si n>1")
        answer["variance"]=("beta^2/n","n^2 lambda^2/[(n-1)^2(n-2)] si n>2")
        answer["mse"]=("beta^2/n","n^2 lambda^2/[(n-1)(n-2)] -2n lambda^2/(n-1)+lambda^2 si n>2")
        if m==0:answer["mv"]=None;answer["warning"]="Sin maximo interior con beta>0"
    elif name=="Gamma":
        if any(x<=0 for x in values):raise ValueError("Gamma requiere Xi>0")
        if m<=0 or v<=0:
            answer["warning"]="Muestra constante: MM no identificable, MV sin maximo finito"
        else:
            answer["mm"]=(m*m/v,v/m)
            answer["equation"]="media=a b; m2=a b^2"
            answer["likelihood"]="L=prod Xi^(a-1) exp(-Xi/b)/(Gamma(a)b^a)"
            answer["loglik"]="ell=(a-1)sum log Xi-Y/b-na log b-n log Gamma(a)"
            answer["maximum"]="log(a)-psi(a)=log(media)-media(log Xi); b=media/a; raiz monotona"
            answer["mv"]=SUBMLE3.gamma_mv(m,sum(math.log(x) for x in values)/n)
            answer["properties"]=("MM/MV consistentes bajo iid y momentos", "sesgo/Var/ECM forma sin cierre exacto aqui")
    elif name=="Beta":
        if any(not 0<x<1 for x in values):raise ValueError("Beta requiere 0<Xi<1")
        k=m*(1-m)/v-1 if v>0 else -1
        if k<=0:
            answer["warning"]="Momentos no identifican a,b; muestra degenerada"
        else:
            answer["mm"]=(m*k,(1-m)*k)
            answer["equation"]="media=a/(a+b); m2=ab/[(a+b)^2(a+b+1)]"
            answer["likelihood"]="L=prod Xi^(a-1)(1-Xi)^(b-1)/B(a,b)^n"
            answer["loglik"]="ell=(a-1)sum log Xi+(b-1)sum log(1-Xi)-n log B(a,b)"
            answer["maximum"]="psi(a)-psi(a+b)=media log Xi; psi(b)-psi(a+b)=media log(1-Xi)"
            answer["mv"]=SUBMLE3.beta_mv(m,sum(math.log(x) for x in values)/n,
                                            sum(math.log(1-x) for x in values)/n,v)
            answer["properties"]=("Newton amortiguado y dominio a,b>0", "sin sesgo/Var/ECM cerrados aqui")
    elif name=="UnifC":
        if len(known)==1:
            low=known[0]
            if not NUM.finite(low) or any(x<low for x in values):raise ValueError("a fijo, Xi>=a")
            answer["mm"]=(2*m-low,);answer["mv"]=(a["max"],)
            answer["unbiased"]=(low+(n+1)*(a["max"]-low)/n,)
            answer["equation"]="E(X)=(a+b)/2; bMM=2media-a"
            answer["likelihood"]="L=(b-a)^-n 1(a<=min, max<=b)"
            answer["maximum"]="b minimo admisible=max Xi"
        else:
            answer["mv"]=(a["min"],a["max"]) if a["min"]<a["max"] else None
            answer["equation"]="Un momento no identifica dos extremos"
            answer["likelihood"]="L=(b-a)^-n 1(a<=min, max<=b)"
            answer["maximum"]="a=maximo admisible=min; b=minimo admisible=max"
            answer["unbiased"]=((n*a["min"]-a["max"])/(n-1),
                                   (n*a["max"]-a["min"])/(n-1)) if n>1 else None
            if answer["mv"] is None:answer["warning"]="Muestra degenerada: sin MV con b>a"
        answer["loglik"]="ell=-n log(b-a) en soporte, -infinito fuera"
    elif name=="UnifD":
        if any(not integer(x) for x in values):raise ValueError("UnifD requiere enteros")
        answer["mv"]=(a["min"],a["max"])
        width=math.sqrt(12*v+1)
        answer["mm"]=(m-(width-1)/2,m+(width-1)/2)
        answer["equation"]="E(X)=(a+b)/2; Var(X)=((b-a+1)^2-1)/12"
        answer["likelihood"]="L=(b-a+1)^-n sobre [min,max]"
        answer["maximum"]="Soporte entero mas corto: [min,max]"
        answer["warning"]="MM continuo: revisar extremos enteros y soporte"
    elif name=="Hip":
        if len(known)!=2:raise ValueError("N y m conocidos")
        N,draw=known
        if not integer(N) or not integer(draw) or N<1 or not 0<draw<=N or N>1000:
            raise ValueError("N,m enteros; N<=1000")
        if any(not integer(x) or x<0 or x>draw for x in values):raise ValueError("Conteos Hip invalidos")
        answer["mm"]=(N*m/draw,)
        answer["equation"]="E(X)=m K/N; KMM=N media/m, entero por evaluar"
        answer["likelihood"]="L(K)=prod C(K,Xi)C(N-K,m-Xi)/C(N,m)"
        answer["maximum"]="Enumerar K entero compatible, comparar log L"
        low=max(values);high=N-draw+min(values)
        if low>high:raise ValueError("N,m y observaciones incompatibles")
        best=None;best_score=None
        for K in range(low,high+1):
            score=sum(NUM.loggamma(K+1)-NUM.loggamma(x+1)-NUM.loggamma(K-x+1)
                     +NUM.loggamma(N-K+1)-NUM.loggamma(draw-x+1)-NUM.loggamma(N-K-draw+x+1)
                     for x in values)
            if best_score is None or score>best_score:best,best_score=K,score
        answer["mv"]=(best,)
        answer["warning"]="MV por busqueda discreta; MM continuo requiere redondeo admisible"
    elif name=="Chi2":
        if any(x<0 for x in values):raise ValueError("Chi2 Xi>=0")
        answer["mm"]=(m,);answer["equation"]="E(X)=nu=media"
        answer["likelihood"]="L=prod Xi^(nu/2-1)exp(-Xi/2)/(2^(nu/2)Gamma(nu/2))"
        answer["loglik"]="ell=(nu/2-1)sum log Xi-Y/2-nu*n log2/2-n log Gamma(nu/2)"
        answer["maximum"]="psi(nu/2)=media log Xi-log2; ell''=-n trigamma(nu/2)/4<0"
        if all(x>0 for x in values):
            target=sum(math.log(x) for x in values)/n-math.log(2)
            high=max(2.,2*m)
            while SUBMLE3.digamma(high/2)<target and high<1e8:high*=2
            answer["mv"]=(NUM.root(lambda nu:SUBMLE3.digamma(nu/2)-target,1e-8,high),)
        else:answer["warning"]="Dato cero: MV interior no calibrada"
    elif name=="t":
        second=v+m*m
        if second>1:answer["mm"]=(2*second/(second-1),)
        answer["equation"]="E(X^2)=nu/(nu-2) si nu>2 y centro 0"
        answer["warning"]="MV de gl no habilitada; MM requiere segundo momento >1"
    elif name=="BetaBin":
        if len(known)!=1 or not integer(known[0]) or known[0]<2:raise ValueError("n ensayos >=2 conocido")
        trials=int(known[0])
        if any(not integer(x) or not 0<=x<=trials for x in values):raise ValueError("Conteos BetaBin")
        q=m/trials;den=trials*q*(1-q)
        ratio=v/den if den>0 else 0.
        if 1<ratio<trials:
            concentration=(trials-ratio)/(ratio-1)
            answer["mm"]=(q*concentration,(1-q)*concentration)
        answer["equation"]="media=n a/(a+b); Var=nq(1-q)(n+a+b)/(1+a+b)"
        answer["likelihood"]="L=prod C(n,Xi)B(Xi+a,n-Xi+b)/B(a,b)"
        answer["warning"]="MM exige sobredispersion 1<R<n; MV 2D numerica pendiente"
    elif name=="Skellam":
        if any(not integer(x) for x in values):raise ValueError("Diferencias enteras")
        if v>=abs(m):answer["mm"]=((v+m)/2,(v-m)/2)
        answer["equation"]="E(X)=lambda1-lambda2; Var(X)=lambda1+lambda2"
        answer["likelihood"]="Convolucion de dos Poisson independientes"
        answer["warning"]="MM requiere m2>=|media|; MV numerica no habilitada"
    elif name=="F":
        if any(x<=0 for x in values):raise ValueError("F requiere Xi>0")
        if 1<m<2:
            b=2*m/(m-1)
            floor=2*b*b/((b-2)**2*(b-4))
            if v>floor:answer["mm"]=(floor*(b-2)/(v-floor),b)
        answer["equation"]="media=v2/(v2-2); Var=2v2^2(v1+v2-2)/[v1(v2-2)^2(v2-4)]"
        answer["warning"]="MM exige v2>4, media 1..2 y varianza admisible; MV 2D pendiente"
    else:
        answer["warning"]="MM/MV no identificados para esta parametrizacion"
    return answer

def estimate_summary(name,n,mean,m2=None,known=(),extra=()):
    """Sufficient summaries for closed one-parameter estimates and Normal."""
    if int(n)!=n or n<1 or not NUM.finite(mean):raise ValueError("n, media")
    n=int(n)
    if name=="Normal":
        if m2 is None or m2<0 or not NUM.finite(m2):raise ValueError("m2 requerido")
        a={"family":name,"n":n,"stats":{"n":n,"mean":mean,"m2":m2,
           "s2":n*m2/(n-1) if n>1 else None},"mm":(mean,m2),
           "mv":(mean,m2) if m2>0 else None,
           "unbiased":(mean,n*m2/(n-1) if n>1 else None),
           "equation":"E(X)=mu; Var(X)=sigma2=m2",
           "likelihood":"L=(2pi sigma2)^(-n/2) exp[-SC(mu)/(2sigma2)]",
           "loglik":"ell=-n log(2pi sigma2)/2-SC(mu)/(2sigma2)",
           "maximum":"mu=media; sigma2=m2 si m2>0",
           "properties":("media insesgada","S2 insesgada para sigma2"),
           "warning":"Muestra constante: sin MV interior" if m2==0 else ""}
        return a
    if name in ("Gamma","Beta"):
        if m2 is None or not NUM.finite(m2) or m2<=0 or len(extra)!=(1 if name=="Gamma" else 2):
            raise ValueError("m2 y medias logaritmicas requeridas")
        if name=="Gamma":
            if mean<=0 or not NUM.finite(extra[0]) or math.log(mean)<=extra[0]:raise ValueError("Resumen Gamma incompatible")
            mm=(mean*mean/m2,m2/mean)
            mv=SUBMLE3.gamma_mv(mean,extra[0])
            equation="media=a beta; m2=a beta^2"
            loglik="ell=(a-1)sum log Xi-Y/beta-na log beta-n log Gamma(a)"
            maximum="log(a)-psi(a)=log(media)-media(log Xi); beta=media/a"
        else:
            if not 0<mean<1 or not 0<m2<mean*(1-mean) or not all(NUM.finite(x) for x in extra):
                raise ValueError("Resumen Beta incompatible")
            k=mean*(1-mean)/m2-1
            mm=(mean*k,(1-mean)*k)
            mv=SUBMLE3.beta_mv(mean,extra[0],extra[1],m2)
            equation="media=a/(a+b); m2=ab/[(a+b)^2(a+b+1)]"
            loglik="ell=(a-1)sum log Xi+(b-1)sum log(1-Xi)-n log B(a,b)"
            maximum="Dos ecuaciones digamma; Newton amortiguado, a,b>0"
        return {"family":name,"n":n,"stats":{"n":n,"mean":mean,"m2":m2,"meanlog":extra},
                "mm":mm,"mv":mv,"unbiased":None,"equation":equation,
                "likelihood":"Producto de densidades iid del modelo",
                "loglik":loglik,"maximum":maximum,
                "properties":("Solucion MV numerica, sin formula cerrada",),
                "warning":"Resumen declarado; verificar suficiencia y origen"}
    if name not in ("Bern","Bin","Poi","Exp","Geo","BN","Pas"):
        raise ValueError("Resumen insuficiente: usar originales")
    if name=="Bern":
        if not 0<=mean<=1:raise ValueError("La media Bernoulli debe estar entre 0 y 1; corrige media o exitos/n")
        value=mean;formula="p=media"
    elif name=="Bin":
        if len(known)!=1 or known[0]<=0 or not 0<=mean<=known[0]:raise ValueError("m conocido")
        value=mean/known[0];formula="p=media/m"
    elif name=="Poi":
        if mean<0:raise ValueError("Media Poi")
        value=mean;formula="lambda=media"
    elif name=="Exp":
        if mean<=0:raise ValueError("Media Exp positiva")
        value=(mean,1/mean);formula="beta=media; lambda=1/beta"
    else:
        r=1 if name=="Geo" else (known[0] if len(known)==1 else None)
        if r is None or r<1:raise ValueError("r conocido")
        low=r if name=="Pas" else 0
        if mean<low:raise ValueError("Media bajo soporte")
        value=r/(r+mean-low);formula="p=r/(r+media-offset)"
    out={"family":name,"n":n,"stats":{"n":n,"mean":mean},
         "mm":value if isinstance(value,tuple) else (value,),
         "mv":value if isinstance(value,tuple) else (value,),
         "unbiased":None,"equation":formula,
         "likelihood":"L=producto de masas/densidades bajo modelo iid",
         "loglik":"Usar estadistico suficiente del modelo",
         "maximum":"Solucion interior o frontera segun soporte",
         "properties":(),"warning":"Resumen declarado; comprobar origen y modelo"}
    return out
