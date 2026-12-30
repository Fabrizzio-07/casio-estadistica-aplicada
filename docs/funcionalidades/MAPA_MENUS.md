# Cotejo de menús con código instalable

Inspección estática del instalador histórico `src/micropython/SUB09B/` y de la actualización actual de 119 fuentes `src/micropython/SUB09B_DESARROLLO/`. Los menús principales 1–13 coinciden; seis módulos internos cambian rutas y cálculos. FINAL09 comparte las opciones principales 1–7, con diferencias internas entre módulos. La navegación se cotejó en `FINUI`, `RGUI`, `TSUI`, `DEUI`, `SUBUI`, `SUB1BUI`, `SUBNUI`, `SUBDUI`, `SUBFORM` y `REGUI8`. Se registra uso físico de los 119 archivos; la comprobación exhaustiva sigue pendiente.

| Menú principal SUB09B | Destino real | Tipo |
| --- | --- | --- |
| 1 Datos | Gestor RAM: nuevo, ver/editar, duplicar, importar `FDATOS`, eliminar ID, fuentes de inferencia | Captura y sesión |
| 2 Procedimientos | Regresión; series; experimentos; gestionar ejercicio | Cálculo y guía |
| 3 Catálogo PC4 | `FTHEORY.catalog()` | Consulta teórica |
| 4 Teclas | Ayuda de `a/f`, `b/c`, `x`, `0`, EXE y gráfico | Ayuda |
| 5 Distribuciones | `FDIST.show()` | Consulta |
| 6 Biblioteca | Resultados guardados voluntariamente en RAM | Sesión |
| 7 Resolver | Fichas guiadas por área del ejercicio | Guía y acceso a cálculo |
| 8 Inferencia | `SUBUI.menu()` | Cálculo |
| 9 Plan y Pearson | `SUB1BUI.menu()` | Cálculo |
| 10 Normalidad y NP | `SUBNUI.menu()` | Cálculo y diagnóstico |
| 11 Prob y vectores | `SUBDUI.menu()` | Cálculo |
| 12 Formulario | `SUBFORM.menu()` | Consulta y, en rutas enlazadas, acceso a cálculo |
| 13 Regresión resumida | `REGUI8.menu()` | Cálculo desde anclas |

## 2 Procedimientos

| Ruta | Datos y configuración | Intermedios y resultado | Ejemplo y límite |
| --- | --- | --- | --- |
| 2→1→1–2 Ajuste/ANOVA | Y, X, intercepto, columnas y alfa | Coeficientes, SSE/MSE, SC, F y tabla ANOVA | Una regresión con Y y dos X. Requiere rango suficiente y supuestos para inferir. |
| 2→1→3–5 t, HLG, F parcial | Modelo ajustado, H0/alternativa y restricciones | EE, estadístico, gl, crítico y p cuando se calibra | H0: βj=0. Una matriz R mal dimensionada invalida el contraste. |
| 2→1→6 IC/IP | Modelo, vector X o pesos, alfa | Estimación, EE y límites de IC de β/combinación/media o IP individual | Predecir Y nueva. El IP incluye variación individual; no confundirlo con IC de media. |
| 2→1→7 Selección | Y/X, intercepto, criterio y umbrales | Candidatos y modelo seleccionado | Elegir columnas. La selección automática no prueba causalidad ni corrige sesgo de búsqueda. |
| 2→1→8–9 Supuestos/gráficos | Modelo y residuos | Diagnósticos y trazados si `casioplot` está disponible | Revisar residuos. Gráficos y memoria real requieren equipo. |
| 2→2→1–5 Series | Serie ordenada, período, calendario, esquema y tendencia | Estacionalidad, MM/IE, Y desestacionalizada, ciclo e irregularidad | Serie trimestral. Extremos sin MM centrada necesitan interpretación. |
| 2→2→6 Pronóstico | Serie configurada, fecha/horizonte, modo y alfa | Punto, IC de media, IP individual o ambos | Pronosticar siguiente trimestre. El modo se elige en 1–4; 5 muestra desarrollo. |
| 2→2→7–10 Test, supuestos, gráficos, solución | Serie y configuración existente | Corte/MAPE, dummy, diagnósticos, gráfico o solución guiada | Comparar modelo. No extrapolar más allá del esquema validado. |
| 2→3→1–4 DCA, DBCA, factorial, DCL | Respuesta, tratamientos, bloques/factores, réplicas y alfa | SC, CM, F, estimandos y vistas | DCA con tratamientos. El diseño determina la tabla y sus grados de libertad. |
| 2→3→5–8 Pares/IC, comparar, supuestos, gráficos | Diseño/modelo ajustado | Diferencias, intervalos, comparaciones y diagnósticos | Comparar DCA/DBCA. Controlar multiplicidad y supuestos. |
| 2→3→9–11 Teoría, resumen, SC/CM/F/gl | Diseño elegido o anclas de resumen | 9 consulta; 10 resume; 11 reconstruye cantidades identificables | No interpretar teoría como motor de análisis de diseños no implementados. |

## 8 Inferencia

Opciones reales de `SUBUI.menu()`: **1 una media, 2 dos medias, 3 pares, 4 una varianza, 5 razón F, 6 F por pares, 7 combinación, 8 datos RAM, 9 último resultado, 10 intervalos, 11 una proporción, 12 dos proporciones, 13 categorías A/B, 14 proporciones ponderadas**. Las opciones 8 y 9 son de gestión/consulta; las demás calculan. Datos según ruta: observaciones, diferencias, conteos o resúmenes. Se configuran H0, dirección de H1, alfa, método y supuestos. Las salidas incluyen estimación, EE, pivote, gl, p/crítico o IC cuando la ley queda calibrada; las vistas ofrecen desarrollo e interpretación. Ejemplo: 8→1 contrasta una media frente a una referencia, tras confirmar diseño y normalidad. **Diferencia de revisión:** en los 114 archivos históricos, MAS finito en esta área muestra “CPF no implementado hasta 01B” y se usa 9→6. En los 119 actuales, las rutas 8→1/2/10/11/12 permiten medias, proporciones e IC finitos mediante `SUBFIN`; pares, varianzas y combinaciones con CPF siguen limitados.

## 9 Plan y Pearson

| Ruta | Datos/configuración | Intermedios/finales y límite |
| --- | --- | --- |
| 9→1/2 | Efecto, varianza/proporción, alfa, cola; beta objetivo para 2 | Potencia, beta o n mínimo bajo modelo elegido. Los 119 actuales añaden “Media t (s piloto)” con `SUBNCT`; bajo CPF se declara aproximación. |
| 9→3/10 | Margen absoluto o porcentual, parámetro y diseño | Tamaño requerido y margen alcanzado. |
| 9→4/7 | Observadas y distribución de referencia | Bondad de ajuste Pearson; revisar esperadas y parámetros estimados. |
| 9→5/8/9 | Tabla de conteos, alfa; diseño independencia u homogeneidad | Márgenes, esperadas Eij, aportes, Chi², gl, p si calibrado. Si alguna Eij<5, la salida es descriptiva; Fisher 2×2 se ofrece cuando procede. |
| 9→6 | Media/proporción y tamaño de población finita | En 114: contraste Z con corrección finita. En 119: Z con varianza conocida, t aproximada con varianza muestral, IC y censo; `CPF09` amplía dos poblaciones. |

## 10 Normalidad y pruebas no paramétricas

| Ruta | Entrada y configuración | Resultado y límite |
| --- | --- | --- |
| 10→1 Forma | Observaciones o diferencias | Asimetría/exceso descriptivos; no es prueba formal de normalidad. |
| 10→2 Kolmogorov-Smirnov | Observaciones, F0 y origen de parámetros | D y calibración solo cuando corresponde; F0 ajustada o discreta puede dar comparación referencial. |
| 10→3 Rachas | Secuencia binaria o conteos | Rachas y contraste bajo intercambiabilidad. |
| 10→4 Signos | Diferencias y referencia | Conteos de signos, p; ceros excluidos. |
| 10→5 Wilcoxon | Diferencias pareadas, referencia y cola | Rangos y contraste bajo simetría. |
| 10→6 Mann-Whitney | Dos grupos independientes | Rangos, estadístico y contraste; formas comparables para lectura de localización. |
| 10→7 Kruskal-Wallis | 2–4 grupos independientes | Rangos por grupo y contraste. |
| 10→8 Friedman | Bloques completos | Rangos dentro de bloques y contraste. |
| 10→9 Spearman | Pares de observaciones | Correlación de rangos e inferencia según calibración. |

Ejemplo: 10→5 contrasta la mediana de diferencias pareadas frente a cero. Revisa ceros y simetría antes de interpretar p.

## 11–13 Submenús adicionales

| Ruta | Datos/configuración | Intermedios/finales, ejemplo y límite |
| --- | --- | --- |
| 11→1/2 Discretas/continuas | Familia, parámetros y operación | Masa/densidad, CDF, SF, intervalo, cuantil o momentos. Ejemplo: probabilidad binomial; comprobar soporte y parametrización. |
| 11→3 Estimación MM/MV | Observaciones o resumen suficiente y familia | Estimadores y desarrollo; verificar identificabilidad. |
| 11→4/5 Vector discreto/continuo | Tabla conjunta o densidad y evento | Marginales, condicionales, momentos o eventos; límites numéricos según ruta. |
| 11→6/7 Relaciones, mezclas y Bayes | Relación consultada o componentes de mezcla | Expresión, probabilidad posterior o mezcla cuando se ingresa modelo; no toda relación consultada es cálculo. |
| 12→1–5 Formulario | Tema, objetivo y diseño declarados | Búsqueda, resumen, catálogo, ley/estimador y guía; solo calcula si abre explícitamente un área implementada. |
| 13→1 ANOVA y SC | n, k, intercepto y anclas SC/CM/F/gl/R² | Reconstrucción identificable, MCE y F/p si procede. Ejemplo: SCR y R²; no inventa filas ni diagnósticos de residuos. |
| 13→2 Coeficiente e IC | b, EE/Var/MCE y cjj/SCE o T, gl, H0 y alfa | EE, T, p, crítico e IC condicionado por supuestos. Ejemplo: recuperar EE desde MCE·cjj. |
| 13→3 Reconstrucción matricial | n, k, intercepto y X'X, inversa, X'Y, b, Cov o anclas | β, Cov, ANOVA y accesos 1 matrices, 2 HLG, 3 t individual cuando hay datos suficientes. Comprobar dimensiones, redondeo y consistencia. |

## Casio BASIC independiente

El índice público incluye cuatro TXT: `PC4REG`, `PC4SER`, `PC4DIAG` y `PC4DIST`. `PC4REG.txt:17` invoca `Prog "PC4SER"` en la ruta de series; por ello hay que cargar `PC4SER` para usar esa opción. `PC4SER` también puede iniciarse directamente. `PC4DIAG` sirve para diagnóstico y `PC4DIST` es opcional. La fuente principal es TXT; `PROGRAM → LOAD` es el flujo documentado. Los G3M no se distribuyen y no se generó uno nuevo. Consulta [memoria nativa](../arquitectura/MEMORIA.md) antes de escribir listas, matrices o escalares.
