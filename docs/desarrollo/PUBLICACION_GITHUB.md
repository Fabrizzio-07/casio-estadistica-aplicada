# Distribución y mantenimiento

La fuente recomendada es [SUB09B actual](../../src/micropython/SUB09B_DESARROLLO/), con 119 módulos. Los instaladores se distribuyen en [GitHub Releases](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/releases).

1. Instalar CPython 3.11 y las dependencias indicadas en [pruebas](../validacion/PRUEBAS_CHECKOUT.md).
2. Ejecutar `python tools/empaquetar_sub09b_actual.py` y `python tools/ejecutar_validacion.py` desde la raíz del repositorio.
3. Verificar las 119 entradas con [el manifiesto](../../tools/sub09b_actual_119.sha256).
4. Adjuntar el ZIP generado y su SHA-256 a la release correspondiente. No mezclar revisiones.
5. Informar las limitaciones físicas y el estado de validación. La etiqueta v1.0.0 no sustituye la indicación de pre-release mientras el protocolo físico esté pendiente.

Las [pruebas de GitHub Actions](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/actions/workflows/pruebas.yml) terminaron con 617 aprobadas, cero fallos y cero errores, y dos omisiones del PDF histórico no distribuido.
