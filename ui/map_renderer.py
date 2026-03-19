"""
Renders the 20x20 disaster grid as a clean tactical light-theme map.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.colors import ListedColormap, LinearSegmentedColormap

from environment.grid import CellType, EnvironmentMap
from config import DRONE_COLORS, GRID_WIDTH, GRID_HEIGHT

# ---------------------------------------------------------------------------
# Cell ordering & color list
# ---------------------------------------------------------------------------
CELL_TYPE_ORDER = [
    CellType.EMPTY,
    CellType.OBSTACLE,
    CellType.COLLAPSED_BUILDING,
    CellType.SURVIVOR,
    CellType.BASE,
    CellType.SURVIVOR_FOUND,
]
CELL_INDEX = {ct: i for i, ct in enumerate(CELL_TYPE_ORDER)}

# ---------------------------------------------------------------------------
# Heatmap colormap — transparent at low, vivid red at high
# (works on light backgrounds)
# ---------------------------------------------------------------------------
TACTICAL_HEAT_CMAP = LinearSegmentedColormap.from_list(
    "tactical_heat",
    [
        (0.00, (1.00, 1.00, 1.00, 0.00)),   # fully transparent
        (0.20, (1.00, 0.90, 0.50, 0.20)),   # light amber
        (0.45, (1.00, 0.55, 0.10, 0.45)),   # orange
        (0.70, (0.90, 0.15, 0.05, 0.65)),   # red-orange
        (1.00, (0.60, 0.00, 0.10, 0.82)),   # deep crimson
    ],
    N=256,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
_FIG_BG   = "#F0F4FA"   # outer figure background
_AXES_BG  = "#EEF2F8"   # cell canvas background
_GRID_COL = "#C4CDD8"   # grid line colour
_TITLE    = "#1E2A3A"   # title text
_LABEL    = "#4A5568"   # axis tick labels
_SPINE    = "#B0BEC8"   # border


def render_grid(
    env: EnvironmentMap,
    drones: list,
    heatmap_array: np.ndarray | None = None,
    show_heatmap: bool = False,
    show_hidden_survivors: bool = False,
) -> plt.Figure:

    from config import CELL_COLORS as _colors
    color_list = [_colors[ct.value] for ct in CELL_TYPE_ORDER]

    # ── build grid index matrix ────────────────────────────────
    grid_matrix = np.zeros((GRID_HEIGHT, GRID_WIDTH), dtype=int)
    for y in range(GRID_HEIGHT):
        for x in range(GRID_WIDTH):
            cell = env.cells.get((x, y))
            if cell is None:
                continue
            display = cell.display_type()
            # Only reveal unrescued survivors — don't override SURVIVOR_FOUND (green)
            if (show_hidden_survivors and cell.has_hidden_survivor
                    and cell.cell_type == CellType.SURVIVOR):
                display = CellType.SURVIVOR
            grid_matrix[GRID_HEIGHT - 1 - y, x] = CELL_INDEX.get(display, 0)

    cmap = ListedColormap(color_list)

    # ── figure & axes ──────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(9, 9), facecolor=_FIG_BG)
    ax.set_facecolor(_AXES_BG)

    ax.imshow(
        grid_matrix,
        cmap=cmap,
        vmin=0,
        vmax=len(CELL_TYPE_ORDER) - 1,
        interpolation="nearest",
        aspect="equal",
    )

    # ── heatmap overlay ────────────────────────────────────────
    if show_heatmap and heatmap_array is not None:
        heat_display = np.flipud(heatmap_array.T)
        ax.imshow(
            heat_display,
            cmap=TACTICAL_HEAT_CMAP,
            alpha=1.0,          # alpha encoded in the cmap itself
            vmin=0.0,
            vmax=1.0,
            interpolation="nearest",
            aspect="equal",
        )

    # ── grid lines ─────────────────────────────────────────────
    ax.set_xticks(np.arange(-0.5, GRID_WIDTH,  1), minor=True)
    ax.set_yticks(np.arange(-0.5, GRID_HEIGHT, 1), minor=True)
    ax.grid(which="minor", color=_GRID_COL, linewidth=0.55, alpha=0.70)
    ax.tick_params(which="minor", bottom=False, left=False)

    # ── axis labels ────────────────────────────────────────────
    ax.set_xticks(range(0, GRID_WIDTH,  2))
    ax.set_xticklabels(range(0, GRID_WIDTH, 2),
                       fontsize=7, color=_LABEL, fontfamily="monospace")
    ax.set_yticks(range(0, GRID_HEIGHT, 2))
    ax.set_yticklabels(range(GRID_HEIGHT - 1, -1, -2),
                       fontsize=7, color=_LABEL, fontfamily="monospace")

    for spine in ax.spines.values():
        spine.set_color(_SPINE)
        spine.set_linewidth(1.2)
    ax.tick_params(colors=_LABEL, length=3)

    # ── hidden survivor markers (drawn ABOVE heatmap so they're always visible)
    if show_hidden_survivors:
        from environment.grid import CellType as _CT
        for (sx, sy), cell in env.cells.items():
            if cell.has_hidden_survivor and cell.cell_type == _CT.SURVIVOR:
                ry = GRID_HEIGHT - 1 - sy
                # outer glow
                ax.plot(sx, ry, "s", markersize=20, color="#FACC15",
                        alpha=0.25, zorder=10, markeredgewidth=0)
                # solid yellow square
                ax.plot(sx, ry, "s", markersize=13, color="#FACC15",
                        alpha=1.0, zorder=11,
                        markeredgecolor="#92400E", markeredgewidth=1.5)
                # "S" label
                ax.text(sx, ry, "S", ha="center", va="center",
                        fontsize=7, fontweight="bold",
                        color="#1C1917", zorder=12, fontfamily="monospace")

    # ── drone path trails ─────────────────────────────────────
    for i, drone in enumerate(drones):
        if not drone.is_operational() or len(drone.path_history) < 2:
            continue
        color = DRONE_COLORS[i % len(DRONE_COLORS)]
        pts = drone.path_history[-28:]   # last 28 positions
        n = len(pts)
        for j in range(1, n):
            x1, y1 = pts[j - 1]
            x2, y2 = pts[j]
            ry1 = GRID_HEIGHT - 1 - y1
            ry2 = GRID_HEIGHT - 1 - y2
            alpha = 0.08 + 0.55 * (j / n)   # fades from near-invisible → 0.63
            ax.plot([x1, x2], [ry1, ry2], "-",
                    color=color, linewidth=1.8,
                    alpha=alpha, zorder=3, solid_capstyle="round")

    # ── drone markers ──────────────────────────────────────────
    for i, drone in enumerate(drones):
        dx, dy = drone.position
        ry = GRID_HEIGHT - 1 - dy
        color = DRONE_COLORS[i % len(DRONE_COLORS)]

        if drone.status.value == "failed":
            # red warning circle + bold X
            ax.plot(dx, ry, "o", markersize=30, color="#DC2626",
                    alpha=0.12, zorder=6, markeredgewidth=0)
            ax.plot(dx, ry, "o", markersize=20, color="#DC2626",
                    alpha=0.20, zorder=7, markeredgewidth=0)
            ax.plot(dx, ry, "x", markersize=16, color="#DC2626",
                    markeredgewidth=3.0, zorder=8)
            ax.text(dx, ry + 0.85, "FAILED",
                    ha="center", va="bottom",
                    fontsize=5.5, fontweight="bold",
                    color="#DC2626", zorder=9,
                    fontfamily="monospace",
                    path_effects=[pe.withStroke(linewidth=2, foreground=_FIG_BG)])
            continue

        if not drone.is_operational():
            continue

        # outer soft glow
        ax.plot(dx, ry, "o", markersize=34, color=color,
                alpha=0.08, zorder=4, markeredgewidth=0)
        # mid ring
        ax.plot(dx, ry, "o", markersize=24, color=color,
                alpha=0.16, zorder=5, markeredgewidth=0)
        # white ring separator
        ax.plot(dx, ry, "o", markersize=16, color="white",
                alpha=0.85, zorder=6, markeredgewidth=0)
        # solid coloured core
        ax.plot(dx, ry, "o", markersize=13, color=color,
                alpha=1.0, zorder=7, markeredgewidth=1.5,
                markeredgecolor="white")
        # letter label — white for contrast on dark core
        ax.text(dx, ry, drone.id[-1].upper(),
                ha="center", va="center",
                fontsize=9, fontweight="bold",
                color="white", zorder=8,
                fontfamily="monospace")

    # ── legend ─────────────────────────────────────────────────
    label_cfg = [
        ("empty",              "EMPTY — open floor",     "#94A3B8"),
        ("obstacle",           "OBSTACLE — impassable",  "#374151"),
        ("collapsed_building", "WRECKAGE — high risk",   "#DC6B19"),
        ("survivor",           "SURVIVOR — rescue!",     "#FACC15"),
        ("survivor_found",     "SECURED — rescued",      "#16A34A"),
        ("base",               "BASE HQ — recharge",     "#2563EB"),
    ]
    legend_patches = [
        mpatches.Patch(
            facecolor=_colors[k],
            edgecolor="#00000022",
            linewidth=0.8,
            label=lbl,
        )
        for k, lbl, _ in label_cfg
    ]

    # Add drone legend entries
    drone_labels = [
        ("ALPHA (A)", DRONE_COLORS[0]),
        ("BETA  (B)", DRONE_COLORS[1]),
        ("GAMMA (C)", DRONE_COLORS[2]),
    ]
    drone_patches = [
        mpatches.Patch(facecolor=c, edgecolor="white", linewidth=0.8, label=lbl)
        for lbl, c in drone_labels
    ]
    failed_patch = mpatches.Patch(facecolor="#DC2626", edgecolor="white",
                                   linewidth=0.8, label="✕  DRONE FAILED")

    # Legend placed BELOW the axes so it never overlaps the map
    leg = ax.legend(
        handles=legend_patches + drone_patches + [failed_patch],
        bbox_to_anchor=(0.5, -0.04),
        loc="upper center",
        fontsize=7,
        facecolor="white",
        edgecolor="#B0BEC8",
        labelcolor="#2D3748",
        framealpha=0.96,
        ncol=5,
        handlelength=1.4,
        handleheight=1.2,
        borderpad=0.7,
        labelspacing=0.45,
        columnspacing=0.9,
    )
    for text in leg.get_texts():
        text.set_fontfamily("monospace")
        text.set_fontsize(7)

    ax.set_title(
        "DISASTER GRID  ·  LIVE TACTICAL FEED",
        fontsize=9, color=_TITLE, pad=10,
        fontfamily="monospace", fontweight="bold",
        loc="center",
    )

    plt.tight_layout(pad=0.5)
    return fig
