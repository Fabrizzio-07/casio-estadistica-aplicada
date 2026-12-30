# Orthogonal fixed-effects designs. Store numerical results, not reports.
DESIGNS = ("DCA", "DBCA", "Factorial", "DCL")
ROLES = (("Trat",), ("Trat", "Bloq"), ("A", "B"), ("Trat", "Filas", "Cols"))


def grouped(keys, y):
    counts, totals = {}, {}
    for key, value in zip(keys, y):
        counts[key] = counts.get(key, 0) + 1
        totals[key] = totals.get(key, 0.) + value
    means = {key: totals[key] / counts[key] for key in counts}
    return (counts, totals, means)


def sc(groups, mean):
    counts, _, means = groups
    return sum(counts[key] * (means[key]-mean)**2 for key in counts)


def table(data, design, fields, alpha=None):
    if data[2] != "EXP" or len(fields) != len(ROLES[design]) or len(set(fields)) != len(fields):
        raise ValueError("Selecciona columnas distintas de EXP")
    if any(field not in data[3] or field in ("Rep","Orden") for field in fields):
        raise ValueError("Columnas de diseno invalidas")
    rows = data[4]
    y = [row[0] for row in rows]
    columns = [[row[data[3].index(field)+1] for row in rows] for field in fields]
    parts = [grouped(keys,y) for keys in columns]
    sizes = [len(p[0]) for p in parts]
    if min(sizes) < 2:
        raise ValueError("Cada factor requiere >=2 niveles")
    n = len(y)
    mean = sum(y)/n
    sst = sum((value-mean)**2 for value in y)
    terms = [(role, sc(part,mean), size-1) for role,part,size in zip(ROLES[design],parts,sizes)]
    reps = None
    cells = None
    cell_ids = None
    if design == 1 or design == 2:
        cell_ids = list(zip(columns[0],columns[1]))
        cells = grouped(cell_ids,y)
        a,b = sizes
        if len(cells[0]) != a*b:
            raise ValueError("Falta una combinacion")
        reps = min(cells[0].values())
        if reps != max(cells[0].values()):
            raise ValueError("Replicas desiguales por celda")
        if design == 1 and reps != 1:
            raise ValueError("DBCA: una Y por Trat x Bloq")
        if design == 2 and reps == 1:
            raise ValueError("r=1: solo aditivo si justificado")
    if design == 3:
        treatment, row, col = columns
        size = sizes[0]
        if size < 3 or sizes != [size]*3 or n != size*size:
            raise ValueError("DCL: cuadrado de orden >=3")
        for x,z in ((row,col),(row,treatment),(col,treatment)):
            if len(set(zip(x,z))) != n:
                raise ValueError("DCL: repeticion o celda faltante")
    if design == 2:
        means_a, means_b = parts[0][2], parts[1][2]
        ab = sum(reps*(cell-means_a[i]-means_b[j]+mean)**2
                 for (i,j),cell in cells[2].items())
        terms.append(("AB", ab,(sizes[0]-1)*(sizes[1]-1)))
        fitted = [cells[2][key] for key in cell_ids]
    else:
        fitted = [mean+sum(parts[j][2][columns[j][i]]-mean for j in range(len(parts)))
                  for i in range(n)]
    residuals = [value-fit for value,fit in zip(y,fitted)]
    sse = sum(value*value for value in residuals)
    if sse <= 1e-24*sst:
        sse = 0.
    return result(design, fields, n, mean, sst, terms, sse, parts, cells, reps,
                  fitted, residuals, data)


def result(design, fields, n, mean, sst, terms, sse, parts, cells, reps,
           fitted=None, residuals=None, data=None):
    df = n-1-sum(term[2] for term in terms)
    return {"design":design, "fields":fields, "n":n, "mu":mean, "SST":sst,
            "SSE":sse, "gl":df, "MSE":sse/df if df>0 else None, "terms":terms,
            "parts":parts, "cells":cells, "rep":reps, "fit":fitted, "e":residuals,
            "data":data}


def f_row(sc, df, fit, alpha):
    if not fit["MSE"] or df <= 0:
        return None
    from PC4CAL import ftest
    return ftest(sc/df/fit["MSE"],df,fit["gl"],alpha)


def factorial_summary(a, b, r, cell_means, source, value, published_f=None):
    from STORE import finite
    if min(a,b,r)<2 or len(cell_means)!=a*b or not all(finite(x) for x in cell_means):
        raise ValueError("Medias de a*b y r>=2")
    if not finite(value) or value<0:
        raise ValueError("Ancla de error invalida")
    keys = [(i+1,j+1) for i in range(a) for j in range(b)]
    n = a*b*r
    mean = sum(cell_means)/(a*b)
    cells = ({key:r for key in keys},{key:r*m for key,m in zip(keys,cell_means)},dict(zip(keys,cell_means)))
    parts = []
    for role, levels in ((0,a),(1,b)):
        counts, totals, means = {}, {}, {}
        for code in range(1,levels+1):
            totals[code] = r*sum(m for key,m in zip(keys,cell_means) if key[role]==code)
            counts[code] = n//levels
            means[code] = totals[code]/counts[code]
        parts.append((counts,totals,means))
    ssa,ssb = sc(parts[0],mean),sc(parts[1],mean)
    ssab = r*sum((m-parts[0][2][i]-parts[1][2][j]+mean)**2 for (i,j),m in zip(keys,cell_means))
    terms = [("A",ssa,a-1),("B",ssb,b-1),("AB",ssab,(a-1)*(b-1))]
    explained = ssa+ssb+ssab
    gl = a*b*(r-1)
    if source == "MSE":
        sse = value*gl
    elif source == "SSE":
        sse = value
    elif source == "SST":
        sse = value-explained
        if sse < -1e-12*max(abs(value),abs(explained),1e-100):
            raise ValueError("SST menor a SC explicada")
        sse = max(0.,sse)
    elif source == "CM/F" and value>0 and published_f is not None and finite(published_f) and published_f>0:
        sse = value/published_f*gl
    else:
        raise ValueError("Se necesita SSE, MSE, SST o CM/F")
    return result(2,("A","B"),n,mean,explained+sse,terms,sse,parts,cells,r)
