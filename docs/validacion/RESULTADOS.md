# Resultados de validación

Fecha: 2026-12-29. Se distinguen comprobaciones de escritorio, registros de uso físico y tareas físicas pendientes.

## Validación definitiva de escritorio

Con CPython **3.11.18**, NumPy **1.26.4** y SciPy **1.11.4**, `tools/ejecutar_validacion.py` ejecutó **41 suites y 619 pruebas: 617 aprobadas, 0 fallidas, 0 errores y 2 omitidas** por el PDF histórico excluido. Separó PC4/FINAL09, SUB09B histórico y SUB09B actual. Los registros de cada suite se generan al ejecutar el validador. [CI en GitHub](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/actions/workflows/pruebas.yml) confirmó los mismos totales. `tools/probar_checkout.py` ejecutó además 326 pruebas históricas con una omisión; `tools/probar_sub09b_actual.py` ejecutó 120 pruebas heredadas de los 119 con una omisión. Estos ejecutores solapan casos y no se suman a 619. [Detalle y límites](VALIDACION_SUB09B_ACTUAL.md).

El empaquetador Python histórico reconstruyó el ZIP de 114 **binariamente idéntico** al original (`7548355a8276830c96ae0cc8fabb406c3e5c5e7d0e1a3ae4bb1ff475d94f2734`). El empaquetador Python actual creó un ZIP de 119 con SHA-256 `d8a911a8239a80baaeb131721d6a8146170ac01c470b8ae1a79054f69076c982`; sus 119 entradas son byte a byte iguales a las del ZIP PowerShell (`514be1cd977556c6d6b707a33d4caa0e4abac06f3af476f26c9468124a449eb4`) y a las fuentes. Los contenedores ZIP actuales difieren binariamente.

**Uso físico registrado:** se utilizaron los 119 archivos en una fx-CG50 sin problemas observados. **Pendiente:** ejecutar y registrar el [protocolo físico](PRUEBAS_FISICAS_SUB09B_119.md) con el paquete final. No se realizaron aquí pruebas físicas ni BASIC/G3M.

## Registro de la etapa de preparación anterior

| Tipo | Resultado de esta auditoría | Límite |
| --- | --- | --- |
| Fuentes copiadas | 66 FINAL09, 114 SUB09B y cuatro TXT BASIC; 0 diferencias SHA-256 con carpetas originales. | Es comparación de bytes, no ejecución. |
| Índice Git de fuentes | Los 303 archivos de `src/` tienen en el índice el mismo contenido byte a byte que el árbol local, comprobado con el hash de objeto sin filtros. | Comparación realizada antes del primer commit. |
| Instalador SUB09B histórico | El ZIP archivado contiene 114 entradas; `tools/verificar_sub09b.ps1` reconstruyó un ZIP de 114 contenidos idénticos, con bytes del contenedor diferentes. | No se instaló de nuevo en calculadora. |
| SUB09B actual de 119 | Se desarrollaron y utilizaron los 119 archivos en la calculadora. Las 119 fuentes se copiaron a `src/micropython/SUB09B_DESARROLLO/` sin diferencias de hash. `tools/empaquetar_sub09b_actual.ps1` generó un ZIP separado y reabrió/verificó 119/119 entradas. | No se repitieron aquí las pruebas físicas ni las suites de CPython; no se extrajo un hash de la calculadora. |
| Imports estáticos | Las declaraciones de importación de primer nivel de ambos árboles citan módulos del mismo paquete, `math`, `casioplot` y `FDATOS`. `FDATOS` es ejemplo opcional en `FIMPORT.py` y se captura `ImportError`. | Imports dinámicos y compatibilidad real de MicroPython requieren pruebas. |
| Pruebas numéricas de escritorio | No ejecutadas **en la etapa anterior**. Los documentos históricos registraban 201 FINAL09 y 326 SUB09B. | Estado superado por la validación definitiva indicada arriba; el PDF histórico continúa excluido. |
| Pruebas de instalación | No ejecutadas. | Requieren equipo o una verificación de transferencia equivalente. |
| Pruebas físicas fx-CG50 | No ejecutadas por esta auditoría. Se utilizaron los 119 archivos actuales físicamente sin problemas observados. | Falta registrar casos, pantallas y alcance; SO, MicroPython, memoria y todos los recorridos no se volvieron a medir aquí. |

Las rutas de las suites públicas en `tests/sub09b/` se adaptaron al árbol `src/`; esta preparación fue comprobada después con CPython 3.11 aislado. El test del PDF histórico se omite explícitamente cuando ese archivo no está incluido. La revisión estática no equivale a prueba de escritorio ni a prueba física.

## Integridad de instaladores

| Paquete | SHA-256 calculado en esta auditoría |
| --- | --- |
| `SUB_REV_09B_INSTALAR_CASIO.zip` | `7548355a8276830c96ae0cc8fabb406c3e5c5e7d0e1a3ae4bb1ff475d94f2734` |
| `SUB_REV_09B_ACTUAL_119_INSTALAR_CASIO.zip` | `514be1cd977556c6d6b707a33d4caa0e4abac06f3af476f26c9468124a449eb4` |

Consultar [Releases](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/releases) para los archivos distribuidos.

## Lista para la calculadora

1. Leer en pantalla el SO y la versión del entorno Python; registrar valores reales.
2. Respaldar unidad y memoria nativa antes de instalar.
3. Transferir FINAL09 y SUB09B por separado; comprobar que cada `FININI.py` carga sus imports locales.
4. Confirmar títulos y todas las opciones del menú principal, ayuda H, `0`, `x`, `a`, `f` y captura `b`/`c`.
5. Ejecutar un caso pequeño de regresión, series, DCA/DBCA e inferencia SUB; cotejar con resultados documentados.
6. Comprobar guardado voluntario y salida sin guardar, uso de RAM, gráficos y tiempos.
7. Cargar TXT BASIC con PROGRAM → LOAD solo tras confirmar nombres, listas y matrices; revisar tokens de distribución.
8. Registrar los casos ya usados físicamente en SUB09B y cualquier incidencia por revisión, datos, pasos y pantalla. Completar el protocolo antes de etiquetar un release como estable.
