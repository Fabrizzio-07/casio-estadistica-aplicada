import ast
import builtins
import io
import math
import pathlib
import sys
import unittest
import re
import runpy
from contextlib import redirect_stdout
from fractions import Fraction
from types import ModuleType
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[2]
RELEASE = ROOT/'src/micropython/FINAL09'
MODULES = RELEASE if (RELEASE/'PC4CAL.py').is_file() else ROOT/'src/micropython/FINAL09'
sys.path.insert(0,str(MODULES))
import PC4CAL as c
import PC4DATA as data
import PC4PY as ui
import PC4VAL as val
import PC4SUP as sup
import KS
import STORE
import RACHAS


def casio_modules(answers=()):
    """Carga solo el paquete transferible con un inventario de builtins reducido."""
    keys=iter(answers)
    available=dict(vars(builtins))
    del available['enumerate']
    available['input']=lambda prompt='':next(keys)
    loaded={}

    def local_import(name,globals=None,locals=None,fromlist=(),level=0):
        if not level and (MODULES/(name+'.py')).is_file():
            return load(name)
        if not level and name=='math':
            return math
        raise ImportError(name)

    def load(name):
        if name not in loaded:
            path=MODULES/(name+'.py')
            module=ModuleType(name)
            module.__dict__['__builtins__']=available
            loaded[name]=module
            exec(compile(path.read_text('ascii'),str(path),'exec'),module.__dict__)
        return loaded[name]

    available['__import__']=local_import
    return load


def solve_exact(a,b):
    n=len(b)
    rows=[[Fraction(v) for v in row]+[Fraction(y)] for row,y in zip(a,b)]
    for j in range(n):
        k=next(i for i in range(j,n) if rows[i][j])
        rows[j],rows[k]=rows[k],rows[j]
        d=rows[j][j]
        rows[j]=[v/d for v in rows[j]]
        for i in range(n):
            if i!=j:
                d=rows[i][j]
                rows[i]=[v-d*w for v,w in zip(rows[i],rows[j])]
    return [row[-1] for row in rows]


class PC4Test(unittest.TestCase):
    def test_v2_reference_complete(self):
        m=c.fit(self.y,[self.x])
        self.assertEqual(m['XtX'],[[5,0],[0,10]])
        self.assertEqual(m['XtY'],[5,20])
        self.assertAlmostEqual(m['SSTc'],44)
        self.assertAlmostEqual(m['YtY'],49)
        self.assertAlmostEqual(m['SSR'],40)
        self.assertAlmostEqual(m['MSE'],4/3)
        t=c.hypothesis(m['beta'],m['cov'],m['gl'],[[0,1]],[1])
        self.assertAlmostEqual(t['t'],2.7386127875)
        self.assertFalse(t['rechaza'])
        self.assertTrue(c.hypothesis(m['beta'],m['cov'],m['gl'],[[0,1]],[1],tail=1)['rechaza'])
        self.assertAlmostEqual(c.fit(self.y,[self.x],False)['MSE'],2.25)
        s=c.series([38,41,42,39]*4,4,False)
        self.assertEqual(s['conteos'],[3,3,3,3])
        self.assertEqual(s['des'],[40]*16)
        self.assertEqual(s['T'],[40]*16)
        self.assertAlmostEqual(c.forecast(s,2),41,places=10)

    def test_v2_launcher_and_route(self):
        with patch.object(ui,'main') as main:
            runpy.run_path(str(MODULES/'PC4INI.py'))
        main.assert_called_once()
        sample=[5,7,6,8,7,9]*2
        with patch.object(ui.PANT,'choice',return_value=1), patch.object(ui,'alpha',return_value=.05),patch.object(ui,'contrast') as show:
            ui.season_tests(sample,2)
        self.assertEqual(show.call_args[0][0],'ANOVA por fase')
        with patch.object(ui.PANT,'choice',return_value=2),patch.object(ui,'alpha',return_value=.05),patch.object(ui.PANT,'notice') as show:
            ui.season_tests(sample,2)
        self.assertIn('Chi2 gl 1',show.call_args[0][0])

    def test_v2_runs_edges(self):
        for alt in (1,2,3):
            r=RACHAS.test([-1,0,1],alt=alt)
            self.assertEqual(r['p'],1)
            self.assertIsNone(r['Z'])
            self.assertIsNone(r['p_normal'])
        with self.assertRaises(ValueError):
            RACHAS.test([],mode=2)
        with self.assertRaises(ValueError):
            RACHAS.test([0,0,1])

    def test_v2_basic_jumps_at_top_level(self):
        for name in ('PC4REG','PC4SER','PC4DIAG','PC4DIST'):
            text=(ROOT/'src/casio-basic/txt'/f'{name}.txt').read_text('ascii')
            stack=[]
            labels=set()
            destinations=set()
            for raw in text.splitlines():
                if raw.startswith("'"):
                    continue
                line=re.sub(r'"[^"]*"','""',raw)
                if line.startswith('Lbl '):
                    self.assertFalse(stack,(name,raw,stack))
                    label=line.split()[1]
                    self.assertNotIn(label,labels)
                    labels.add(label)
                dest=re.search(r'\bGoto (\w+)$',line)
                if dest:
                    self.assertFalse(stack,(name,raw,stack))
                    destinations.add(dest.group(1))
                if 'Disps' in line:
                    self.assertTrue(line.endswith('Disps'),(name,raw))
                step=re.sub(r'^(?:Then|Else) +','',line)
                token=step.split(' ',1)[0]
                if token in ('If','Do','For','While'):
                    stack.append(token)
                if token in ('IfEnd','LpWhile','Next','WhileEnd'):
                    self.assertEqual(stack.pop(),{'IfEnd':'If','LpWhile':'Do','Next':'For','WhileEnd':'While'}[token])
            self.assertFalse(stack)
            self.assertLessEqual(destinations,labels)
            if name in ('PC4REG','PC4DIAG'):
                self.assertNotIn('List Ans[',text)
                for matrix in ('A','B'):
                    self.assertIn('Dim Mat '+matrix+'->List 6',text)
    x=[-2,-1,0,1,2]
    y=[-2,-2,1,2,6]

    def test_regression_both_and_anova(self):
        m=c.fit(self.y,[self.x])
        self.assertAlmostEqual(m['beta'][0],1)
        self.assertAlmostEqual(m['beta'][1],2)
        rows,f=c.anova(m,True)
        self.assertAlmostEqual(f['F'],30)
        self.assertAlmostEqual(rows[0][1]+rows[1][1],rows[2][1])
        self.assertAlmostEqual(m['R2'],10/11)
        no=c.fit(self.y,[self.x],False)
        self.assertAlmostEqual(no['SSE'],9)
        self.assertAlmostEqual(c.anova(no,False)[1]['F'],160/9)
        with self.assertRaises(ValueError):
            c.anova(no,True)
        by_products=c.from_products(5,1,True,m['XtX'],m['XtY'],m['YtY'])
        self.assertAlmostEqual(by_products['SSE'],4)
        self.assertNotIn('resid',by_products)

    def test_singular_missing_invalid_products(self):
        for y,cols in ((self.y,[self.x,self.x]),(self.y,[self.x[:-1]]),([1,2],[[3,4]])):
            with self.assertRaises(ValueError):
                c.fit(y,cols)
        with self.assertRaises(ValueError):
            c.from_products(10,1,True,[[10,0],[0,-1]],[0,2],2)

    def test_contrast_and_prediction(self):
        m=c.fit(self.y,[self.x])
        t=c.hypothesis(m['beta'],m['cov'],m['gl'],[[0,1]],[0])
        f=c.partial(44,4,5,1,2)
        self.assertAlmostEqual(t['t']**2,f['F'])
        self.assertAlmostEqual(t['p'],f['p'],places=7)
        joint=c.hypothesis(m['beta'],m['cov'],m['gl'],[[1,0],[0,1]],[1,1])
        self.assertAlmostEqual(joint['F'],3.75)
        nonzero=c.hypothesis(m['beta'],m['cov'],m['gl'],[[0,1]],[1])
        self.assertAlmostEqual(nonzero['t']**2,7.5)
        self.assertAlmostEqual(c.interval(m,[1,1])['EE']**2,.4)
        self.assertAlmostEqual(c.interval(m,[1,1],predict=True)['EE']**2,26/15)
        with self.assertRaises(ValueError):
            c.hypothesis(m['beta'],m['cov'],m['gl'],[[0,1],[0,1]],[1,1])

    def test_lack_of_fit_and_selection(self):
        m=c.fit([0,2,3,5,8,10],[[0,0,1,1,2,2]])
        r=c.lack_of_fit(m)
        self.assertAlmostEqual(r['SSPE'],6)
        self.assertAlmostEqual(r['SSLF'],4/3)
        self.assertAlmostEqual(r['F'],2/3)
        cols=[[-3,-2,-1,0,1,2,3,4],[1,-1,0,1,-1,0,1,-1]]
        y=[3*x+d for x,d in zip(cols[0],[0,.2,-.1,.15,-.2,.4,-.1,.3])]
        for method in ('forward','backward','stepwise','t'):
            selected,rows,events=c.selection(y,cols,method)
            self.assertEqual(selected,(0,))
            self.assertTrue(events)
        _,rows,_=c.selection(y,cols,'todos')
        self.assertEqual(len(rows),4)
        self.assertAlmostEqual(rows[(0,1)]['Cp'],3)
        self.assertAlmostEqual(rows[(0,)]['Cp'],rows[(0,)]['SSE']/rows[(0,1)]['MSE']-8+4)

    def test_series(self):
        pattern=[-2,1,2,-1]
        y=[40+pattern[i%4] for i in range(16)]
        a=c.series(y,4,False)
        self.assertEqual(a['E'],pattern)
        self.assertAlmostEqual(c.forecast(a,1),38)
        m=c.series([40+5*pattern[i%4] for i in range(16)],4,True)
        self.assertAlmostEqual(sum(m['E'])/4,1)
        self.assertAlmostEqual(c.forecast(m,2),45)
        self.assertEqual(c.time_codes(4),[-1.5,-.5,.5,1.5])
        self.assertEqual(c.time_codes(5),[-2,-1,0,1,2])
        self.assertEqual(c.time_codes(3,1),[1,2,3])
        with self.assertRaises(ValueError):
            c.series([-1]*16,4,True)
        with self.assertRaises(ValueError):
            c.series([1,2,3],4,False)

    def test_pc4_26_1(self):
        # FB405 PC4 26-1, pregunta 1. Decimales originales como enteros /100.
        y=[320,450,470,420,500,570,670,780,690,700,930,940,1070,1160,1450,1220]
        x1=[50,53,63,69,82,100,113,130,150,181,217,229,240,243,249,254]
        x2=[740,510,390,140,220,700,1310,1640,510,290,620,320,240,490,1010,670]
        x3=[740,540,491,193,360,1400,2960,4264,1530,1049,2690,1465,1152,2381,5029,3403]
        exact=[[Fraction(1),Fraction(v),Fraction(w,100),Fraction(z,100)]
               for v,w,z in zip(x1,x2,x3)]
        yy=[Fraction(v,100) for v in y]
        tx=list(zip(*exact))
        gram=[[sum(x*y for x,y in zip(a,b)) for b in tx] for a in tx]
        rhs=[sum(x*y for x,y in zip(a,yy)) for a in tx]
        beta=solve_exact(gram,rhs)
        m=c.fit(yy,[x1,[v/100 for v in x2],[v/100 for v in x3]])
        for a,b in zip(m['beta'],beta):
            self.assertAlmostEqual(a,float(b))
        sse=sum((v-sum(a*b for a,b in zip(row,beta)))**2 for v,row in zip(yy,exact))
        self.assertAlmostEqual(m['SSE'],float(sse))
        q=c.hypothesis(m['beta'],m['cov'],m['gl'],[[0,1,0,0],[0,0,0,1]],[2,1])
        self.assertTrue(q['rechaza'])
        self.assertEqual(q['gl2'],12)

    def test_pc4_26_1_summary(self):
        # Pregunta 2. MSE y R2 publicados están redondeados.
        for k,mse,r2 in ((2,11.2902,.633333),(4,4.09944,.89645)):
            sse=mse*(12-k-1)
            sst=sse/(1-r2)
            self.assertAlmostEqual(sst,277.123,delta=.03)

    def test_store_cancel_preserves_old(self):
        obj={'beta':[1]}
        ui.SLOTS[0]=obj
        with patch.object(ui.PANT,'choice',return_value=1),patch.object(ui,'enum',return_value=1),patch.object(ui,'yes',return_value=False):
            ui.save({'beta':[2]})
        self.assertIs(ui.SLOTS[0],obj)
        with patch('builtins.input',return_value='x'),redirect_stdout(io.StringIO()):
            with self.assertRaises(ui.Cancel):
                ui.vector('Y')
        STORE.reset()
        STORE.add('L1',[1,2,3])
        with patch('builtins.input',side_effect=['2','0','1']),redirect_stdout(io.StringIO()) as out:
            copied=ui.vector('Y')
        self.assertIn('1  n=3',out.getvalue())
        self.assertIn('RAM PYTHON; no STAT',out.getvalue())
        copied[0]=99
        self.assertEqual(STORE.list_by_slot(1),[1,2,3])

    def test_entry_menu(self):
        with patch('builtins.input',side_effect=['1','1','1','5','1','1','-2','-2','1','2','6',
                '1','-2','-1','0','1','2','2','1','0','0','0']),redirect_stdout(io.StringIO()) as out:
            ui.main()
        self.assertIn('Ajuste PC4',out.getvalue())
        self.assertEqual(out.getvalue().count('Numero observaciones'),1)
        self.assertEqual(out.getvalue().count('Observacion 5/5'),2)

    def test_v3_numeric_vector_and_cancel(self):
        STORE.reset()
        with patch.dict(data.LAST_VECTORS,clear=True),redirect_stdout(io.StringIO()) as out:
            with patch('builtins.input',side_effect=['1','3','4','5','6','2','0','2','0']):
                self.assertEqual(data.read_vector('Muestra'),[4,5,6])
            self.assertIn('Observacion 2/3',out.getvalue())
            for keys in (['1','3','9','x'],['2','x'],
                         ['1','3','7','8','9','2','0','2','x']):
                with patch('builtins.input',side_effect=keys):
                    with self.assertRaises(data.Cancel):
                        data.read_vector('Muestra')
                self.assertEqual(STORE.list_by_slot(2),[4,5,6])
            with patch('builtins.input',return_value='3'):
                self.assertEqual(data.read_vector('Muestra'),[4,5,6])

    def test_v3_dataset_cancel_edit_and_reuse(self):
        initial=([1,2,3],[[2,3,9]])
        with patch.object(data,'LAST_DATA',initial),redirect_stdout(io.StringIO()):
            with patch('builtins.input',side_effect=['1','3','1','1','7','6','5','1','4','x']):
                with self.assertRaises(data.Cancel):
                    data.dataset()
            self.assertIs(data.LAST_DATA,initial)
            with patch('builtins.input',side_effect=['3','2','1','2','5','0','2']):
                self.assertEqual(data.dataset(),([1,2,3],[[2,5,9]]))
            self.assertEqual(initial,([1,2,3],[[2,3,9]]))

    def test_v3_matrix_capture_atomic(self):
        with patch.dict(data.LAST_VECTORS,{'R fila 1':[9,8]},clear=True),redirect_stdout(io.StringIO()):
            with patch('builtins.input',side_effect=['1','1','2','1','x']):
                with self.assertRaises(data.Cancel):
                    data.read_matrix('R fila ',2,2)
            self.assertEqual(data.LAST_VECTORS,{'R fila 1':[9,8]})
            with patch('builtins.input',side_effect=['1','1','2','1','3','4']):
                self.assertEqual(data.read_matrix('R fila ',2,2),[[1,2],[3,4]])

    def test_v3_selection_keeps_data_and_comparison(self):
        with patch.object(data,'dataset',return_value=(self.y,[self.x])) as get_data, \
             patch.object(ui,'SELECTION_DATA',None),patch.dict(ui.SELECTION_RESULTS,clear=True), \
             patch.object(ui.PANT,'choice',side_effect=[1,2,3,1,3,2,4,1,4,2,0]), \
             patch.object(ui.PANT,'notice') as notice,patch.object(ui,'num',side_effect=[.03,.15,.04,.12,.07]), \
             patch.object(ui,'yes',return_value=False):
            ui.select_models()
            get_data.assert_called_once_with(require_x=True)
            self.assertEqual(set(ui.SELECTION_RESULTS),set(ui.METHODS))
            self.assertEqual(ui.SELECTION_RESULTS['stepwise'][2:],(.03,.15))
            pages=[line for call in notice.call_args_list for line in call[0][0]]
            self.assertIn('Iteracion 1',pages)
            self.assertIn('Misma Y y mismas filas',pages)
            self.assertTrue(any(line.startswith('Cp ') for line in pages))
            for label in ('SSE_R ','MSE completo ','Beta ','EE beta '):
                self.assertTrue(any(line.startswith(label) for line in pages),label)

    def test_v4_basic_adjustment_matches_diagnostic(self):
        folder=ROOT/'src/casio-basic/txt'
        reg=(folder/'PC4REG.txt').read_text('ascii').splitlines()
        diag=(folder/'PC4DIAG.txt').read_text('ascii').splitlines()
        self.assertFalse(any(line.startswith("'") for line in reg[1:]))
        self.assertEqual(reg.count('Lbl W'),1)
        for instruction in ('Fill(1,Mat S)','Trn Mat X*Mat X->Mat T','Mat T^<-1>*Mat R->Mat W'):
            self.assertIn(instruction,diag)
            self.assertIn(instruction,reg)
        order=['Augment(Mat S,Mat V)->Mat X','Trn Mat X*Mat X->Mat T','Trn Mat X*Mat U->Mat R',
               'Det Mat T=0=>Goto 9','Mat T^<-1>*Mat R->Mat W','Mat T^<-1>->Mat S',
               'Mat S->Mat T','Mat U-Mat X*Mat W->Mat Z','Mat Ans[1,1]->E','E/L->B']
        positions=[reg.index(line) for line in order]
        self.assertEqual(positions,sorted(positions))

    def test_v4_lack_of_fit_table_and_contrast(self):
        model=c.fit([0,2,3,5,8,10],[[0,0,1,1,2,2]])
        r=c.lack_of_fit(model)
        for key,value in {'n':6,'g':3,'SSPE':6,'SSLF':4/3,'SSE':22/3,'glPE':3,
                          'glLF':1,'glE':4,'MSPE':2,'MSLF':4/3,'F':2/3}.items():
            self.assertAlmostEqual(r[key],value)
        self.assertAlmostEqual(r['p'],.4740213885)
        self.assertAlmostEqual(r['crit'],10.127964486,places=6)
        self.assertFalse(r['rechaza'])
        self.assertEqual(ui.MODE,2)
        with patch.object(ui.PANT,'choice',side_effect=[1,1,0]),patch.object(ui,'alpha',return_value=.05), \
             patch.object(ui.PANT,'notice') as notice:
            ui.residual_tests(model)
        lines=notice.call_args[0][0]
        for line in ('n 6','g 3','SSPE (SC) 6.0000','SSLF (SC) 1.3333','SSE (SC) 7.3333',
                     'glPE 3','glLF 1','glE 4','MSPE (CM) 2.0000','MSLF (CM) 1.3333',
                     'F calculada 0.6667','F(1,3)','Alfa 0.0500','P-valor 0.4740','No rechazar H0'):
            self.assertIn(line,lines)
        self.assertLess(lines.index('SSE (SC) 7.3333'),lines.index('CONTRASTE'))

    def test_v4_reconstructed_anova_shows_global_f(self):
        with patch.object(ui.PANT,'choice',side_effect=[4,2]),patch.object(ui,'enum',side_effect=[12,2]), \
             patch.object(ui,'yes',side_effect=[True,True]),patch.object(ui,'num',side_effect=[11.2902,.633333]), \
             patch.object(ui,'alpha',return_value=.05),patch.object(ui.PANT,'notice') as notice:
            ui.summary()
        lines=notice.call_args[0][0]
        expected={'SSE (SC)':101.6118,'SSR (SC)':175.5110,'SST (SC)':277.1228,
                  'MSR (CM)':87.7555,'MSE (CM)':11.2902,'F calculada':7.7727,
                  'R2':.6333,'R2 ajustado':.5519}
        for label,value in expected.items():
            self.assertIn(label+' %.4f'%value,lines)
        for line in ('glR 2','glE 9','glT 11','CONTRASTE GLOBAL','H0: pendientes=0',
                     'H1: al menos uno !=0','Alfa 0.0500','F(2,9)','Rechazar H0'):
            self.assertIn(line,lines)
        self.assertTrue(any(line.startswith('Valor critico ') for line in lines))
        self.assertTrue(any(line.startswith('P-valor ') for line in lines))

    def test_v4_quick_can_page_development_without_refitting(self):
        model=c.fit(self.y,[self.x])
        with patch.object(ui,'MODE',1),patch.object(c,'anova',wraps=c.anova) as calculate:
            shown=[]
            def page(lines,prompt='Opcion: '):
                self.assertLessEqual(len(lines),6)
                self.assertTrue(all(len(s)<=22 for s in lines))
                shown.extend(lines)
                if '1 Ver desarrollo' in lines:
                    return '1'
                return '9' if '9 Sig' in lines else '0'
            with patch.object(ui.PANT,'ask',side_effect=page):
                ui.show_anova(model,True,.05)
            calculate.assert_called_once_with(model,True,.05)
        self.assertIn('SSR (SC) 40.0000',shown)
        self.assertIn('F calculada 30.0000',shown)
        self.assertIn('CONTRASTE GLOBAL',shown)

    def test_v4_contrast_development_terms(self):
        model=c.fit(self.y,[self.x])
        with patch.object(ui,'enum',side_effect=[5,1,2]),patch.object(ui,'yes',return_value=True), \
             patch.object(ui,'num',side_effect=[44,4]),patch.object(ui,'alpha',return_value=.05), \
             patch.object(ui.PANT,'notice') as notice:
            ui.compare_summary()
        lines=notice.call_args[0][0]
        for line in ('SSE_R 44','SSE_C 4','SC extra 40','CM extra 40.0000',
                     'MSE completo 1.3333','F calculada 30.0000'):
            self.assertIn(line,lines)
        r=c.hypothesis(model['beta'],model['cov'],model['gl'],[[0,1]],[1])
        self.assertAlmostEqual(r['estimado'][0],2)
        self.assertEqual(r['referencia'],[1])
        self.assertAlmostEqual(r['cov_R'][0][0],2/15)
        r=c.interval(model,[1,1])
        self.assertEqual((r['gl'],r['alfa']),(3,.05))
        self.assertAlmostEqual(r['margen'],r['t crit']*r['EE'])

    def test_v4_vif_and_aporte_fields(self):
        with patch.object(ui.PANT,'choice',side_effect=[4,4,2,0]),patch.object(ui.PANT,'notice') as notice:
            ui.residual_tests(c.fit(self.y,[self.x]))
        lines=notice.call_args[0][0]
        for line in ('Regresor X1','VIF 1.0000','Tolerancia 1.0000','SC extra 40.0000',
                     'SSE completo 4.0000','R2 parcial 0.9091','Observacion 1'):
            self.assertIn(line,lines)

    def test_v5_transferable_imports_and_builtins(self):
        modules={p.stem for p in MODULES.glob('*.py')}
        for path in MODULES.glob('*.py'):
            tree=ast.parse(path.read_text('ascii'),filename=str(path),feature_version=(3,5))
            for node in ast.walk(tree):
                if isinstance(node,ast.Name):
                    self.assertNotEqual(node.id,'enumerate',path.name)
                if isinstance(node,ast.Import):
                    self.assertTrue(all(a.name in modules | {'math','casioplot','FDATOS'} for a in node.names),path.name)
                if isinstance(node,ast.ImportFrom):
                    self.assertEqual(node.level,0,path.name)
                    self.assertIn(node.module,modules | {'math'},path.name)

    def test_v5_launcher_without_enumerate(self):
        for mode in ('1','2'):
            keys=['1','1','1','5','1','1','-2','-2','1','2','6',
                  '1','-2','-1','0','1','2','2',mode,'9','0','0','0']
            load=casio_modules(keys)
            with redirect_stdout(io.StringIO()) as out:
                load('PC4INI')
            self.assertNotIn('enumerate',load('PC4PY').__dict__['__builtins__'])
            self.assertIn('Ajuste PC4',out.getvalue())
            self.assertIn('Beta 0 = 1.0000' if mode=='1' else 'Beta 1 = 2.0000',out.getvalue())
            model=load('PC4CAL').fit(self.y,[self.x],mode=='1')
            self.assertEqual(model['X'][0],[1,-2] if mode=='1' else [-2])

    def test_v5_transformation_pipeline_without_enumerate(self):
        keys=['1','1','2','1','1','2','2','2','2','4','2','1','3','1','2','4','1']
        restricted=casio_modules(keys)('PC4PY')
        x=[-3,-2,-1,0,1,2,3,4,5,6]
        cat=[1,2,2,1,2,1,1,2,1,2]
        y=[math.exp(2+.1*v+.2*(k==2)+.03*v*v+.04*v*(k==2)) for v,k in zip(x,cat)]
        with patch.object(restricted.DATA,'dataset',return_value=(y,[x,cat])),redirect_stdout(io.StringIO()):
            model=restricted.raw()
        self.assertEqual((model['n'],model['k'],model['p']),(10,4,5))
        self.assertEqual(model['X'][1],[1,-2,1,4,-2])
        for got,want in zip(model['beta'],[2,.1,.2,.03,.04]):
            self.assertAlmostEqual(got,want)
        self.assertEqual(model['origen_y'],y)
        self.assertEqual(model['origen_x'],[x,cat])

    def test_v5_without_enumerate_matrices_lof_and_prediction(self):
        restricted=casio_modules()('PC4PY')
        calc=restricted.CAL
        fit=calc.fit([0,2,3,5,8,10],[[0,0,1,1,2,2]])
        with patch.object(restricted.PANT,'choice',side_effect=[1,2,3,0,1,1,0]), \
             patch.object(restricted,'alpha',return_value=.05),patch.object(restricted.PANT,'notice') as notice:
            restricted.results(fit)
            restricted.residual_tests(fit)
        lines=[line for call in notice.call_args_list for line in call[0][0]]
        for label in ('X (fila,col.)','XtX (fila,col.)','cov (fila,col.)','fitted','resid',
                      'SSPE (SC) 6.0000','F calculada 0.6667'):
            self.assertIn(label,lines)
        actual=calc.interval(fit,[1,2],predict=True)
        self.assertAlmostEqual(actual['centro'],26/3)
        self.assertGreater(actual['sup'],actual['centro'])
        with self.assertRaises(ValueError):
            calc.fit(self.y,[self.x,self.x])
        with self.assertRaises(ValueError):
            calc.fit(self.y,[self.x[:-1]])
        with self.assertRaises(ValueError):
            calc.fit(self.y,[[0,0,0,0,float('nan')]])
        series=calc.series([38,41,42,39]*4,4,False)
        self.assertEqual(series['E'],[-2,1,2,-1])
        self.assertAlmostEqual(calc.forecast(series,2),41,places=10)

    def test_v5_intermediate_results_vary_with_design(self):
        restricted=casio_modules()('PC4PY')
        for n,k,intercept in ((7,2,True),(11,3,False),(40,4,True)):
            p=k+int(intercept)
            cols=[[Fraction(2*i-n+1,n)**j for i in range(n)] for j in range(1,k+1)]
            design=[([Fraction(1)] if intercept else [])+[col[i] for col in cols] for i in range(n)]
            y=[i%3-1+sum(v*(j+1) for j,v in enumerate(row)) for i,row in enumerate(design)]
            tx=list(zip(*design))
            gram=[[sum(v*w for v,w in zip(a,b)) for b in tx] for a in tx]
            rhs=[sum(v*w for v,w in zip(a,y)) for a in tx]
            beta=solve_exact(gram,rhs)
            adjusted=[sum(a*b for a,b in zip(row,beta)) for row in design]
            sse=sum((a-b)**2 for a,b in zip(y,adjusted))
            model=restricted.CAL.fit(y,cols,intercept)
            self.assertEqual((model['n'],model['p'],model['gl']),(n,p,n-p))
            for got,want in zip(model['beta'],beta):
                self.assertAlmostEqual(got,float(want))
            self.assertAlmostEqual(model['XtX'][-1][-1],float(gram[-1][-1]))
            self.assertAlmostEqual(model['XtY'][-1],float(rhs[-1]))
            self.assertAlmostEqual(model['YtY'],float(sum(v*v for v in y)))
            for got,want in zip(model['fitted'],adjusted):
                self.assertAlmostEqual(got,float(want))
            self.assertAlmostEqual(model['SSE'],float(sse))
            self.assertAlmostEqual(model['MSE'],float(sse/(n-p)))
            with patch.object(restricted.PANT,'notice') as shown:
                restricted.show_anova(model,intercept,.05)
            lines=shown.call_args[0][0]
            self.assertIn('glE '+str(n-p),lines)
            self.assertIn('MSE (CM) '+restricted.fmt(model['MSE']),lines)
            self.assertIn('F(%d,%d)'%(p-int(intercept),n-p),lines)

    def test_v5_basic_intermediate_display_order(self):
        text=(ROOT/'src/casio-basic/txt/PC4REG.txt').read_text('ascii')
        pages=[
            'Locate 1,1,"1 DATOS DE ENTRADA"','"2 DISENO X: MAT X"Disps\nMat XDisps',
            '"3 X\'X: MAT T TEMP"Disps\nMat TDisps','"4 X\'Y: MAT R"Disps\nMat RDisps',
            'Locate 1,1,"5 Y\'Y: ESCALAR H"\nLocate 1,3,H','"6 INV X\'X: MAT T"Disps\nMat TDisps',
            '"7 BETA: MAT W"Disps\nMat WDisps','"8 AJUSTADOS: MAT ANS"Disps\nMat X*Mat WDisps',
            '"9 RESIDUOS: MAT Z"Disps\nMat ZDisps','"10 COV BETA: MAT ANS"Disps\nB*Mat TDisps',
            'Locate 1,1,"11 ANOVA centrada"','Locate 1,1,"12 ANOVA: F GLOBAL"'
        ]
        positions=[text.index(page) for page in pages]
        self.assertEqual(positions,sorted(positions))
        self.assertIn('Theta=47=>Goto 0\n(Theta<>31 And Theta<>62)=>Goto Q',text)
        self.assertIn('Mat Ans se reemplaza',text)

    def test_v6_replicates_with_and_without_intercept(self):
        columns=[[0,0,1,1,0,0,1,1],[0,0,0,0,1,1,1,1]]
        y=[0,2,1,2,3,5,6,7]
        for intercept in (True,False):
            model=c.fit(y,columns,intercept)
            r=c.lack_of_fit(model)
            self.assertEqual((r['n'],r['g'],r['glPE'],r['glLF'],r['glE']),
                             (8,4,4,2-int(intercept),6-int(intercept)))
            self.assertAlmostEqual(r['SSPE'],5)
            self.assertAlmostEqual(r['SSE'],r['SSPE']+r['SSLF'])
        with self.assertRaisesRegex(ValueError,'Sin replicas'):
            c.lack_of_fit(c.fit(self.y,[self.x]))
        with self.assertRaisesRegex(ValueError,'Error puro cero'):
            c.lack_of_fit(c.fit([0,0,2,2,6,6],[[0,0,1,1,2,2]]))

    def test_v6_spearman_midrank_and_tails(self):
        x=[1,1,2,3,3,4]
        errors=[-3,1,1,-2,2,5]
        r=val.spearman(x,errors)
        self.assertEqual(r['rangos_x'],[1.5,1.5,3,4.5,4.5,6])
        self.assertEqual(r['rangos_y'],[5,1.5,1.5,3.5,3.5,6])
        self.assertEqual(r['sum_d2'],16.5)
        self.assertAlmostEqual(r['rho'],.5)
        self.assertNotAlmostEqual(r['rho'],1-6*r['sum_d2']/(6*(36-1)))
        self.assertEqual(r['gl'],4)
        right=val.spearman(x,errors,tail=1,squared=True)
        left=val.spearman(x,errors,tail=-1)
        self.assertAlmostEqual(right['p'],r['p']/2)
        self.assertAlmostEqual(left['p'],1-right['p'])
        self.assertIsNone(val.spearman([1,2,3],[2,4,6])['p'])
        with self.assertRaisesRegex(ValueError,'constante'):
            val.spearman(x,[1]*6)

    def test_v6_runs_and_dw(self):
        errors=[-2,-1,0,1,2,-1,1]
        r=val.runs(errors)
        self.assertEqual(r['signos'],['-','-','0','+','+','-','+'])
        self.assertEqual((r['R'],r['N1'],r['N2'],r['ceros']),(4,3,3,1))
        self.assertAlmostEqual(r['muR'],4)
        self.assertAlmostEqual(r['varR'],1.2)
        self.assertAlmostEqual(r['p'],1)
        self.assertAlmostEqual(r['DW'],17/12)
        self.assertEqual(val.runs([5,4,9,3,7,6,1],mode=2)['corte'],5)

    def test_v6_ks_discrepancies_and_calibration(self):
        data=[-1,0,1,2]
        r=KS.normal(data,0,1)
        for i,(x,left,right,f,plus,minus) in enumerate(r['filas']):
            self.assertAlmostEqual(f,(1+math.erf(x/math.sqrt(2)))/2)
            self.assertEqual((left,right),(i/4,(i+1)/4))
            self.assertAlmostEqual(plus,right-f)
            self.assertAlmostEqual(minus,f-left)
        self.assertEqual(r['D'],max(r['D1'],r['D2']))
        self.assertIsNotNone(r['Dcrit'])
        self.assertEqual(KS.normal(data,estimated=True)['metodo'],'LILLIE TAB')
        desc=KS.normal([-1,0,0,2],estimated=True,calibrated=False)
        self.assertTrue(desc['empates'])
        self.assertEqual(desc['filas'][1],desc['filas'][2])
        self.assertEqual(desc['filas'][1][1:3],(.25,.75))
        self.assertIsNone(desc['p'])
        self.assertIsNone(desc['Dcrit'])
        self.assertEqual(len(KS.qq_normal(data)),4)

    def test_v6_heteroscedasticity_and_jb(self):
        m=c.fit([0,2,3,5,8,10],[[0,0,1,1,2,2]])
        bp=val.heteroscedasticity(m,classic=True)
        koenker=val.heteroscedasticity(m)
        self.assertAlmostEqual(koenker['stat'],6*koenker['aux']['R2'])
        self.assertAlmostEqual(bp['stat'],bp['aux']['SSR']/(2*(m['SSE']/6)**2))
        self.assertAlmostEqual(bp['crit'],3.8414588207)
        jb=val.jarque_bera([-2,-1,0,1,2])
        self.assertAlmostEqual(jb['asimetria'],0)
        self.assertAlmostEqual(jb['curtosis'],1.7)
        self.assertAlmostEqual(jb['stat'],5*1.3**2/24)
        with self.assertRaises(ValueError):
            val.jarque_bera([.1]*7)

    def test_v6_collinearity_general_and_singular(self):
        x=[0,1,2,3,4,5]
        z=[0,1,0,0,1,1]
        result=val.multicollinearity([x,z,[3,2,1,3,3,2]])
        self.assertAlmostEqual(result['Sxx'][0][0],17.5)
        self.assertAlmostEqual(result['cov'][0][0],3.5)
        for i in range(3):
            self.assertAlmostEqual(result['Rxx'][i][i],1)
            self.assertAlmostEqual(result['aux'][i]['VIF']*result['aux'][i]['tol'],1)
        rho=val.pearson_test(x,z)['rho']
        self.assertAlmostEqual(rho,result['Rxx'][1][0])
        singular=val.multicollinearity([x,[10+2*v for v in x],z,[.1]*6])
        self.assertEqual(singular['aux'][0]['tol'],0)
        self.assertEqual(singular['aux'][1]['tol'],0)
        self.assertIsNone(singular['Rxx'][0][3])
        self.assertNotIn('VIF',singular['aux'][3])
        self.assertEqual(len(singular['aux'][2]['indices']),1)
        with self.assertRaisesRegex(ValueError,'constantes'):
            val.pearson_test(x,[1]*6)

    def test_v6_supuestos_routes_and_summary_without_enumerate(self):
        isolated=casio_modules()
        app=isolated('PC4PY')
        mod=isolated('PC4SUP')
        model=app.CAL.fit([0,2,3,5,8,10],[[0,0,1,1,2,2]])
        keys=[1,1,2,3,2,3,1,1,4,1,1,1,4,2,1,4,3,1,4,4,1,0]
        with patch.object(app.PANT,'choice',side_effect=keys),patch.object(app.PANT,'notice') as show, \
             patch.object(app,'alpha',return_value=.05),patch.object(app,'enum',side_effect=[1,0]), \
             patch.object(app.DATA,'dataset') as dataset:
            app.residual_tests(model)
        dataset.assert_not_called()
        table=model['validacion']
        self.assertEqual(set(topic for topic,_ in table),set(mod.TOPICS))
        self.assertIsNone(table[('Normalidad','K-S residuos')][2])
        self.assertIsNone(table[('Homogeneidad','Propiedades MCO')][2])
        observed=[line for call in show.call_args_list for line in call[0][0]]
        for line in ('SSPE (SC) 6.0000','Suma d^2 32.5000','Durbin-Watson','Sin decision calibrada',
                     'Rxx Pearson (fila,col.)','RESUMEN DE SUPUESTOS'):
            self.assertIn(line,observed)
        with patch.object(sup.PANT,'notice') as fresh:
            sup.summary({})
        self.assertEqual(fresh.call_args[0][0].count('Pendiente'),6)

    def test_v6_pc4_24_3_municipios(self):
        # PC4 24-3, pregunta 1e. CR sobre proteccion, renta y marginalidad.
        cents=[100,126,99,120,76,107,118,101,86,121]
        pp=[55,52,52,57,51,50,64,50,48,64]
        rm=[153,109,161,144,187,136,190,129,143,183]
        pm=[133,161,162,157,136,163,155,138,130,156]
        cols=[pp,[Fraction(v,100) for v in rm],pm]
        y=[Fraction(v,100) for v in cents]
        tx=[[1]*len(y)]+cols
        gram=[[sum(v*w for v,w in zip(a,b)) for b in tx] for a in tx]
        rhs=[sum(v*w for v,w in zip(a,y)) for a in tx]
        beta=solve_exact(gram,rhs)
        residual=[v-sum(b*x for b,x in zip(beta,row)) for v,row in zip(y,zip(*tx))]
        model=c.fit(y,cols)
        for e,exact in zip(model['resid'],residual):
            self.assertAlmostEqual(e,float(exact))
        for column,rho,pval in zip(cols,(.1467951687,.1515151515,-.1151515152),
                                  (.6857161991,.6760651760,.7514196523)):
            r=val.spearman(column,model['resid'])
            self.assertAlmostEqual(r['rho'],rho)
            self.assertAlmostEqual(r['p'],pval)
            self.assertFalse(r['rechaza'])
        run=val.runs(model['resid'])
        self.assertEqual((run['R'],run['N1'],run['N2']),(6,6,4))
        self.assertEqual(run['p'],1)
        self.assertAlmostEqual(run['DW'],2.5284915013)

    def test_v7_yes_no_and_cancel(self):
        for key,result in (('1',True),('2',False)):
            with patch('builtins.input',return_value=key),redirect_stdout(io.StringIO()):
                self.assertIs(ui.yes('ANOVA centrada?'),result)
        for key in ('0','X',''):
            with patch('builtins.input',return_value=key),redirect_stdout(io.StringIO()):
                with self.assertRaises(ui.Cancel):
                    ui.yes('ANOVA centrada?')

    def test_v7_cancel_anova_before_alpha_and_preserve_model(self):
        model=c.fit(self.y,[self.x])
        with patch.object(ui.PANT,'choice',return_value=0),patch.object(ui,'alpha') as alpha:
            with self.assertRaises(ui.Cancel):
                ui.anova(model)
        alpha.assert_not_called()
        keys=['0','1','1','0','1','1','','0','3','1','1','0','0','0']
        with patch('builtins.input',side_effect=keys) as entering,redirect_stdout(io.StringIO()) as out, \
             patch.object(ui.CAL,'fit',side_effect=AssertionError('El ajuste debe conservarse')):
            ui.model_menu(model)
        self.assertEqual(sum('Alfa o x' in call[0][0] for call in entering.call_args_list),1)
        self.assertEqual(out.getvalue().count('\nCONTRASTES\n'),2)
        self.assertIn('MATRICES Y AJUSTE',out.getvalue())
        self.assertAlmostEqual(model['beta'][1],2)

    def test_v7_cancel_summary_and_save_return_to_submenu(self):
        with patch.object(ui.PANT,'choice',side_effect=[4,1,0,0]) as menu, \
             patch.object(ui,'enum',side_effect=[12,2]),patch.object(ui,'alpha') as alpha:
            ui.summary()
        self.assertEqual([call[0][0] for call in menu.call_args_list].count('RESUMENES PC4'),2)
        alpha.assert_not_called()
        old=c.fit(self.y,[self.x])
        new=c.fit([v+1 for v in self.y],[self.x])
        with patch.object(ui,'SLOTS',[old,None,None]),patch.object(ui.PANT,'notice'), \
             patch.object(ui.PANT,'choice',side_effect=[3,2,1,0,0,0]) as menu, \
             patch.object(ui,'enum',return_value=1):
            ui.model_menu(new)
            self.assertIs(ui.SLOTS[0],old)
        self.assertEqual([call[0][0] for call in menu.call_args_list].count('DATOS DEL MODELO'),2)

    def test_v7_development_and_theory_keep_results(self):
        model=c.fit(self.y,[self.x])
        for mode in (2,3):
            shown=[]
            def page(lines,prompt='Opcion: '):
                self.assertLessEqual(len(lines),6)
                self.assertTrue(all(len(s)<=22 for s in lines))
                shown.extend(lines)
                return '9' if '9 Sig' in lines else '0'
            with patch.object(ui,'MODE',mode),patch.object(ui.PANT,'choice',return_value=0), \
                 patch.object(ui.PANT,'ask',side_effect=page):
                ui.model_menu(model)
                ui.show_anova(model,True,.05)
            for line in ('SSE 4.0000','ANOVA / F global: 1>1','Supuestos: 2>4','Falta ajuste: 2>4>1>1',
                         'Matrices: 3>1','SSR (SC) 40.0000','MSE (CM) 1.3333','F calculada 30.0000'):
                self.assertIn(line,shown)

    def test_v7_multiple_regression_global_reference(self):
        y=[4,-4,3,-1,8,2]
        x1=[-1,-1,0,0,1,1]
        x2=[-1,1,-1,1,-1,1]
        m=c.fit(y,[x1,x2])
        for got,want in zip(m['beta'],[2,2.5,-3]):
            self.assertAlmostEqual(got,want)
        expect={'SSE':7,'SSR':79,'SST':86,'MSE':7/3,'R2':79/86,'R2aj':.8643410853}
        for key,value in expect.items():
            self.assertAlmostEqual(m[key],value)
        _,test=c.anova(m,True)
        self.assertEqual((test['gl1'],test['gl2']),(2,3))
        self.assertAlmostEqual(test['F'],16.92857143)
        self.assertAlmostEqual(test['p'],(7/86)**1.5)
        self.assertAlmostEqual(test['p'],.0232219873)

    def test_v7_basic_distribution_statements_and_numeric_reference(self):
        basic=ROOT/'src/casio-basic/txt'
        text=(basic/'PC4REG.txt').read_text('ascii')
        diag=(basic/'PC4DIST.txt').read_text('ascii')
        for instrument in (text,diag):
            for line in ('InvFCD(Y,I,L)\nAns->X','FCD(J,1Exp99,I,L)\nAns->Y',
                         'InvTCD(Y,L)\nAns->X'):
                self.assertIn(line,instrument)
            for line in instrument.splitlines():
                if re.search(r'\b(?:InvFCD|FCD|InvTCD|tCD)\(',line):
                    self.assertRegex(line,r'^(?:InvFCD|FCD|InvTCD|tCD)\([^()]+\)$')
        self.assertIn('tCD(Y,1Exp99,L)\nAns->Y\nF=0=>2*Y->Y',text)
        self.assertIn('tCD(J,1Exp99,L)\nAns->Y',diag)
        self.assertLess(text.index('Locate 1,1,"F COLA DERECHA"'),text.index('InvFCD('))
        self.assertNotIn('" "Disps',text)
        sc=text[text.index('Then Locate 1,1,"11 ANOVA centrada"'):text.index('Locate 1,1,"ANOVA: CM Y R2"')]
        for label in ('SSR','SSE','SST','gl R/E/T'):
            self.assertIn('"'+label+'"',sc)
        self.assertIn('LpWhile Theta<>31 And Theta<>47',sc)
        def right_f_1_3(value):
            u=math.sqrt(value/3)
            return 1-2*(math.atan(u)+u/(1+u*u))/math.pi
        reference=c.ftest(30,1,3,.05)
        self.assertAlmostEqual(reference['p'],.0119669123,places=9)
        self.assertAlmostEqual(reference['p'],right_f_1_3(30),places=9)
        self.assertAlmostEqual(reference['crit'],10.127964486,places=6)
        for a in (.01,.05,.10):
            r=c.ftest(30,1,3,a)
            self.assertAlmostEqual(right_f_1_3(r['crit']),a,places=7)
            self.assertAlmostEqual(c.ttest(math.sqrt(30),3,a)['p'],r['p'],places=7)

    def test_period_and_transformed_trend(self):
        y=[20+[1,-1,3,-3][i%4] for i in range(20)]
        lag,score=max(c.periodicity(y),key=lambda item:item[1])
        self.assertEqual(lag,4)
        self.assertGreater(score,.7)
        exp=c.series([math.exp(1+i*.1) for i in range(20)],2,True,
                     kind='exponencial',start=0)
        self.assertAlmostEqual(c.forecast(exp,1),math.exp(3),places=8)
        with self.assertRaises(ValueError):
            c.series(y,4,False,kind='potencia',start=0)


if __name__=='__main__':
    unittest.main()
