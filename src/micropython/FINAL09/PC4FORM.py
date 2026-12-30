# Fichas opcionales de PC4. Puede omitirse este modulo del paquete.
import PANT

ROWS = {
    "F14": ["Rachas","R=1+cambios de signo","Modelo PC4 > 2 IC e IP / residuos > 4 Residuos",
            "4 Mas supuestos > 1 Independencia"],
    "F29": ["Sumas RLS","Sxy=sum(x*y)-n*xm*ym","b1=Sxy/Sxx","PC4REG > ajuste"],
    "F32": ["ANOVA regresion","SST=SSR+SSE","F=MSR/MSE","PC4REG > 2 ANOVA"],
    "F34": ["Contraste t","t=(beta-h0)/EE","gl=n-p","PC4REG > 3 t"],
    "F36": ["Media y prediccion","h=x0' inv(X'X) x0","EE media=sqrt(MSE*h)","PC4REG > 5 IC/IP"],
    "F40": ["Falta de ajuste","SSE=SSPE+SSLF","F=(SSLF/(g-p))/(SSPE/(n-g))",
            "Modelo PC4 > 2 IC e IP / residuos > 4 Residuos > 1 Linealidad"],
    "F44": ["Regresion multiple","beta=inv(X'X) X'Y","Cov=MSE inv(X'X)","PC4REG > modelo; PC4INI > Regresion"],
    "PC401": ["Hipotesis general","w=R beta-m","F=w' inv(R Cov R') w/q","PC4REG > 4 (K=R'); PC4INI > R beta=m"],
    "PC402": ["F parcial","F=((SSEr-SSEc)/q)/MSEc","q=pc-pr; cola derecha","PC4INI > Regresion > Resumidos"],
    "PC403": ["Subconjuntos y Cp","Cp=SSE/MSEcompleto-n+2p","Misma Y y mismas filas",
              "PC4INI > Seleccion > 1 Todos los subconj.",
              "Comparar: 4 Mas opciones > 2 Comparar resultados"],
    "PC404": ["Rxx, VIF y tolerancia","VIF=1/(1-Rj^2)","Tolerancia=1/VIF",
              "Modelo PC4 > 2 IC e IP / residuos > 4 Residuos > 4 Mas supuestos > 3 Multicolinealidad"],
    "PC405": ["Serie y estacionalidad","Y=T+E+C+I o T*E*C*I","Centrar E: media 0 o 1","PC4REG F2; PC4INI > Series"],
    "PC406": ["Tendencia temporal","t=i-(n+1)/2, i=1..n","Anotar unidad y fecha","PC4REG F2 > 2 Tendencia"],
    "PC407": ["Spearman","r_s=Pearson de rangos medios","t=r_s sqrt((n-2)/(1-r_s^2)); aprox.",
              "Modelo PC4 > 2 IC e IP / residuos > 4 Residuos > 3 Homocedasticidad > 1 Spearman"],
    "PC408": ["Normalidad K-S","D=max(D+,D-)","D de residuos sin p calibrado",
              "Modelo PC4 > 2 IC e IP / residuos > 4 Residuos > 4 Mas supuestos > 2 Normalidad"],
    "PC409": ["BP y Koenker","BP=SSR(aux)/(2*(SSE/n)^2)","Koenker=n*R2(aux); Chi2(k) aprox.",
              "Modelo PC4 > 2 IC e IP / residuos > 4 Residuos > 3 Homocedasticidad"],
}

def main():
    while True:
        code=PANT.ask(['F14 F29 F32 F34','F36 F40 F44','PC401 a PC409','0 volver'],'Codigo: ').upper()
        if code in ('0','','X'):
            return None
        if code in ROWS:
            PANT.notice(ROWS[code])
            if PANT.choice('ABRIR PROCEDIMIENTO',['Continuar al menu','Otra formula'])==1:
                if code in ('PC405','PC406'):
                    return 'series'
                if code=='PC403':
                    return 'seleccion'
                return 'regresion'
        else:
            PANT.notice(['Codigo no disponible'])
