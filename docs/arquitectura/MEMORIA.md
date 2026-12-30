# Memoria nativa y sesión

| Programa | Lee | Escribe o puede sobrescribir |
| --- | --- | --- |
| PC4REG | Mat A: Y; Mat B: X; o List 1: Y y List 2–5: X. Mat K/M para hipótesis. | List 6; Mat U, V, X, W, Z, T, R, S; Mat Ans; escalares A–Z. |
| PC4DIAG | Mat A/B | List 6; Mat S, X, T, R, W; N, K, Q y Ans. |
| PC4SER | List 1 | Mat U/V, Ans y escalares de trabajo. |
| MicroPython FINAL/SUB | Datos capturados o importados en sesión | RAM Python; la salida de la sesión puede perderlos. |

Antes de escribir en listas, matrices o programas nativos, confirma el destino en la interfaz y respalda la memoria que necesites conservar.
