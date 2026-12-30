# Capture for proportions. Core confirmation and reporting are shared.
import FVIEW as V
import SUBCAP as C
import SUBDATA as D


def counts(session,kind,label):
    key = C.choose(label,("Conteos nuevos","Reusar tabla RAM"))
    if key==0:
        return C.capture(kind),()
    return C.stored(session,(kind,),False)


def run(session,scenario,target,interval=False):
    from SUBUI import prepare,ready,view
    category = target=="category"
    if category and not V.confirm("A/B excluyentes en una muestra?"):
        raise ValueError("Requiere categorias excluyentes")
    inputs = (counts(session,"category" if category else "count","Datos de proporcion"),)
    if target=="diffprop":
        inputs += (counts(session,"count","Segundo grupo"),)
    names = tuple(D.label(d,f)[0] for d,f in inputs)
    parameter = "pA/(pA+pB)" if category else "p1-p2" if target=="diffprop" else "p"
    req = {"target":target,"parameter":parameter,"label":(" / ".join(names),"proporcion"),
           "operation":"test","group_names":names,
           "null":.5 if target!="diffprop" else 0.,"conditions":(scenario,)}
    if category:
        req["method"] = "bin"
        req["tail"] = ("two","left","right")[C.choose("A vs B",("Diferente !=","A menor","A mayor"))]
        req["fixed_null"] = True
    elif target=="diffprop":
        req["method"] = "Newcombe" if interval else "Zprop2"
        if not interval:
            req["fixed_null"] = True
        prepare(req,interval)
    else:
        if interval:
            req["method"] = ("bin","Wilson")[C.choose("IC proporcion",("Exacto central [A]","Wilson [A]"))]
        prepare(req,interval)
        if not interval:
            _,n = D.summary(inputs[0][0])
            p0 = req["null"]
            recommend = "Binomial" if min(n*p0,n*(1-p0))<5 else "Z"
            choices = ("Zprop","bin") if recommend=="Z" else ("bin","Zprop")
            labels = {"bin":"Binomial [A]","Zprop":"Normal Z [D/U]"}
            req["method"] = choices[C.choose("Sugerido "+recommend,tuple(labels[m] for m in choices))]
    view(session,session.calculate(inputs,req,ready(req,inputs)))
