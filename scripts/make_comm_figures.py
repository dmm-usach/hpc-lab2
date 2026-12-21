#!/usr/bin/env python3
"""Esquemas de descomposición de dominio y comunicación.

Genera:
  docs/figs/decomposition.png
  docs/figs/halo_exchange.png
  docs/figs/communication_volume.png
  docs/figs/hybrid_threads.png
  docs/figs/hybrid_4x8.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Patch, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "figs")
os.makedirs(OUT, exist_ok=True)

C_PROC = "#cfe2f3"
C_PROC_EDGE = "#3d6b8e"
C_GHOST = "#f6b26b"
C_GHOST_EDGE = "#b45f06"
C_COMM = "#cc4125"
C_LOCAL = "#93c47d"
C_LOCAL_EDGE = "#38761d"
C_COMP = "#9fc5e8"
C_BARRIER = "#cc0000"
C_TEXT = "#222222"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def box(ax, x, y, w, h, fc, ec, lw=1.2, ls="-", alpha=1.0):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec,
                           linewidth=lw, linestyle=ls, alpha=alpha))


def arrow(ax, p0, p1, color=C_COMM, lw=1.8, style="-|>", ls="-", zorder=None):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=15,
                                 linewidth=lw, color=color, linestyle=ls,
                                 shrinkA=0, shrinkB=0, zorder=zorder))


def clean(ax, xlim, ylim):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")


# ---------------------------------------------------------------------------
def decomposition():
    fig, ax = plt.subplots(figsize=(12, 4.3))
    P, w, h, gap, x0, y0 = 4, 2.45, 1.55, 0.75, 0.4, 1.35
    g = 0.18  # ancho del halo
    xr = x0 + P * (w + gap) - gap

    for r in range(P):
        x = x0 + r * (w + gap)
        box(ax, x, y0, w, h, C_PROC, C_PROC_EDGE)
        box(ax, x, y0, g, h, C_GHOST, C_GHOST_EDGE, lw=0.8)
        box(ax, x + g, y0, g, h, C_COMP, C_PROC_EDGE, lw=0.8)
        box(ax, x + w - 2 * g, y0, g, h, C_COMP, C_PROC_EDGE, lw=0.8)
        box(ax, x + w - g, y0, g, h, C_GHOST, C_GHOST_EDGE, lw=0.8)
        ax.text(x + w / 2, y0 + h / 2 + 0.10, f"rank {r}",
                ha="center", va="center", fontsize=12)
        ax.text(x + w / 2, y0 + h / 2 - 0.24, "nx capas",
                ha="center", va="center", fontsize=8, color="#555")
        ax.text(x + w / 2, y0 - 0.26,
                f"[{r * 64}, {(r + 1) * 64})",
                ha="center", va="center", fontsize=8, color="#555")
        if r < P - 1:
            # capa de borde de r -> halo izquierdo de r+1, y viceversa
            nxt = x + w + gap
            arrow(ax, (x + w - 1.5 * g, y0 + 0.72 * h),
                  (nxt + 0.5 * g, y0 + 0.72 * h), lw=1.6, zorder=5)
            arrow(ax, (nxt + 1.5 * g, y0 + 0.28 * h),
                  (x + w - 0.5 * g, y0 + 0.28 * h), lw=1.6, zorder=5)

    ax.annotate("halo\n(copia)", xy=(x0 + 0.09, y0 + h / 2),
                xytext=(x0 - 0.55, y0 + h + 0.35), fontsize=8.5,
                color=C_GHOST_EDGE, ha="center",
                arrowprops=dict(arrowstyle="-", color=C_GHOST_EDGE, lw=0.8))
    ax.text((x0 + xr) / 2, y0 + h + 0.45,
            "cada capa = NY × NZ celdas; la capa de borde (azul) se copia en el halo (naranja) del vecino",
            ha="center", fontsize=9, color="#555")


    # borde periódico
    ax.text((x0 + xr) / 2, y0 - 1.15,
            "borde periódico: rank 3 se comunica con rank 0",
            ha="center", fontsize=9, color="#6a329f")

    # eje x
    arrow(ax, (x0, y0 - 0.60), (xr + 0.5, y0 - 0.60), color="#444", lw=1.1)
    ax.text(xr + 0.62, y0 - 0.60, "x", fontsize=11, va="center")
    ax.text((x0 + xr) / 2, y0 - 0.88,
            "N celdas globales (ejemplo N=256, P=4 → nx=64)",
            ha="center", fontsize=8.5, color="#555")

    clean(ax, (x0 - 0.7, xr + 0.95), (0.3, y0 + h + 0.85))
    ax.set_title("Descomposición del dominio entre procesos (P = 4)", fontsize=14,
                 weight="bold", pad=6)
    fig.savefig(os.path.join(OUT, "decomposition.png"), dpi=200,
                bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
def halo_exchange():
    # Cada rank, de izquierda a derecha: ghost_lo | face_lo | interior |
    # face_hi | ghost_hi (igual que en src/gas.cpp).
    fig, ax = plt.subplots(figsize=(12, 5.0))
    y0, h, s, w = 1.9, 2.2, 0.55, 4.9
    left, right = 0.3, 6.8

    for x, name in ((left, "rank r"), (right, "rank r+1")):
        box(ax, x, y0, w, h, C_PROC, C_PROC_EDGE)
        box(ax, x, y0, s, h, C_GHOST, C_GHOST_EDGE, lw=0.9)
        box(ax, x + s, y0, s, h, C_COMP, C_PROC_EDGE, lw=0.9)
        box(ax, x + w - 2 * s, y0, s, h, C_COMP, C_PROC_EDGE, lw=0.9)
        box(ax, x + w - s, y0, s, h, C_GHOST, C_GHOST_EDGE, lw=0.9)
        ax.text(x + w / 2, y0 + h / 2, name, ha="center", va="center",
                fontsize=15)

    face_hi, ghost_hi = left + w - 1.5 * s, left + w - 0.5 * s
    ghost_lo, face_lo = right + 0.5 * s, right + 1.5 * s
    for x, txt, dy, color in (
            (face_hi, "face_hi", 0.16, C_PROC_EDGE),
            (ghost_hi, "ghost_hi", 0.50, C_GHOST_EDGE),
            (ghost_lo, "ghost_lo", 0.50, C_GHOST_EDGE),
            (face_lo, "face_lo", 0.16, C_PROC_EDGE)):
        ax.text(x, y0 + h + dy, txt, fontsize=12, color=color, ha="center")

    arrow(ax, (face_hi, y0 + h - 0.50), (ghost_lo, y0 + h - 0.50), lw=2.4)
    arrow(ax, (face_lo, y0 + 0.50), (ghost_hi, y0 + 0.50), lw=2.4)

    code = ("bsp_put(right, face_hi, ghost_lo, 0, bytes);\n"
            "bsp_put(left,  face_lo, ghost_hi, 0, bytes);\n"
            "bsp_sync();")
    ax.text(6.0, 0.85, code, ha="center", va="center",
            family="monospace", fontsize=12,
            bbox=dict(facecolor="#f7f7f7", edgecolor="#999999",
                      boxstyle="round,pad=0.35"))

    clean(ax, (0.0, 12.0), (0.1, y0 + h + 0.85))
    ax.set_title("Intercambio de halos entre dos procesos", fontsize=16,
                 weight="bold", pad=4)
    fig.savefig(os.path.join(OUT, "halo_exchange.png"), dpi=200,
                bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
def communication_volume():
    fig, ax = plt.subplots(figsize=(11, 5.4))
    x0, y0, w, h = 2.4, 1.9, 7.0, 2.6

    # interior
    box(ax, x0, y0, w, h, C_PROC, C_PROC_EDGE, lw=1.2)
    # caras x (se envían): azul oscuro, igual que la capa de borde en las
    # demás figuras (el naranja queda solo para los halos que reciben)
    box(ax, x0 - 0.28, y0, 0.28, h, C_COMP, C_PROC_EDGE, lw=1.0)
    box(ax, x0 + w, y0, 0.28, h, C_COMP, C_PROC_EDGE, lw=1.0)
    # bordes y (copias locales)
    box(ax, x0, y0 + h, w, 0.22, C_LOCAL, C_LOCAL_EDGE, lw=1.0)
    box(ax, x0, y0 - 0.22, w, 0.22, C_LOCAL, C_LOCAL_EDGE, lw=1.0)

    ax.text(x0 + w / 2, y0 + h / 2 + 0.10,
            "interior: nx-2 capas", ha="center", fontsize=10, color="#1c3f5e")
    ax.text(x0 + w / 2, y0 + h / 2 - 0.30,
            "cómputo local (OpenMP)", ha="center", fontsize=8.5,
            color="#1c3f5e")

    # etiquetas caras x
    ax.annotate("cara x = 0\n(se envía)", xy=(x0 - 0.14, y0 + h * 0.55),
                xytext=(x0 - 1.55, y0 + h * 0.85), fontsize=9,
                color=C_PROC_EDGE, ha="center",
                arrowprops=dict(arrowstyle="-", color=C_PROC_EDGE, lw=0.8))
    ax.annotate("cara x = nx-1\n(se envía)", xy=(x0 + w + 0.14, y0 + h * 0.55),
                xytext=(x0 + w + 1.45, y0 + h * 0.85), fontsize=9,
                color=C_PROC_EDGE, ha="center",
                arrowprops=dict(arrowstyle="-", color=C_PROC_EDGE, lw=0.8))

    ax.text(x0 + w / 2, y0 + h + 0.36, "borde y: copia local",
            ha="center", fontsize=8.5, color=C_LOCAL_EDGE)
    ax.text(x0 + w / 2, y0 - 0.45, "borde y: copia local",
            ha="center", fontsize=8.5, color=C_LOCAL_EDGE)

    # dimensiones
    ax.annotate("", xy=(x0 - 0.28, y0 - 0.85), xytext=(x0 + w + 0.28, y0 - 0.85),
                arrowprops=dict(arrowstyle="<->", color="#444", lw=1.0))
    ax.text(x0 + w / 2, y0 - 1.10, "nx capas (dirección de la partición)",
            ha="center", fontsize=8.5, color="#444")
    ax.text(x0 + w / 2, y0 - 1.55,
            "z: NZ capas (no dibujado); los bordes y/z son copias locales",
            ha="center", fontsize=8.5, color="#555")

    # leyenda
    handles = [
        Patch(facecolor=C_COMP, edgecolor=C_PROC_EDGE,
              label="2 caras x (se envían): bsp_put"),
        Patch(facecolor=C_LOCAL, edgecolor=C_LOCAL_EDGE,
              label="bordes y/z: copia local"),
        Patch(facecolor=C_PROC, edgecolor=C_PROC_EDGE,
              label="interior: cómputo local"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               fontsize=8.5)

    ax.text(x0 + w / 2, y0 + h + 1.15,
            "Qué se comunica en cada paso: 2 caras, no el volumen",
            ha="center", fontsize=13, weight="bold")
    ax.text(x0 + w / 2, y0 + h + 0.82,
            "cada cara es una capa de NY × NZ celdas",
            ha="center", fontsize=9.5, color="#555")

    clean(ax, (0.5, x0 + w + 1.9), (0.2, y0 + h + 1.35))
    fig.savefig(os.path.join(OUT, "communication_volume.png"), dpi=200,
                bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
def decomposition_uneven():
    fig, ax = plt.subplots(figsize=(12, 5.2))
    N, P = 10, 3
    base, rem = N // P, N % P
    nx = [base + (1 if r < rem else 0) for r in range(P)]
    x0 = [r * base + min(r, rem) for r in range(P)]

    scale, h, gap, y0 = 0.62, 1.5, 0.8, 1.7
    g = 0.16  # ancho del halo
    xs = []
    x = 0.5
    for r in range(P):
        w = nx[r] * scale
        xs.append((x, w))
        box(ax, x, y0, w, h, C_PROC, C_PROC_EDGE)
        box(ax, x, y0, g, h, C_GHOST, C_GHOST_EDGE, lw=0.8)
        box(ax, x + g, y0, g, h, C_COMP, C_PROC_EDGE, lw=0.8)
        box(ax, x + w - 2 * g, y0, g, h, C_COMP, C_PROC_EDGE, lw=0.8)
        box(ax, x + w - g, y0, g, h, C_GHOST, C_GHOST_EDGE, lw=0.8)
        ax.text(x + w / 2, y0 + h / 2 + 0.12, f"rank {r}",
                ha="center", fontsize=11)
        ax.text(x + w / 2, y0 + h / 2 - 0.22, f"nx = {nx[r]}",
                ha="center", fontsize=9, color="#555")
        ax.text(x + w / 2, y0 - 0.28, f"x0 = {x0[r]}",
                ha="center", fontsize=8.5, color="#555")
        ax.text(x + w / 2, y0 - 0.55, f"[{x0[r]}, {x0[r] + nx[r]})",
                ha="center", fontsize=8.5, color="#555")
        if r < P - 1:
            # capa de borde de r -> halo izquierdo de r+1, y viceversa
            xr, nxt = x + w, x + w + gap
            arrow(ax, (xr - 1.5 * g, y0 + 0.75 * h),
                  (nxt + 0.5 * g, y0 + 0.75 * h), lw=1.6, zorder=5)
            arrow(ax, (nxt + 1.5 * g, y0 + 0.25 * h),
                  (xr - 0.5 * g, y0 + 0.25 * h), lw=1.6, zorder=5)
        x += w + gap

    ax.text(0.5, y0 + h + 0.65,
            f"N = {N}, P = {P}  →  base = {base}, resto = {rem}",
            fontsize=11.5, weight="bold")
    ax.text(0.5, y0 + h + 0.35,
            "el resto se reparte en los primeros ranks:  nx(r) = base + 1  si  r < resto",
            fontsize=9, color="#555")
    ax.text(0.5, y0 + h + 0.95,
            "Reparto cuando N no es divisible por P",
            fontsize=13.5, weight="bold")
    ax.text((xs[0][0] + xs[-1][0] + xs[-1][1]) / 2, 0.55,
            "borde periódico: rank 2 se comunica con rank 0",
            ha="center", fontsize=9, color="#6a329f")

    clean(ax, (0.1, xs[-1][0] + xs[-1][1] + 0.3), (0.3, y0 + h + 1.15))
    fig.savefig(os.path.join(OUT, "decomposition_uneven.png"), dpi=200,
                bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
def iso(x, y, z):
    return (x + 0.55 * y, z + 0.32 * y)


def poly3(ax, pts, fc, ec, lw=1.0, alpha=1.0, ls="-", z=2):
    ax.add_patch(Polygon([iso(*p) for p in pts], closed=True, facecolor=fc,
                         edgecolor=ec, linewidth=lw, alpha=alpha,
                         linestyle=ls, zorder=z))


def communication_volume_3d():
    fig, ax = plt.subplots(figsize=(10.5, 5.0))
    nx, ny, nz = 4.0, 2.2, 2.2

    # volumen interior
    poly3(ax, [(0, 0, 0), (nx, 0, 0), (nx, 0, nz), (0, 0, nz)],
          C_PROC, C_PROC_EDGE, z=3)
    poly3(ax, [(0, 0, nz), (nx, 0, nz), (nx, ny, nz), (0, ny, nz)],
          "#bcd5ea", C_PROC_EDGE, z=2)
    poly3(ax, [(nx, 0, 0), (nx, ny, 0), (nx, ny, nz), (nx, 0, nz)],
          "#aecde6", C_PROC_EDGE, z=2)

    # caras x explotadas
    xl = -0.9
    poly3(ax, [(xl, 0, 0), (xl, ny, 0), (xl, ny, nz), (xl, 0, nz)],
          C_COMP, C_PROC_EDGE, z=4)
    xr = nx + 0.9
    poly3(ax, [(xr, 0, 0), (xr, ny, 0), (xr, ny, nz), (xr, 0, nz)],
          C_COMP, C_PROC_EDGE, z=4)

    # conectores
    for (x0_, y0_, z0_) in [(0, 0, 0), (0, ny, 0), (0, ny, nz), (0, 0, nz)]:
        ax.plot([iso(xl, y0_, z0_)[0], iso(x0_, y0_, z0_)[0]],
                [iso(xl, y0_, z0_)[1], iso(x0_, y0_, z0_)[1]],
                ls="--", color=C_PROC_EDGE, lw=0.8, zorder=1)
    for (x0_, y0_, z0_) in [(nx, 0, 0), (nx, ny, 0), (nx, ny, nz),
                            (nx, 0, nz)]:
        ax.plot([iso(xr, y0_, z0_)[0], iso(x0_, y0_, z0_)[0]],
                [iso(xr, y0_, z0_)[1], iso(x0_, y0_, z0_)[1]],
                ls="--", color=C_PROC_EDGE, lw=0.8, zorder=1)

    # etiquetas
    ax.text(*iso(nx / 2, 0, nz / 2), "interior\ncómputo local",
            ha="center", va="center", fontsize=9, color="#12395a")


    # dimensiones
    ax.annotate("", xy=iso(0, 0, -0.2), xytext=iso(nx, 0, -0.2),
                arrowprops=dict(arrowstyle="<->", color="#444", lw=1.0))
    ax.text(*iso(nx / 2, 0, -0.55), "nx", ha="center", fontsize=9,
            color="#444", zorder=10)


    handles = [
        Patch(facecolor=C_COMP, edgecolor=C_PROC_EDGE,
              label="caras x (se envían): bsp_put"),
        Patch(facecolor=C_PROC, edgecolor=C_PROC_EDGE,
              label="volumen interior: cómputo local"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False,
               fontsize=8.5)

    clean(ax, (-2.4, 7.6), (-0.8, 3.6))
    fig.savefig(os.path.join(OUT, "communication_volume_3d.png"), dpi=200,
                bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
def hybrid_threads(P=4, T=4, name="hybrid_threads.png"):
    # schedule(static) + collapse(3) con x como lazo externo: cada hilo recibe
    # un grupo de capas contiguas en x (nx/T capas si la división es exacta).
    fig, ax = plt.subplots(figsize=(10, 4.9))
    x0, y0 = 0.3, 0.8
    bw, bh, hw = 2.1, 3.0, 0.14
    gap = 0.28
    shades = ["#cfe2f3", "#8ab6d6"]
    for p in range(P):
        x = x0 + p * (bw + gap)
        box(ax, x, y0, hw, bh, C_GHOST, C_GHOST_EDGE, lw=0.7)
        box(ax, x + bw - hw, y0, hw, bh, C_GHOST, C_GHOST_EDGE, lw=0.7)
        tw = (bw - 2 * hw) / T
        for t in range(T):
            xt = x + hw + t * tw
            box(ax, xt, y0, tw, bh, shades[t % 2], "#7a9cbb", lw=0.5)
            ax.text(xt + tw / 2, y0 + bh / 2, f"h{t}", ha="center",
                    va="center", fontsize=8.5, color="#1c3f5e")
        ax.text(x + bw / 2, y0 + bh + 0.15, f"proceso {p}",
                ha="center", fontsize=13)

    xr = x0 + P * (bw + gap) - gap
    arrow(ax, (x0, y0 - 0.30), (xr, y0 - 0.30), color="#444", lw=1.2)
    ax.text(xr + 0.10, y0 - 0.30, "x", fontsize=13, va="center")

    clean(ax, (x0 - 0.1, xr + 0.35), (0.2, y0 + bh + 0.5))
    ax.set_title(f"P = {P} procesos × T = {T} hilos", fontsize=16,
                 weight="bold", pad=4)
    fig.savefig(os.path.join(OUT, name), dpi=200,
                bbox_inches="tight")
    plt.close(fig)


def main():
    decomposition()
    decomposition_uneven()
    halo_exchange()
    communication_volume()
    communication_volume_3d()
    hybrid_threads()
    hybrid_threads(P=4, T=8, name="hybrid_4x8.png")
    print("Figuras en", OUT)


if __name__ == "__main__":
    main()
