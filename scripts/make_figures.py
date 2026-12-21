#!/usr/bin/env python3
"""Genera las figuras del informe y la presentación.

Requiere que existan los .vti en data/figs (ver README). No necesita MPI.
"""
import csv
import os
import struct

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "figs")
OUT = os.path.join(ROOT, "docs", "figs")
os.makedirs(OUT, exist_ok=True)

DX_MM = 1.0          # tamaño de celda usado en las corridas de figura
DT_US = 1.64217      # paso temporal del neón con dx=1 mm
RHO_P0 = 3.0         # densidad lattice que corresponde a p0
P0_ATM = 1.0


def read_vti(path):
    raw = open(path, "rb").read()
    j = raw.index(b"_", raw.index(b"<AppendedData")) + 1
    n = struct.unpack("<I", raw[j:j + 4])[0]
    data = np.frombuffer(raw[j + 4:j + 4 + n], dtype=np.uint8)
    N = int(round(n ** (1.0 / 3.0)))
    if N ** 3 != n:
        raise ValueError(f"{path}: se esperaba un cubo, n={n}")
    # VTK guarda x rápido: arr[z, y, x]
    return data.reshape((N, N, N))


def block_mean(a, k=2):
    h, w = a.shape
    h -= h % k
    w -= w % k
    return a[:h, :w].reshape(h // k, k, w // k, k).mean(axis=(1, 3))


def save_slices(prefix, steps, path, ncols=2):
    n = len(steps)
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.6 * ncols, 4.2 * nrows),
                             constrained_layout=True)
    axes = np.atleast_1d(axes).ravel()
    for ax, step in zip(axes, steps):
        a = read_vti(os.path.join(DATA, f"{prefix}_{step:05d}.vti"))
        N = a.shape[0]
        # promedio de una losa de 5 capas en z y suavizado 2x2
        slab = a[max(0, N // 2 - 2):N // 2 + 3, :, :].mean(axis=0)
        sl = block_mean(slab, 2)
        im = ax.imshow(sl, origin="lower", extent=[0, N * DX_MM, 0, N * DX_MM],
                       vmin=0, vmax=3, cmap="viridis", interpolation="nearest")
        ax.set_title(f"t = {step} pasos ({step * DT_US:.0f} µs)")
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("y [mm]")
        ax.set_aspect("equal")
        if "chamber" in prefix:
            ax.axvline(0.25 * N * DX_MM, color="w", ls="--", lw=0.8, alpha=0.8)
    for ax in axes[n:]:
        ax.axis("off")
    cb = fig.colorbar(im, ax=axes.tolist(), shrink=0.85, pad=0.02)
    cb.set_label(r"$\rho$ [partículas/celda]")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def save_chamber_profile():
    steps = [0, 50, 100, 150]
    fig, ax = plt.subplots(figsize=(7.2, 4.2), constrained_layout=True)
    for step in steps:
        a = read_vti(os.path.join(DATA, f"chamber2_{step:05d}.vti"))
        N = a.shape[0]
        prof = a.mean(axis=(0, 1))  # promedio en y,z -> perfil en x
        ax.plot(np.arange(N) * DX_MM, prof,
                label=f"t = {step} pasos ({step * DT_US:.0f} µs)")
    N = a.shape[0]
    ax.axvline(0.25 * N * DX_MM, color="k", ls="--", lw=1.0)
    ax.text(0.25 * N * DX_MM + 2, 2.55, "interfaz inicial", fontsize=8)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel(r"$\rho$ [partículas/celda]")
    ax.set_xlim(0, N * DX_MM)
    ax.set_ylim(0, 3.1)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    sec = ax.secondary_yaxis(
        "right",
        functions=(lambda r: r / RHO_P0 * P0_ATM,
                   lambda p: p / P0_ATM * RHO_P0))
    sec.set_ylabel("p [atm]")
    fig.savefig(os.path.join(OUT, "chamber_profile.png"), dpi=180)
    plt.close(fig)


def save_scaling():
    # N=512, 200 pasos, laptop 8C/16T (Docker), sin VTK.
    data = [
        ("1×1", 1, 1, 1, 173.985995, 0.052463),
        ("1×2", 1, 2, 2, 93.449018, 0.057426),
        ("1×4", 1, 4, 4, 51.940979, 0.058579),
        ("1×8", 1, 8, 8, 32.511121, 0.094842),
        ("1×16", 1, 16, 16, 33.558825, 0.062355),
        ("2×2", 2, 2, 4, 57.534151, 0.496990),
        ("2×4", 2, 4, 8, 33.092350, 0.347587),
        ("2×8", 2, 8, 16, 38.021352, 1.241483),
        ("4×2", 4, 2, 8, 38.756247, 4.875211),
        ("4×4", 4, 4, 16, 35.172286, 1.313433),
        ("8×1", 8, 1, 8, 38.101570, 2.479270),
        ("8×2", 8, 2, 16, 40.416157, 3.948521),
    ]
    base = data[0][4]
    labels = [d[0] for d in data]
    times = [d[4] for d in data]
    threads = [d[3] for d in data]
    cmap = {1: "tab:blue", 2: "tab:red", 4: "tab:orange", 8: "tab:green"}
    colors = [cmap[d[1]] for d in data]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2),
                                   constrained_layout=True)
    ax1.bar(labels, times, color=colors)
    ax1.set_ylabel("tiempo del loop [s]")
    ax1.set_title("N=512, 200 pasos (laptop 8C/16T)")
    ax1.tick_params(axis="x", rotation=45)
    ax1.grid(axis="y", alpha=0.3)
    for i, t in enumerate(times):
        ax1.text(i, t + 2.5, _es(t, 1), ha="center", fontsize=8)

    speed = [base / t for t in times]
    ax2.plot([1, 8], [1, 8], "k--", lw=1, label="ideal (8 núcleos)")
    ax2.scatter(threads, speed, c=colors, s=65, zorder=3)
    # Etiquetas a un lado del punto; donde se juntan, se separan en vertical.
    offsets = {
        "1×1": (8, -4), "1×2": (8, -4), "1×4": (8, 0), "2×2": (8, -8),
        "1×8": (8, 6), "2×4": (-30, -2), "8×1": (8, -3), "4×2": (-30, -8),
        "1×16": (-38, 6), "4×4": (8, -2), "2×8": (-32, -5), "8×2": (8, -9),
    }
    for d, s in zip(data, speed):
        ax2.annotate(d[0], (d[3], s), textcoords="offset points",
                     xytext=offsets[d[0]], fontsize=9)
    ax2.set_xlabel("hilos totales (P×T)")
    ax2.set_ylabel("speedup vs 1×1")
    ax2.set_xlim(0, 18)
    ax2.set_ylim(0, 8.5)
    ax2.grid(alpha=0.3)
    ax2.legend(fontsize=8)
    fig.savefig(os.path.join(OUT, "scaling.png"), dpi=180)
    plt.close(fig)

    # Fracción de comunicación (solo configuraciones con P>1)
    sel = [d for d in data if d[1] > 1]
    fig, ax = plt.subplots(figsize=(6.4, 3.4), constrained_layout=True)
    frac = [100.0 * d[5] / d[4] for d in sel]
    ax.bar([d[0] for d in sel], frac, color=[cmap[d[1]] for d in sel])
    ax.set_ylabel("comunicación / tiempo [%]")
    ax.set_title("Costo de bsp_sync + halos (N=512)")
    ax.set_ylim(0, max(frac) * 1.18)
    ax.grid(axis="y", alpha=0.3)
    for i, f in enumerate(frac):
        ax.text(i, f + 0.3, f"{_es(f, 1)} %", ha="center", fontsize=8)
    fig.savefig(os.path.join(OUT, "comm_fraction.png"), dpi=180)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figuras de la presentación de clase. Son archivos aparte para no cambiar los
# del informe (scaling.png y comm_fraction.png). Leen docs/mediciones/.
# 1×8, 2×4 y 4×8: mediana de 5 corridas; las demás, una corrida.
# ---------------------------------------------------------------------------
C_FOCO = "#262686"    # azul de los bloques de Beamer
C_RESTO = "#b4b4dc"   # lavanda del tema
C_TINTA = "#222222"
C_SUAVE = "#555555"
MEDICIONES = os.path.join(ROOT, "docs", "mediciones")


def _es(x, dec):
    return f"{x:.{dec}f}".replace(".", ",")


def leer_mediciones():
    """{"PxT": (tiempo, % comunicación, repeticiones)} con N=512."""
    series = {}
    for nombre in ("scaling_n512_s200_20261216_160316.csv",
                   "scaling_n512_s200_extra_20261216_161158.csv",
                   "n512_4x8_x5.csv"):
        actual = {}
        with open(os.path.join(MEDICIONES, nombre)) as f:
            for r in csv.DictReader(f):
                t, c = float(r["time_loop_s"]), float(r["comm_max_s"])
                actual.setdefault(f"{r['P']}×{r['T']}", []).append(
                    (t, 100 * c / t))
        series.update(actual)   # la serie de 5 reemplaza a la de una corrida
    return {k: (float(np.median([a for a, _ in v])),
                float(np.median([b for _, b in v])), len(v))
            for k, v in series.items()}


def save_rendimiento_clase():
    # Solo las que cuentan la historia; las 13 están en el informe.
    med = leer_mediciones()
    filas = [("1×1", "serial"),
             ("1×8", "solo OpenMP"),
             ("2×4", "mejor híbrido"),
             ("8×1", "solo BSP"),
             ("4×8", "solicitada")]
    base = med["1×1"][0]
    fig, ax = plt.subplots(figsize=(4.3, 2.75), constrained_layout=True)
    for y, (cfg, tipo) in enumerate(filas):
        t, _, n = med[cfg]
        sp, foco = base / t, n > 1
        ax.barh(y, sp, height=0.62, color=C_FOCO if foco else C_RESTO)
        peso = "bold" if foco else "normal"
        ax.text(-0.14, y - 0.14, cfg, ha="right", va="center", fontsize=10.5,
                color=C_TINTA, weight=peso)
        ax.text(-0.14, y + 0.24, tipo, ha="right", va="center", fontsize=7.5,
                color=C_SUAVE)
        ax.text(sp + 0.12, y, f"{_es(sp, 2)}×  ({_es(t, 2)} s)", ha="left",
                va="center", fontsize=9.5, color=C_TINTA, weight=peso)
    ax.axvline(0, color="#999999", lw=0.8)
    ax.set_xlim(0, 8.6)
    ax.set_ylim(len(filas) - 0.5, -0.5)
    ax.axis("off")
    ax.set_title("Speedup (y tiempo del loop)", fontsize=9, color=C_TINTA,
                 loc="left")
    fig.legend(handles=[Patch(color=C_FOCO, label="mediana de 5 corridas"),
                        Patch(color=C_RESTO, label="una corrida")],
               loc="outside lower center", ncol=2, frameon=False, fontsize=8)
    fig.savefig(os.path.join(OUT, "rendimiento_clase.png"), dpi=300)
    plt.close(fig)


def save_comunicacion_clase():
    # % del tiempo total; se destacan las de 4 procesos: envían lo mismo
    med = leer_mediciones()
    cfgs = ["2×4", "2×8", "4×2", "4×4", "4×8", "8×1", "8×2"]
    fig, ax = plt.subplots(figsize=(4.1, 2.9), constrained_layout=True)
    for i, cfg in enumerate(cfgs):
        f, foco = med[cfg][1], cfg.startswith("4×")
        ax.bar(i, f, width=0.70, color=C_FOCO if foco else C_RESTO)
        ax.text(i, f + 0.25, f"{_es(f, 1)} %", ha="center",
                va="bottom", fontsize=9.5 if foco else 8.5, color=C_TINTA,
                weight="bold" if foco else "normal")
    ax.set_xticks(range(len(cfgs)))
    ax.set_xticklabels(cfgs, fontsize=10, color=C_TINTA)
    ax.set_yticks([])
    ax.set_ylim(0, 14)
    for lado in ("top", "right", "left"):
        ax.spines[lado].set_visible(False)
    ax.spines["bottom"].set_color("#999999")
    ax.tick_params(axis="x", length=0)
    ax.set_xlabel("procesos × hilos", fontsize=8.5, color=C_SUAVE)
    ax.set_title("Comunicación (% del tiempo total)", fontsize=9,
                 color=C_TINTA, loc="left")
    fig.savefig(os.path.join(OUT, "comunicacion_clase.png"), dpi=300)
    plt.close(fig)


def main():
    save_slices("chamber2", [0, 50, 100, 150],
                os.path.join(OUT, "chamber_slices.png"))
    save_slices("chamber2", [0, 50, 100],
                os.path.join(OUT, "chamber_slices_wide.png"), ncols=3)
    save_slices("chamber2", [0, 100],
                os.path.join(OUT, "chamber_slices_wide2.png"), ncols=2)
    save_slices("sphere2", [0, 25, 50, 75],
                os.path.join(OUT, "sphere_slices.png"))
    save_chamber_profile()
    save_scaling()
    save_rendimiento_clase()
    save_comunicacion_clase()
    print("Figuras en", OUT)


if __name__ == "__main__":
    main()
