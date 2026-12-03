"""Figure factories for Epidemic Lab.

All functions come in two forms:
  - plot_*(...)         → creates a new Figure (used by tests and PNG export)
  - draw_*(ax, ...)     → draws into an existing Axes (used by the live Qt UI)

The draw_* functions are the canonical path for the app: they clear the given
axes and re-paint, so the canvas always uses its true pixel size and resizes
correctly when the window is dragged or maximised.  No Figure object is ever
replaced after the canvas is embedded.

All figure factories use constrained_layout=True and avoid tight_layout() so
nothing is ever clipped.  No pyplot global state is used.
"""

import numpy as np
from matplotlib.figure import Figure

# ── Visual identity ───────────────────────────────────────────────────────────
COLOR_S = "#1f77b4"
COLOR_I = "#d62728"
COLOR_R = "#2ca02c"

STRATEGY_COLORS = {
    "uncontrolled": "#d62728",
    "constant":     "#ff7f0e",
    "optimized":    "#1a7f37",
}
STRATEGY_LABELS = {
    "uncontrolled": "Uncontrolled",
    "constant":     "Constant intervention",
    "optimized":    "Optimized intervention",
}

# Font sizes — slightly larger than before for readability
_TITLE_FS  = 13
_LABEL_FS  = 11
_TICK_FS   = 10
_LEGEND_FS = 10
_LW        = 2.5   # line width for all curves


def _style_axes(ax, xlabel, ylabel, title):
    ax.set_xlabel(xlabel, fontsize=_LABEL_FS)
    ax.set_ylabel(ylabel, fontsize=_LABEL_FS)
    ax.set_title(title, fontsize=_TITLE_FS, fontweight="bold", pad=8)
    ax.tick_params(labelsize=_TICK_FS)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


# ── draw_* — paint into an existing Axes (primary path in the Qt app) ─────────

def draw_full_dynamics(ax, t, S, I, R):
    """Clear ax and draw S/I/R trajectories."""
    ax.cla()
    ax.plot(t, S, color=COLOR_S, linewidth=_LW, label="Susceptible")
    ax.plot(t, I, color=COLOR_I, linewidth=_LW, label="Infected")
    ax.plot(t, R, color=COLOR_R, linewidth=_LW, label="Recovered")
    _style_axes(ax, "Time (days)", "Individuals", "SIR dynamics")
    ax.legend(frameon=False, fontsize=_LEGEND_FS)


def draw_strategy_comparison(ax, t, strategies):
    """Clear ax and draw I(t) for each strategy in strategies dict."""
    ax.cla()
    for name, I in strategies.items():
        if name not in STRATEGY_COLORS:
            continue
        ax.plot(t, I,
                color=STRATEGY_COLORS[name],
                linewidth=_LW,
                label=STRATEGY_LABELS[name])
    _style_axes(ax, "Time (days)", "Infected individuals",
                "Intervention strategy comparison")
    ax.legend(frameon=False, fontsize=_LEGEND_FS)


def draw_intervention_schedule(ax, edges, u):
    """Clear ax and draw piecewise-constant intervention schedule.

    Budget is NOT drawn — intensity (dimensionless) and budget (u·days) have
    different units; budget usage is shown as a numeric indicator in the UI.
    """
    edges = np.asarray(edges, dtype=float)
    u     = np.asarray(u,     dtype=float)
    ax.cla()
    ax.step(edges[:-1], u, where="post",
            color=STRATEGY_COLORS["optimized"], linewidth=_LW)
    ax.fill_between(edges[:-1], 0, u, step="post",
                    color=STRATEGY_COLORS["optimized"], alpha=0.18)
    _style_axes(ax, "Time (days)",
                "Intervention intensity  u  (dimensionless)",
                "Optimised intervention schedule")
    ax.set_ylim(0, max(1.0, float(u.max()) * 1.12) if u.size else 1.0)


# ── plot_* — create a standalone Figure (used by tests and PNG export) ─────────

def _new_fig():
    fig = Figure(constrained_layout=True)
    ax  = fig.add_subplot(1, 1, 1)
    return fig, ax


def plot_full_dynamics(t, S, I, R):
    fig, ax = _new_fig()
    draw_full_dynamics(ax, t, S, I, R)
    return fig, ax


def plot_sir_results(t, S, I, R):
    """Backward-compatible wrapper."""
    return plot_full_dynamics(t, S, I, R)


def plot_strategy_comparison(t, strategies):
    fig, ax = _new_fig()
    draw_strategy_comparison(ax, t, strategies)
    return fig, ax


def plot_intervention_schedule(edges, u):
    fig, ax = _new_fig()
    draw_intervention_schedule(ax, edges, u)
    return fig, ax
