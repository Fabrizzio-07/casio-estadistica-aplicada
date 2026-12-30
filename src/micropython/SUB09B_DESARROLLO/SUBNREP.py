"""One stored result drives the five views of shape and rank procedures."""
import FVIEW as V
import SUBCAP as C
import SUBRAM as R
from SUBMOD import fmt

FORMULAS={
 "shape":("AS=m3/s^3; exceso=m4/s^4-3","EE(AS)=sqrt(6/n); EE(K)=sqrt(24/n)."),
 "ks":("D=max(D+,D-); D+=max(Fn-F0); D-=max(F0-Fn-)",
       "Fn- antes de x; Fn hasta x; F0 CDF bajo H0."),
 "runs":("R=1+sum I(cambio de categoria).","E(R)=1+2*n1*n2/(n1+n2)."),
 "signs":("B=sum I(D_i>0) entre diferencias no nulas.",
          "B~Bin(n efectivo,.5) bajo H0 de signos equiprobables."),
 "wilcoxon":("W+=sum rangos |D| con D>0; W- con D<0.",
             "Ceros excluidos y rangos promedio en empates."),
 "mann":("U1=R1-n1*(n1+1)/2; U2=n1*n2-U1.","R1 suma rangos del grupo 1."),
 "kruskal":("H=[12/(N*(N+1))*sum(R_i^2/n_i)-3*(N+1)]/C.",
            "C=1-sum(t^3-t)/(N^3-N); t tamano de cada empate."),
 "friedman":("Q=[12/(b*k*(k+1))*sum(R_j^2)-3*b*(k+1)]/C.",
             "R_j suma rangos por tratamiento; b bloques; k tratamientos; C corrige empates."),
 "spearman":("rho=corr(rango(X),rango(Y)).","Rangos promediados en empates.")
}

def summary(request,result):
    yield request["title"]
    yield request["hypothesis"]
    yield "Alfa "+fmt(request["alpha"])
    yield "Diseno "+request["design"]
    yield "Supuestos "+request["assumptions"]
    yield result["method"]
    if request["method"]=="shape":
        yield ("AS "+fmt(result["skew"]),"EE_AS "+fmt(result["se_skew"]),
               "Banda "+str(result["skew_band"]))
        yield ("Exceso K-3 "+fmt(result["excess"]),
               "EE_K "+fmt(result["se_excess"]),
               "Banda "+str(result["excess_band"]))
        yield "Compatible con normal" if result["compatible"] else "Indicadores fuera de banda"
        yield "Incluir cero no demuestra normalidad"
    else:
        yield "Estadistico "+fmt(result["stat"])
        if request["method"]=="ks":
            yield ("D+ "+fmt(result["D1"]),"D- "+fmt(result["D2"]),
                   "D "+fmt(result["D"]))
            for row in result["filas"]:
                yield ("x "+fmt(row[0]),"F_n- "+fmt(row[1]),
                       "F_n "+fmt(row[2]),"F0 "+fmt(row[3]))
                yield ("Dif+ "+fmt(row[4]),"Dif- "+fmt(row[5]))
                if len(row)>6:
                    yield "F0- "+fmt(row[6])
            if "reference" in result:
                critical,above=result["reference"]
                yield ("VALOR CRITICO REFERENCIAL", "NO CALIBRADO PARA PARAMETROS ESTIMADOS",
                       "D critico clasico "+fmt(critical),
                       "D supera la referencia" if above else "D no supera la referencia",
                       "Comparacion sin decision inferencial")
        elif request["method"]=="runs":
            yield ("n1 "+str(result["n1"]),"n2 "+str(result["n2"]),
                   "R "+str(result["stat"]),"Empates excluidos "+str(result["excluded"]))
            yield ("E(R) "+fmt(result["mean"]),"Var(R) "+fmt(result["variance"]),
                   "Colas "+fmt(result["lower"])+" / "+fmt(result["upper"]))
            if result["z"] is not None:
                yield "Z sin CC "+fmt(result["z"])+"; p con CC"
        elif request["method"]=="signs":
            yield ("Signos + "+str(result["positive"]),"Signos - "+str(result["negative"]),
                   "Ceros "+str(result["zeros"]))
        elif request["method"]=="wilcoxon":
            yield ("W+ "+fmt(result["wplus"]),"W- "+fmt(result["wminus"]),
                   "Ceros "+str(result["zeros"]),"Rangos "+str(result["ranks"]))
        elif request["method"]=="mann":
            yield ("U1 "+fmt(result["u1"]),"U2 "+fmt(result["u2"]),
                   "R1 "+fmt(result["rank1"]),"R2 "+fmt(result["rank2"]),
                   "Z "+fmt(result["z"]),"Z con CC "+fmt(result["zc"]))
        elif "ranks" in result:
            yield "Rangos/sumas "+str(result["ranks"])
        yield "Region "+str(result["critical"])
        bound=result.get("lim_p")
        yield "p "+(bound if bound and bound[:1] in ("<",">") else
                    fmt(result["p"]) if result["p"] is not None else "sin calibrar")
        if result["p"] is None:
            yield "Sin decision inferencial"
        else:
            yield "Se rechaza H0" if result["reject"] else "No se rechaza H0"
    yield "Fuente "+request["source"]


def view(session,record):
    request,result,_=record
    while True:
        key=V.menu("Resultado SUB 02",("1 Rapido 2 Desarrollo","3 Interpretacion 4 Teoria",
                                    "5 Modo examen","6 Solo resultado","12 Opciones guardado","0 Volver")).lower()
        if key in ("0","x"):
            return
        if key=="6":
            request,result,_=record
            if request["method"]=="shape":
                lines=(request["title"],"AS "+fmt(result["skew"]),
                       "Exceso "+fmt(result["excess"]),
                       "Compatible con normal" if result["compatible"] else "Indicadores fuera de banda")
            else:
                lines=(request["title"],result["method"],"Estadistico "+fmt(result["stat"]),
                       "p "+(fmt(result["p"]) if result.get("p") is not None else "sin calibrar"),
                       "Sin decision inferencial" if result.get("p") is None else
                       "Se rechaza H0" if result["reject"] else "No se rechaza H0")
            V.report("Solo resultado",lines)
        elif key=="12":
            try:
                R.offer(session,record)
            except (V.Cancel,ValueError,MemoryError) as error:
                print(str(error) or "Guardado cancelado; resultado disponible")
        elif key in ("1","2","3","4","5"):
            detail=tuple(summary(request,result))
            if request["method"]=="shape" and key in ("2","5"):
                lines=(("1 Datos y convencion","n = "+str(result["n"]),result["method"],
                       "2 Formula")+FORMULAS["shape"]+
                       ("3 Sustitucion y limites",)+detail+
                       ("4 Interpretacion","La banda es aproximada; incluir cero no demuestra normalidad."))
            elif key in ("2","5"):
                lines=("1 Hipotesis y datos",request["hypothesis"],request["design"],
                       "2 Nivel alfa "+fmt(request["alpha"]),
                       "3 Estadistico y ley",result["method"],request["assumptions"],
                       "4 Region critica "+str(result.get("critical")),
                       "5 Calculos y decision")+detail+("6 Conclusion",
                       "Bajo los supuestos indicados." if result.get("p") is not None else
                       "Diagnostico descriptivo sin p calibrada.")
            elif key=="3":
                lines=(request["hypothesis"],result["method"])+detail
            elif key=="4":
                lines=FORMULAS[request["method"]]+(request["assumptions"],result["method"],
                       "Exacta o aproximada segun tamano y empates.")
            else:
                lines=detail
            if key=="5":
                lines+=("Formula y simbolos",)+FORMULAS[request["method"]]
            V.report(("Rapido","Desarrollo","Interpretacion","Teoria","Modo examen")[int(key)-1],
                     lines)
