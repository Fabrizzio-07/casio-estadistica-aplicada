"""Course notation, model conditions and provenance for probability cards."""
CARDS={
"Bern":("X~Bern(p)","X=1 exito, 0 fracaso","p=P(exito), 0<=p<=1","{0,1}",
        "P(X=x)=p^x(1-p)^(1-x)","F(k)=sum_{j<=k} P(X=j)","Suma iid -> Bin", "No requiere aproximacion","Una respuesta si/no"),
"UnifD":("X~UnifD(a,b)","X=entero equiprobable","a,b extremos enteros, a<=b","a,...,b",
         "P(X=x)=1/(b-a+1)","F(k)=numero de enteros <=k/(b-a+1)","Discreta equiprobable", "No aproximacion automatica","Numero elegido al azar"),
"Bin":("X~Bin(n,p)","X=numero de exitos","n ensayos iid; p exito fijo","0,...,n",
       "P(X=k)=C(n,k)p^k(1-p)^(n-k)","F(k)=sum_0^k masa","Suma de Bernoulli iid", "Normal si np,n(1-p) suficientes; CC. Poi si p pequeno,np moderado","Exitos en n intentos"),
"Hip":("X~Hip(N,K,m)","X=exitos en m extracciones","N poblacion; K exitos; m sin reemplazo","max(0,m-N+K)..min(K,m)",
       "P(X=k)=C(K,k)C(N-K,m-k)/C(N,m)","F(k)=sum masa hasta k","Marginal de Hip multivariante", "Bin(m,K/N) si fraccion de muestreo pequena; evaluar CPF","Muestra de lote finito"),
"Poi":("X~Poi(lambda)","X=eventos en intervalo fijo","lambda=cuenta media>=0","0,1,...",
       "P(X=k)=e^-lambda lambda^k/k!","F(k)=sum_0^k masa","Suma de Poi independientes", "Normal con CC si lambda grande","Llegadas por hora"),
"Geo":("X~GeoF(p)","X=fracasos antes de primer exito","p exito por ensayo iid, 0<p<=1","0,1,...",
       "P(X=k)=(1-p)^k p","F(k)=1-(1-p)^(k+1)","BN con r=1; ensayos T=X+1", "No normal por defecto","Fallos antes de lograr exito"),
"BN":("X~BNF(r,p)","X=fracasos antes de r exitos","r entero>=1; p exito iid","0,1,...",
      "P(X=k)=C(k+r-1,k)p^r(1-p)^k","F(k)=sum_0^k masa","Suma de r GeoF; Pascal T=X+r", "Normal solo con parametros y soporte adecuados","Fallos hasta r aciertos"),
"Pas":("T~Pas(r,p)","T=ensayos hasta r exitos","r entero>=1; p exito iid","r,r+1,...",
       "P(T=t)=C(t-1,r-1)p^r(1-p)^(t-r)","F(t)=P(BNF<=t-r)","T=BNF+r exactamente", "No aproximacion automatica","Intentos hasta r aciertos"),
"BetaBin":("X~BetaBin(n,a,b)","X=exitos con p aleatoria Beta","n ensayos; a,b forma Beta>0","0,...,n",
           "P(X=k)=C(n,k)B(k+a,n-k+b)/B(a,b)","F(k)=sum_0^k masa","Mezcla Binomial-Beta", "Bin solo si mezcla se concentra","Heterogeneidad de probabilidades"),
"Skellam":("X=Y1-Y2", "X=diferencia de conteos", "Y1~Poi(l1), Y2~Poi(l2) independientes", "todos los enteros",
           "P(X=k)=sum_j Poi(j+k;l1)Poi(j;l2)","F(k)=sum masa truncada con control", "Diferencia de Poi independientes", "Normal si ambas tasas grandes, validar","Diferencia de llegadas"),
"UnifC":("X~U(a,b)","X=medicion uniforme continua","a,b extremos reales, b>a","[a,b]",
          "f(x)=1/(b-a) en [a,b]","F(x)=(x-a)/(b-a) dentro", "Transformacion de U(0,1)", "No aproximacion necesaria","Punto uniforme de intervalo"),
"Normal":("X~N(mu,sigma^2)","X=medicion continua normal","mu media; sigma>0 SD","R",
          "f=exp[-(x-mu)^2/(2sigma^2)]/(sigma sqrt(2pi))","F=Phi((x-mu)/sigma)","Suma lineal independiente normal", "CLT para medias bajo condiciones; no exacta en datos arbitrarios","Error de medicion modelado"),
"Exp":("X~Exp(beta)","X=tiempo hasta evento","beta>0 escala=media; lambda=1/beta tasa","[0,infinito)",
       "f(x)=exp(-x/beta)/beta","F(x)=1-exp(-x/beta)","Ga(1,beta); espera en proceso Poi", "No aproximacion automatica","Tiempo entre llegadas"),
"Gamma":("X~Ga(a,beta)","X=tiempo positivo acumulado","a>0 forma; beta>0 escala, tasa=1/beta","[0,infinito)",
         "f=x^(a-1)e^(-x/beta)/(Gamma(a)beta^a)","F=P(a,x/beta) gamma regularizada", "Suma de a Exp si a entero; Chi2=Ga(v/2,2)", "Normal para a grande con criterio","Espera al evento a"),
"Beta":("X~Beta(a,b)","X=fraccion continua","a,b>0 parametros de forma","[0,1]",
        "f=x^(a-1)(1-x)^(b-1)/B(a,b)","F=I_x(a,b) beta regularizada", "Cociente de Gamma independientes misma escala", "Normal con formas grandes y alejada de bordes","Fraccion aleatoria"),
"Chi2":("X~Chi2(v)","X=suma de cuadrados Z independientes","v>0 gl; entero en construccion clasica","[0,infinito)",
        "f=Ga(v/2,2)","F=P(v/2,x/2)","Suma de v N(0,1)^2 para v entero", "Normal centrada/escalada para v grande","Pivote de varianza"),
"t":("T~t(v)","T=Z/sqrt(U/v)","v>0 gl; Z normal, U Chi2(v) independientes","R",
      "f=Gamma((v+1)/2)/(sqrt(v pi)Gamma(v/2))(1+t^2/v)^(-(v+1)/2)","F=beta regularizada", "T=Z/sqrt(U/v)", "Normal para gl grandes","Pivote de media"),
"F":("X~F(v1,v2)","X=(U1/v1)/(U2/v2)","v1,v2>0 gl; U1,U2 Chi2 independientes","[0,infinito)",
      "f=beta-prima escalada", "F=I_{v1 x/(v1 x+v2)}(v1/2,v2/2)","Razones Chi2 independientes; 1/F permuta gl", "No aproximacion automatica","Cociente de varianzas")}

def card(name):
    if name not in CARDS:raise ValueError("Familia desconocida")
    fields=CARDS[name]
    return ("Notacion "+fields[0],fields[1],"Parametros: "+fields[2],
            "Soporte "+fields[3],fields[4],fields[5],
            "Relacion: "+fields[6],"Aproximacion: "+fields[7],
            "Ejemplo: "+fields[8])

MOMENTS={
 "Bern":"E=p; Var=p(1-p)","UnifD":"E=(a+b)/2; Var=((b-a+1)^2-1)/12",
 "Bin":"E=np; Var=np(1-p)","Hip":"E=mK/N; Var=m(K/N)(1-K/N)(N-m)/(N-1)",
 "Poi":"E=lambda; Var=lambda","Geo":"E=(1-p)/p; Var=(1-p)/p^2",
 "BN":"E=r(1-p)/p; Var=r(1-p)/p^2","Pas":"E=r/p; Var=r(1-p)/p^2",
 "BetaBin":"E=na/(a+b); Var=nab(n+a+b)/[(a+b)^2(a+b+1)]",
 "Skellam":"E=lambda1-lambda2; Var=lambda1+lambda2",
 "UnifC":"E=(a+b)/2; Var=(b-a)^2/12","Normal":"E=mu; Var=sigma^2",
 "Exp":"E=beta=1/lambda; Var=beta^2","Gamma":"E=a*beta; Var=a*beta^2",
 "Beta":"E=a/(a+b); Var=ab/[(a+b)^2(a+b+1)]","Chi2":"E=v; Var=2v",
 "t":"E=0 si v>1; Var=v/(v-2) si v>2",
 "F":"E=v2/(v2-2) si v2>2; Var=2v2^2(v1+v2-2)/(v1*(v2-2)^2*(v2-4)) si v2>4"
}

ESTIMATION={
 "Bern":("p_MM=p_MV=xbar=sum X_i/n","L=p^sumX*(1-p)^(n-sumX); incluye fronteras 0 y 1."),
 "Bin":("Con m ensayos por observacion: p_MM=p_MV=xbar/m","Maximiza p^sumX*(1-p)^(nm-sumX)."),
 "Poi":("lambda_MM=lambda_MV=xbar","logL=sum X_i * log(lambda)-n*lambda+cte; 0 si todos cero."),
 "Geo":("p_MM=p_MV=1/(1+xbar), X cuenta fracasos","L=p^n*(1-p)^sumX."),
 "BN":("r conocido, X fracasos: p_MM=p_MV=r/(r+xbar)","logL=nr log(p)+sum X log(1-p)+cte."),
 "Pas":("r conocido, X ensayos: p_MM=p_MV=r/xbar","logL=nr log(p)+(sum X-nr) log(1-p)+cte."),
 "Normal":("mu=xbar; var_MV=m2=sum(x-xbar)^2/n","s^2=n*m2/(n-1) insesgada. Si m2=0 no hay maximo interior."),
 "Exp":("beta_MM=beta_MV=xbar; lambda_MV=1/xbar","logL=-n log(beta)-sum X/beta. Escala requiere xbar>0."),
 "Gamma":("MM: a=xbar^2/m2, beta=m2/xbar","MV: log(a)-psi(a)=log(xbar)-media(log X); beta=xbar/a."),
 "Beta":("MM: q=xbar(1-xbar)/m2-1, a=xbar*q, b=(1-xbar)*q",
         "MV: psi(a)-psi(a+b)=media(log X), psi(b)-psi(a+b)=media(log(1-X))."),
 "UnifD":("MV: a=min(X), b=max(X) enteros.","MM: centro=xbar y amplitud discreta desde m2; exige extremos enteros coherentes."),
 "UnifC":("MM manual: a,b=xbar +/- sqrt(3*m2); motor MM con a fijo: b=2*xbar-a.",
          "MV=min,max. L=(b-a)^(-n) si contiene todos los datos. Empate total: frontera."),
 "Hip":("K_MM=N*xbar/m con N,m declarados.","K_MV: busca enteros posibles maximizando producto de masas."),
 "Chi2":("v_MM=xbar.","MV: psi(v/2)=media(log X)-log(2), con X>0."),
 "t":("Para v>2, MM: v=2*r2/(r2-1); r2=promedio Xi^2>1.","MV de gl no habilitada."),
 "F":("MM desde media y varianza si existen y forman una solucion valida.","MV de gl no habilitada."),
 "BetaBin":("Con m fijo, MM iguala media y varianza de BetaBin.","MV conjunta de a,b no habilitada."),
 "Skellam":("MM: lambda1=(m2+xbar)/2, lambda2=(m2-xbar)/2.","MV conjunta no habilitada.")
}

RELATIONS=(
 ("Bin -> Normal", "np y n(1-p) suficientemente grandes", "N(np,np(1-p)); correccion de continuidad k+0.5 en CDF; aproximada"),
 ("Bin -> Poisson", "n grande, p pequeno, lambda=np moderado", "Poi(np); aproximada"),
 ("Hip -> Bin", "m/N pequeno, extracciones casi independientes", "Bin(m,K/N); aproximada; CPF refleja diferencia"),
 ("Poi -> Normal", "lambda grande", "N(lambda,lambda) con continuidad; aproximada"),
 ("Proceso Poisson", "Incrementos estacionarios independientes, tasa lambda", "N(t)~Poi(lambda t); espera k~Ga(k,escala 1/lambda); exacta"),
 ("Chi2", "Zi~N(0,1) independientes", "sum Zi^2~Chi2(v); exacta"),
 ("Student t", "Z~N(0,1), U~Chi2(v) independientes", "Z/sqrt(U/v)~t(v); exacta"),
 ("F de Fisher", "U1,U2 Chi2 independientes", "(U1/v1)/(U2/v2)~F(v1,v2); exacta"),
 ("Gamma/Expo", "k esperas Exp iid misma escala", "suma~Ga(k,beta); exacta"),
 ("Beta-binomial", "P~Beta(a,b); X|P~Bin(n,P)", "X~BetaBin(n,a,b); exacta"))
