import DECAL as M
import DEREP as R
import FVIEW as V

TOPICS = M.DESIGNS + ("Pares e intervalos","Comparar disenos","Supuestos","Graficos","Teoria de disenos")
DEFAULT = (("Trat",),("Trat","Bloque"),("A","B"),("Trat","Fila","Col"))


class Menu:
    def __init__(self, session, pick):
        self.session = session
        self.pick = pick
        self.topic = 0
        self.active = None
        self.level = self.family_level = .05
        self.checked = set()
        self.requests = {}

    def run(self):
        while True:
            try:
                if not self.topic:
                    key = V.menu("EXPERIMENTOS",("1 DCA 2 DBCA","3 Factorial 4 DCL","5 Pares/IC 6 Comparar",
                                "7 Sup. 8 Graficos","9 Teoria 10 Resumen","11 SC CM F gl","0 Volver"))
                    if key in ("0","x","X"):
                        return None
                    if key in ("1","2","3","4","5","6","7","8","9"):
                        self.topic = int(key)
                    elif key=="10":
                        from DESUM5 import menu
                        menu(self.session)
                    elif key=="11":
                        from EXPAN8 import run
                        run(self.session)
                    continue
                title = TOPICS[self.topic-1]
                action = V.menu(title,("1 Rapido 2 Desarrollo","3 Teoria 4 Alfa","8 Opciones 0 Volver","11 Modo examen"))
                if action in ("0","x","X"):
                    self.topic = 0
                elif action=="3":
                    self.theory()
                elif action=="8":
                    self.options()
                elif action=="4":
                    self.alpha(True)
                elif action in ("1","2","11"):
                    if self.topic==9:
                        self.theory()
                    elif self.topic==6 or self.load():
                        detail = action in ("2","11")
                        if self.topic==8 and not detail:
                            return self.graph()
                        from FBOOK import reporter
                        data=self.active["data"] if self.active and self.topic!=6 else None
                        V.report(title,self.results(detail),detail and self.topic<=4,
                                 reporter(self.session,title,data))
            except V.Cancel:
                print("Operacion cancelada")
            except (ValueError,OverflowError,ZeroDivisionError) as error:
                print(error)

    def theory(self):
        import DETHEO as T
        if self.topic==9:
            T.catalog()
        else:
            V.report(TOPICS[self.topic-1],T.CARDS[self.topic])

    def options(self):
        key = V.menu("OPCIONES DE",("1 Cambiar datos/modelo","2 Alfa 3 Nueva consulta",
                                    "4 Precision 0 Volver"))
        if key=="1":
            if self.topic==6:
                self.active = None
                self.requests.pop(6,None)
                self.checked.discard(6)
            else:
                self.load(True)
        elif key=="2":
            self.alpha(True)
        elif key=="3":
            self.requests.pop(self.topic,None)
            self.checked.discard(self.topic)
            if self.topic==5:
                self.checked.discard("familia")
            if self.topic==8:
                self.requests.pop("graph",None)
        elif key=="4":
            R.DIGITS = V.bounded("Decimales 4..7",4,7,R.DIGITS)

    def alpha(self,force=False,family=False,multiplicity=1):
        if force and self.topic==5:
            family = V.bounded("1 Alfa puntual\n2 Alfa Bonferroni",1,2,1)==2
        if family:
            self.family_level = V.checked_alpha(self.family_level,self.checked,"familia",force,"Alfa familia",multiplicity)
        else:
            self.level = V.checked_alpha(self.level,self.checked,self.topic,force)

    def load(self, force=False):
        if self.topic<=4:
            design = self.topic-1
        elif self.active is not None and not force:
            return True
        else:
            design = V.bounded("1 DCA 2 DBCA 3 Fact 4 DCL",1,4)-1
        if not force and self.active is not None and self.active["design"]==design:
            return True
        labels = ("1 Elegir ID RAM","2 Captura estructurada")
        if design==2:
            labels += ("3 Resumen factorial",)
        route = V.menu(M.DESIGNS[design],labels+("0 Volver",))
        if route=="3" and design==2:
            from DECAP import summary
            new = summary()
        elif route in ("1","2"):
            if route=="1":
                data = self.pick(self.session,("EXP",))
            else:
                from DECAP import take
                data = take(self.session,design)
            if data is None:
                return False
            fields = DEFAULT[design]
            if not all(field in data[3] for field in fields) or (route=="1" and V.confirm("Cambiar columnas?")):
                from DEPOST import select
                pool = [f for f in data[3] if f not in ("Rep","Orden")]
                if len(pool)<len(fields):
                    raise ValueError("Faltan columnas para diseno")
                chosen = []
                for role in M.ROLES[design]:
                    field = select(role,pool)
                    chosen.append(field)
                    pool.remove(field)
                fields = tuple(chosen)
            new = self.model(data,design,fields)
        else:
            return False
        if self.active is not None:
            self.checked.clear()
        self.active = new
        self.requests = {}
        return True

    def model(self, data, design, fields):
        key = ("DE",design,tuple(fields))
        cached = self.session.result(key,data)
        if cached is None:
            cached = M.table(data,design,fields)
            self.session.remember(key,data,cached)
        return cached

    def compare_prepare(self):
        import DEINF as I
        from DEPOST import select
        full = self.active
        current = full["data"] if full else None
        if current is None or full["design"]==0 and not self.compatible(current):
            has_data = any(d[2]=="EXP" and self.compatible(d) for d in self.session.sets.values())
            existing = ("1 Elegir EXP RAM",) if has_data else ()
            route = V.menu("ORIGEN COMPARACION",existing+("2 Capturar DBCA","3 Capturar factorial","0 Volver"))
            if route=="1" and has_data:
                current = self.pick(self.session,("EXP",))
            else:
                from DECAP import take
                current = take(self.session,int(route)-1) if route in ("2","3") else None
            full = None
        if current is None:
            raise V.Cancel()
        available = (full["design"],) if full and full["design"] else self.compatible(current)
        options = ()
        if 1 in available:
            options += ("1 DCA vs DBCA",)
        if 2 in available:
            options += ("2 DCA vs factorial", "3 Un factor vs dos", "4 Aditivo vs con AB")
        if 3 in available:
            options += ("5 DCA o DBCA vs DCL",)
        if not options:
            raise ValueError("EXP requiere Trat/Bloque, A/B o Trat/Fila/Col")
        choice = V.menu("COMPARAR MODELOS",options+("0 Volver",))
        if choice not in tuple(item[0] for item in options):
            raise V.Cancel()
        design = 1 if choice=="1" else (3 if choice=="5" else 2)
        if full is None or full["design"]!=design:
            full = self.model(current,design,DEFAULT[design])
        fields = full["fields"]
        if self.active is None or self.active["design"]==0:
            self.active = full
        if choice=="4":
            return (I.additive(full),full)
        if choice=="5" and select("MODELO REDUCIDO",("DCA","DBCA"))=="DBCA":
            other = select("Bloque que se mantiene",fields[1:])
            return (self.model(full["data"],1,(fields[0],other)),full)
        factor = select("Factor que se mantiene",fields) if choice in ("2","3") else fields[0]
        reduced = self.model(full["data"],0,(factor,))
        return (reduced,I.additive(full) if choice=="3" else full)

    def compatible(self,data):
        return tuple(i for i in (1,2,3) if all(c in data[3] for c in DEFAULT[i]))

    def compare_report(self, request, detail):
        import DEINF as I
        reduced, full = request
        ratio, test = I.eff(reduced,full,self.level)
        def label(fit):
            return "Fact. aditivo" if fit["design"]==2 and len(fit["terms"])==2 else M.DESIGNS[fit["design"]]
        first = label(reduced)+" vs "+label(full)
        yield (first,"N %d (mismas filas)" % full["n"],"MSE red/comp "+R.q(ratio))
        if test:
            yield ("F parcial "+R.q(test["F"]),"gl %s,%s" % (test["gl1"],test["gl2"]),
                   "Fcrit "+R.q(test["crit"]),R.ptext(test["p"],self.level)+(" R" if test["rechaza"] else " NR"),
                   "Alfa "+R.q(self.level))
        else:
            yield "F parcial ND"
        for role, model in (("Red",reduced),("Comp",full)):
            fields = list(model["fields"])
            if model["design"]==2 and len(model["terms"])==3:
                fields.append("AB")
            yield (role+" "+label(model),"Incluye "+" + ".join(fields),
                   "SSE "+R.q(model["SSE"]),"gl E %d" % model["gl"],"MSE "+R.q(model["MSE"]))
        excluded = [field for field in full["fields"] if field not in reduced["fields"]]
        if full["design"]==2 and len(full["terms"])==3:
            excluded.append("AB")
        yield "Red omite "+", ".join(excluded)
        if ratio is not None:
            yield "Menor MSE en completo" if ratio>1 else ("Menor MSE en reducido" if ratio<1 else "MSE iguales")
        if test:
            yield "R: aportan extras" if test["rechaza"] else "NR: aporte incierto"
        if detail and test:
            yield ("H0: extras nulos","H1: algun extra !=0","RR F>=crit; RNR <")
            yield "F=(SSEr-SSEc)/q/MSEc"
            yield ("q "+R.q(test["gl1"]),"SSEr-SSEc "+R.q(reduced["SSE"]-full["SSE"]))
            yield ("CM adicional "+R.q((reduced["SSE"]-full["SSE"])/test["gl1"]),
                   "MSE completo "+R.q(full["MSE"]), "F "+R.q(test["F"]))
            yield ("Cociente simple MSEr", "/MSEc sin ajuste.", "Para igual estimando", "compara Var o EE.")

    def graph(self):
        import DEDIA
        if 8 not in self.requests:
            print("1 Perfil 2 Medias")
            print("3 e-Yhat 4 e-orden")
            print("5 QQ 6 Celdas")
            self.requests[8] = V.bounded("Vista 1..7 (7 grupos)",1,7,1)
        if "graph" not in self.requests:
            title, curves, labels, join = DEDIA.graph(self.active,self.requests[8])
            self.requests["graph"] = title,curves,labels,None,join
        return self.requests["graph"]

    def results(self, detail):
        if self.topic<=4:
            self.alpha()
            for item in R.tests(self.active,self.level,detail,detail):
                yield item
        elif self.topic==5:
            import DEPOST
            if 5 not in self.requests:
                self.requests[5] = DEPOST.prepare(self.active)
            req = self.requests[5]
            family = DEPOST.family_request(req)
            count = (req[7] if req[0]=="pairs" else req[4]) if family else 1
            self.alpha(family=family,multiplicity=count)
            best_pairs = getattr(self,"best_pairs",True)
            if req[0]=="best" and detail and best_pairs:
                size = len(req[6])
                self.alpha(family=True,multiplicity=size*(size-1)//2)
            data = self.active["data"]
            labels = self.session.labels.get(data[0],{}) if data else {}
            level = self.family_level if family else self.level
            for item in DEPOST.report(self.active,req,level,detail,labels,self.family_level,best_pairs):
                yield item
        elif self.topic==6:
            if 6 not in self.requests:
                self.requests[6] = self.compare_prepare()
            self.alpha()
            for item in self.compare_report(self.requests[6],detail):
                yield item
        elif self.topic==7:
            import DEDIA
            if 7 not in self.requests:
                self.requests[7] = V.bounded("1 Bartlett 2 JB\n3 Rachas 4 Forma",1,4,1)
            if self.requests[7]!=4:
                self.alpha()
            for item in DEDIA.report(self.active,self.requests[7],self.level,detail):
                yield item
        else:
            title, curves, _, _, _ = self.graph()
            yield title
            mode = self.requests[8]
            if mode in (1,6):
                for item in R.group_rows("Celda A/B",self.active["cells"],self.active["mu"]):
                    yield item
            else:
                for label, points in curves:
                    yield label+" (x,y)"
                    for x,y in points:
                        yield R.q(x)+" "+R.q(y)
