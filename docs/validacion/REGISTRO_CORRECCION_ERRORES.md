# Registro de incidencias y correcciones

Fecha: 2026-12-29. Los originales de los 119 módulos, su manifiesto y sus instaladores se conservaron intactos. Ninguna incidencia reproducida exigió modificar algoritmos de la calculadora. La primera corrida de escritorio registró 9 fallos de 603 ejecuciones; la corrida final, 0 fallos de 619 ejecuciones.

| ID y severidad | Módulo / función | Causa y reproducción | Corrección y prueba posterior | Clasificación |
| --- | --- | --- | --- | --- |
| F01, media | `tests/sub09b/test_pc4.py`, imports transferibles | La prueba prohibía `from math` y `import FDATOS`; ambos usos están presentes en el paquete y `FDATOS` es opcional. Primera corrida: 44 ejecutadas, fallo en `test_v5_transferable_imports_and_builtins`. | Admitir `math` y `FDATOS` en la lista del test. La suite PC4 terminó 44/44 sin fallos. | Prueba obsoleta, no import de producción inválido. |
| F02, media | `test_sub_01a.py`, diseño MAS finito | El test heredado exigía “no implementado”; los 119 actuales avanzan a “Datos para media”. Primera corrida actual: 37 ejecutadas, una fallida; la histórica pasó. | Comprobar cada comportamiento según `SUBFIN.one_result`; la histórica sigue exigiendo “no implementado” y la actual captura de datos. Ambas suites de 37 terminaron sin fallos. | Diferencia intencional entre revisiones. |
| F03, baja | `test_pc4.py`, pronóstico 41 | Igualdad exacta rechazó `40.99999999999999`, diferencia de redondeo binario sin cambio de decisión estadística. | Usar tolerancia decimal de 10 lugares en dos aserciones. PC4 44/44. | Prueba numérica demasiado estricta. |
| F04, media | `test_sub_09.py`, `CPF09.contrast` | La prueba heredada esperaba p Normal `0.08098337` con una varianza estimada; la revisión actual usa t aproximada de Welch con gl de Satterthwaite y p `0.08439987`. | El test histórico conserva el oráculo Normal; el actual calcula gl y usa `scipy.stats.t.sf`. Ambas suites de 10 terminaron sin fallos; el nuevo oráculo independiente vuelve a comprobar el caso. | Diferencia metodológica declarada, no error matemático demostrado. |
| F05, media | `test_final_rev01/05/08.py`, FINAL09 | Esas pruebas heredadas esperaban título SUB, hashes SUB y un guion de serie propio de SUB al ejecutarse sobre FINAL09. La secuencia FINAL09 muestra “ID no disponible” y conserva tres conjuntos de RAM antes del final del guion. | Expectativas por revisión, hashes exactos de FINAL09 y comprobación explícita de su mensaje/estado. Las 157 pruebas heredadas ejecutadas sobre FINAL09 pasaron. | Error de ruta/expectativa de prueba; no se mezclaron fuentes. |

La corrección de F01 dejó claro que `FDATOS` es una importación opcional capturada por `FIMPORT.py`; las bibliotecas de escritorio no se añadieron al instalador. Los oráculos posteriores cubren los siete módulos modificados o añadidos de los 119. La clasificación se basa en reproducción local y revisión del código; no equivale a certificación física exhaustiva.

## Corrección de integración continua

La primera ejecución de GitHub Actions detectó ocho errores en dos ejecuciones de REV05. Se añadió el conjunto de datos `tests/Ejemplos/FDATOS.py` sin modificar los algoritmos. La [segunda ejecución](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/actions/workflows/pruebas.yml) confirmó cero errores y cero fallos.
