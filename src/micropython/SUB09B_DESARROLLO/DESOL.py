MODELS = (
    ("Un factor fijo", "Yij=mu+tau_i+eij", "sum(ni*tau_i)=0",
     "Ajustado=media trat", "gl trat=k-1", "gl error=N-k"),
    ("Bloques completos", "Yij=mu+tau_i+b_j+eij", "sum(tau)=sum(b)=0",
     "Yhat=media trat", "+media bloque-mu", "gl error=(t-1)(b-1)",
     "Una Y por celda", "Interaccion y error", "no se separan."),
    ("Factorial fijo A x B", "Yijk=mu+A_i+B_j", "+AB_ij+eijk",
     "sum(A)=sum(B)=0", "AB suma 0 por cada", "fila y columna.",
     "Yhat=media celda", "gl A=a-1; gl B=b-1", "gl AB=(a-1)(b-1)", "gl error=ab(r-1)"),
    ("Cuadrado latino", "Y=mu+tau+fila+col+e", "Cada efecto suma 0.",
     "Yhat=media trat", "+media fila+media col", "-2*mu", "gl cada fuente=s-1",
     "gl error=(s-1)(s-2)", "Una vez por fila", "y por columna."),
)

SOURCES = {
    "Trat": ("tratamientos", "H0 medias trat iguales", "H1 algun par difiere"),
    "Bloq": ("bloques", "H0 todo b_j=0", "H1 algun b_j != 0"),
    "Filas": ("filas", "H0 efecto fila=0", "H1 alguna fila != 0"),
    "Cols": ("columnas", "H0 efecto columna=0", "H1 alguna col != 0"),
    "A": ("medias marginales A", "H0 todo A_i=0", "H1 algun A_i != 0"),
    "B": ("medias marginales B", "H0 todo B_j=0", "H1 algun B_j != 0"),
    "AB": ("interaccion A x B", "H0 todo AB_ij=0", "H1 algun AB_ij != 0"),
}


def outcome(label, rejected):
    source = SOURCES[label][0]
    if rejected:
        if label == "AB":
            return ("Hay evidencia de AB.", "El efecto de A cambia",
                    "segun el nivel de B.", "Usa efectos simples.")
        return ("Hay evidencia de", "diferencias entre", source+".")
    return ("Evidencia insuficiente", "de diferencias entre", source+".") if label != "AB" else (
        "Evidencia insuficiente", "de interaccion A x B.")


def model(fit):
    yield "Objetivo: separar SC"
    for line in MODELS[fit["design"]]:
        yield line
    fields = (("Trat",),("Trat","Bloq"),("A","B"),("Trat","Filas","Cols"))[fit["design"]]
    for role,name in zip(fields,fit["fields"]):
        yield role+" = "+name
    yield ("mu: media general", "e: error N(0,sigma^2)", "Errores independientes", "Varianza comun")
    if fit["design"] in (1, 3):
        yield ("Bloques aditivos.", "Controlan variacion", "ajena al tratamiento.")
    if fit["design"] == 0:
        yield ("Una dummy por nivel", "salvo el de referencia", "si se incluye b0.", "Mismo SSE que DCA.")
    if fit["design"] == 2:
        yield ("Con r=1, AB y error", "no se estiman aparte.", "Solo si es defendible:", "modelo aditivo.")


def sums(fit, q):
    n, mean, sst, sse = fit["n"], fit["mu"], fit["SST"], fit["SSE"]
    total = n*mean
    correction = n*mean**2
    yield ("N "+str(n), "Y.. total "+q(total), "mu=Y../N",
           "%s/%d = %s" % (q(total),n,q(mean)))
    yield ("FC=(Y..)^2/N", "Y.. "+q(total), "FC "+q(correction))
    yield ("SST=sum(Y^2)-FC", "sum(Y^2) "+q(sst+correction), "FC "+q(correction), "SST "+q(sst))
    for (source, ss, _), part in zip(fit["terms"],fit["parts"]):
        counts, totals, _ = part
        addends = [totals[g]**2/counts[g] for g in counts]
        yield ("SC "+source, "sum(Tg^2/ng)-FC", "Suma "+q(sum(addends)), "FC "+q(correction), "SC "+q(ss))
    if fit["design"] == 2 and len(fit["terms"]) == 3:
        replicas = fit["rep"]
        ss = fit["terms"][-1][1]
        yield ("AB=celda-A-B+mu", "SCAB=r*sum(AB^2)", "r "+str(replicas),
               "sum(AB^2) "+q(ss/replicas), "SCAB "+q(ss))
    yield ("SSE=SST-sum(SC)", "SST "+q(sst), "sum(SC) "+q(sst-sse), "SSE "+q(sse))


def test_detail(result, ss, gl, mse, alpha, q):
    yield ("F=CM/MSE", "CM=SC/gl", "CM "+q(ss/gl), "MSE "+q(mse), "F "+q(result["F"]))
    yield ("Bajo H0: F(%d,%d)" % (gl,result["gl2"]),
           "RR F>=Fcrit", "RNR F<Fcrit", "Alfa "+q(alpha))
    yield "Se rechaza H0." if result["rechaza"] else "No se rechaza H0."
