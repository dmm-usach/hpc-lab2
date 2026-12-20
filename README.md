# Expansión de un gas 3D con autómata celular híbrido (BSPlib + OpenMP)

**Autores:** Gonzalo Ahumada y Daniel Muñoz.
Laboratorio 2 — High Performance Computing, Universidad de Santiago de Chile.

Simulación de un gas que se expande en una malla cúbica, con un **autómata celular
de gas reticular (LGA)** en 3D y paralelismo híbrido:

- **Procesos:** BSPlib (BSPonMPI), con el cubo dividido en bloques de capas.
- **Hilos:** OpenMP dentro de cada bloque.
- **Salida:** archivos `.vti` con la densidad por celda, para ParaView.

El modelo, la validación y el análisis de resultados están en el informe.

## Contenido

```
├── src/gas.cpp          # simulador: autómata, BSP + OpenMP y salida VTK
├── tests/hello.cpp      # prueba de procesos e hilos
├── tests/halo.cpp       # prueba del intercambio de bordes
├── scripts/             # compilar, ejecutar, medir y generar figuras
├── docker/Dockerfile    # entorno: Ubuntu + OpenMPI + BSPonMPI
├── docs/mediciones/     # tiempos medidos (CSV)
└── CMakeLists.txt
```

## Cómo ejecutarlo

### Con Docker (recomendado)

BSPonMPI no está en los repositorios de paquetes; el `Dockerfile` lo descarga y lo
compila. Desde esta carpeta:

```bash
# 1. Crear el entorno (una vez)
docker build -t hpc-lab2:latest -f docker/Dockerfile .

# 2. Compilar
./scripts/docker_shell.sh bash -lc './scripts/build.sh'

# 3. Ejecutar 4 procesos × 8 hilos, con N=256 y 200 pasos
./scripts/docker_shell.sh bash -lc './scripts/run.sh 4 8 256 200'
```

El orden de `run.sh` es: procesos, hilos, N, pasos.

### Sin Docker

Requiere C++17, CMake 3.20, OpenMP, MPI y BSPonMPI instalados.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
OMP_NUM_THREADS=8 mpirun -np 4 --bind-to none ./build/gas 256 200 8 0 gas
```

Si BSPonMPI no está en `/usr/local`, se indica con `-DBSPONMPI_LIBRARY` y
`-DBSPONMPI_INCLUDE_DIR`. `--bind-to none` evita que MPI ate cada proceso a un solo
núcleo, lo que dejaría a sus hilos compitiendo por él.

### Pruebas

```bash
./scripts/docker_shell.sh bash -lc 'mpirun -np 4 --bind-to none ./build/hello 8'
./scripts/docker_shell.sh bash -lc 'mpirun -np 4 --bind-to none ./build/halo_test 8'
```

La primera debe mostrar 8 hilos en cada uno de los 4 procesos. La segunda,
`errores=0` en todos.

## Uso del programa

```
./build/gas [N] [pasos] [hilos] [cada_cuanto_vtk] [prefijo]

  N                celdas por lado (256)
  pasos            pasos de simulación (1000)
  hilos            hilos OpenMP por proceso (1)
  cada_cuanto_vtk  0 = solo al inicio y al final; n = cada n pasos; -1 = sin VTK (0)
  prefijo          nombre de los archivos .vti (gas)
```

El número de procesos lo fija `mpirun -np`. Los demás parámetros son variables de
entorno:

| Variable | Valor por defecto | Significado |
|---|---|---|
| `GEOM` | `sphere` | `sphere` (esfera densa) o `chamber` (cámara de dos presiones) |
| `RHO_H` | `3.0` | densidad alta, en partículas por celda |
| `RHO_L` | `0` (`0.3` en `chamber`) | densidad baja |
| `P_RATIO` | — | razón de presiones; define `RHO_L = RHO_H / P_RATIO` |
| `IFACE_FRAC` | `0.25` | posición de la interfaz, como fracción de `N` |
| `RAMP` | `0` | ancho del gradiente inicial, en celdas |
| `GAS` | `neon` | `neon` o `helium`, para convertir a unidades físicas |
| `DX_MM` | `1` | tamaño de celda en mm; `0` = una partícula por molécula |
| `T0_K`, `P0_ATM` | `300`, `1` | temperatura y presión de referencia |
| `PROFILE_CSV` | — | archivo donde guardar el perfil de densidad por paso |
| `PROFILE_EVERY` | `1` | cada cuántos pasos guardar el perfil |

Ejemplo, cámara de dos presiones 10:1 con un archivo cada 50 pasos (dentro del
contenedor):

```bash
GEOM=chamber P_RATIO=10 RAMP=8 OMP_NUM_THREADS=4 \
  mpirun -np 4 --bind-to none ./build/gas 128 150 4 50 chamber
```

Al terminar, el programa imprime la masa y el momento iniciales y finales, que deben
ser idénticos, y los tiempos:

```
mass0=412365 momentum0=(-273,82,-506)
mass1=412365 (delta=0)
momentum1=(-273,82,-506)
time_loop=... s compute_max=... s comm_max=... s
```

## Modelo, en breve

- Cada celda guarda 6 bits: una partícula por dirección (±x, ±y, ±z), máximo una por
  dirección.
- **Colisión:** una tabla cambia el estado de la celda por otro con la misma masa y
  el mismo momento.
- **Streaming:** cada partícula avanza a la celda vecina en su dirección.
- **Bordes:** periódicos en las tres direcciones.

En cada paso, los procesos calculan las colisiones, envían sus dos capas
fronterizas con `bsp_put`, se sincronizan con `bsp_sync` y mueven las partículas. Si
`N` no es divisible por el número de procesos, el resto se reparte entre los
primeros.

## Resultados

Laptop AMD Ryzen 7 PRO 4750U (8 núcleos físicos, 16 hilos lógicos), Docker, `N=512`,
200 pasos, sin VTK:

| Procesos × hilos | Tiempo (s) | Speedup | Corridas |
|---|---:|---:|---|
| 1×1 (serial) | 173.99 | 1.00 | 1 |
| 1×8 (solo OpenMP) | 32.79 | 5.31 | mediana de 5 |
| 2×4 (mejor híbrido) | 34.03 | 5.11 | mediana de 5 |
| 8×1 (solo BSP) | 38.10 | 4.57 | 1 |
| 4×8 (configuración solicitada) | 38.96 | 4.47 | mediana de 5 |

- Con 8 hilos en total, el híbrido 2×4 rinde de forma similar a solo OpenMP.
- 4×8 ejecuta correctamente, pero sus 32 hilos comparten 8 núcleos y no supera a 1×8.
  También se ejecutó con `N=1024`, en 285 s.
- Masa y momento se conservan exactamente, y la salida con 1 y con 4 procesos es
  idéntica byte a byte.

Las 13 combinaciones están en el informe y los datos en `docs/mediciones/`. Para
repetir las mediciones:

```bash
./scripts/docker_shell.sh bash -lc \
  'N=512 STEPS=200 CONFIGS="1x1 1x8 2x4 8x1 4x8" ./scripts/scaling.sh'
```

El resultado queda en `results/`.

## Figuras

Se generan fuera del contenedor, con Python 3, NumPy y Matplotlib. Los esquemas de
paralelización no necesitan datos:

```bash
python3 scripts/make_comm_figures.py
```

Las de simulación y rendimiento necesitan primero estas corridas:

```bash
mkdir -p data/figs
./scripts/docker_shell.sh bash -lc '
  export OMP_NUM_THREADS=4 RUN="mpirun -np 4 --bind-to none ./build/gas"
  GEOM=chamber P_RATIO=10 RAMP=8 PROFILE_CSV=data/figs/chamber_profile.csv \
    $RUN 128 150 4 50 data/figs/chamber2
  GEOM=sphere PROFILE_CSV=data/figs/sphere_profile.csv \
    $RUN 128 75 4 25 data/figs/sphere2'
python3 scripts/make_figures.py
python3 scripts/plot_evolution.py
```

Todas quedan en `docs/figs/`.

## Limitaciones

- El modelo es isotérmico y, con 6 direcciones, no es isótropo: describe la expansión
  de forma cualitativa.
- Los bordes son periódicos: no simula un recipiente cerrado.
- Las mediciones son de una laptop de 8 núcleos, así que no muestran la escalabilidad
  de 4×8 con 32 núcleos.
