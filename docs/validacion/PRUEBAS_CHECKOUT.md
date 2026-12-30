# Pruebas desde un checkout limpio

El objetivo de escritorio es **CPython 3.11**. La calculadora usa la adaptación registrada de **MicroPython 1.9.4**, pendiente de lectura actual en el equipo; las pruebas de PC no sustituyen una ejecución física. NumPy y SciPy son oráculos de pruebas y nunca se copian a `SUB09B/` en la calculadora.

## Preparar el entorno

En esta validación `uv` instaló CPython 3.11.18 aislado dentro del proyecto. Si ya tienes `uv`, en PowerShell puedes repetirlo sin cambiar Python global:

```powershell
$env:UV_CACHE_DIR = Join-Path (Get-Location).Path '.uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location).Path '.uv-python'
uv python install 3.11
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements-desktop.txt
.\.venv\Scripts\python.exe tools\ejecutar_validacion.py
```

En Windows instala CPython 3.11 desde [python.org](https://www.python.org/downloads/) y comprueba `py -3.11 --version`. Desde la raíz del checkout:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop.txt
.\.venv\Scripts\python.exe tools\empaquetar_sub09b.py
.\.venv\Scripts\python.exe tools\probar_checkout.py
.\.venv\Scripts\python.exe tools\empaquetar_sub09b_actual.py
.\.venv\Scripts\python.exe tools\probar_sub09b_actual.py
```

En Linux o macOS, con `python3.11` instalado:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-desktop.txt
.venv/bin/python tools/empaquetar_sub09b.py
.venv/bin/python tools/probar_checkout.py
.venv/bin/python tools/empaquetar_sub09b_actual.py
.venv/bin/python tools/probar_sub09b_actual.py
```

El empaquetador usa solamente la biblioteca estándar de Python. Las dependencias fijadas en `requirements-desktop.txt` son para las suites numéricas: NumPy 1.26.4 y SciPy 1.11.4. El test que leía el PDF histórico se omite si ese PDF no está en el checkout público; `pypdf` solo sería necesario para repetir esa comprobación local opcional.

## Resultado esperado y límites

El empaquetador debe reconocer **114** módulos, comprobar hashes, nombres 8.3, sintaxis/imports y generar `dist/SUB_REV_09B_INSTALAR_CASIO.zip`. Debe indicar si su SHA-256 coincide **binariamente** con el ZIP histórico; una diferencia de metadatos del contenedor no invalida la igualdad de contenido de las 114 entradas.

El empaquetador actual debe reconocer **119** archivos, cotejarlos con `tools/sub09b_actual_119.sha256`, comprobar nombres, sintaxis e imports y generar `dist/SUB_REV_09B_ACTUAL_119_INSTALAR_CASIO.zip`. El empaquetador Python permite reconstruir el instalador desde cualquier checkout compatible. Los dos empaquetadores dejan intacto el ZIP histórico.

`tools/ejecutar_validacion.py` terminó aquí **41 suites, 619 ejecuciones, 0 fallos, 2 omisiones** y conservó cada log en el directorio generado de registros. El ejecutor histórico también terminó **326** pruebas (una omisión del PDF); el actual terminó **120** heredadas (una omisión). `tests/sub09b/test_actual_119.py` añadió 16 oráculos. [Detalle](VALIDACION_SUB09B_ACTUAL.md). [GitHub Actions](https://github.com/Fabrizzio-07/casio-estadistica-aplicada/actions/workflows/pruebas.yml) confirmó 617 aprobadas, cero fallos, cero errores y dos omisiones.

Los tests copiados usan `src/micropython/SUB09B`, `src/micropython/FINAL09`, `src/casio-basic/txt` y `tests/sub09b/Datos`; el ejecutor ajusta `FINAL_TEST_RELEASE`, `FINAL_PROJECT_ROOT` y los ejemplos REV03/REV04 sin rutas absolutas de un equipo específico. La suite se ejecuta en procesos separados para reducir contaminación entre módulos importados.

La [acción de GitHub](https://github.com/actions/setup-python) fija Python 3.11 en un runner y ejecuta empaquetado y pruebas sin publicar artefactos. La ejecución de CI confirmó la disponibilidad de dependencias y la ejecución de las suites públicas.
