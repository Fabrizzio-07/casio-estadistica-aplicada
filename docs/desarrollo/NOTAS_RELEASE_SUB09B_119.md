# Notas de release v1.0.0 — SUB09B

**Etiqueta de publicación:** `v1.0.0` (pre-release propuesto). El título interno SUB09B se conserva. la fecha de esta validación de escritorio es 2026-12-29. Esta revisión es la recomendada para nuevos usuarios, separada de FINAL09 y del ZIP SUB09B histórico de 114.

## Entregable

`SUB_REV_09B_ACTUAL_119_INSTALAR_CASIO.zip` contiene exactamente 119 módulos `.py` planos para `/SUB09B/`. ZIP PowerShell local SHA-256 `514be1cd977556c6d6b707a33d4caa0e4abac06f3af476f26c9468124a449eb4`; el instalador reconstruido desde el repositorio con Python tiene SHA-256 `d8a911a8239a80baaeb131721d6a8146170ac01c470b8ae1a79054f69076c982`. Sus 119 contenidos son idénticos. El [manifiesto](../../tools/sub09b_actual_119.sha256) fija los hashes individuales. El instalador histórico no se reemplaza. El ZIP y su `.sha256` se distribuyen mediante [Releases](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/releases).

## Cambios de esta versión

La revisión actual añade potencia y tamaño mediante t no central y desviación piloto (`SUBNCT`, `SUBPLAN`, `SUB1BUI`), rutas de medias/proporciones e IC con corrección finita (`SUBFIN`, `SUBUI`), dos poblaciones con t aproximada de Welch (`CPF09`), manejo de censos e informes ampliados (`SUB1BREP`). La t con CPF sigue identificada como aproximación. Los módulos `PC4DATA`, `PC4INI`, `PC4PY` y `PC4SUP` se incluyen en el instalador aunque no sean alcanzados desde `FININI.py`. [Mapa de menús](../funcionalidades/MAPA_MENUS.md) y [catálogo](../funcionalidades/CATALOGO.md) detallan las rutas.

## Instalación, prueba y límites

Consulta [instalación](../instalacion/MICROPYTHON.md), [manual de usuario](../manual-usuario/MICROPYTHON.md) y [ejemplos físicos propuestos](../validacion/PRUEBAS_FISICAS_SUB09B_119.md). En CPython 3.11.18 se ejecutaron 41 suites por revisión, 619 ejecuciones, 0 fallos, 2 omisiones de PDF histórico; véase [validación](../validacion/VALIDACION_SUB09B_ACTUAL.md). Se utilizaron físicamente los 119 archivos sin problemas observados; falta un protocolo exhaustivo de todas las rutas y memoria en la fx-CG50. SO 03.80.0222 y MicroPython 1.9.4 son valores documentados, pendientes de lectura actual. Casio BASIC TXT y G3M requieren revisión propia.

**Validación pendiente:** completar el protocolo físico del paquete final. [GitHub Actions](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/actions/workflows/pruebas.yml) confirmó 617 aprobadas, cero fallos, cero errores y dos omisiones.
