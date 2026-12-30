# Manual de usuario MicroPython

Sigue primero la [instalación](../instalacion/MICROPYTHON.md). Las instrucciones de interfaz se basan en el código y los manuales de revisión; los menús de FINAL09 y SUB09B no han sido repetidos en un equipo en esta auditoría.

## Inicio y navegación

Abre `FININI.py` desde Python. El menú principal de FINAL09 tiene **1 Datos, 2 Procedimientos, 3 Catálogo PC4, 4 Teclas, 5 Distribuciones, 6 Biblioteca, 7 Resolver**. SUB09B agrega **8 Inferencia, 9 Plan y Pearson, 10 Normalidad y NP, 11 Prob y vectores, 12 Formulario, 13 Regresión resumida**. Escribe el número y pulsa EXE. `0` vuelve, `x` cancela una captura, `b` retrocede donde se indica, `c` consulta ayuda o datos, y `f`/`a` avanzan o retroceden páginas. `H` muestra ayuda contextual donde esté disponible. Los números pueden variar dentro de un submenú; lee el título antes de confirmar.

## Datos, cálculo y resultados

En **1 Datos**, crea un conjunto, indica si es regresión, serie o experimento, captura valores y revisa las filas y metadatos antes de calcular. **2 Procedimientos** abre esas tres áreas y la gestión de ejercicio. Selecciona el conjunto, ajusta el procedimiento y los parámetros pedidos por pantalla: alfa, intercepto, períodos, diseño o contraste, según el área. Confirma la vista previa y los supuestos. La pantalla de resultado ofrece vistas rápida, desarrollo, teoría e interpretación donde correspondan. No concluyas un contraste si la pantalla declara calibración insuficiente.

En SUB09B, **8 Inferencia** puede capturar datos resumidos o usar datos RAM. Elige hipótesis nula, alternativa, nivel y supuestos antes de confirmar el cálculo. Por ejemplo, para una media sigue **8 → 1**, proporciona la muestra o el resumen solicitado, selecciona el contraste e interpreta estimación, estadístico, p e intervalo solo cuando el método queda calibrado. El [catálogo](../funcionalidades/CATALOGO.md) distingue las rutas implementadas de las fórmulas consultables.

Para nuevos usuarios se recomienda la actualización SUB09B de **119 archivos**. Si declaras **MAS finito sin reemplazo** en **8 → 1/2/10/11/12**, la revisión actual abre las rutas de medias, proporciones e intervalos con corrección finita; la revisión histórica de 114 restringía parte de estas rutas. **9 → 1/2** ofrece el modelo «Media t (s piloto)» para potencia y tamaño con t no central. Estas aproximaciones declaran sus supuestos en pantalla. Los informes muestran gl, ley, error estándar, valores p e intervalos cuando proceden; un censo evita el pivote inferencial.

## Sesión y guardado

Los conjuntos y borradores son RAM de sesión. En las vistas SUB09B, **6 Solo resultado** consulta sin guardar; **12 Opciones guardado** permite guardar voluntariamente. Algunas vistas usan `g` para guardado. **Biblioteca** muestra resultados conservados durante la sesión. Revisa la confirmación antes de eliminar un ID o reemplazar datos. Al salir o reiniciar Python se puede perder la sesión; no la uses como único respaldo de datos.

El menú histórico muestra seis espacios de conjuntos y cuatro libros de resultados. La memoria real libre, la latencia y el comportamiento con datos grandes no se midieron en esta auditoría. Los archivos de más de 300 líneas se preparan en PC; el límite de 300 líneas citado en la documentación corresponde al **editor Python**, no a una prueba de imposibilidad de ejecución.

## Ayuda y recuperación

`H` abre ayuda de la página y `hN` puede consultar una opción específica en SUB09B; `0` sale de la ayuda. Si aparece un error, anota revisión, secuencia de menú, datos, mensaje y pantalla. Revisa primero que todos los módulos estén en una sola carpeta de la revisión elegida. Para un problema de memoria, sal del programa de forma normal, reinicia la sesión y usa un conjunto pequeño; conserva el caso para el protocolo físico. Si un resultado parece incorrecto, coteja datos, unidades, diseño, alfa y supuestos antes de repetirlo.
