# Mediciones 4×8

Pasos para medir la configuración de **4 procesos × 8 hilos** en la misma laptop de
la tabla del informe (Ryzen 7 PRO 4750U).

**Tiempo:** unos 20 minutos, quizás más. La laptop tiene 8 núcleos físicos, así que
los 32 hilos se turnan. Es normal que 4×8 salga igual o más lento que 1×8.

**Antes de empezar:**

- Laptop enchufada y los demás programas cerrados.
- Unos 3 GB de memoria libres, para el paso 3.
- Estar en la carpeta del repo.

---

## 1. Actualizar y compilar

```bash
git pull
docker build -t hpc-lab2:latest -f docker/Dockerfile .
./scripts/docker_shell.sh bash -lc './scripts/build.sh'
```

## 2. Medir con N=512, 5 veces (unos 9 minutos)

Repite 1×8 y 2×4 para comprobar que los tiempos calzan con la tabla actual.

```bash
./scripts/docker_shell.sh bash -lc 'N=512 STEPS=200 CONFIGS="1x8 2x4 4x8 1x8 2x4 4x8 1x8 2x4 4x8 1x8 2x4 4x8 1x8 2x4 4x8" ./scripts/scaling.sh'
cp "$(ls -t results/scaling_*.csv | head -1)" results/n512_4x8_x5.csv
```

Tiempos de referencia de la tabla: 1×8 = 32,51 s y 2×4 = 33,09 s.

## 3. Medir con N=1024, 1 vez (unos 5 minutos)

Comprueba que el tamaño grande también funciona con 4×8.

```bash
./scripts/docker_shell.sh bash -lc 'N=1024 STEPS=200 CONFIGS="4x8" ./scripts/scaling.sh'
cp "$(ls -t results/scaling_*.csv | head -1)" results/n1024_4x8.csv
```

## 4. Revisar antes de subir

```bash
cat results/n512_4x8_x5.csv
cat results/n1024_4x8.csv
```

En cada fila, las dos últimas columnas (`mass0` y `mass1`) deben ser iguales:

| Archivo | Filas | Masa |
|---|---|---|
| `n512_4x8_x5.csv` | 15 | 3298373 |
| `n1024_4x8.csv` | 1 | 26356640 |

## 5. Subir los resultados

El `-f` es necesario porque `results/` está ignorada por Git. También sube los CSV
de las mediciones anteriores.

```bash
git add -f results/*.csv
git commit -m "Agrega mediciones 4x8"
git pull --rebase
git push origin main
```
