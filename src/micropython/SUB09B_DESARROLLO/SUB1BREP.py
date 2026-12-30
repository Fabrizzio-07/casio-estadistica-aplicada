"""Presentation of planning and Pearson results without implicit saving."""
import FVIEW as V
import SUBRAM as R
from SUBMOD import fmt


def pearson_conclusion(res):
    if res["p"] is None:
        return "Sin decision Pearson calibrada; revisar esperadas."
    if res.get("kind")=="independencia":
        return ("Evidencia de asociacion entre variables." if res["reject"] else
                "Sin evidencia suficiente de asociacion entre variables.")
    if res.get("kind")=="homogeneidad":
        return ("Evidencia de diferencias entre distribuciones poblacionales." if res["reject"] else
                "Sin evidencia suficiente de diferencias entre distribuciones poblacionales.")
    return "Discrepancia con H0." if res["reject"] else "Discrepancia insuficiente con H0."


def pearson_result(req,res):
    lines=("Chi2 observado = "+fmt(res["stat"]),"gl = "+str(res["df"]))
    if res["p"] is not None and res["critical"] is not None:
        lines+=("Alfa = "+fmt(req["alpha"]),"Critico derecha = "+fmt(res["critical"]),
                "Rechazo: Chi2 > "+fmt(res["critical"]),"p = "+fmt(res["p"]),
                "p < alfa" if res["p"]<req["alpha"] else "p >= alfa",
                "Rechazar H0" if res["reject"] else "No rechazar H0")
    else:
        lines+=("p y critico no calibrados","Sin region ni decision inferencial")
    return lines+(pearson_conclusion(res),)


def table_sections(req,res):
    rows=res["rows"]; r=len(rows); c=len(rows[0]); n=sum(res["row_totals"])
    independent=res.get("kind")=="independencia"
    sections=[
        ("1 Contraste",("Independencia" if independent else "Homogeneidad",
            "H0: A y B independientes" if independent else
            "H0: distribuciones iguales entre poblaciones",
            "H1: A y B asociadas" if independent else
            "H1: alguna distribucion poblacional difiere",
            req["hypothesis"],req.get("alternative",""),
            "Alfa = "+fmt(req["alpha"]),"r=%d c=%d n=%d"%(r,c,n),
            "Supuestos: muestreo aleatorio; observaciones independientes.",
            "Chi2 aproximada solo con Eij >= 5.")),
        ("2 Observadas",tuple("O fila %d: "%(i+1)+" ".join(fmt(v) for v in row)
                              for i,row in zip(range(r),rows))),
        ("3 Margenes",tuple("O%d. = %s"%(i+1,fmt(v)) for i,v in zip(range(r),res["row_totals"]))+
                       tuple("O.%d = %s"%(j+1,fmt(v)) for j,v in zip(range(c),res["col_totals"]))+
                       ("Total n = "+fmt(n),)),
        ("4 Esperadas",("Eij=Oi.*O.j/n",)+tuple(
            "E%d%d=(%s*%s)/%s=%s"%(i+1,j+1,fmt(res["row_totals"][i]),
                                  fmt(res["col_totals"][j]),fmt(n),fmt(res["expected"][i][j]))
            for i in range(r) for j in range(c))),
        ("5 Aportes",("Aij=(Oij-Eij)^2/Eij",)+tuple(
            "A%d%d=(%s-%s)^2/%s=%s"%(i+1,j+1,fmt(rows[i][j]),fmt(res["expected"][i][j]),
                                     fmt(res["expected"][i][j]),fmt(res["contributions"][i][j]))
            for i in range(r) for j in range(c))),
        ("6 Contraste",("Chi2=sum Aij = "+fmt(res["stat"]),
                       "gl=(r-1)(c-1)=(%d-1)(%d-1)=%d"%(r,c,res["df"]),
                       "Ley H0: Chi2(%d) aprox."%res["df"])+pearson_result(req,res)),
        ("7 Conclusion",(pearson_conclusion(res),))]
    if res["p"] is None:
        bad=tuple("E%d%d=%s < 5"%(i+1,j+1,fmt(res["expected"][i][j]))
                  for i in range(r) for j in range(c) if res["expected"][i][j]<5)
        sections.append(("8 Advertencia",bad+(res.get("warning") or "Aproximacion invalida",
                         "Chi2 es solo descriptivo.",
                         "Fisher 2x2 disponible." if r==c==2 else
                         "Reagrupar categorias con sustento o usar otro metodo verificado.")))
    if "fisher" in res:
        sections.append(("9 Fisher",("Fisher exacta [A] p = "+fmt(res["fisher"]),)))
    return tuple(sections)


def table_pages(req,res):
    blocks=[]
    for number,(title,lines) in zip(range(1,10),table_sections(req,res)):
        blocks.extend((number,title)); blocks.extend(lines)
    return tuple(blocks)


def summary(req,res):
    yield req["title"]; yield req["hypothesis"]; yield "Alfa "+fmt(req["alpha"])
    if req["type"]=="pearson" and "original" not in res:
        for line in pearson_result(req,res): yield line
        if res.get("warning"): yield res["warning"]
        if "fisher" in res: yield "Fisher exacta [A] p "+fmt(res["fisher"])
        return
    for line in req["trace"]: yield line
    if req["type"]=="power":
        yield "Delta "+fmt(res["delta"])
        yield "n1 %d n2 %d"%(res["n1"],res["n2"]) if "n1" in res else "n "+str(res["n"])
        yield "Beta calculada "+fmt(res["beta"]); yield "Potencia "+fmt(res["power"])
        yield "P(rechazo|H0) "+fmt(res.get("attained",req["alpha"]))
        yield "P(rechazo|H1) "+fmt(res["power"])
        if "se" in res: yield "EE piloto "+fmt(res["se"])
        if "df" in res and "ncp" in res:
            yield "Modelo "+res["model"]
            yield "gl = n-1 = "+fmt(res["df"])
            yield "No centralidad (mu1-mu0)/EE = "+fmt(res["ncp"])
            yield "Criticos t bajo H0 "+str(res["cuts"])
            yield "Bajo H1: t no central; beta=P(no rechazo|H1)"
        if res.get("previous") is not None: yield "Potencia n previo "+fmt(res["previous"])
        if "mirror" in res:
            yield "Theta1 opuesta "+fmt(res["mirror"][0])+" Potencia "+fmt(res["mirror"][1])
        if "cost" in res: yield "Costo total "+fmt(res["cost"])
    elif req["type"]=="margin":
        yield "n1 %d n2 %d"%(res["n1"],res["n2"]) if "n1" in res else "n "+str(res["n"])
        yield "Margen pedido "+fmt(res["requested"])
        yield "Margen alcanzado "+fmt(res["margin"])
    elif req["type"]=="finite":
        for name in ("N","n","estimate","se","law","df","critical"):
            if name in res and res[name] is not None:
                yield name+" "+fmt(res[name])
        if res.get("operation")!="ic" and res.get("stat") is not None:
            yield "Estadistico "+fmt(res["stat"])
            yield "p "+fmt(res["p"])
            yield "Rechazar H0" if res["reject"] else "No rechazar H0"
        if "ci" in res: yield "IC CPF aprox. "+str(res["ci"])
        if res.get("description"): yield res["description"]
    else:
        for line in pearson_result(req,res): yield line
        if "original" in res:
            yield "Agrupacion "+str(res["groups"])
            for i,(o,e) in zip(range(len(res["rows"])),res["rows"]):
                yield "Clase %d O=%s E=%s A=%s"%(i+1,fmt(o),fmt(e),fmt(res["contributions"][i]))
                yield "(%s-%s)^2/%s=%s"%(fmt(o),fmt(e),fmt(e),fmt(res["contributions"][i]))
        if res.get("warning"): yield res["warning"]


def view(session,record):
    req,res,_=record
    while True:
        key=V.menu("Resultado SUB 01B",("1 Rapido 2 Desarrollo","3 Interpretacion 4 Teoria",
                                     "5 Modo examen","6 Solo resultado","12 Opciones guardado","0 Volver")).lower()
        if key in ("0","x"): return
        if key=="12":
            try: R.offer(session,record)
            except (V.Cancel,ValueError,MemoryError) as error:
                print(str(error) or "Guardado cancelado; resultado disponible")
        elif key in ("1","2","3","4","5","6"):
            if req["type"]=="pearson" and "original" not in res:
                if key in ("2","5"):
                    V.report("Desarrollo" if key=="2" else "Modo examen",table_pages(req,res),True)
                elif key=="3":
                    V.report("Interpretacion",(req["hypothesis"],req.get("alternative",""),
                                                 pearson_conclusion(res)))
                elif key=="4":
                    V.report("Teoria",("Eij=Oi.*O.j/n","Chi2=sum (Oij-Eij)^2/Eij",
                                      "gl=(r-1)(c-1)","Aprox. requiere Eij>=5"))
                else:
                    V.report("Solo resultado" if key=="6" else "Rapido",tuple(summary(req,res)))
                continue
            lines=tuple(summary(req,res))
            if key in ("2","5"):
                lines=("1 Hipotesis",req["hypothesis"],"2 Nivel alfa "+fmt(req["alpha"]),
                       "3 Modelo y supuestos")+tuple(req["trace"])+("4 Region y ley",
                       "5 Calculo y decision")+lines+("6 Conclusion",
                       "Resultado condicionado al diseno y modelo.")
            elif key=="3":
                lines=(req["hypothesis"],)+tuple(pearson_result(req,res) if req["type"]=="pearson" else lines)
            elif key=="4": lines=tuple(req["trace"])
            V.report(("Rapido","Desarrollo","Interpretacion","Teoria","Modo examen",
                      "Solo resultado")[int(key)-1],lines)
