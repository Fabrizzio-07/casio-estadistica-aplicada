"""Planning calculations. Variances are explicit; all probabilities use SUBDIST."""
import math
import SUBDIST as D
import NUM


def proposal(theta0, tail, domain=None, delta=None, theta1=None):
    if theta1 is None:
        if delta is None:
            delta = .05*abs(theta0)
        if not delta>0:
            raise ValueError("Indique una magnitud Delta positiva")
        theta1 = theta0+delta*(-1 if tail=="left" else 1)
    if theta1==theta0 or tail=="right" and theta1<theta0 or tail=="left" and theta1>theta0:
        raise ValueError("Alternativa incompatible")
    if domain=="proportion" and not 0<=theta1<=1:
        raise ValueError("Alternativa fuera de [0,1]")
    return theta1, abs(theta1-theta0)


def se(variance,n,population=None,denominator="N-1"):
    if n<1 or int(n)!=n or variance<0 or not NUM.finite(variance):
        raise ValueError("n o varianza invalida")
    if population is None:
        return math.sqrt(variance/n)
    if population<n or population<2 or int(population)!=population:
        raise ValueError("N finita invalida")
    factor = (population-n)/(population-1 if denominator=="N-1" else population)
    return math.sqrt(variance/n*factor)


def margin_size(variance,margin,alpha=.05,population=None,denominator="N-1"):
    if not 0<alpha<1 or margin<0:
        raise ValueError("Alfa o margen invalido")
    if margin==0:
        if population is None:
            raise ValueError("Margen cero exige censo")
        return population
    z=D.quantile("Normal",alpha/2,upper=True)
    n0=z*z*variance/(margin*margin)
    if population is None:
        return max(1,int(math.ceil(n0)))
    if denominator=="N-1":
        estimate=n0*population/(population-1+n0)
    else:
        estimate=n0*population/(population+n0)
    n=max(1,min(population,int(math.ceil(estimate-1.e-12))))
    while n<population and z*se(variance,n,population,denominator)>margin:
        n+=1
    while n>1 and z*se(variance,n-1,population,denominator)<=margin:
        n-=1
    return n


def normal_power(theta0,theta1,variance,n,alpha=.05,tail="left",population=None):
    if not 0<alpha<1 or tail not in ("left","right","two"):
        raise ValueError("Alfa o cola invalida")
    spread=se(variance,n,population)
    if spread==0:
        raise ValueError("Censo: sin error de muestreo")
    cuts=[]
    if tail in ("left","two"):
        cuts.append(theta0+D.quantile("Normal",alpha/(2 if tail=="two" else 1))*spread)
    if tail in ("right","two"):
        cuts.append(theta0+D.quantile("Normal",alpha/(2 if tail=="two" else 1),upper=True)*spread)
    power=0.
    if tail in ("left","two"):
        power+=D.cdf("Normal",(cuts[0]-theta1)/spread)
    if tail in ("right","two"):
        power+=D.sf("Normal",(cuts[-1]-theta1)/spread)
    return {"cuts":tuple(cuts),"alpha":alpha,"beta":1-power,"power":power,
            "n":n,"se":spread,"theta1":theta1,"delta":abs(theta1-theta0),
            "model":"Normal con varianza piloto" if population is not None else "Normal"}


def student_power(theta0,theta1,variance,n,alpha=.05,tail="left",population=None):
    """Potencia t no central, exacta en modelo normal iid con sigma piloto.
    Con CPF es una aproximacion de diseno, NO t no central exacta para MAS.
    """
    if not 0<alpha<1 or tail not in ("left","right","two"):
        raise ValueError("Alfa o cola invalida")
    if int(n)!=n or n<2 or variance<=0 or not NUM.finite(variance):
        raise ValueError("n>=2 y varianza piloto positiva")
    if population is not None and (int(population)!=population or population<=n):
        raise ValueError("N debe ser entero mayor que n para potencia t")
    import SUBNCT as NC
    df=n-1
    spread=se(variance,n,population,"N" if population is not None else "N-1")
    nc=(theta1-theta0)/spread
    cuts=[]
    power=0.
    if tail in ("left","two"):
        low=D.quantile("t",alpha/(2 if tail=="two" else 1),(df,))
        cuts.append(low)
        power+=NC.cdf(low,df,nc)
    if tail in ("right","two"):
        high=D.quantile("t",alpha/(2 if tail=="two" else 1),(df,),upper=True)
        cuts.append(high)
        power+=NC.sf(high,df,nc)
    power=max(0.,min(1.,power))
    return {"cuts":tuple(cuts),"alpha":alpha,"beta":1-power,"power":power,
            "n":n,"df":df,"ncp":nc,"se":spread,"theta1":theta1,
            "theta0":theta0,"delta":abs(theta1-theta0),
            "model":("t no central, normal iid (sigma piloto)" if population is None
                     else "t no central con CPF: APROXIMACION MAS sin reemplazo")}


def student_size(theta0,theta1,variance,alpha=.05,beta=.15,tail="left",population=None):
    """Primer n que cumple potencia aproximada, sujeto a n < N si hay CPF."""
    power_guard(theta0,theta1,alpha,beta,tail)
    end=population-1 if population is not None else None
    def calc(n):
        return student_power(theta0,theta1,variance,n,alpha,tail,population)
    n,_,prev=first_size(lambda n:calc(n)["power"],1-beta,2,end)
    out=calc(n)
    out["previous"]=prev
    return out


# Integers above this bound cannot all be distinguished by binary64.
MAX_INTEGER=2**53-1


def first_size(metric, goal, start, end=None, decreasing=False, seed=None):
    def meets(value):
        return value<=goal if decreasing else value>=goal
    limit=MAX_INTEGER if end is None else min(end,MAX_INTEGER)
    if start>limit:
        raise ValueError("Sin diseno factible para los tamanos minimos")
    first=metric(start)
    if meets(first):
        return start,first,None
    low=start
    high=min(limit,max(start+1,seed or 2*start))
    while True:
        last=metric(high)
        if meets(last):
            break
        if high==limit:
            cause="Diseno maximo" if end is not None else "Limite de precision entera"
            raise ValueError("%s n1=%s; alcanzado %.10g; diferencia %.10g" %
                             (cause,high,last,last-goal))
        low,high=high,min(limit,high*2)
    while high-low>1:
        mid=(low+high)//2
        if meets(metric(mid)):
            high=mid
        else:
            low=mid
    return high,metric(high),metric(high-1)


def power_guard(theta0,theta1,alpha,beta,tail):
    if not 0<alpha<1 or not 0<beta<1 or tail not in ("left","right","two"):
        raise ValueError("Revisa alfa, beta objetivo y cola")
    proposal(theta0,tail,theta1=theta1)


def power_size(theta0,theta1,variance,alpha=.05,beta=.15,tail="left",
               population=None,minimum=2,maximum=None):
    power_guard(theta0,theta1,alpha,beta,tail)
    end=population-1 if population is not None else maximum
    if maximum is not None and end is not None:
        end=min(end,maximum)
    def result(n):
        return normal_power(theta0,theta1,variance,n,alpha,tail,population)
    n,_,previous=first_size(lambda n:result(n)["power"],1-beta,minimum,end)
    out=result(n)
    out["previous"]=previous
    return out


def binomial_power(n,p0,p1,alpha=.05,tail="right"):
    if not 0<=p0<=1 or not 0<=p1<=1 or not 0<alpha<1:
        raise ValueError("Parametros binomiales")
    if not 0<=n<=D.MAX_BINOM or int(n)!=n:
        raise ValueError("n fuera del soporte")
    lower=None
    upper=None
    cut=alpha/(2 if tail=="two" else 1)
    if tail in ("left","two"):
        for k in range(n):
            if D.binom_cdf(k,n,p0)<=cut:
                lower=k
    if tail in ("right","two"):
        for k in range(n+1):
            if D.binom_sf(k-1,n,p0)<=cut:
                upper=k
                break
    def area(p):
        return ((D.binom_cdf(lower,n,p) if lower is not None else 0.)+
                (D.binom_sf(upper-1,n,p) if upper is not None else 0.))
    attained=area(p0)
    power=area(p1)
    return {"lower":lower,"upper":upper,"attained":attained,"power":power,
            "beta":1-power,"n":n,"theta1":p1,"delta":abs(p1-p0),
            "model":"Binomial exacta, colas inclusivas"}


def binomial_size(p0,p1,alpha=.05,beta=.15,tail="right",maximum=500):
    if not 0<beta<1:
        raise ValueError("Beta objetivo invalida")
    for n in range(1,maximum+1):
        result=binomial_power(n,p0,p1,alpha,tail)
        if result["power"]>=1-beta:
            return result
    raise ValueError("Tamano exacto supera limite explorado")


def pair_power(theta0,theta1,variance1,variance2,n1,n2,alpha=.05,
               tail="two",population1=None,population2=None):
    spread=math.sqrt(se(variance1,n1,population1)**2+
                     se(variance2,n2,population2)**2)
    if spread==0:
        raise ValueError("EE nulo")
    standard=normal_power(theta0,theta1,spread*spread,1,alpha,tail)
    standard["n1"]=n1
    standard["n2"]=n2
    standard["model"]="Normal para diferencia independiente con varianzas piloto; CPF si se declaro"
    return standard


def allocation(ratio,N1,N2,maximum):
    if ratio<=0 or not NUM.finite(ratio):
        raise ValueError("Razon n2/n1 positiva y finita")
    for N in (N1,N2):
        if N is not None and (N<2 or int(N)!=N):
            raise ValueError("Poblacion entera, N>=2")
    def second(n):
        size=n*ratio
        if not NUM.finite(size) or size>MAX_INTEGER:
            raise ValueError("n2 fuera de precision entera")
        return int(math.ceil(size))
    end=maximum
    if N1 is not None:
        end=N1 if end is None else min(end,N1)
    if N2 is not None and N2/ratio<=MAX_INTEGER:
        cap=int(N2/ratio)
        while cap>0 and second(cap)>N2:
            cap-=1
        while cap<MAX_INTEGER and second(cap+1)<=N2:
            cap+=1
        end=cap if end is None else min(end,cap)
    return second,end


def pair_size(theta0,theta1,variance1,variance2,ratio,alpha=.05,beta=.15,
              tail="two",population1=None,population2=None,maximum=None):
    power_guard(theta0,theta1,alpha,beta,tail)
    second,end=allocation(ratio,population1,population2,maximum)
    if variance1<0 or variance2<0 or variance1+variance2==0:
        raise ValueError("Varianzas no negativas y al menos una positiva")
    def result(n):
        n2=second(n)
        if (variance1==0 or n==population1) and (variance2==0 or n2==population2):
            return {"n1":n,"n2":n2,"n":n,"se":0.,"power":1.,"beta":0.,
                    "cuts":(theta0,),"model":"Sin error muestral bajo los insumos",
                    "alpha":alpha,"delta":abs(theta1-theta0),"theta1":theta1}
        return pair_power(theta0,theta1,variance1,variance2,n,n2,alpha,
                          tail,population1,population2)
    n,_,previous=first_size(lambda n:result(n)["power"],1-beta,2,end)
    out=result(n)
    out["previous"]=previous
    return out


def pair_margin_size(variance1,variance2,margin,ratio=1.,alpha=.05,
                     population1=None,population2=None,maximum=None):
    if margin<0 or not NUM.finite(margin) or not 0<alpha<1:
        raise ValueError("Margen finito no negativo y alfa entre 0 y 1")
    second,end=allocation(ratio,population1,population2,maximum)
    z=D.quantile("Normal",alpha/2,upper=True)
    def error(n):
        return z*math.sqrt(se(variance1,n,population1)**2+
                           se(variance2,second(n),population2)**2)
    if margin==0 and (population1 is None and variance1>0 or population2 is None and variance2>0):
        raise ValueError("Margen cero exige censo de cada grupo con varianza positiva")
    guess=z*z*(variance1+variance2/ratio)/(margin*margin) if margin>0 else 0
    seed=int(guess) if NUM.finite(guess) and 2<=guess<=MAX_INTEGER else None
    n,value,_=first_size(error,margin,2,end,True,seed)
    return n,second(n),value


def proportion_power(p0,p1,n,alpha=.05,tail="two",population=None):
    if not 0<p0<1 or not 0<p1<1:
        raise ValueError("Aproximacion Normal exige 0<p0,p1<1")
    if min(n*p0,n*(1-p0),n*p1,n*(1-p1))<5:
        raise ValueError("Recuentos <5: use binomial exacta")
    base=normal_power(p0,p1,p0*(1-p0),n,alpha,tail,population)
    spread=se(p1*(1-p1),n,population)
    cuts=base["cuts"]
    power=0.
    if tail in ("left","two"):
        power+=D.cdf("Normal",(cuts[0]-p1)/spread)
    if tail in ("right","two"):
        power+=D.sf("Normal",(cuts[-1]-p1)/spread)
    base["power"]=power
    base["beta"]=1-power
    base["model"]="Normal proporcion; EE0 y EE1 distintos"
    return base


def proportion_size(p0,p1,alpha=.05,beta=.15,tail="two",
                    population=None,maximum=None):
    power_guard(p0,p1,alpha,beta,tail)
    if not 0<p0<1 or not 0<p1<1:
        raise ValueError("Normal requiere proporciones interiores; revisa exacta")
    end=population-1 if population is not None else maximum
    if maximum is not None and end is not None:
        end=min(end,maximum)
    min_prob=min(p0,1-p0,p1,1-p1)
    start=max(2,int(math.ceil(5/min_prob)))
    if start*min_prob<5:
        start+=1
    def result(n):
        return proportion_power(p0,p1,n,alpha,tail,population)
    n,_,previous=first_size(lambda n:result(n)["power"],1-beta,start,end)
    out=result(n)
    out["previous"]=previous
    return out
