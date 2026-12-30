# ProgramaFINAL

- La fuente canónica más reciente es `src/micropython/SUB09B_DESARROLLO/`: 119 módulos `.py`, utilizados físicamente en la fx-CG50. El nombre de carpeta se conserva por historial. Recomendar esta revisión a nuevos usuarios; el uso físico confirmado no equivale a validación exhaustiva.
- Mantener separados `src/micropython/SUB09B/` (instalador histórico de 114), `src/micropython/FINAL09/` y los 119 actuales. No mezclar módulos ni sobrescribir sus ZIP o respaldos. Si se demuestra un error de producción, preservar los 119 actuales y crear una revisión diferenciada antes de corregirlo.
- `src/` contiene fuentes del programa; `tests/` pruebas; `docs/` manuales e informes; `tools/` scripts de escritorio. Mantener el repositorio autónomo para las pruebas y el empaquetado.
- Para el instalador histórico ejecutar `tools/empaquetar_sub09b.py` y su manifiesto de 114. Para la revisión actual ejecutar `tools/empaquetar_sub09b_actual.py` o el script PowerShell equivalente con `tools/sub09b_actual_119.sha256`; exige 119 entradas planas ASCII 8.3. No reemplazar el ZIP histórico.
- Ejecutar pruebas por revisión con CPython 3.11 y `requirements-desktop.txt`; `tools/ejecutar_validacion.py` registra cada suite aunque falle. NumPy y SciPy son solo oráculos de escritorio. Separar sus resultados de la inspección estática y la ejecución física. Actualizar README, catálogo, manuales, CHANGELOG e informe de validación ante cambios reales.
- Respetar MicroPython 1.9.4 y SO 03.80.0222 como versiones registradas, pendientes de comprobación actual en el equipo; no añadir dependencias de CPython al instalador. Conservar nombres compatibles, ASCII, memoria limitada, navegación y restricciones del editor Python. No asumir que pasar pruebas de PC implica compatibilidad física.
- Casio BASIC TXT es la ruta principal de PC4. MicroPython complementa los algoritmos existentes. G3M se genera únicamente mediante el flujo nativo probado.
- Confirmar en la interfaz antes de escribir en memoria nativa. Evitar borrados globales. Documentar matrices, listas y escalares.
- Distinguir pruebas numéricas en PC, inspección estática y ejecución física. Las 300 líneas corresponden al editor de Python.

- Distribuir los instaladores mediante GitHub Releases; conservar las convenciones estadísticas documentadas en el repositorio.
