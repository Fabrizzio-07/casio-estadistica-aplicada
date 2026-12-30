"""Five views of one immutable descriptive probability result."""
import FVIEW as V
import SUBRAM as R
import SUBDTHEO as T
from SUBMOD import fmt

def text(value):
    if value is None:return "no identificado"
    if isinstance(value,(tuple,list)):
        return "("+", ".join(text(v) for v in value)+")"
    if isinstance(value,dict):
        return ", ".join(str(k)+":"+text(value[k]) for k in sorted(value))
    return fmt(value)

def summary(request,result):
    yield request["title"]
    yield "Procedencia "+request.get("source","U")
    yield "Origen "+request.get("origin","entrada")
    for line in result.get("quick",()):yield line
    if result.get("warning"):yield "Aviso: "+result["warning"]

def developed(request,result):
    yield "1 Modelo y datos"
    yield request["title"]
    yield request.get("origin","Entrada")
    for line in result.get("model",()):yield line
    yield "2 Procedimiento"
    for line in result.get("formula",()):yield line
    yield "3 Sustitucion"
    for line in result.get("substitution",()):yield line
    yield "4 Calculo"
    for line in result.get("quick",()):yield line
    yield "5 Interpretacion"
    for line in result.get("interpretation",()):yield line
    if result.get("warning"):yield "Aviso: "+result["warning"]

def theory(request,result):
    if result.get("family") in T.CARDS:
        for line in T.card(result["family"]):yield line
    for line in result.get("theory",()):yield line
    if result.get("warning"):yield "Aviso: "+result["warning"]

def view(session,record):
    while True:
        R.check(session,record)
        key=V.menu("Resultado SUB 03",("1 Rapido 2 Desarrollo","3 Interpretacion 4 Teoria",
                                      "5 Modo examen","6 Solo resultado","12 Opciones guardado","0 Volver")).lower()
        if key in ("0","x"):return
        if key=="6":
            request,result,_=record
            V.report("Solo resultado",tuple(summary(request,result)))
        elif key=="12":
            try:
                R.offer(session,record)
            except (V.Cancel,ValueError,MemoryError) as error:
                print(str(error) or "Guardado cancelado; resultado disponible")
        elif key in ("1","2","3","4","5"):
            request,result,_=record
            if key=="1":lines=summary(request,result)
            elif key=="5" and result.get("exam"):
                V.report("Modo examen",result["exam"],True)
                continue
            elif key in ("2","5"):lines=developed(request,result)
            elif key=="3":lines=result.get("interpretation",())+("Aviso: "+result["warning"],) if result.get("warning") else result.get("interpretation",())
            else:lines=theory(request,result)
            V.report(("Rapido","Desarrollo","Interpretacion","Teoria","Modo examen")[int(key)-1],lines)
