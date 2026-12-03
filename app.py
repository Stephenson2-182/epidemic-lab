"""Epidemic Lab — offline scientific desktop application (PySide6).
                                                                                                                         
Architecture note on canvas management                                                                                   
---------------------------------------                                                                                  
Each CanvasTab owns one Figure and one FigureCanvasQTAgg for its entire
lifetime.  When new simulation data arrives we call draw_*() from
visualization.py to clear and repaint the existing Axes — we never replace
the Figure object.  This is the only approach that lets the Qt layout engine
control the canvas size correctly: the canvas resizes naturally with the
window and splitter, and the figure always fills the full available area.

Entry point: python app.py
"""

import sys
import traceback

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as MplNavBar

from PySide6.QtCore import Qt, QThread, Signal, QSize, QLocale
from PySide6.QtGui import QAction, QFont, QCursor
from PySide6.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from analysis import (
    attack_rate,
    calculate_peak,
    calculate_R0,
    constant_intervention_u,
    cumulative_infections,
    infectious_person_days,
    intervention_effort,
    new_infections,
    objective_value,
)
from export import export_comparison_csv, export_schedule_csv, export_trajectory_csv
from optimization import optimize_intervention
from simulation import run_sir_simulation, simulate_piecewise
from visualization import (
    draw_full_dynamics,
    draw_intervention_schedule,
    draw_strategy_comparison,
)

# ── Reference defaults (regression scenario) ─────────────────────────────────
DEFAULTS = {
    "S0": 9990, "I0": 10, "R0": 0,
    "beta": 0.00004, "gamma": 0.2, "days": 100,
    "budget": 30.0, "u_max": 0.8, "interval": 7, "cost": 100.0,
}

STRATEGY_NAMES  = ["uncontrolled", "constant", "optimized"]
STRATEGY_LABELS = {
    "uncontrolled": "Uncontrolled",
    "constant":     "Constant",
    "optimized":    "Optimized",
}

INDICATOR_ROWS = [
    ("peak_infections",       "Peak infections (individuals)"),
    ("peak_day",              "Peak day (days)"),
    ("new_infections",        "New infections (individuals)"),
    ("cumulative_infections", "Cumulative infections (individuals)"),
    ("attack_rate",           "Attack rate  (% of initial pop.)"),
    ("infectious_person_days","Infectious person-days"),
    ("infections_prevented",  "Infections prevented vs. baseline"),
    ("intervention_effort",   "Intervention effort (u·days)"),
    ("objective",             "Objective value"),
]

# ── Button stylesheet ─────────────────────────────────────────────────────────
_BTN_RUN_STYLE = """
QPushButton {
    font-weight: bold;
    font-size: 13px;
    background-color: #39FF14;
    color: #101510;
    border: none;
    border-radius: 5px;
    padding: 7px 14px;
}
QPushButton:hover {
    background-color: #8aff70;
}
QPushButton:pressed {
    background-color: #29bb12;
}
QPushButton:disabled {
    background-color: #292d29;
    color: #a0a7a0;
}
"""

_BTN_RESET_STYLE = """
QPushButton {
    font-size: 12px;
    background-color: #201c29;
    color: #eee7f3;
    border: 1px solid #55445f;
    border-radius: 4px;
    padding: 5px 10px;
}
QPushButton:hover {
    background-color: #a0a7a0;
}
QPushButton:pressed {
    background-color: #55445f;
}
"""


# ─────────────────────────────────────────────────────────────────────────────
class OptimizationWorker(QThread):
    """Off-thread SLSQP wrapper.  No widget access from run()."""

    optimization_finished = Signal(dict)
    failed                = Signal(str)

    def __init__(self, params, parent=None):
        super().__init__(parent)
        self.params = params

    def run(self):
        try:
            p = self.params
            result = optimize_intervention(
                p["S0"], p["I0"], p["R0"], p["beta"], p["gamma"], p["days"],
                budget=p["budget"], intervention_cost=p["cost"],
                u_max=p["u_max"], interval=p["interval"],
            )
            self.optimization_finished.emit(result)
        except Exception:
            self.failed.emit(traceback.format_exc(limit=5))


# ─────────────────────────────────────────────────────────────────────────────
class CanvasTab(QWidget):
    """One matplotlib Figure embedded in Qt with a navigation toolbar.

    The Figure and canvas are created once and live for the entire session.
    Drawing code clears and repaints the Axes; the Figure object is never
    replaced, so the canvas always fills its allocated space correctly.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        # One figure, one axes, lives forever
        self.fig = Figure(constrained_layout=True)
        self.ax  = self.fig.add_subplot(1, 1, 1)
        self.ax.set_axis_off()
        self.ax.text(0.5, 0.5, "AWAITING SIMULATION — RUN TO INITIATE PROTOCOL",
                     transform=self.ax.transAxes, ha="center", va="center",
                     color="#a3ef67", fontsize=10, wrap=True)

        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.canvas.setMinimumSize(QSize(200, 150))
        # Let the canvas report its preferred size as expanding
        self.canvas.updateGeometry()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(MplNavBar(self.canvas, self))
        layout.addWidget(self.canvas, stretch=1)

        # Also make the tab widget itself expand
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def get_figure(self):
        return self.fig

    def refresh(self):
        """Call after drawing into self.ax to repaint the canvas."""
        self.ax.set_axis_on()
        self.canvas.draw_idle()


# ─────────────────────────────────────────────────────────────────────────────
class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle(
            "Epidemic Lab — SIR Simulation & Intervention Optimisation")
        self.resize(1360, 840)

        self.results    = None   # dict: strategy -> {t, S, I, R, u}
        self.opt_result = None   # raw optimizer output dict
        self.worker     = None   # live OptimizationWorker

        self._build_ui()
        self._build_toolbar()

    # ──────────────────────────────────────────────── layout ─────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(4, 4, 4, 4)
        root.setSpacing(4)

        # Outer horizontal splitter: parameter panel | right area
        h_split = QSplitter(Qt.Horizontal)
        h_split.setChildrenCollapsible(False)
        root.addWidget(h_split)

        h_split.addWidget(self._build_parameter_panel())

        # Results tabs and persistent status row
        results_panel = QWidget()
        results_layout = QVBoxLayout(results_panel)
        results_layout.setContentsMargins(0, 0, 0, 0)
        results_layout.setSpacing(4)

        # ── Graph tabs ───────────────────────────────────────────────────────
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.tab_comparison = CanvasTab()
        self.tab_schedule   = CanvasTab()
        self.tab_dynamics   = CanvasTab()
        self.tabs.addTab(self.tab_comparison, "Strategy comparison")
        self.tabs.addTab(self.tab_schedule,   "Optimised intervention schedule")
        self.tabs.addTab(self.tab_dynamics,   "Full dynamics  (S / I / R)")

        results_layout.addWidget(self.tabs, 1)

        # ── Indicators panel ─────────────────────────────────────────────────
        bottom = QWidget()
        bottom.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bl = QVBoxLayout(bottom)
        bl.setContentsMargins(2, 4, 2, 2)
        bl.setSpacing(4)

        # Status row: optimizer message + budget bar
        status_row = QHBoxLayout()
        self.opt_status_label = QLabel("Optimizer: not run yet.")
        self.opt_status_label.setWordWrap(True)
        self.opt_status_label.setStyleSheet("color:#c4b8d0; font-style:italic;")
        self.budget_bar = QProgressBar()
        self.budget_bar.setFormat("Budget used: %v / %m  (u·days)")
        self.budget_bar.setRange(0, 100)
        self.budget_bar.setValue(0)
        self.budget_bar.setMaximumHeight(20)
        status_row.addWidget(self.opt_status_label, 3)
        status_row.addWidget(self.budget_bar, 2)
        results_layout.addLayout(status_row)

        lbl = QLabel("<b>Scientific indicators</b>")
        bl.addWidget(lbl)

        self.indicator_table = QTableWidget(len(INDICATOR_ROWS), 3)
        self.indicator_table.setHorizontalHeaderLabels(
            [STRATEGY_LABELS[n] for n in STRATEGY_NAMES])
        self.indicator_table.setVerticalHeaderLabels(
            [lbl for _, lbl in INDICATOR_ROWS])
        self.indicator_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.indicator_table.setAlternatingRowColors(True)
        self.indicator_table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents)
        hh = self.indicator_table.horizontalHeader()
        for col in range(3):
            hh.setSectionResizeMode(col, QHeaderView.Stretch)

        self.indicator_table.setMinimumHeight(150)
        self.indicator_table.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.indicator_table.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.indicator_table.verticalHeader().setDefaultSectionSize(24)
        bl.addWidget(self.indicator_table, 1)
        self.tabs.addTab(bottom, "Scientific indicators")
        h_split.addWidget(results_panel)
        h_split.setStretchFactor(0, 0)
        h_split.setStretchFactor(1, 1)
        h_split.setSizes([330, 1030])

        self.statusBar().showMessage("Ready — set parameters and click Run.")

    # ──────────────────────────────────────────── parameter panel ────────────
    def _build_parameter_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(3)
        panel.setStyleSheet("QGroupBox { margin-top: 12px; padding: 4px; } QSpinBox, QDoubleSpinBox { min-height: 19px; padding: 2px 4px; }")

        header = QLabel("Parameters")
        header.setFont(QFont("Segoe UI", 12, QFont.Bold))
        layout.addWidget(header)

        # ── Initial population ───────────────────────────────────────────────
        pop_grp  = QGroupBox("Initial population (individuals)")
        pop_form = QFormLayout(pop_grp)
        pop_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        pop_form.setContentsMargins(6, 6, 6, 6)
        pop_form.setVerticalSpacing(3)

        self.spin_S0 = QSpinBox()
        self.spin_S0.setRange(0, 100_000_000)
        self.spin_S0.setValue(DEFAULTS["S0"])
        self.spin_S0.setToolTip("Initially susceptible individuals")
        pop_form.addRow("Susceptible  S(0)", self.spin_S0)

        self.spin_I0 = QSpinBox()
        self.spin_I0.setRange(0, 100_000_000)
        self.spin_I0.setValue(DEFAULTS["I0"])
        self.spin_I0.setToolTip("Initially infectious individuals")
        pop_form.addRow("Infected  I(0)", self.spin_I0)

        self.spin_R0_init = QSpinBox()
        self.spin_R0_init.setRange(0, 100_000_000)
        self.spin_R0_init.setValue(DEFAULTS["R0"])
        self.spin_R0_init.setToolTip("Initially recovered (immune) individuals")
        pop_form.addRow("Recovered  R(0)", self.spin_R0_init)

        layout.addWidget(pop_grp)

        # ── Epidemic parameters ──────────────────────────────────────────────
        epi_grp  = QGroupBox("Epidemic parameters")
        epi_form = QFormLayout(epi_grp)
        epi_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        epi_form.setContentsMargins(6, 6, 6, 6)
        epi_form.setVerticalSpacing(3)

        self.spin_beta = QDoubleSpinBox()
        self.spin_beta.setDecimals(6)
        self.spin_beta.setRange(1e-6, 1.0)
        self.spin_beta.setSingleStep(1e-5)
        self.spin_beta.setValue(DEFAULTS["beta"])
        self.spin_beta.setToolTip(
            "Transmission rate β [1/(person·day)]\n"
            "Unnormalized model: dS/dt = −β(1−u)SI\n"
            "R₀ = β·S₀/γ")
        epi_form.addRow("β  [1/(person·day)]", self.spin_beta)

        self.spin_gamma = QDoubleSpinBox()
        self.spin_gamma.setDecimals(4)
        self.spin_gamma.setRange(0.001, 1.0)
        self.spin_gamma.setSingleStep(0.01)
        self.spin_gamma.setValue(DEFAULTS["gamma"])
        self.spin_gamma.setToolTip(
            "Recovery rate γ [1/day]\nMean infectious period = 1/γ days")
        epi_form.addRow("γ  [1/day]", self.spin_gamma)

        self.spin_days = QSpinBox()
        self.spin_days.setRange(10, 730)
        self.spin_days.setValue(DEFAULTS["days"])
        self.spin_days.setToolTip("Simulation duration in days")
        epi_form.addRow("Duration (days)", self.spin_days)

        layout.addWidget(epi_grp)

        # ── Optimisation settings (collapsible) ──────────────────────────────
        self.opt_grp  = QGroupBox("Optimisation settings")
        self.opt_grp.setCheckable(True)
        self.opt_grp.setChecked(True)
        opt_form = QFormLayout(self.opt_grp)
        opt_form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        opt_form.setContentsMargins(6, 6, 6, 6)
        opt_form.setVerticalSpacing(3)

        self.spin_budget = QDoubleSpinBox()
        self.spin_budget.setDecimals(2)
        self.spin_budget.setRange(0.01, 100_000)
        self.spin_budget.setSingleStep(1.0)
        self.spin_budget.setValue(DEFAULTS["budget"])
        self.spin_budget.setToolTip(
            "Total intervention budget (u·days).\n"
            "Constraint: Σ uᵢ·Δtᵢ ≤ budget")
        opt_form.addRow("Budget (u·days)", self.spin_budget)

        self.spin_umax = QDoubleSpinBox()
        self.spin_umax.setDecimals(2)
        self.spin_umax.setRange(0.01, 1.0)
        self.spin_umax.setSingleStep(0.05)
        self.spin_umax.setValue(DEFAULTS["u_max"])
        self.spin_umax.setToolTip(
            "Maximum intervention intensity per interval  (0 < u ≤ u_max ≤ 1)")
        opt_form.addRow("Max intensity  u_max", self.spin_umax)

        self.spin_interval = QSpinBox()
        self.spin_interval.setRange(1, 365)
        self.spin_interval.setValue(DEFAULTS["interval"])
        self.spin_interval.setToolTip(
            "Interval length in days (piecewise-constant u).\n"
            "Integer-aligned; last interval may be shorter.")
        opt_form.addRow("Interval (days)", self.spin_interval)

        self.spin_cost = QDoubleSpinBox()
        self.spin_cost.setDecimals(1)
        self.spin_cost.setRange(0.0, 100_000)
        self.spin_cost.setSingleStep(10.0)
        self.spin_cost.setValue(DEFAULTS["cost"])
        self.spin_cost.setToolTip(
            "Quadratic control cost coefficient c:\n"
            "control cost = c · Σ uᵢÂ²·Δtᵢ")
        opt_form.addRow("Cost coefficient", self.spin_cost)

        layout.addWidget(self.opt_grp)

        # ── Buttons ──────────────────────────────────────────────────────────
        self.btn_run = QPushButton("Run simulation")
        self.btn_run.setMinimumHeight(34)
        self.btn_run.setStyleSheet(_BTN_RUN_STYLE)
        self.btn_run.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_run.clicked.connect(self.on_run)
        layout.addWidget(self.btn_run)

        self.btn_reset = QPushButton("Reset to defaults")
        self.btn_reset.setMinimumHeight(28)
        self.btn_reset.setStyleSheet(_BTN_RESET_STYLE)
        self.btn_reset.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_reset.setToolTip(
            "Restore all parameters to the reference demonstration scenario\n"
            "(S₀=9990, I₀=10, β=0.00004, γ=0.2, 100 days, budget=30, …)")
        self.btn_reset.clicked.connect(self.on_reset_defaults)
        layout.addWidget(self.btn_reset)

        # Live R₀ preview
        self.label_R0 = QLabel()
        self.label_R0.setStyleSheet("color:#eee7f3; font-size:12px; margin-top:2px;")
        self._update_R0_preview()
        layout.addWidget(self.label_R0)

        for sp in (self.spin_S0, self.spin_beta, self.spin_gamma):
            sp.valueChanged.connect(self._update_R0_preview)

        layout.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)
        scroll.setMinimumWidth(290)
        scroll.setMaximumWidth(430)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        for spin in panel.findChildren(QSpinBox) + panel.findChildren(QDoubleSpinBox):
            spin.setLocale(QLocale(QLocale.English, QLocale.UnitedStates))
        scroll.setFrameShape(QScrollArea.NoFrame)
        return scroll

    # ──────────────────────────────────────────────── toolbar ─────────────────
    def _build_toolbar(self):
        tb = QToolBar("Main")
        tb.setMovable(False)
        tb.setIconSize(QSize(16, 16))
        self.addToolBar(tb)

        a = QAction(" Save figure (PNG)", self)
        a.setStatusTip("Save the active tab's figure as PNG at 200 dpi")
        a.triggered.connect(self.on_save_figure)
        tb.addAction(a)

        tb.addSeparator()

        a = QAction(" Export data (CSV)", self)
        a.setStatusTip("Export trajectories, comparison and schedule as CSV")
        a.triggered.connect(self.on_export_csv)
        tb.addAction(a)

        tb.addSeparator()

        a = QAction("About", self)
        a.triggered.connect(self.on_about)
        tb.addAction(a)

    # ──────────────────────────────────────────────── helpers ─────────────────
    def _update_R0_preview(self):
        try:
            r0 = calculate_R0(self.spin_beta.value(),
                              self.spin_gamma.value(),
                              self.spin_S0.value())
            self.label_R0.setText("R₀ = β·S₀/γ = <b>%.3f</b>" % r0)
        except ValueError:
            self.label_R0.setText("R₀: γ must be > 0")

    def _collect_params(self):
        return {
            "S0":       self.spin_S0.value(),
            "I0":       self.spin_I0.value(),
            "R0":       self.spin_R0_init.value(),
            "beta":     self.spin_beta.value(),
            "gamma":    self.spin_gamma.value(),
            "days":     self.spin_days.value(),
            "budget":   self.spin_budget.value(),
            "u_max":    self.spin_umax.value(),
            "interval": self.spin_interval.value(),
            "cost":     self.spin_cost.value(),
        }

    def _validate(self, p):
        errs = []
        if p["S0"] + p["I0"] + p["R0"] <= 0:
            errs.append("Initial population must be greater than zero.")
        if p["beta"] <= 0 or p["gamma"] <= 0:
            errs.append("β and γ must be greater than zero.")
        if p["budget"] <= 0:
            errs.append("Intervention budget must be greater than zero.")
        if not (0 < p["u_max"] <= 1):
            errs.append("u_max must be in (0, 1].")
        if p["interval"] < 1:
            errs.append("Intervention interval must be at least 1 day.")
        if errs:
            QMessageBox.warning(self, "Invalid parameters", "\n".join(errs))
            return False
        return True

    # ──────────────────────────────────────────────── actions ─────────────────
    def on_reset_defaults(self):
        """Restore all spinboxes to the reference demonstration scenario."""
        # Block signals to avoid triggering R0 preview multiple times
        widgets = [self.spin_S0, self.spin_I0, self.spin_R0_init,
                   self.spin_beta, self.spin_gamma, self.spin_days,
                   self.spin_budget, self.spin_umax,
                   self.spin_interval, self.spin_cost]
        for w in widgets:
            w.blockSignals(True)

        self.spin_S0.setValue(DEFAULTS["S0"])
        self.spin_I0.setValue(DEFAULTS["I0"])
        self.spin_R0_init.setValue(DEFAULTS["R0"])
        self.spin_beta.setValue(DEFAULTS["beta"])
        self.spin_gamma.setValue(DEFAULTS["gamma"])
        self.spin_days.setValue(DEFAULTS["days"])
        self.spin_budget.setValue(DEFAULTS["budget"])
        self.spin_umax.setValue(DEFAULTS["u_max"])
        self.spin_interval.setValue(DEFAULTS["interval"])
        self.spin_cost.setValue(DEFAULTS["cost"])

        for w in widgets:
            w.blockSignals(False)

        self._update_R0_preview()
        self.statusBar().showMessage(
            "Parameters reset to reference scenario — click Run to simulate.")

    def on_run(self):
        if self.worker is not None and self.worker.isRunning():
            return  # prevent duplicate runs

        p = self._collect_params()
        if not self._validate(p):
            return

        # Fast synchronous part
        try:
            t, S_u, I_u, R_u = run_sir_simulation(
                p["S0"], p["I0"], p["R0"], p["beta"], p["gamma"], p["days"])
            u_const = constant_intervention_u(
                p["budget"], p["days"], p["u_max"])
            t_c, S_c, I_c, R_c = simulate_piecewise(
                p["S0"], p["I0"], p["R0"], p["beta"], p["gamma"],
                p["days"], u_const)
        except Exception as exc:
            QMessageBox.critical(
                self, "Simulation error",
                "Failed to run simulation:\n\n" + traceback.format_exc(limit=4))
            return

        self.results = {
            "uncontrolled": {
                "t": t,   "S": S_u, "I": I_u, "R": R_u, "u": 0.0},
            "constant": {
                "t": t_c, "S": S_c, "I": I_c, "R": R_c, "u": u_const},
        }
        self.opt_result = None

        self._draw_two_strategies()

        # ── Kick off background optimisation ────────────────────────────────
        self.btn_run.setEnabled(False)
        self.btn_run.setText("Optimizing…")
        self.budget_bar.setRange(0, 0)       # indeterminate spinner
        self.budget_bar.setFormat("Optimizing…")
        self.opt_status_label.setText("Optimizer: running…")
        self.opt_status_label.setStyleSheet("color:#ff9b42;")

        self.worker = OptimizationWorker(p, self)
        self.worker.optimization_finished.connect(self.on_optimization_finished)
        self.worker.failed.connect(self.on_optimization_failed)
        self.worker.start()

    def on_optimization_finished(self, res):
        self.worker = None
        p = self._collect_params()

        self.btn_run.setEnabled(True)
        self.btn_run.setText("Run simulation")

        budget_max = max(int(round(p["budget"])), 1)
        self.budget_bar.setRange(0, budget_max)
        self.budget_bar.setValue(
            min(int(round(res["budget_used"])), budget_max))
        self.budget_bar.setFormat("Budget used: %v / %m  (u·days)")

        if not res["success"]:
            self.opt_status_label.setText(
                "Optimizer: FAILED — %s  (fallback shown)" % res["message"])
            self.opt_status_label.setStyleSheet(
                "color:#ff5263; font-weight:bold;")
        else:
            self.opt_status_label.setText(
                "Optimizer: converged.  Budget used: %.2f / %.2f  u·days"
                % (res["budget_used"], p["budget"]))
            self.opt_status_label.setStyleSheet("color:#a3ef67;")

        self.opt_result = res
        self.results["optimized"] = {
            "t": res["t"], "S": res["S"], "I": res["I"], "R": res["R"],
            "u": res["intervention"],
        }
        self._draw_all_strategies()
        self.statusBar().showMessage(
            "Complete — uncontrolled | constant | optimised")

    def on_optimization_failed(self, message):
        self.worker = None
        self.btn_run.setEnabled(True)
        self.btn_run.setText("Run simulation")
        self.budget_bar.setRange(0, 100)
        self.budget_bar.setValue(0)
        self.budget_bar.setFormat("Budget used: —")
        self.opt_status_label.setText("Optimizer: ERROR")
        self.opt_status_label.setStyleSheet(
            "color:#ff5263; font-weight:bold;")
        QMessageBox.critical(
            self, "Optimisation failed",
            "The optimisation raised an exception:\n\n" + message)
        self.statusBar().showMessage("Optimisation failed.")

    # ──────────────────────────────────────────────── drawing ─────────────────
    def _draw_two_strategies(self):
        """Draw uncontrolled + constant into existing axes and refresh."""
        r = self.results

        draw_strategy_comparison(
            self.tab_comparison.ax,
            r["uncontrolled"]["t"],
            {k: r[k]["I"] for k in ("uncontrolled", "constant")})
        self.tab_comparison.refresh()

        draw_full_dynamics(
            self.tab_dynamics.ax,
            r["uncontrolled"]["t"],
            r["uncontrolled"]["S"],
            r["uncontrolled"]["I"],
            r["uncontrolled"]["R"])
        self.tab_dynamics.refresh()

        self._fill_indicators(with_optimized=False)
        self.statusBar().showMessage(
            "Uncontrolled and constant strategies ready — optimising…")

    def _draw_all_strategies(self):
        """Draw all three strategies into existing axes and refresh."""
        r = self.results
        o = r["optimized"]

        draw_strategy_comparison(
            self.tab_comparison.ax,
            r["uncontrolled"]["t"],
            {k: r[k]["I"] for k in ("uncontrolled", "constant", "optimized")})
        self.tab_comparison.refresh()

        draw_full_dynamics(
            self.tab_dynamics.ax,
            o["t"], o["S"], o["I"], o["R"])
        self.tab_dynamics.refresh()

        draw_intervention_schedule(
            self.tab_schedule.ax,
            self.opt_result["intervals"],
            self.opt_result["intervention"])
        self.tab_schedule.refresh()

        self._fill_indicators(with_optimized=True)

    # ──────────────────────────────────────────── indicators ──────────────────
    def _fill_indicators(self, with_optimized):
        p = self._collect_params()
        widths_const = np.array([float(p["days"])])

        baseline_new = new_infections(self.results["uncontrolled"]["S"])

        values = {}
        for name in ("uncontrolled", "constant"):
            r = self.results[name]
            try:
                values[name] = self._strategy_indicators(
                    r["t"], r["S"], r["I"], p,
                    np.array([float(r["u"])]), widths_const,
                    baseline_new if name != "uncontrolled" else None)
            except Exception:
                values[name] = {}  # leave cells as "—" on error

        if with_optimized and self.opt_result is not None:
            o = self.results["optimized"]
            widths_opt = np.diff(self.opt_result["intervals"])
            try:
                values["optimized"] = self._strategy_indicators(
                    o["t"], o["S"], o["I"], p,
                    self.opt_result["intervention"], widths_opt,
                    baseline_new)
                # Use optimizer's own reported objective value
                values["optimized"]["objective"] = self.opt_result["objective"]
            except Exception:
                values["optimized"] = {}

        for row, (key, _) in enumerate(INDICATOR_ROWS):
            for col, name in enumerate(STRATEGY_NAMES):
                item = QTableWidgetItem()
                val = (values.get(name) or {}).get(key)
                item.setText(self._fmt(key, val) if val is not None else "—")
                item.setTextAlignment(Qt.AlignCenter)
                self.indicator_table.setItem(row, col, item)

        self.indicator_table.resizeRowsToContents()

    @staticmethod
    def _strategy_indicators(t, S, I, p, u, widths, baseline_new):
        peak, peak_day = calculate_peak(t, I)
        new_inf = new_infections(S)
        d = {
            "peak_infections":        float(peak),
            "peak_day":               float(peak_day),
            "new_infections":         float(new_inf),
            "cumulative_infections":  float(cumulative_infections(S, p["I0"])),
            "attack_rate":            float(attack_rate(
                                          S, p["S0"], p["I0"], p["R0"])),
            "infectious_person_days": float(infectious_person_days(t, I)),
            "intervention_effort":    float(intervention_effort(u, widths)),
            "objective":              float(objective_value(
                                          I, t, u, widths, p["cost"],
                                          p["S0"] + p["I0"] + p["R0"],
                                          p["days"])),
        }
        if baseline_new is not None:
            d["infections_prevented"] = float(baseline_new) - float(new_inf)
        return d

    @staticmethod
    def _fmt(key, value):
        if value is None:
            return "—"
        if key == "peak_day":
            return "%.0f" % value
        if key == "attack_rate":
            return "%.2f %%" % (100.0 * value)
        if key in ("new_infections", "cumulative_infections",
                   "infections_prevented", "peak_infections",
                   "infectious_person_days"):
            return "{:,.0f}".format(value)
        if key == "intervention_effort":
            return "%.3f" % value
        # objective
        return "{:,.1f}".format(value)

    # ──────────────────────────────────────────────── export ──────────────────
    def on_save_figure(self):
        tab = self.tabs.currentWidget()
        if not hasattr(tab, "fig"):
            QMessageBox.information(self, "Save figure", "Select a graph tab before saving a PNG.")
            return
        suggested = {
            0: "strategy_comparison.png",
            1: "intervention_schedule.png",
            2: "sir_dynamics.png",
        }.get(self.tabs.currentIndex(), "figure.png")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save figure as PNG", suggested, "PNG image (*.png)")
        if path:
            tab.fig.savefig(path, dpi=200, bbox_inches="tight")
            self.statusBar().showMessage("Figure saved: %s" % path)

    def on_export_csv(self):
        if not self.results:
            QMessageBox.information(self, "No data",
                                    "Run a simulation first.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export data as CSV", "epidemic_lab_data.csv",
            "CSV file (*.csv)")
        if not path:
            return
        try:
            for name, r in self.results.items():
                export_trajectory_csv(
                    path.replace(".csv", "_%s.csv" % name),
                    r["t"], r["S"], r["I"], r["R"])
            export_comparison_csv(
                path.replace(".csv", "_comparison.csv"),
                self.results["uncontrolled"]["t"],
                {k: v["I"] for k, v in self.results.items()})
            if self.opt_result is not None:
                export_schedule_csv(
                    path.replace(".csv", "_schedule.csv"),
                    self.opt_result["intervals"],
                    self.opt_result["intervention"])
            self.statusBar().showMessage(
                "CSV files written alongside %s" % path)
        except OSError as exc:
            QMessageBox.critical(self, "Export failed", str(exc))

    def on_about(self):
        QMessageBox.about(
            self, "About Epidemic Lab",
            "<b>Epidemic Lab</b><br>"
            "Offline SIR epidemic simulation and constrained intervention "
            "optimisation.<br><br>"
            "<b>Model (unnormalized transmission)</b><br>"
            "dS/dt = −β(1−u)·S·I<br>"
            "dI/dt =  β(1−u)·S·I − γ·I<br>"
            "dR/dt =  γ·I<br>"
            "R₀ = β·S₀/γ<br><br>"
            "<b>Optimiser</b><br>"
            "SLSQP (local gradient-based method).<br>"
            "No global-optimality claim.")

    # ──────────────────────────────────────────────── close ───────────────────
    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.worker.wait(10_000)
        event.accept()


# ─────────────────────────────────────────────────────────────────────────────
def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
