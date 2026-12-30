"""Entradas transcritas para 01A, con escenarios declarados de modelo y cola."""


def request(target="mean",method="t",op="test",tail="two",null=0.,alpha=.05,weights=(1,),conditions=()):
    parameters = {"mean":"mu","variance":"var","ratio":"var1/var2","prop":"p",
                  "diffprop":"p1-p2","category":"pA/(pA+pB)","pairsf":"var_i/var_j"}
    return dict(target=target,method=method,operation=op,tail=tail,null=null,alpha=alpha,
                weights=weights,conditions=conditions,parameter=parameters[target],group_names=("A","B","C"),
                label=("Poblacion de prueba",""))


UNKNOWN = (("Normalidad","no comprobable","Solo se declaran resumenes."),)
E26_SUM = ((7,9.1,.2**2,None),(8,14.3,.4**2,None),(9,5.6,.1**2,None))
E26_TIMES = ((8,94,8**2,None),(10,98,6**2,None))
E231 = ((18,486,42**2,None),(16,462,38**2,None))
E232 = ((12,486,42**2,None),(15,462,24**2,None))


def fixtures():
    def rec(name,label,r,samples):
        return name,dict(r,label=label),samples
    return (
        rec("ES26-1 P1",("Suma de resistencias","ohm"),
            request(method="WelchG",op="ic",weights=(1,1,1),conditions=UNKNOWN),E26_SUM),
        rec("ES26-1 P2a",("Variabilidad de la nueva prueba","puntos^2"),
            request("variance","chi2",tail="right",null=25,conditions=UNKNOWN),((20,None,64,None),)),
        rec("ES26-1 P3 F previa",("Modificada/original","sin unidad"),
            request("ratio","F",null=1,conditions=UNKNOWN),E26_TIMES),
        rec("ES26-1 P3 Welch",("Modificada menos original","h"),
            request(method="Welch",tail="left",weights=(1,-1),conditions=UNKNOWN),E26_TIMES),
        rec("ES23-1 P1a",("Marca I / II","sin unidad"),
            request("ratio","F",null=1,conditions=UNKNOWN),E231),
        rec("ES23-1 P1b",("Marca I menos II","unidad del enunciado"),
            request(method="Welch",weights=(1,-1),conditions=UNKNOWN),E231),
        rec("ES23-1 P1c",("Marca I menos II","unidad del enunciado"),
            request(method="Welch",op="ic",alpha=.01,weights=(1,-1),conditions=UNKNOWN),E231),
        rec("ES23-2 P1a",("Marca I / II","sin unidad"),
            request("ratio","F",null=.5,conditions=UNKNOWN),E232),
        rec("ES23-2 P1b",("Marca I menos II","unidad del enunciado"),
            request(method="Welch",null=20,tail="right",weights=(1,-1),conditions=UNKNOWN),E232),
        rec("ES23-2 P1c",("Mezcla lineal I/3 + 2II/3","unidad del enunciado"),
            request(method="WelchG",op="ic",alpha=.01,weights=(1/3,2/3),conditions=UNKNOWN),E232),
        rec("ES24-2 P1a",("Candidato 2 / blanco","proporcion condicional"),
            request("category","bin",null=.5),((116,255),)),
    )
