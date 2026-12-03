
import sys
import numpy as np

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QGroupBox,
    QHeaderView, QSizePolicy, QSplitter, QFrame
)

from PySide6.QtCore import Qt, QLocale
from pathlib import Path
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg,
    NavigationToolbar2QT
)

from data_loader import load_dataset
from estimation import estimate_parameters, predict_future


class CalibrationView(QWidget):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("Epidemic Lab - Data-driven analysis")
        self.resize(1200, 800)

        self.dataset = None
        self.result = None

        self.build_ui()

    def build_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(5)
        title = QLabel("Pathogen Calibration")
        title.setStyleSheet("font-size: 19px; font-weight: bold; color: #FF963F;")
        layout.addWidget(title)
        controls = QHBoxLayout()
        self.import_button = QPushButton("Import CSV")
        self.import_button.clicked.connect(self.import_data)
        self.file_label = QLabel("No dataset loaded")
        self.file_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        controls.addWidget(self.import_button)
        controls.addWidget(self.file_label, 1)
        self.estimate_button = QPushButton("Estimate parameters")
        self.estimate_button.clicked.connect(self.calibrate)
        self.estimate_button.setEnabled(False)
        controls.addWidget(self.estimate_button)
        layout.addLayout(controls)

        cards = QHBoxLayout()
        cards.setSpacing(5)
        for attr, caption in [("beta_label", "TRANSMISSION β"), ("gamma_label", "RECOVERY γ"), ("r0_label", "REPRODUCTION R₀"), ("duration_label", "INFECTIOUS PERIOD"), ("rmse_label", "FIT ERROR / RMSE")]:
            card = QFrame()
            card.setStyleSheet("QFrame {background:#191622; border:1px solid #493654; border-radius:5px;} QLabel {border:none; background:transparent;}")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(8, 4, 8, 4)
            cl.setSpacing(2)
            heading = QLabel(caption)
            heading.setStyleSheet("color:#c8b8d5; font-size:11px;")
            value = QLabel("—")
            value.setStyleSheet("color:#a9ed65; font-size:17px; font-weight:bold;")
            setattr(self, attr, value)
            cl.addWidget(heading)
            cl.addWidget(value)
            cards.addWidget(card, 1)
        layout.addLayout(cards)

        actions = QHBoxLayout()
        self.future_days = QSpinBox()
        self.future_days.setLocale(QLocale(QLocale.Language.English, QLocale.Country.UnitedStates))
        self.future_days.setRange(1, 365)
        self.future_days.setValue(70)
        self.future_days.setSuffix(" days")
        actions.addWidget(QLabel("Prediction horizon:"))
        actions.addWidget(self.future_days)
        for attr, caption, handler in [("predict_button", "Predict future", self.forecast), ("optimize_button", "Optimize future interventions", self.open_optimization), ("network_button", "Spatial propagation", self.open_network)]:
            button = QPushButton(caption)
            button.clicked.connect(handler)
            button.setEnabled(False)
            setattr(self, attr, button)
            actions.addWidget(button)
        layout.addLayout(actions)
        primary = "QPushButton {background:#39FF14;color:#101015;font-weight:bold;border-radius:4px;padding:6px 12px;} QPushButton:hover {background:#80ff65;} QPushButton:disabled {background:#28232f;color:#81798a;}"
        for button in (self.import_button, self.estimate_button, self.predict_button):
            button.setStyleSheet(primary)

        split = QSplitter(Qt.Orientation.Vertical)
        split.setChildrenCollapsible(False)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Day", "Susceptible", "Infected", "Recovered"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(24)
        self.table.setMinimumHeight(65)
        split.addWidget(self.table)
        plot = QWidget()
        pl = QVBoxLayout(plot)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(2)
        self.figure = Figure(constrained_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.canvas.setMinimumSize(100, 100)
        self.ax = self.figure.add_subplot(111)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        pl.addWidget(self.toolbar)
        pl.addWidget(self.canvas, 1)
        split.addWidget(plot)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([100, 500])
        layout.addWidget(split, 1)
        self.status = QLabel("Ready — import historical CSV data.")
        self.status.setStyleSheet("color:#c8b8d5; padding:3px;")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.ax.set_axis_off()
        self.ax.text(.5, .55, "// AWAITING OUTBREAK TELEMETRY", transform=self.ax.transAxes, ha="center", va="center", color="#39FF14", fontsize=13, fontweight="bold")
        self.ax.text(.5, .43, "Import CSV to initiate calibration protocol", transform=self.ax.transAxes, ha="center", va="center", color="#c8b8d5", fontsize=10)
        self.canvas.draw_idle()

    def import_data(self):

        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "Import epidemic dataset",
            "",
            "CSV files (*.csv)"
        )

        if not filepath:
            return

        try:

            self.dataset = load_dataset(filepath)

            days, S, I, R = self.dataset

            self.optimize_button.setEnabled(False)
            self.network_button.setEnabled(False)

            self.result = None
            self.file_label.setText(Path(filepath).name)
            self.file_label.setToolTip(filepath)

            self.table.setRowCount(len(days))

            for row, values in enumerate(zip(days, S, I, R)):

                for col, value in enumerate(values):

                    item = QTableWidgetItem(
                        f"{value:.2f}"
                    )

                    self.table.setItem(row, col, item)

            self.beta_label.setText("—")
            self.gamma_label.setText("—")
            self.r0_label.setText("—")
            self.duration_label.setText(
                "—"
            )
            self.rmse_label.setText("—")

            self.estimate_button.setEnabled(True)
            self.predict_button.setEnabled(False)

            self.ax.clear()

            self.ax.scatter(
                days, I,
                color="#c4a4ff",
                label="Observed infections"
            )

            self.style_graph("Historical epidemic data")

            self.status.setText(
                f"Dataset loaded: {len(days)} observations"
            )

        except Exception as error:

            QMessageBox.critical(
                self, "Import error", str(error)
            )

    def calibrate(self):

        if self.dataset is None:
            return

        try:

            self.optimize_button.setEnabled(False)
            self.network_button.setEnabled(False)
            self.predict_button.setEnabled(False)

            days, S, I, R = self.dataset

            result = estimate_parameters(days, S, I, R)

            if not result["success"]:
                raise RuntimeError(result["message"])

            self.result = result

            self.beta_label.setText(
                f"{result['beta']:.3e}"
            )

            self.gamma_label.setText(
                f"{result['gamma']:.5f}"
            )

            self.r0_label.setText(
                f"{result['R0']:.3f}"
            )

            self.duration_label.setText(
                f"{result['infectious_duration']:.2f} days"
            )

            self.rmse_label.setText(
                f"{result['rmse']:.3g}"
            )

            self.ax.clear()

            self.ax.scatter(
                days, I,
                color="#c4a4ff",
                label="Observed infections"
            )

            self.ax.plot(
                days,
                result["fitted"][:, 1],
                color="#FF6B00",
                linewidth=2.5,
                label="Calibrated model"
            )

            self.style_graph("Parameter estimation")

            self.optimize_button.setEnabled(True)
            self.network_button.setEnabled(True)

            self.status.setText(
                "Parameter estimation successful."
            )
            self.predict_button.setEnabled(True)
            self.optimize_button.setEnabled(True)
            self.network_button.setEnabled(True)

        except Exception as error:

            self.optimize_button.setEnabled(False)
            self.predict_button.setEnabled(False)

            QMessageBox.critical(
                self, "Estimation error", str(error)
            )

    def forecast(self):

        if self.result is None:
            return

        try:

            days, S, I, R = self.dataset

            t, Sf, If, Rf = predict_future(
                days, S, I, R,
                self.result["beta"],
                self.result["gamma"],
                self.future_days.value()
            )

            self.ax.clear()

            self.ax.scatter(
                days, I,
                color="#c4a4ff",
                label="Observed infections"
            )

            self.ax.plot(
                days,
                self.result["fitted"][:, 1],
                color="#FF6B00",
                linewidth=2,
                label="Calibrated model"
            )

            self.ax.plot(
                t, If,
                color="#39FF14",
                linestyle="--",
                linewidth=2.5,
                label="Predicted infections"
            )

            self.ax.axvline(
                days[-1],
                color="#d7cde4",
                linestyle=":",
                label="Forecast starts"
            )

            self.ax.axvspan(
                days[-1],
                t[-1],
                color="#39FF14",
                alpha=0.05
            )

            self.style_graph(
                "Data-driven epidemic prediction"
            )

            peak_index = np.argmax(If)

            self.status.setText(
                f"Predicted peak: {If[peak_index]:.0f} infected"
                f" | Day: {t[peak_index]:.1f}"
                f" | Final infected: {If[-1]:.1f}"
            )

        except Exception as error:

            QMessageBox.critical(
                self, "Prediction error", str(error)
            )

    def open_optimization(self):

        if self.dataset is None or self.result is None:
            return

        from app import MainWindow

        days, S, I, R = self.dataset

        S0 = round(float(S[-1]))
        I0 = round(float(I[-1]))

        N = round(float(S[-1] + I[-1] + R[-1]))

        R0 = N - S0 - I0

        beta = float(self.result["beta"])
        gamma = float(self.result["gamma"])

        horizon = self.future_days.value()

        self.optimization_window = MainWindow()

        w = self.optimization_window

        w.spin_beta.setDecimals(12)
        w.spin_gamma.setDecimals(10)

        inputs = [
            (w.spin_S0, S0),
            (w.spin_I0, I0),
            (w.spin_R0_init, R0),
            (w.spin_beta, beta),
            (w.spin_gamma, gamma),
            (w.spin_days, horizon)
        ]

        for widget, value in inputs:

            if not widget.minimum() <= value <= widget.maximum():

                QMessageBox.warning(
                    self,
                    "Unsupported parameter",
                    f"Value {value} is outside the "
                    "optimization interface's allowed range."
                )

                return

            widget.setValue(value)

        w.setWindowTitle(
            "Epidemic Lab - Data-driven intervention optimization"
        )

        w.showMaximized()


    def open_network(self):

        if self.dataset is None or self.result is None:
            return

        from network_view import NetworkView

        days, S, I, R = self.dataset

        beta = float(self.result["beta"])
        gamma = float(self.result["gamma"])

        self.network_window = NetworkView()

        w = self.network_window

        w.beta.setDecimals(12)
        w.gamma.setDecimals(10)

        inputs = [
            (w.beta, beta),
            (w.gamma, gamma),
            (w.days, self.future_days.value())
        ]

        for widget, value in inputs:

            if not widget.minimum() <= value <= widget.maximum():

                QMessageBox.warning(
                    self,
                    "Unsupported parameter",
                    f"Value {value} is outside the allowed range."
                )

                return

            widget.setValue(value)

        w.setWindowTitle(
            "Epidemic Lab - Data-driven spatial propagation"
        )

        w.showMaximized()

    def style_graph(self, title):

        self.ax.set_axis_on()
        self.ax.set_title(title)
        self.ax.set_xlabel("Time (days)")
        self.ax.set_ylabel("Infected individuals")

        self.ax.legend()
        self.ax.grid(True, alpha=0.3)

        self.canvas.draw_idle()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")

    window = CalibrationView()

    window.show()

    sys.exit(app.exec())
