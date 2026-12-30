import FVIEW as V
import RGFIT as M
import RGREP as R


def ask(data):
    key = V.menu("DIAGNOSTICO",("1 Normalidad 2 Rachas", "3 Varianza 4 Falta ajuste",
                                 "5 VIF/Rxx 6 Influencia", "7 Tabla e 8 e vs X", "9 Forma 0 Volver"))
    if key not in ("1","2","3","4","5","6","7","8","9"):
        raise V.Cancel()
    arg = None
    if key=="1":
        arg = V.bounded("1 JB 2 Distancia KS",1,2,1)
    elif key=="2" and data[2]!="SER" and not V.confirm("Filas en orden real?"):
        raise ValueError("Orden real necesario")
    elif key=="3":
        kind = V.bounded("1 Koenker 2 BP 3 Spear",1,3,1)
        x = V.bounded("X original (0=Yhat)",0,data[3][0],0) if kind==3 else None
        arg = kind,x
    elif key=="8":
        arg = V.bounded("X original",1,data[3][0]) if data[3][0] else None
        if arg is None:
            raise ValueError("Sin X originales")
    elif key=="9":
        arg = V.bounded("1 Residuos 2 Y cruda",1,2,1)
    return key,arg


def report(model,data,config,request,alpha,detail):
    import PC4CAL as C
    import PC4VAL as P
    key,arg = request
    errors = model["resid"]
    if key in ("1","2","3") and model["MSE"]<=0:
        raise ValueError("MSE cero: sin dispersion residual")
    if key=="9":
        from TSOUT import shape_report
        offset = int(data[2]=="SER")
        values = errors if arg==1 else [row[offset] for row in data[4]]
        for row in shape_report(values,detail):
            yield row
    elif key=="1":
        if arg==1:
            result = P.jarque_bera(errors,alpha)
            yield "JB orientativo (e)"
            for item in R.test(result):
                yield item
            if detail:
                yield ("H0 normalidad","H1 no normalidad","RR Chi2>=crit")
                yield ("Sesgo "+R.q(result["asimetria"]),"Curtosis "+R.q(result["curtosis"]))
        else:
            from KS import normal
            result = normal(errors,None,None,alpha,True,False)
            yield ("K-S descriptivo", "D "+R.q(result["D"]),"Ajuste induce dependencia")
        yield "Complementa con Q-Q"
    elif key=="2":
        result = P.runs(errors,alpha,1,2)
        yield ("Rachas (mediana)","R "+str(result["R"]),"RI %s RS %s"%(result["RI"],result["RS"]),
               R.ptext(result["p"],alpha)+(" R" if result["rechaza"] else " NR"))
        yield ("DW descriptivo",R.q(result["DW"]),"Rachas e: orientativo")
        if detail:
            yield ("H0 orden aleatorio","H1 patron de signos","RR p<=alfa; RNR resto")
            yield "n1=%d n2=%d"%(result["N1"],result["N2"])
    elif key=="3":
        kind,x = arg
        if kind==3:
            offset = int(data[2]=="SER")
            values = [row[x+offset] for row in data[4]] if x else model["fitted"]
            result = P.spearman(values,errors,alpha,fitted=not x)
            yield ("Spearman |e| aprox.","rho "+R.q(result["rho"]))
            if result["p"] is None:
                yield "Cola ND con |rho|=1"
                return
        else:
            full = M.rows_model(model,data,config)
            result = P.heteroscedasticity(full,alpha,kind==2)
            yield "BP, Chi2 aprox." if kind==2 else "Koenker, Chi2 aprox."
        for item in R.test(result):
            yield item
        if detail:
            if kind==3:
                yield ("H0 rho=0","H1 rho distinto de 0","RR |t|>=crit")
                yield "Rangos medios en empates"
            else:
                yield ("H0 varianza comun","H1 varianza variable","RR Chi2>=crit")
                yield "BP supone normalidad" if kind==2 else "n*R2 auxiliar de e^2"
    elif key=="4":
        result = C.lack_of_fit(M.rows_model(model,data,config),alpha)
        for item in R.test(result):
            yield item
        yield ("SSLF "+R.q(result["SSLF"]),"SSPE "+R.q(result["SSPE"]),"SSE "+R.q(result["SSE"]))
        if detail:
            yield ("H0 forma media valida","H1 falta de ajuste","RR F>=Fcrit")
            yield ("g configs="+str(result["g"]),"gl LF=g-p "+str(result["glLF"]),"gl PE=n-g "+str(result["glPE"]))
            yield "F=MSLF/MSPE="+R.q(result["MSLF"])+"/"+R.q(result["MSPE"])
    elif key=="5":
        _,cols = M.yx(data,config)
        check = P.multicollinearity(cols)
        yield "VIF auxiliares con b0"
        for i,item in zip(range(len(cols)),check["aux"]):
            yield (M.recipe(config[1][i]),"VIF "+R.q(item.get("VIF")),"Tol "+R.q(item.get("tol")))
        if detail:
            for i,row in zip(range(len(cols)),check["Rxx"]):
                yield "Rxx fila "+str(i+1)
                for j,r in zip(range(len(row)),row):
                    yield "%d,%d %s"%(i+1,j+1,R.q(r))
    elif key=="6":
        values,_ = C.diagnostics(M.rows_model(model,data,config))
        yield "Por fila: h, e*, Cook"
        for i,(h,e,cook) in zip(range(len(values)),values):
            yield ("Fila %d h %s"%(i+1,R.q(h)),"e* "+R.q(e),"Cook "+R.q(cook))
        if detail:
            yield "Leverage h=x'Inv*x"
            yield "Cook orienta influencia"
    elif key=="7":
        yield "En escala de ajuste"
        for i,estimate,e in zip(range(model["n"]),model["fitted"],errors):
            yield ("Fila %d Yhat %s"%(i+1,R.q(estimate)),"e "+R.q(e))
    else:
        yield "Diagnostico de forma"
        offset = int(data[2]=="SER")
        for row,e in zip(data[4],errors):
            yield ("X%d %s"%(arg,R.q(row[arg+offset])),"e "+R.q(e))
        yield "Usa grafico e vs X"


def graphic(model,data,key,x=None,join=False,config=None):
    errors = model["resid"]
    if key=="1":
        from KS import qq_normal
        points = qq_normal(errors)
        layers = [("Referencia",[points[0],points[-1]]),("Residuos",points)]
        ends = (R.q(points[0][0]),R.q(points[-1][0]))
        return graphic_args("Q-Q orientativo",layers,ends,(True,False),"Cuantil Normal","Residuo",False,(0,2))
    if key in ("5","6"):
        y,cols = M.yx(data,config)
        if key=="6" and len(cols)!=1:
            raise ValueError("Recta: requiere un regresor")
        coords = model["fitted"] if key=="5" else cols[0]
        lo,hi = min(coords),max(coords)
        a = min(range(len(coords)),key=lambda i:coords[i])
        b = max(range(len(coords)),key=lambda i:coords[i])
        line = [(lo,lo),(hi,hi)] if key=="5" else [(lo,model["fitted"][a]),(hi,model["fitted"][b])]
        layers = [("Referencia" if key=="5" else "Ajuste",line),("Observado",list(zip(coords,y)))]
        axis = "Y ajustada" if key=="5" else M.recipe(config[1][0])
        return graphic_args("Y vs "+axis,layers,(R.q(lo),R.q(hi)),(True,False),axis,
                            "ln(Y) observada" if config[2] else "Y observada",False,(0,2))
    if key=="2":
        coords = model["fitted"]
        label, axis = "e vs Yhat", "Y ajustada"
    elif key=="3":
        coords = range(1,model["n"]+1)
        label, axis = "e vs orden", "Orden observado"
    else:
        offset = int(data[2]=="SER")
        coords = [row[x+offset] for row in data[4]]
        label, axis = "e vs X%d"%x, "X%d original"%x
    return graphic_args(label,[("Residuos",list(zip(coords,errors)))],(R.q(min(coords)),R.q(max(coords))),
                        key=="3" and join,axis,"Residuo",True,(2,))


def graphic_args(title,layers,ends,join,x,y,zero,markers):
    return title,layers,ends,None,join,None,(x,y,zero,markers)


def choose_graph(data):
    key = V.menu("GRAFICOS DE REGRESION",("1 Q-Q 2 e vs ajuste", "3 e vs orden 4 e vs X",
                                          "5 Y vs Yhat 6 Recta", "0 Volver"))
    if key not in ("1","2","3","4","5","6"):
        raise V.Cancel()
    if key=="3" and data[2]!="SER" and not V.confirm("Filas en orden real?"):
        raise ValueError("Orden real necesario")
    join = key=="3" and V.confirm("Unir los puntos?")
    if key=="4" and not data[3][0]:
        raise ValueError("Sin X originales")
    return key,V.bounded("X original",1,data[3][0]) if key=="4" else None,join


def graph_rows(plot):
    yield (plot[0],plot[6][0]+" / "+plot[6][1])
    for name,points in plot[1]:
        yield name
        for x,y in points:
            yield ("x "+R.q(x),"y "+R.q(y))
