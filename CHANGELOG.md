# Historial de cambios

## SUB09B actual, 119 archivos — v1.0.0

- La actualización se utilizó físicamente e incorpora mejoras posteriores al instalador histórico: potencia mediante t no central, tamaño con desviación piloto, inferencia de población finita, aproximación de Welch, intervalos, censos, nuevas rutas y reportes ampliados. El detalle funcional verificado figura en el catálogo y el mapa de menús.
- La fuente canónica sigue en `src/micropython/SUB09B_DESARROLLO/`; el nuevo instalador incluye exactamente 119 archivos. El ZIP histórico de 114 permanece intacto. Identificador de release: `v1.0.0` (pre-release propuesto); el título interno no se cambia.
- En esta validación se corrigieron expectativas obsoletas de pruebas por diferencias legítimas entre revisiones, una importación opcional de `FDATOS` y comparaciones decimales exactas. **No se modificaron algoritmos ni fuentes de calculadora.**
- CPython 3.11.18 con NumPy 1.26.4 y SciPy 1.11.4 se usó para la ejecución completa; consulta los resultados y las limitaciones en `docs/validacion/`.

## Preparación del repositorio — 2026-12-29

- Inventario SHA-256 y auditoría de revisiones existentes.
- Respaldo íntegro fechado y verificado antes de copiar fuentes.
- Copias separadas de FINAL09, SUB09B y Casio BASIC TXT en `src/`; sin cambios en algoritmos.
- Documentación de instalación, uso, estado de validación y publicación.
- Se identificó un árbol de trabajo SUB09B posterior al ZIP: 119 `.py`, frente a 118 del ZIP completo y 114 del instalador. El manifiesto histórico corresponde al ZIP, no a ese árbol posterior.
- Los 119 archivos corresponden a la actualización más reciente, utilizada físicamente. Se generó un instalador nuevo de 119 archivos, conservando intacto el ZIP histórico de 114.

Este registro resume las revisiones distribuidas.

- Se incorporó el ejemplo REV05 a `tests/Ejemplos/FDATOS.py`; GitHub Actions confirmó 617 pruebas aprobadas, 0 fallos, 0 errores y 2 omitidas.
