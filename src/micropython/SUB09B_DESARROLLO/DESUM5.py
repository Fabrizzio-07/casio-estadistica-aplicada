"""ANOVA from sufficient sums, without fabricating residual observations."""
import FVIEW as V
import SUBDATA as S
from SUBDREP import view,text

def reconstruct(n,terms,source,value,alpha=.05):
    from PC4CAL import ftest
    if int(n)!=n or n<3 or not 0<alpha<1 or not terms:
        raise ValueError("n, terminos o alfa")
    df=n-1-sum(row[2] for row in terms)
    if df<=0 or any(sc<0 or int(gl)!=gl or gl<1 for _,sc,gl in terms):
        raise ValueError("gl o SC incompatibles")
    total_terms=sum(row[1] for row in terms)
    if source=="SSE":sse=value;sst=total_terms+sse
    elif source=="MSE":sse=value*df;sst=total_terms+sse
    elif source=="SST":sst=value;sse=sst-total_terms
    else:raise ValueError("Ancla SSE/MSE/SST")
    if sse<0 or sst<0 or sse>sst+1e-8*max(sst,1):raise ValueError("Sumas incoherentes")
    mse=sse/df
    rows=[]
    for label,sc,gl in terms:
        test=ftest((sc/gl)/mse,gl,df,alpha) if mse>0 else None
        rows.append((label,sc,gl,sc/gl,test))
    return {"n":n,"df":df,"SST":sst,"SSE":sse,"MSE":mse,"rows":rows,
            "warning":"Resumen sin residuos: diagnosticos no identificables"}

def menu(session):
    design=("DCA","DBCA","DCL","Factorial")[int(V.bounded("1 DCA 2 DBCA 3 DCL 4 Fact",1,4))-1]
    n=V.bounded("n total",3,1000000)
    labels=("Trat",) if design=="DCA" else (("Trat","Bloq") if design=="DBCA" else
            ("Trat","Fila","Col") if design=="DCL" else ("A","B","AB"))
    terms=[]
    for label in labels:
        sc=V.number("SC "+label)
        gl=V.bounded("gl "+label,1,n-2)
        terms.append((label,sc,gl))
    anchor=("SSE","MSE","SST")[V.bounded("1 SSE 2 MSE 3 SST",1,3)-1]
    value=V.number(anchor)
    alpha=V.alpha(.05)
    V.report("Antes de ANOVA",("Fuente "+design,"n "+str(n),"Ancla "+anchor,"Sin datos originales"))
    if not V.confirm("Calcular resumen?"):raise V.Cancel()
    result=reconstruct(n,terms,anchor,value,alpha)
    quick=("SST="+text(result["SST"]),"SSE="+text(result["SSE"]),
           "gl E="+text(result["df"]),"MSE="+text(result["MSE"]))
    for label,sc,gl,cm,test in result["rows"]:
        quick+=(label+" SC="+text(sc)+" gl="+text(gl)+" CM="+text(cm),
                "F="+text(test["F"])+" p="+text(test["p"]) if test else "F no identificable")
    payload={"kind":"anova_summary","quick":quick,"model":("Diseno "+design,"N="+text(n)),
             "formula":("gl E=n-1-sum gl fuentes","MSE=SSE/gl E","F=(SC/gl)/MSE"),
             "substitution":("Ancla "+anchor+"="+text(value),),
             "interpretation":("H0 por fuente: efectos nulos; H1: algun efecto no nulo.",
                               "Conclusion condicionada a supuestos del diseno."),
             "theory":("DCA/DBCA/DCL/factorial tienen modelos distintos.",),
             "warning":result["warning"]}
    data=S.draft("D03","Resumen "+design,"",tuple((sc,gl) for _,sc,gl in terms)+((n,value),))
    record=session.calculate(((data,()),),{"target":"d03","title":"ANOVA "+design,
                           "origin":"SC y gl declarados","source":"D/U"},payload)
    view(session,record)
