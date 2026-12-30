import FVIEW as V
import RGFIT as M
import RGREP as R

TOPICS = ("Ajuste", "ANOVA regresion", "t individual", "Hipotesis lineal",
          "F parcial", "IC e IP", "Seleccion", "Supuestos", "Graficos")
NAMES = ("1 Ajuste 2 ANOVA", "3 t 4 Hipotesis Rb", "5 F parcial 6 IC/IP",
         "7 Seleccion 8 Sup.", "9 Graficos 0 Volver")


from EXER09 import subset


class Menu:
    def __init__(self,session,pick):
        self.session,self.pick = session,pick
        self.data,self.config = None,None
        self.topic,self.alpha = 0,.05
        self.requests,self.summaries = {},{}
        self.fresh = False
        self.chosen = None
        self.checked = set()

    def choose_data(self):
        data = self.pick(self.session,("REG","SER"),True)
        if data is None:
            return False
        if self.data is not None and data is not self.data:
            self.checked.clear()
        self.data = data
        self.config = M.defaults(data) if self.fresh else self.session.reg_specs.get(data[0],M.defaults(data))
        self.requests.clear()
        self.summaries.clear()
        self.chosen = None
        return True

    def set_config(self,config):
        M.yx(self.data,config)
        self.config = config
        self.session.reg_specs[self.data[0]] = config
        self.requests.clear()
        self.summaries.clear()
        self.checked.clear()
        self.chosen = None

    def intercept(self,initial=False):
        if self.data is None and not self.choose_data():
            return False
        old = self.config
        title = "Actual: con b0" if old[0] else "Actual: sin b0"
        choice = V.menu(title,("1 Con intercepto","2 Sin intercepto","0 Volver"))
        if choice not in ("1","2"):
            return False
        config = (choice=="1",old[1],old[2])
        if config != old:
            if not initial and self.session.result(("reg04",old),self.data) is not None:
                M.fit(self.session,self.data,config)
                self.session.results.pop((("reg04",old),self.data[0],self.data[1]),None)
            self.set_config(config)
        else:
            self.session.reg_specs[self.data[0]] = config
        return True

    def level(self,force=False):
        self.alpha = V.checked_alpha(self.alpha,self.checked,self.topic,force)

    def configure(self):
        import FEDIT
        if self.data is None and not self.choose_data():
            return
        k = self.data[3][0]
        key = V.menu("COLUMNAS DEL MODELO",("1 X originales","2 Recetas X", "0 Volver"))
        if key=="1":
            intercept = bool(V.bounded("Intercepto 1 si 0 no",0,1,1))
            specs = tuple((i+1,"x",None) for i in subset(k,"Columnas X"))
        elif key=="2":
            _,intercept,specs = FEDIT.regression_config(k)
        else:
            return
        log_y = V.bounded("1 Y 2 Ln(Y)",1,2,1)==2
        self.set_config((intercept,specs,log_y))

    def summary(self):
        import RGSUM as S
        summary,uses = S.request(self.topic)
        for topic in uses:
            self.summaries[topic] = summary
            self.requests.pop(topic,None)
        return bool(uses)

    def load(self):
        if self.topic in self.summaries:
            return True
        if self.data is None and self.topic<=6:
            key = V.menu("ORIGEN EN RAM",("1 ID o captura","2 Resumen","0 Volver"))
            if key=="2":
                return self.summary()
            if key!="1":
                return False
        if self.data is None and not self.choose_data():
            return False
        if self.fresh:
            accepted=self.intercept(True)
            self.fresh=not accepted
            return accepted
        return self.data[0] in self.session.reg_specs or self.intercept(True)

    def options(self):
        key = V.menu("OPCIONES REG",("1 Otro ID 2 Columnas/Y","3 Otra consulta 4 Alfa",
                                    "5 Resumen 6 Usar selec.","7 Filas 8 Guardar", "9 Matrices 10 Resumen nuevo","0 Volver"))
        if key=="1":
            self.choose_data()
        elif key=="2":
            self.configure()
        elif key=="10":
            self.summaries.clear()
            self.requests.clear()
            self.checked.clear()
            self.summary()
        elif key=="3":
            self.requests.pop(self.topic,None)
            self.checked.discard(self.topic)
            if self.topic==7:
                self.chosen = None
        elif key=="4":
            self.level(True)
        elif key=="5":
            self.summary()
        elif key=="6":
            self.candidate(True)
        elif key=="7":
            self.summaries.pop(self.topic,None)
            self.requests.pop(self.topic,None)
        elif key in ("8","9"):
            if self.data is None:
                raise ValueError("Activa filas REG o SER")
            model = M.fit(self.session,self.data,self.config)
            if key=="8":
                from FBOOK import save
                save(self.session,"regresion",self.data,self.config,model)
            else:
                from TSOUT import matrices
                full = M.rows_model(model,self.data,self.config)
                V.report("Matrices REG",matrices(model,full["X"],full["Y"]))

    def candidate(self,apply=False):
        if self.chosen is None:
            raise ValueError("Ejecuta seleccion primero")
        chosen = self.chosen[0]
        if chosen is None:
            chosen = subset(len(self.config[1]),"Subconjunto Z")
        if not apply:
            V.report("Candidato",self.candidate_report(chosen))
            return
        config = self.candidate_config(chosen)
        if not config[0] and not config[1]:
            raise ValueError("Modelo nulo: Yhat=0; sin beta")
        M.fit(self.session,self.data,config)
        self.set_config(config)
        print("Modelo activo actualizado")

    def candidate_config(self,chosen):
        return self.config[0],tuple(self.config[1][j] for j in chosen),self.config[2]

    def candidate_report(self,chosen):
        score = self.chosen[1].get(chosen)
        if score is None:
            return ("Candidato sin ajuste valido",)
        cfg = self.candidate_config(chosen)
        model = M.fit(self.session,self.data,cfg) if cfg[0] or cfg[1] else score
        return R.candidate(model,cfg,score)

    def selection(self,detail):
        import RGSEL
        if not self.config[1]:
            raise ValueError("Configura los candidatos X")
        if 7 not in self.requests:
            method = ("todos","stepwise","t","forward","backward")[V.bounded(
                "1 Todos 2 Stepwise 3 t\n4 Forward 5 Backward",1,5,2)-1]
            enter = V.alpha(.05,"Alfa entrada") if method in ("stepwise","t","forward") else .05
            remove = V.alpha(.10,"Alfa salida") if method in ("stepwise","backward") else .10
            y,columns = M.yx(self.data,self.config)
            result = RGSEL.selection(y,columns,method,enter,remove,self.config[0])
            self.requests[7] = (method,enter,remove)
            self.chosen = result
        method,enter,remove = self.requests[7]
        final = self.chosen[0]
        result = self.candidate_report(final) if final is not None else ()
        return R.selection(self.chosen,self.config,method,enter,remove,detail,result)

    def graphic(self,model,detail):
        import RGDIA
        if 9 not in self.requests:
            self.requests[9] = RGDIA.choose_graph(self.data)
        view,x,join = self.requests[9]
        plot = RGDIA.graphic(model,self.data,view,x,join,self.config)
        return RGDIA.graph_rows(plot) if detail else plot

    def results(self,detail):
        k = self.topic
        summary = self.summaries.get(k)
        if k==7:
            return self.selection(detail)
        if k==5 and summary is not None:
            from PC4CAL import partial
            self.level()
            return R.partial(partial(*summary,alpha=self.alpha),detail,False)
        model = summary if summary is not None else M.fit(self.session,self.data,self.config)
        config = (model["intercept"],(),False) if summary is not None else self.config
        if k==1:
            if detail and summary is None:
                import MATRIX
                from PC4CAL import matvec
                full = M.rows_model(model,self.data,config)
                tx = MATRIX.transpose(full["X"])
                model = model.copy()
                model["XtX"],model["XtY"] = MATRIX.mul(tx,full["X"]),matvec(tx,full["Y"])
            return R.fit_report(model,config,detail)
        if k==2:
            self.level()
            return R.anova(model,self.alpha,detail)
        if k==5:
            if k not in self.requests:
                for j,spec in zip(range(len(config[1])),config[1]):
                    print("%d %s"%(j+1,M.recipe(spec)))
                keep = subset(len(config[1]),"Columnas que siguen")
                if len(keep)>=len(config[1]):
                    raise ValueError("Elige subconjunto propio")
                self.requests[k] = keep
            self.level()
            result = M.reduced(self.session,self.data,config,model,self.requests[k],self.alpha)
            return R.partial(result,detail,True,config[1],self.requests[k])
        if k in (3,4,6):
            import RGINF as I
            if k==6:
                if k not in self.requests:
                    self.requests[k] = I.interval_request(model,None if summary is not None else self.data,config)
                self.level()
                return I.interval(model,config,self.requests[k],self.alpha,detail)
            if k not in self.requests:
                self.requests[k] = I.hypothesis_request(model,k==3)
            if self.requests[k] is not None:
                self.level()
            return I.hypothesis(model,self.requests[k],self.alpha,detail,k==3)
        if k==8:
            import RGDIA
            if k not in self.requests:
                self.requests[k] = RGDIA.ask(self.data)
            mode, method = self.requests[k]
            if mode in ("2","3","4") or (mode,method)==("1",1):
                self.level()
            return RGDIA.report(model,self.data,self.config,self.requests[k],self.alpha,detail)
        return self.graphic(model,detail)

    def run(self,single=False):
        while True:
            try:
                if not self.topic:
                    if single:
                        return None
                    key = V.menu("REGRESION",NAMES).lower()
                    if key in ("0","x"):
                        return None
                    if key in ("1","2","3","4","5","6","7","8","9"):
                        self.topic = int(key)
                    continue
                title = TOPICS[self.topic-1]
                if self.config is not None and self.topic not in self.summaries:
                    print("Con intercepto" if self.config[0] else "Sin intercepto")
                key = V.menu(title,("1 Rapido 2 Desarrollo","3 Teoria 4 Alfa",
                                    "5 Intercepto 6 Modelo" if self.topic==7 else "5 Intercepto",
                                    "8 Opciones 10 Interpretacion","11 Modo examen 0 Volver")).lower()
                if key in ("0","x"):
                    self.topic = 0
                elif key=="3":
                    from RGTHEO import CARDS
                    V.report(title,CARDS[self.topic])
                elif key=="8":
                    self.options()
                elif key=="4":
                    self.level(True)
                elif key=="5":
                    self.intercept()
                elif key=="6" and self.topic==7:
                    action = V.menu("MODELO SELECCIONADO",("1 Consultar", "2 Aplicar", "0 Volver"))
                    if action in ("1","2"):
                        self.candidate(action=="2")
                elif key in ("1","2","10","11") and self.load():
                    result = self.results(key in ("2","11"))
                    if self.topic==9 and key=="1":
                        return result
                    from FBOOK import reporter
                    V.report("Interpretacion" if key=="10" else "Modo examen" if key=="11" else title,
                             result,store=reporter(self.session,title,self.data))
            except V.Cancel:
                print("Operacion cancelada")
            except (ValueError,OverflowError,ZeroDivisionError) as exc:
                self.requests.pop(self.topic,None)
                print(exc)
