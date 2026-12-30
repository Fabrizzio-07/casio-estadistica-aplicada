# Validación de SUB09B actual, 119 archivos

Fecha de ejecución local: 2026-12-29. **Fuente canónica:** `src/micropython/SUB09B_DESARROLLO/`. Se desarrollaron los cambios posteriores y se utilizaron estos 119 archivos en una fx-CG50 sin fallos observados. Esta ejecución fue **de escritorio**, no una repetición de la prueba física.

## Entorno y reproducción

CPython **3.11.18** aislado en `.venv/`, NumPy **1.26.4**, SciPy **1.11.4**; `uv` 0.13.6 instaló el entorno. `.venv/`, `.uv-python/` y `.uv-cache/` están excluidos de Git. Desde la raíz: `python tools/empaquetar_sub09b_actual.py` y `python tools/ejecutar_validacion.py` tras instalar `requirements-desktop.txt`. El ejecutor guarda logs individuales en un directorio generado, excluido de Git. Se buscó antes Python global sin encontrarlo; la revisión externa usó CPython 3.13.5, NumPy 2.3.5 y SciPy 1.17.0. Sus resultados se registran como revisión externa comunicada, no como ejecución local nuestra.

## Resultados reales

| Grupo | Pruebas ejecutadas | Aprobadas | Fallidas | Errores | Omitidas | Observación |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| PC4 sobre FINAL09 | 44 | 44 | 0 | 0 | 0 | Prueba de compatibilidad heredada. |
| Suites FINAL01–09 sobre FINAL09 | 157 | 157 | 0 | 0 | 0 | FINAL09 es una revisión separada. |
| Suites FINAL01–09 sobre SUB09B histórico | 157 | 157 | 0 | 0 | 0 | Se usa su árbol de 114. |
| Suites SUB sobre SUB09B histórico | 125 | 124 | 0 | 0 | 1 | PDF histórico ausente del checkout público. |
| Suites SUB heredadas sobre SUB09B actual | 120 | 119 | 0 | 0 | 1 | La prueba de cierre del instalador histórico se mantiene en su revisión. |
| Oráculos nuevos para los 119 actuales | 16 | 16 | 0 | 0 | 0 | t no central, potencia/tamaño, CPF, Welch, menús e informe. |
| **Total de ejecuciones** | **619** | **617** | **0** | **0** | **2** | 41 suites separadas. Algunas pruebas heredadas se ejecutan en más de una revisión. |

El resultado por suite se puede reproducir con el ejecutor. [GitHub Actions](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/actions/workflows/pruebas.yml) confirmó 617 aprobadas, cero fallos, cero errores y dos omisiones. Además, `tools/probar_checkout.py` ejecutó **326** pruebas históricas (325 aprobadas, una omitida) y `tools/probar_sub09b_actual.py` ejecutó **120** pruebas heredadas (119 aprobadas, una omitida). Estos ejecutores solapan casos con la tabla: no se suman como cobertura nueva. La omisión del PDF evita publicar un documento académico; no omite un cálculo.

Las suites cubren áreas implementadas, con distinto grado de profundidad:

| Área | Evidencia de escritorio | Límite de la evidencia |
| --- | --- | --- |
| Regresión, selección, matrices, diagnósticos e intervalos | `test_pc4.py`, `test_final_rev07/08/09.py`, `test_sub_08/09.py` | No se exploraron todas las matrices casi singulares ni todas las combinaciones de predictores. |
| Series, estacionalidad, tendencia y pronóstico | `test_final_rev05/07/08/09.py`, `test_sub_05.py` | Los gráficos, memoria y teclas reales requieren calculadora. |
| ANOVA y diseños experimentales | `test_final_rev08/09.py`, `test_sub_08.py` | Los ejemplos docentes no constituyen un barrido exhaustivo de diseños y tamaños. |
| Inferencia, distribuciones, normalidad y no paramétricas | `test_sub_01a/01b/02/03/07_rc/08/09.py` | La validez depende de diseño y supuestos declarados; otras entradas extremas pueden faltar. |
| Potencia t, CPF, Welch, censos y rutas nuevas | `test_actual_119.py` y suites SUB heredadas | 16 casos nuevos con oráculos; falta el protocolo físico del paquete final. |

La inspección de imports y sintaxis de los **119 módulos** se realizó en el empaquetador Python. La tabla representa pruebas concretas, no una afirmación de cobertura completa de todas las rutas o de ausencia de fallos futuros.

## Paquetes e integridad

`tools/empaquetar_sub09b.py` reconstruyó **114** entradas y reprodujo **binariamente** el ZIP histórico: SHA-256 `7548355a8276830c96ae0cc8fabb406c3e5c5e7d0e1a3ae4bb1ff475d94f2734`. `tools/empaquetar_sub09b_actual.py` reconstruyó **119** entradas; SHA-256 del contenedor Python `d8a911a8239a80baaeb131721d6a8146170ac01c470b8ae1a79054f69076c982`. El contenedor PowerShell previamente verificado tiene SHA-256 `514be1cd977556c6d6b707a33d4caa0e4abac06f3af476f26c9468124a449eb4`. Se comprobó aquí que las **119 entradas coinciden byte a byte** entre ambos ZIP y la fuente canónica; los contenedores no son binariamente iguales. Los 119 originales locales también coinciden byte a byte con la fuente canónica. El instalador histórico quedó intacto.

## Alcance numérico y pendientes

Los 16 casos nuevos comparan CDF/SF t no central y potencia con `scipy.stats.nct`, y fórmulas independientes para errores estándar, grados de libertad, p, intervalos y tamaño mínimo. `SciPy` es un oráculo de escritorio; no entra en el instalador. La parametrización de t no central coincide con la [definición de SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.nct.html). La corrección finita con varianza muestral sigue el factor descrito en [Penn State STAT 506](https://online.stat.psu.edu/stat506/Lesson01). La t con CPF se presenta como **aproximación**, no como ley exacta del diseño sin reemplazo.

Las suites no agotan todas las combinaciones de modelos, datos extremos, navegación ni límites de memoria. Pendientes: instalación y protocolo físico de esta versión empaquetada, lectura de SO/MicroPython reales, carga y ejecución BASIC/G3M y comprobación exhaustiva de pantallas. El uso físico previo sigue registrado por separado. No se encontró un error de producción demostrado que justificara crear SUB_REV_10 o editar los 119 archivos.
