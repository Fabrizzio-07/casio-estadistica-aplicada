# Instalación y uso de Casio BASIC

Los cuatro TXT de `src/casio-basic/txt/` son las fuentes distribuidas: `PC4REG.txt`, `PC4SER.txt`, `PC4DIAG.txt` y `PC4DIST.txt`. La ruta documentada de conversión es **copiar TXT al almacenamiento USB de la fx-CG50 y usar PROGRAM → LOAD** en la calculadora. No se ha probado aquí otro conversor ni se ha generado un G3M nuevo. Los G3M históricos no forman parte de esta distribución.

1. Respalda los programas de memoria principal, listas y matrices de la calculadora. Comprueba el nombre de cada programa ya instalado.
2. Copia por USB los TXT que necesites a la unidad de almacenamiento; expulsa de forma segura.
3. En **MENU → PROGRAM → LOAD**, elige cada TXT. Si el nombre ya existe, comprueba en pantalla antes de reemplazarlo. Empieza por `PC4REG` y carga `PC4SER` si utilizarás series; `PC4DIAG` ayuda a aislar incidencias y `PC4DIST` es opcional.
4. Inicia `PC4REG` desde **PROGRAM**. `PC4SER` también puede iniciarse directamente. Usa EXE para confirmar y EXIT para regresar según la pantalla.

**Regresión:** `PC4REG` puede leer Y de Mat A y X de Mat B, o Y de List 1 y X de List 2 a 5; también ofrece captura manual. Las hipótesis pueden requerir Mat K y Mat M. Antes de escribir en memoria nativa, comprueba la solicitud de confirmación en la interfaz. Respalda `List 6` y las matrices de trabajo. El cálculo puede reemplazar Mat U, V, X, W, Z, T, R, S y Ans, además de escalares A–Z. El mapa detallado está en [Memoria BASIC](../arquitectura/MEMORIA.md).

**Series:** `PC4SER` lee List 1 y escribe Mat U/V, Ans y escalares; comparte memoria de trabajo con regresión. Para recuperar resultados de regresión tras series, ejecuta nuevamente el ajuste. Una captura interrumpida puede dejar datos parciales en U/V.

La conversión TXT→programa mediante LOAD aparece en la guía histórica, pero la instalación actual, los tokens de distribución y la coexistencia con programas previos siguen pendientes de repetición física. No borres todos los programas ni aceptes sobrescrituras sin cotejar el nombre. Los archivos TXT son fuente editable; los G3M son formato nativo histórico o entregable del flujo probado, no una sustitución automática del TXT.

## Otros modelos

Consulta la [tabla de compatibilidad](../../README.md#compatibilidad-de-calculadoras). La disponibilidad del intérprete o del formato de programas no equivale a validación de este proyecto en otros equipos.
