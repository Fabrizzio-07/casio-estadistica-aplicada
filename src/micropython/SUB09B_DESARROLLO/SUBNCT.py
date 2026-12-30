"""CDF t no central mediante integracion sobre chi-cuadrado; sin SciPy.
T=(Z+lambda)/sqrt(V/nu), Z normal, V chi2_nu independientes.
Para MAS sin reemplazo, usar SOLO como aproximacion con CPF.
"""
import math
import NUM


def _phi(x):
    # Aproximacion normal A&S 7.1.26; error absoluto < 8e-8.
    a = abs(x)
    t = 1. / (1. + .2316419*a)
    poly = t*(.319381530 + t*(-.356563782 + t*(1.781477937 +
            t*(-1.821255978 + t*1.330274429))))
    tail = .3989422804014327 * math.exp(-.5*a*a) * poly
    return tail if x < 0 else 1.-tail


def cdf(x, nu, lam):
    if nu < 1 or not NUM.finite(nu) or not NUM.finite(x) or not NUM.finite(lam):
        raise ValueError('Parametros t no central invalidos')
    # U=sqrt(V/2). f(U)=2*U^(nu-1)*exp(-U^2)/Gamma(nu/2).
    # Su masa esta concentrada cerca de sqrt(nu/2).
    a = .5 * nu
    peak = math.sqrt(a)
    lo = max(0., peak - 9.)
    hi = peak + 9.
    # En df=1, la densidad es positiva en u=0.
    log_norm = math.log(2.) - NUM.loggamma(a)
    scale = math.sqrt(2. / nu)
    def f(u):
        if u == 0.:
            density = math.exp(log_norm) if nu == 1 else 0.
        else:
            logp = log_norm + (nu - 1.)*math.log(u) - u*u
            density = math.exp(logp) if logp > -745. else 0.
        return density * _phi(x * scale * u - lam)
    out = NUM.integrate(f, lo, hi, 512 if nu <= 3 else 256)
    return min(1., max(0., out))


def sf(x, nu, lam):
    # Relacion de simetria estable para colas pequenas.
    return cdf(-x, nu, -lam)
