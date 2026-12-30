import DECAL as M
import DEINF as I
import DEREP as R
import FVIEW as V


def select(title, values):
    if len(values)==1:
        return values[0]
    page = 0
    total = (len(values)+3)//4
    while True:
        print(title[:15]+(" %d/%d" % (page+1,total) if total>1 else ""))
        for i in range(page*4,min((page+1)*4,len(values))):
            print("%d %s" % (i+1,values[i]))
        key = V.ask("Opcion: ").lower()
        if key in ("0","x"):
            raise V.Cancel()
        if key=="a":
            page = max(0,page-1)
        elif key=="f":
            page = min(total-1,page+1)
        else:
            try:
                i = int(key)
                if 1<=i<=len(values):
                    return values[i-1]
            except ValueError:
                pass


def targets(fit):
    role = 0
    mode = "trat"
    if fit["design"]==2:
        mode = select("ESTIMANDO",("A","B","celda","A dentro de B","B dentro de A"))
        if mode in ("A","B"):
            levels = sorted(fit["parts"][int(mode=="B")][0])
            label = "Marginal "+mode
            source = mode
        else:
            levels = sorted(fit["cells"][0])
            label = "Media celda A/B"
            source = "Celdas"
            if mode != "celda":
                fixed_axis = int(mode=="A dentro de B")
                fixed = select("Fija nivel",sorted(fit["parts"][fixed_axis][0]))
                levels = [key for key in levels if key[fixed_axis]==fixed]
                label = mode+" "+str(fixed)
                source = "Simple"
            mode = "celda"
    else:
        roles = M.ROLES[fit["design"]]
        chosen = select("FACTOR",roles)
        role = roles.index(chosen)
        source = chosen
        levels = sorted(fit["parts"][role][0])
        label = "Media "+chosen
    return label, source, role, levels, {key:I.weights(fit,mode,key,role) for key in levels}


def choose_level(levels, title):
    titles = [R.name(level) for level in levels]
    return levels[titles.index(select(title,titles))]


def batch_pairs(levels, start, stop):
    chosen = []
    count = 0
    for i in range(len(levels)-1):
        for j in range(i+1,len(levels)):
            if start<=count<stop:
                chosen.append((levels[i],levels[j]))
            count += 1
            if count>=stop:
                return chosen
    return chosen


def prepare(fit,order=None):
    if order is None:
        order = V.bounded("1 Pares 2 Media 3 Efecto\n4 Contraste 5 Mejor",1,5)
    if order==4:
        role = 0
        if fit["design"] in (1,3):
            roles = M.ROLES[fit["design"]]
            role = roles.index(select("PESOS SOBRE MEDIAS",roles))
        keys = sorted(I.basis(fit,role)[0])
        w = {key:V.number("Peso "+R.name(key),default=0) for key in keys}
        w = {key:value for key,value in w.items() if value}
        if abs(sum(w.values()))>1e-10*sum(abs(value) for value in w.values()):
            raise ValueError("Contraste: pesos suman 0")
        return ("single","Contraste lineal",w,role,V.bounded("m Bonf (1 nominal)",1,1000,1),False,True)
    if order==3 and fit["design"]==2 and V.confirm("Efecto AB de celda?"):
        key = choose_level(sorted(fit["cells"][0]),"Celda A/B")
        return ("single","Efecto AB "+R.name(key),I.interaction(fit,*key),0,
                V.bounded("m Bonf (1 nominal)",1,1000,1),False,True)
    label, source, role, levels, w = targets(fit)
    if order==1:
        method = ("lsd","protegido","bonf")[V.bounded("1 LSD 2 Proteg 3 Bonf",1,3,3)-1]
        all_pairs = V.bounded("1 Un par 2 Todos",1,2,2)==2
        if all_pairs:
            total = len(levels)*(len(levels)-1)//2
            batches = (total+7)//8
            pos = V.bounded("Lote de 8 pares",1,batches,1)-1 if batches>1 else 0
            pairs = batch_pairs(levels,pos*8,(pos+1)*8)
            family = total
            batch = (pos+1,batches)
        else:
            first = choose_level(levels,"Primero")
            second = choose_level(levels,"Segundo")
            pairs = I.pair_list(levels,first,second)
            family = V.bounded("m pares de familia",1,1000,1) if method=="bonf" else 1
            batch = (1,1)
        return ("pairs",label,w,pairs,method,role,source,family,batch)
    if order==5:
        maximize = V.bounded("1 Maximiza 2 Minimiza",1,2,1)==1
        means = I.basis(fit,role)[2]
        values = {j:sum(ww*means[k] for k,ww in w[j].items()) for j in levels}
        best = (max if maximize else min)(values.values())
        tied = [j for j in levels if values[j]==best]
        key = tied[0]
        return ("best",label,key,tied,w,role,levels,maximize,source)
    key = choose_level(levels,label)
    prediction = False
    m = 1
    if order==3:
        if source=="Simple":
            center = {cell:1/len(levels) for cell in levels}
            w = I.subtract(w[key],center)
            label = "Efecto simple"
        else:
            w = I.effect(fit,w[key],role)
            label = "Efecto vs mu"
    else:
        w = w[key]
        if (fit["design"]==0 or source=="Celdas" or source=="Simple") and len(w)==1:
            prediction = V.bounded("1 IC media 2 IP Y",1,2,1)==2
        if prediction:
            label = "IP nueva Y"
    if not prediction:
        m = V.bounded("m Bonf (1 nominal)",1,1000,1)
    return ("single",label+" "+R.name(key),w,role,m,prediction,order==3)


def level_name(field, code, labels):
    label = labels.get(field,{}).get(code)
    return "%s %s (%s)" % (field,label,code) if label else "%s nivel %s" % (field,code)


def describe(fit, key, role, source, labels):
    if type(key)==tuple:
        return tuple(level_name(field,code,labels) for field,code in zip(fit["fields"],key))
    axis = int(source=="B") if fit["design"]==2 else role
    return (level_name(fit["fields"][axis],key,labels),)


def family_request(request):
    return (request[0]=="pairs" and request[4]=="bonf") or (request[0]=="single" and request[4]>1)


def report(fit, request, alpha, detail, labels=None, family_alpha=None,best_pairs=True):
    labels = labels or {}
    mode = request[0]
    if mode=="single":
        _, label, weights, role, family, prediction, test = request
        yield (("Alfa familia " if family>1 else "Alfa ")+R.q(alpha),"Familia m "+str(family))
        result = I.contrast(fit,weights,alpha,family,role,prediction)
        for item in R.interval(label,result,alpha,detail,test,(fit,weights,role,family,prediction)):
            yield item
    elif mode=="pairs":
        _, label, targets, pairs, method, role, source, family, batch = request
        m = family if method=="bonf" else 1
        yield (label,method+" m="+str(m),"Lote %d/%d"%batch,
               ("Alfa familia " if method=="bonf" else "Alfa ")+R.q(alpha))
        if method!="bonf":
            yield "LSD sin control global"
        if detail:
            yield ("Diferencia: primero", "menos segundo.",
                   "Familia: pares del", "estimando indicado.")
            if method=="protegido":
                yield ("Paso previo: F global", "del efecto comparado", "debe ser significativa.")
        for i,j,result in I.comparisons(fit,targets,pairs,alpha,method,role,source,family):
            weights = I.subtract(targets[i],targets[j]) if detail else None
            for item in R.interval(R.name(i)+" - "+R.name(j),result,alpha,detail,True,
                                   (fit,weights,role,m,False)):
                yield item
    else:
        _, label, best, tied, targets, role, levels, maximize, source = request
        yield ("Mejor obs. (max Y)" if maximize else "Mejor obs. (min Y)",)+describe(fit,best,role,source,labels)
        if len(tied)>1:
            yield "Empate: "+", ".join(R.name(x) for x in tied)
        value = I.contrast(fit,targets[best],alpha,role=role)
        for item in R.interval("IC nominal "+R.q(100*(1-alpha))+"%",value,alpha,detail,False,
                               (fit,targets[best],role,1,False)):
            yield item
        yield "IC de media elegida. Superioridad: ver pares simultaneos."
        if detail and best_pairs:
            level = alpha if family_alpha is None else family_alpha
            yield ("Pares vs mejor", "Alfa familia "+R.q(level),"Cuenta todos los pares")
            pairs = [(best,x) for x in levels if x!=best]
            family = len(levels)*(len(levels)-1)//2
            for i,j,row in I.comparisons(fit,targets,pairs,level,"bonf",role,family=family):
                for item in R.interval(R.name(i)+" - "+R.name(j),row,level,False):
                    yield item
