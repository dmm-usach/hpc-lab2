# Mediciones versionadas

Corridas realizadas el 2026-12-19 en la laptop AMD Ryzen 7 PRO 4750U
(8 núcleos físicos / 16 hilos lógicos), dentro de Docker, sin VTK y con
`--bind-to none`. Se siguieron los pasos de
[`../MEDICIONES_4x8.md`](../MEDICIONES_4x8.md).

## Archivos

- `n512_4x8_x5.csv`: 5 repeticiones de `1×8`, `2×4` y `4×8` con `N=512` y
  200 pasos (15 filas).
- `n1024_4x8.csv`: una corrida de `4×8` con `N=1024` y 200 pasos.
- `scaling_n512_s200_*.csv`: mediciones `N=512` de la tabla principal del
  informe (12 configuraciones en total).

En todos los casos `mass0 == mass1` (ΔM = 0).

## Resumen `N=512` (5 repeticiones)

| Configuración | Hilos totales | Mediana (s) | Mín. (s) | Máx. (s) |
|---|---:|---:|---:|---:|
| `1×8` | 8 | 32.79 | 29.46 | 34.66 |
| `2×4` | 8 | 34.03 | 31.98 | 38.89 |
| `4×8` | 32 | 38.96 | 37.70 | 39.41 |

Masa global en las 15 filas: `3298373`.

## Resumen `N=1024`

| Configuración | Hilos totales | Tiempo (s) | Cómputo (s) | Comunicación (s) | Masa |
|---|---:|---:|---:|---:|---:|
| `4×8` | 32 | 285.43 | 279.79 | 6.43 (2.3%) | 26356640 |

La masa inicial y final coinciden (`delta=0`) y el momento también se conserva.

## Lectura

- Con solo 8 núcleos físicos, `4×8` (32 hilos) no mejora a `1×8`: los hilos
  lógicos comparten núcleos y la barrera BSP pesa más. Es lo esperado y sirve
  para justificar un nodo de 32 hilos para el objetivo `4×8`.
- `N=1024` completa correctamente con `4×8` y la comunicación baja a ~2.3%
  del tiempo total.
- Las corridas se hicieron con aplicaciones de escritorio abiertas, por lo que
  hay dispersión entre repeticiones; se reporta la mediana.
