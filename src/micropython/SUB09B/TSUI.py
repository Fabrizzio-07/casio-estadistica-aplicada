import FDATA as D
import FVIEW as V
import TSCORE as S
import TCAL

TOPICS = ("Esquema y periodo", "Signif. estacional", "Medias moviles e IE", "Y* y componentes",
          "Tendencia", "Pronosticos e IC/IP", "Validacion train/test", "Supuestos", "Graficos")


class Menu:
    def __init__(self, session, pick):
        self.session, self.pick = session, pick
        self.data = None
        self.topic = 0
        self.cfg = S.config()
        self.level,self.checked = .05,set()
        self.method = "dummy"
        self.steps = None
        self.mode = "point"
        self.split = None
        self.graph = 1
        self.scenario = None
        self.dummy = ((),False)
        self.last_test = None
        self.cycle_method = "docente"
        self.seas_options = self.seas_active = self.selected_fit = None
        self.diagnostic = 1
        self.candidates = None
        self.guided_season = None

    def select(self):
        if self.data is not None:
            return True
        chosen = self.pick(self.session, ("SER", "REG"), True)
        if chosen is None:
            return False
        meta = chosen[3]
        if chosen[2] == "REG":
            meta = self.session.time_meta.get(chosen[0])
            if meta is None:
                if not V.confirm("Filas cronologicas?"):
                    return False
                import FEDIT
                meta = (chosen[3][0],) + FEDIT.metadata("SER", (0, 4, 1, 0, "paso"))[1:]
                self.session.time_meta[chosen[0]] = meta
        self.use(chosen,meta)
        return True

    def use(self, chosen, meta):
        self.data = S.Data(chosen,meta)
        if self.data.p==1:
            self.cfg = self.cfg[:6]+(True,)+self.cfg[7:]
        self.steps = (self.data.last + 1,)
        n = min(16, self.data.n - 1)
        self.split = (n, self.data.n - n, False)

    def reset(self):
        self.data = None
        self.cfg = S.config()
        self.scenario = None
        self.dummy = ((),False)
        self.last_test = None
        self.seas_options = self.seas_active = self.selected_fit = None
        self.diagnostic = 1
        self.candidates = None
        self.guided_season = None
        self.checked.clear()

    def fit(self):
        if self.selected_fit is not None and self.selected_fit["cfg"]==self.cfg:
            return self.selected_fit
        key = ("serie", self.cfg)
        result = self.session.result(key, self.data.data)
        if result is None:
            idx = None if self.cfg[6] else self.indices()
            result = S.fit(self.data, self.data.n, self.cfg, idx)
            self.session.remember(key, self.data.data, result)
        return result

    def indices(self):
        key = ("ie", self.cfg[:3])
        idx = self.session.result(key, self.data.data)
        if idx is None:
            idx = S.indices(self.data, self.data.n, *self.cfg[:3])
            self.session.remember(key, self.data.data, idx)
        return idx

    def compare(self):
        from TSVALID import validate
        n, count, positive_scale = self.split
        key = ("test", self.cfg, self.split, self.level, self.dummy,self.candidates)
        result = self.session.result(key, self.data.data)
        if result is None:
            result = validate(self.data,n,count,self.cfg,self.level,positive_scale,self.dummy,self.candidates)
            self.session.remember(key, self.data.data, result)
        self.last_test = (n, count, self.level, result)
        return result

    def run(self):
        while True:
            try:
                if not self.topic:
                    choice = V.menu("SERIES TEMPORALES", ("1 Esquema 2 Estac.",
                                  "3 MM/IE 4 Y* y C/I", "5 Tend. 6 Pronostico",
                                  "7 Test 8 Supuestos", "9 Graficos 10 Soluc.", "0 Volver")).lower()
                    if choice in ("0","x"):
                        return None
                    if choice in ("1","2","3","4","5","6","7","8","9"):
                        self.topic = int(choice)
                    elif choice=="10":
                        from TSXUI import exam
                        exam(self)
                    continue
                if self.topic == 6:
                    from TSFCUI import run
                    run(self)
                    continue
                if self.data:
                    print("#%d %s %s"%(self.data.data[0],"Mult" if self.cfg[0] else "Adit", "Y" if self.cfg[6] else "Y*"))
                choice = V.menu(TOPICS[self.topic - 1], ("1 Rapido 2 Desarrollo",
                                "3 Teoria 4 Alfa", "8 Opciones 0 Volver","11 Modo examen")).lower()
                if choice in ("0","x"):
                    self.topic = 0
                elif choice == "3":
                    import TSTHEO
                    V.view(TSTHEO.CARDS[self.topic] + TSTHEO.ORDER)
                elif choice == "8":
                    self.options()
                elif choice == "4":
                    self.level = V.checked_alpha(self.level,self.checked,self.topic,True)
                elif choice in ("1", "2","11") and self.select():
                    if self.topic == 9 and choice == "1":
                        return self.graph_data()
                    if self.topic in (2,5,7) or self.topic==8 and self.diagnostic<=2:
                        self.level = V.checked_alpha(self.level,self.checked,self.topic)
                    if self.topic==4:
                        from TSOUT import cycle_report
                        V.report("Ciclo e irregular",cycle_report(self.data,self.fit(),self.cycle_method,choice!="1"))
                    elif choice=="11":
                        from FBOOK import reporter
                        V.report("Modo examen",self.report(True),
                                 store=reporter(self.session,"Series "+TOPICS[self.topic-1],self.data.data))
                    else:
                        V.view(self.report(choice == "2"))
            except V.Cancel:
                print("Operacion cancelada")
            except (ValueError, OverflowError, ZeroDivisionError) as error:
                print(error)

    def options(self):
        choice = V.menu("OPCIONES", ("1 Cambiar conjunto", "2 Esquema y modelo",
                        "3 Alfa 4 Opc. vista", "5 Config. 6 Biblio.", "0 Volver"))
        if choice == "1":
            self.reset()
            self.select()
        elif choice == "2":
            self.configure()
        elif choice == "3":
            self.level = V.checked_alpha(self.level,self.checked,self.topic,True)
        elif choice == "4":
            self.local_options()
        elif choice == "5":
            from TSXUI import show_config
            show_config(self)
        elif choice=="6":
            from FBOOK import menu
            menu(self.session,self)

    def configure(self):
        from TSXUI import configure
        configure(self)

    def local_options(self):
        if self.topic == 2:
            method = V.bounded("1 ANOVA 2 KW 3 Dummy\n4 Configurar dummy", 1, 4, 3)
            self.method = ("anova", "kw", "dummy", "dummy")[method - 1]
            self.guided_season = "uno"
            if method==4 and self.select():
                from TSDS import settings
                self.seas_options = settings(self)
                self.seas_active = None
        elif self.topic==3 and self.select():
            from FBOOK import save
            save(self.session,"indices",self.data.data,self.cfg,self.indices())
        elif self.topic==4:
            self.cycle_method = ("docente","mm")[V.bounded("1 Docente 2 MMC REV06",1,2,1)-1]
        elif self.topic == 5 and self.select():
            self.trend_options()
        elif self.topic == 6 and self.select():
            self.forecast_options()
        elif self.topic == 7 and self.select():
            selection = V.menu("TEST", ("1 Corte y MAPE", "2 Modelo dummy", "3 Ver test previo", "0 Volver"))
            if selection == "1":
                n = V.bounded("n Train", 2, self.data.n-1, self.split[0])
                count = V.bounded("n Test", 1, self.data.n-n, self.data.n-n)
                self.split = (n, count, V.confirm("Y de razon para MAPE?"))
            elif selection == "2":
                self.dummy_options()
            elif selection == "3" and self.last_test:
                from TSREP import validation
                n, count, alpha, result = self.last_test
                V.view(validation(self.data, result, n, count, alpha, True))
        elif self.topic==8:
            self.diagnostic = V.bounded("1 Tendencia 2 Estac.\n3 Forma eT 4 Forma eE\n5 Forma Y",1,5,1)
        elif self.topic == 9:
            print("1 Y 2 Y y T 3 Y* y T")
            print("4 Prevision 5 Resid.")
            self.graph = V.bounded("6 Test 7 e estac.\n8 QQ estac.", 1, 8, self.graph)

    def trend_options(self):
        from TSXUI import trend_tools
        trend_tools(self)

    def dummy_options(self):
        choice = V.menu("MODELO DUMMY", ("1 Tendencia + dummies", "2 X + dummies", "0 Volver"))
        if choice in ("1","2"):
            size = V.bounded("Numero dummies (0 auto)", 0, min(4,self.data.p-1), 0)
            phases = tuple(V.bounded("Fase a incluir",1,self.data.p) for _ in range(size))
            self.dummy = (phases,choice == "2")

    def forecast_options(self):
        from TSFCUI import scope
        scope(self, choose_mode=True)

    def scenario_forecast(self, mode=None):
        from TSVALID import rlm, future_reg, dummy_fit, dummy_vector, point
        if mode is None:
            mode = "point" if self.mode == "both" else self.mode
        choice, raw_x = self.scenario
        if choice == "5":
            key = ("dummy-future",self.dummy)
            fit = self.session.result(key, self.data.data)
            if fit is None:
                fit = dummy_fit(self.data,self.data.n,*self.dummy)
                self.session.remember(key,self.data.data,fit)
            w = dummy_vector(self.data,fit,self.steps[0],raw_x)
            return fit, point(fit[0],w,mode,self.level)
        fit = self.session.result("rlm-future", self.data.data)
        if fit is None:
            fit = rlm(self.data, self.data.n)
            self.session.remember("rlm-future", self.data.data, fit)
        return fit, future_reg(self.data, fit, raw_x, mode, self.level)

    def forecast_report(self, detail, blocks=False):
        from TSREP import forecast_blocks, scenario_report, flat
        if self.scenario is None:
            rows = forecast_blocks(self.data, self.fit(), self.steps, self.mode, self.level, detail)
        else:
            rows = scenario_report(self, detail)
        return rows if blocks else flat(rows)

    def report(self, detail):
        import TSREP as R
        import TSSTAT
        if self.topic == 1:
            return R.scheme(self.data, detail)
        if self.topic == 2:
            if self.method=="dummy":
                from TSDS import diagnostic_model, report
                return report(diagnostic_model(self),self.level,detail)
            key = ("estacional", self.method, self.level)
            result = self.session.result(key, self.data.data)
            if result is None:
                result = TSSTAT.season(self.data, self.method, self.level)
                self.session.remember(key, self.data.data, result)
            sizes, test, sums = result
            if self.method=="anova":
                from TSDS import anova_model
                self.seas_active = anova_model(self.data)
            return R.season(self.method, sizes, test, sums, self.level, detail)
        if self.topic == 3:
            return R.indices(self.data, self.indices(), self.cfg, detail)
        if self.topic == 4:
            return R.components(self.data, self.fit(), detail)
        if self.topic == 5:
            return R.trend(self.data, self.fit(), self.level, detail)
        if self.topic == 6:
            return self.forecast_report(detail)
        if self.topic == 7:
            n, count, mape = self.split
            return R.validation(self.data, self.compare(), n, count, self.level, detail)
        if self.topic == 8:
            from TSXUI import diagnostic
            return diagnostic(self,detail)
        title, curves = self.graph_data()[:2]
        return [title] + [name+" "+(R.num(step) if self.graph==8 else self.data.date(step))+" "+R.num(y)
                          for name, group in curves for step, y in group]

    def graph_data(self):
        if self.graph in (7,8):
            from TSDS import graphic
            return graphic(self,self.graph==8)
        from TSGRAPH import request
        return request(self)
