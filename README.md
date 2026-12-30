# ProgramaFINAL para Casio fx-CG50

Proyecto desarrollado por **Fabrizzio Ancajima Cruz**.

Programas docentes de estadística en MicroPython y Casio BASIC para la calculadora **Casio fx-CG50**. Incluyen regresión, series de tiempo, diseño experimental e inferencia. El código se organiza por revisiones independientes; las fórmulas de consulta no siempre corresponden a cálculos implementados.

## Versiones y estado

| Revisión | Entrada | Estado documentado |
| --- | --- | --- |
| PC4 v7 | `PC4INI.py` y `PC4REG` | Base histórica; 44 pruebas de escritorio registradas. |
| FINAL06 | `FINAL06/FININI.py` | Revisión operativa con aprobación física reportada en el historial. |
| [FINAL09](src/micropython/FINAL09/) | `FININI.py` | Revisión separada; suites de escritorio ejecutadas en CPython 3.11, prueba física actual pendiente. |
| [SUB09B actual](src/micropython/SUB09B_DESARROLLO/) | `FININI.py` | **Recomendada para nuevos usuarios**. 119 archivos `.py`; actualización utilizada en una fx-CG50 sin problemas observados. Suites de escritorio ejecutadas; uso físico no equivale a validación exhaustiva. |
| [SUB09B histórico](src/micropython/SUB09B/) | `FININI.py` | **114 instalables**; coincide byte a byte con el ZIP archivado. 326 pruebas de escritorio ejecutadas en el entorno aislado, con una omisión del test de PDF no público. |

FINAL09 y SUB09B tienen menús y módulos distintos. **No se deben mezclar sus archivos.** El sistema 03.80.0222 y MicroPython 1.9.4 son versiones **registradas en la documentación histórica**, no comprobadas actualmente en el hardware. La validación de esta auditoría se describe en [Resultados de validación](docs/validacion/RESULTADOS.md).

## Descarga y validación

[Descargar desde GitHub Releases](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/releases) · [Pruebas automatizadas: 617 aprobadas, 0 errores, 2 omitidas](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/actions/workflows/pruebas.yml).

La versión v1.0.0 se propone como pre-release mientras se completa el protocolo físico.

## Compatibilidad de calculadoras

| Modelo o familia | MicroPython (`.py`) | Casio BASIC (TXT / G3M) |
| --- | --- | --- |
| fx-CG50 | Modelo objetivo; uso físico realizado sin problemas observados. Protocolo completo pendiente. | TXT disponibles; carga y conversión G3M pendientes de validación física actual. |
| fx-CG50 AU, GRAPH90+ E | Candidatas de la misma familia; no probadas con este proyecto. | Candidatas; verificar comandos y formato. |
| fx-CG10, fx-CG20, fx-CG20 AU | Sin modo Python nativo en esta familia. | Candidatas para BASIC de la serie CG; no probadas. |
| fx-9860GIII, fx-9750GIII | Admiten MicroPython; requieren comprobar memoria, pantalla y gráficos antes de usar este paquete. | BASIC potencialmente adaptable; no asumir compatibilidad G3M (familia G1M/G2M). |
| fx-CG100, GRAPH MATH+, fx-1AU GRAPH | Familia con Python; compatibilidad del proyecto pendiente. | No se declara compatibilidad con estos TXT/G3M. |

Disponer de Python o BASIC no garantiza que el programa funcione sin cambios. Se distribuyen fuentes TXT, no archivos G3M. Para convertir o cargar programas BASIC, consultar el [manual](docs/instalacion/CASIO_BASIC.md).

Referencias oficiales: [familias y actualizaciones CASIO](https://edu.casio.com/es/download_service/graph/download/), [fx-CG50](https://edu.casio.com/intl/calculators/graphing/fxcg50/), [fx-9860GIII](https://www.casio.com/es/scientific-calculators/product.FX-9860GIII/), [Python de la fx-CG100](https://support.casio.com/global/es/calc/manual/fx-CG100_1AUGRAPH_es/BONDSYlkjdoxxc.html).

## Instalación rápida y primer inicio

1. Respalda la unidad USB de la calculadora en el PC.
2. Para la versión más reciente elige los **119 `.py`** de `src/micropython/SUB09B_DESARROLLO/` o descarga y extrae `SUB_REV_09B_ACTUAL_119_INSTALAR_CASIO.zip` desde [Releases](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/releases). Copia los 119 archivos planos a `/SUB09B/` en la unidad visible de la FX-CG50. FINAL09 (66 archivos) y el SUB09B histórico (114 instalables) se mantienen como alternativas separadas.
3. Expulsa la unidad de forma segura. En la calculadora, abre **MENU → Python → carpeta elegida → FININI.py → F1 RUN**. Comprueba el título de la revisión antes de usarla.
4. En el menú elige **1 Datos** para capturar o consultar datos y **2 Procedimientos** para un cálculo. Confirma opciones con EXE; `0` vuelve. Consulta la ayuda `H` donde esté disponible.

La instalación actual de 119 SUB09B se ha utilizado físicamente; el protocolo completo de validación sigue pendiente. Sigue el [manual MicroPython](docs/instalacion/MICROPYTHON.md) antes de transferir datos importantes.

## Dos rutas de uso

**MicroPython** utiliza módulos `.py` y guarda los conjuntos y resultados de la sesión en RAM del programa. FINAL09 ofrece regresión, series, experimentos y fichas de resolución; SUB09B agrega inferencia, planificación, distribuciones, pruebas no paramétricas y otras rutas. Por ejemplo, en SUB09B, **8 Inferencia → 1 Una media** solicita datos, hipótesis y nivel; muestra el cálculo y su interpretación según los supuestos indicados. No reemplaza la comprobación del diseño estadístico.

**Casio BASIC** utiliza [TXT](src/casio-basic/txt/) como fuente principal y se inicia desde PROGRAM tras `LOAD`. Usa listas, matrices y escalares nativos, que pueden sobrescribirse. Los G3M no forman parte de esta distribución; no se ha validado un nuevo flujo de generación. Consulta el [manual BASIC](docs/instalacion/CASIO_BASIC.md) y el [mapa de memoria](docs/arquitectura/MEMORIA.md).

## Documentación

- [Catálogo de funcionalidades](docs/funcionalidades/CATALOGO.md)
- [Mapa de menús cotejado con código](docs/funcionalidades/MAPA_MENUS.md)
- [Manual de usuario MicroPython](docs/manual-usuario/MICROPYTHON.md)
- [Instalación de MicroPython](docs/instalacion/MICROPYTHON.md) y [Casio BASIC](docs/instalacion/CASIO_BASIC.md)
- [Auditoría](docs/desarrollo/AUDITORIA_REPOSITORIO.md), [comparación de versiones](docs/desarrollo/COMPARACION_VERSIONES.md) y [publicación](docs/desarrollo/PUBLICACION_GITHUB.md)
- [Pruebas desde un checkout limpio](docs/validacion/PRUEBAS_CHECKOUT.md) y [auditoría de prepublicación](docs/desarrollo/AUDITORIA_PREPUBLICACION.md)
- [Validación de los 119 archivos](docs/validacion/VALIDACION_SUB09B_ACTUAL.md) y [notas de release](docs/desarrollo/NOTAS_RELEASE_SUB09B_119.md)

## Organización y límites

`src/` contiene copias verificadas por hash de los instalables y TXT actuales; `tests/` conserva copias de las pruebas. `docs/` reúne guías nuevas. Los instaladores se descargan desde GitHub Releases.

`src/micropython/SUB09B_DESARROLLO/` es la **fuente canónica de la versión actual**: 119 archivos `.py`. Contiene seis módulos distintos del ZIP histórico y cinco archivos adicionales. Su instalador nuevo se genera por separado; no sustituye el ZIP histórico de 114.

La memoria real, tiempos, gráficos, imports entre carpetas y compatibilidad de USB siguen pendientes de evaluación en la fx-CG50. Los límites matemáticos y condiciones de cada procedimiento se describen en el catálogo y manuales.

