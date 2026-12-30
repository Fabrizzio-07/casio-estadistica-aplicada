# Comparación de versiones

Auditoría local del 2026-12-29. Las referencias de pruebas físicas describen registros históricos, no una ejecución en esta auditoría.

| Línea | Entrada y paquete | Módulos | Capacidad y estado |
| --- | --- | ---: | --- |
| PC4 v7 | `PC4INI.py`, `PC4REG` BASIC | 21 PY según diagnóstico histórico | Base de regresión y series; 44 pruebas de PC registradas. BASIC v7 requiere pruebas físicas pendientes de comandos de distribución. |
| FINAL06 | No distribuida | 56 | Regresión, series, experimentos. La documentación histórica registra 152 pruebas de PC y aprobación física comunicada por el usuario. Referencia operativa histórica. |
| FINAL09 | `src/micropython/FINAL09/FININI.py` | 66 | Añade fichas y guía de resolución sobre FINAL08. Regresión, series de tiempo y diseños experimentales; 201 pruebas de PC documentadas. Instalación física pendiente. |
| SUB09_FINAL | `SUB09/FININI.py`; ZIP completo e instalable | 114 instalables | Amplía FINAL con inferencia, distribuciones, normalidad, no paramétricas, planificación y regresión por resúmenes. Base declarada de SUB09B. |
| SUB09B histórico | `src/micropython/SUB09B/FININI.py`; ZIP archivado | 114 instalables | Corrige informes, navegación y guardado voluntario de SUB09_FINAL. 326 pruebas de PC documentadas para esta revisión. |
| SUB09B actual | `src/micropython/SUB09B_DESARROLLO/FININI.py`; nuevo ZIP separado | 119 instalables | **Recomendada para nuevos usuarios**. Añade CPF, IC y potencia t; se registra uso físico de los 119 sin fallos observados. Suites de escritorio ejecutadas con CPython 3.11; protocolo físico exhaustivo pendiente. |

También existen FINAL01–05, 07–08; SUB01A, 01B, 02–06, 07_RC y 08_FINAL; PC4 v1–v6. Estas revisiones no forman parte de esta distribución.

## Diferencias comprobadas entre FINAL09 y SUB09B

La comparación de los `.py` **instalables históricos** en `src/micropython/FINAL09/` y `src/micropython/SUB09B/` dio 43 módulos idénticos por SHA-256, 19 nombres compartidos con bytes diferentes, 52 nombres exclusivos de SUB09B y cuatro exclusivos de FINAL09 (`PC4DATA.py`, `PC4INI.py`, `PC4PY.py`, `PC4SUP.py`). Entre los modificados están `FINUI.py`, `FDATA.py`, `FVIEW.py`, `RGFIT.py`, `RGINF.py`, `RGSEL.py`, `RGUI.py`, `TSREP.py` y `TSUI.py`. La coincidencia de otros nombres no demuestra equivalencia de procedimientos o rutas de menú. Por ello ambas ramas se distribuyen por separado. Al comparar FINAL09 con el árbol **actual** SUB09B de 119, el resultado cambia a 47 idénticos, 19 divergentes, 53 exclusivos de SUB y ninguno exclusivo de FINAL; este árbol sí corresponde al nuevo instalador separado.

En FINAL09 el menú principal ofrece Datos, Procedimientos, Catálogo PC4, Teclas, Distribuciones, Biblioteca y Resolver. En SUB09B mantiene esas rutas y añade Inferencia (8), Plan y Pearson (9), Normalidad y NP (10), Prob y vectores (11), Formulario (12) y Regresión resumida (13). Dentro de Procedimientos se conservan Regresión, Series, Experimentos y Gestión de ejercicio. El formulario 12 contiene fórmulas consultables: su presencia no implica cálculo automático.

La suite SUB09B incluye los tests heredados FINAL01–09 y PC4, además de `test_sub_*.py`; el registro histórico declara 201 + 125 = 326 pruebas. La actualización actual contiene **119** `.py`, mientras el ZIP completo histórico contiene **118** fuentes y su instalador **114**. Frente al instalador histórico, la actualización tiene cinco módulos adicionales (`PC4DATA.py`, `PC4INI.py`, `PC4PY.py`, `PC4SUP.py`, `SUBNCT.py`) y seis módulos con distinto hash (`CPF09.py`, `SUB1BREP.py`, `SUB1BUI.py`, `SUBFIN.py`, `SUBPLAN.py`, `SUBUI.py`). El `SUBPLAN.py` actual importa `SUBNCT.py`. El manifiesto histórico describe sus 114 entradas, y `tools/sub09b_actual_119.sha256` describe las 119 actuales. Los 119 módulos se utilizaron en la calculadora. Se preservaron en `src/micropython/SUB09B_DESARROLLO/` y se generó un ZIP nuevo separado; no se alteró el ZIP existente.

## Identificación para publicación

- **Referencia física registrada:** FINAL06. La evidencia es documental y no se repitió con la calculadora en esta auditoría.
- **Candidatas de distribución:** FINAL09, SUB09B histórico y SUB09B actual de 119, con nombres y paquetes separados.
- **Estado físico:** FINAL09 sigue pendiente en la documentación examinada. Se registra uso físico de los 119 archivos actuales de SUB09B sin problemas observados. No se ha registrado aún una matriz completa de casos, hashes extraídos del equipo y resultados; antes de un release etiquetado estable, documentar instalación, imports, menús, memoria y cálculos.
