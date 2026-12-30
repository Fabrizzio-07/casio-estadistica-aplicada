# Instalación de MicroPython

## Antes de copiar

La calculadora prevista es la fx-CG50. SO 03.80.0222 y MicroPython 1.9.4 son versiones registradas en documentos anteriores, sin lectura actual del equipo. Respalda primero la unidad visible de la calculadora. Mantén FINAL y SUB en carpetas distintas: comparten nombres de módulos con contenido diferente.

## Archivos y destino

| Revisión | Origen de este repositorio | Destino previsto en unidad USB | Cantidad |
| --- | --- | --- | ---: |
| FINAL09 | `src/micropython/FINAL09/*.py` | `/FINAL09/` | 66 |
| SUB09B actual | `src/micropython/SUB09B_DESARROLLO/*.py` | `/SUB09B/` | 119 |
| SUB09B histórico | `src/micropython/SUB09B/*.py` | `/SUB09B/` | 114 |

No agregues un segundo nivel de carpeta ni copies pruebas al destino. El ZIP nuevo `SUB_REV_09B_ACTUAL_119_INSTALAR_CASIO.zip` contiene los **119 `.py` planos** de la actualización actual, con SHA-256 `514be1cd977556c6d6b707a33d4caa0e4abac06f3af476f26c9468124a449eb4`. El instalador histórico de 114 coincide byte a byte con `src/micropython/SUB09B/` y permanece intacto. **No mezcles archivos de ambos ZIP:** antes de reemplazar una instalación, respalda la carpeta `/SUB09B/` y coteja sus nombres.

## Procedimiento

1. Conecta la calculadora al PC y selecciona **F1 USB Flash** si aparece esa opción. Copia todo lo visible a una carpeta de respaldo del PC.
2. Crea `/FINAL09/` o `/SUB09B/` en la unidad y copia todos los `.py` de la revisión elegida. Para la actualización actual de SUB09B deben ser 119 archivos; cuatro son módulos PC4 históricos conservados en el instalador.
3. Comprueba que `FININI.py` y los demás módulos están en la misma carpeta. Expulsa la unidad de forma segura.
4. En la calculadora abre **MENU → Python → carpeta elegida → FININI.py → F1 RUN**. Anota el título exacto mostrado.
5. Si falla, registra pantalla, ruta, revisión y módulo mencionado. Conserva la copia de la unidad y vuelve a la revisión previamente instalada.

No ejecutes a la vez módulos de FINAL09 y SUB09B en una misma carpeta. Se utilizaron físicamente los 119 archivos de SUB09B sin fallos observados; el protocolo exhaustivo sigue pendiente. El paquete de instalación no incluye SciPy: esa biblioteca se usa solamente como referencia en pruebas de escritorio.

## Otros modelos

Consulta la [tabla de compatibilidad](../../README.md#compatibilidad-de-calculadoras). La disponibilidad del intérprete o del formato de programas no equivale a validación de este proyecto en otros equipos.
