import sys
import csv
from pathlib import Path
import numpy as np

from PySide6.QtCore import Qt

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QSpinBox,
    QSlider,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView
)

from matplotlib.figure import Figure
from matplotlib.patches import Circle
from matplotlib.backends.backend_qtagg import (
    FigureCanvasQTAgg,
    NavigationToolbar2QT
)

from network_data_loader import load_network_dataset

from network_estimation import (
    estimate_network_parameters,
    predict_network_future
)


class NetworkCalibrationView(QWidget):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "Epidemic Lab - Data-driven spatial analysis"
        )

        self.dataset = None
        self.result = None
        self.forecast_data = None

        self.build_ui()

    def build_ui(self):

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 5, 8, 5)
        layout.setSpacing(5)

        title = QLabel(
            "EPIDEMIC LAB — Data-driven spatial analysis"
        )

        title.setStyleSheet(
            "font-size: 24px; font-weight: bold;"
        )

        layout.addWidget(title)

        # Import controls

        controls = QHBoxLayout()

        self.import_button = QPushButton(
            "Import custom CSV"
        )

        self.import_button.clicked.connect(self.import_data)

        self.file_label = QLabel("No dataset loaded")

        controls.addWidget(self.import_button)
        controls.addWidget(self.file_label, 1)

        layout.addLayout(controls)

        # City preview

        self.table = QTableWidget()

        self.table.setColumnCount(5)

        self.table.setHorizontalHeaderLabels([
            "City", "Susceptible", "Infected",
            "Recovered", "Population"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.setMaximumHeight(100)

        layout.addWidget(self.table)

        # Estimated parameters

        self.parameters = QLabel(
            "Beta: — | Gamma: — | RMSE: —"
        )

        self.parameters.setStyleSheet(
            "font-size: 16px; font-weight: bold;"
        )

        layout.addWidget(self.parameters)

        # Analysis controls

        actions = QHBoxLayout()

        self.estimate_button = QPushButton(
            "Estimate parameters"
        )

        self.estimate_button.setEnabled(False)
        self.estimate_button.clicked.connect(self.calibrate)

        self.future_days = QSpinBox()
        self.future_days.setRange(1, 365)
        self.future_days.setValue(70)
        self.future_days.setSuffix(" days")

        self.predict_button = QPushButton(
            "Predict spatial propagation"
        )

        self.predict_button.setObjectName("primary")
        self.predict_button.setEnabled(False)
        self.predict_button.clicked.connect(self.forecast)

        actions.addWidget(self.estimate_button)
        actions.addWidget(QLabel("Prediction horizon:"))
        actions.addWidget(self.future_days)
        actions.addWidget(self.predict_button)

        layout.addLayout(actions)

        # Graphs

        self.figure = Figure(constrained_layout=True)

        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumSize(100, 100)

        self.ax_network = self.figure.add_subplot(121)
        self.ax_curves = self.figure.add_subplot(122)

        self.toolbar = NavigationToolbar2QT(
            self.canvas, self
        )

        layout.addWidget(self.toolbar)

        self.canvas.setMinimumHeight(100)

        layout.addWidget(self.canvas, 5)

        # Time slider

        self.day_label = QLabel("Simulation day: —")

        self.slider = QSlider(Qt.Orientation.Horizontal)

        self.slider.setEnabled(False)

        self.slider.valueChanged.connect(
            self.update_network
        )

        layout.addWidget(self.day_label)
        layout.addWidget(self.slider)

        self.status = QLabel("Ready")

        layout.addWidget(self.status)

    def import_data(self):

        epidemic_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select epidemic CSV",
            str(Path(__file__).resolve().parent / "data"),
            "CSV files (*.csv)"
        )

        if not epidemic_path:
            return

        mobility_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select mobility CSV",
            str(Path(__file__).resolve().parent / "data"),
            "CSV files (*.csv)"
        )

        if not mobility_path:
            return

        self.load_data(epidemic_path, mobility_path)

    def load_data(self, epidemic_path, mobility_path):
        try:
            for path, required in ((epidemic_path, {"day", "city", "S", "I", "R"}), (mobility_path, {"source", "target", "weight"})):
                with open(path, encoding="utf-8-sig", newline="") as file:
                    columns = csv.DictReader(file).fieldnames or []
                if not required.issubset(columns):
                    raise ValueError(f"File: {path}\nDetected columns: {columns}\nExpected columns: {sorted(required)}")

            self.dataset = load_network_dataset(
                epidemic_path,
                mobility_path
            )

            days, cities, S, I, R, M = self.dataset

            self.result = None
            self.forecast_data = None

            self.predict_button.setEnabled(False)
            self.slider.setEnabled(False)

            self.parameters.setText(
                "Beta: — | Gamma: — | RMSE: —"
            )

            self.file_label.setText(
                f"{len(cities)} cities | "
                f"{len(days)} observation dates"
            )

            self.table.setRowCount(len(cities))

            for i, city in enumerate(cities):

                values = [
                    city,
                    f"{S[-1, i]:.2f}",
                    f"{I[-1, i]:.2f}",
                    f"{R[-1, i]:.2f}",
                    f"{S[-1, i] + I[-1, i] + R[-1, i]:.2f}"
                ]

                for j, value in enumerate(values):

                    self.table.setItem(
                        i, j, QTableWidgetItem(value)
                    )

            self.ax_curves.clear()

            for i, city in enumerate(cities):

                self.ax_curves.plot(
                    days, I[:, i], label=city
                )

            self.style_curves("Historical observations")

            self.draw_network(
                I[-1],
                S[-1] + I[-1] + R[-1]
            )

            self.estimate_button.setEnabled(True)

            self.day_label.setText(
                f"Last observed day: {days[-1]:g}"
            )

            self.status.setText(
                "Network reconstructed from CSV files."
            )

            self.canvas.draw_idle()

        except Exception as error:

            QMessageBox.critical(
                self, "Import error",
                f"Epidemic: {epidemic_path}\nMobility: {mobility_path}\n\n{error}"
            )

    def calibrate(self):

        if self.dataset is None:
            return

        try:

            self.result = None
            self.forecast_data = None

            self.predict_button.setEnabled(False)
            self.slider.setEnabled(False)

            days, cities, S, I, R, M = self.dataset

            result = estimate_network_parameters(
                days, S, I, R, M
            )

            if not result["success"]:
                raise RuntimeError(result["message"])

            self.result = result

            self.parameters.setText(
                f"Beta: {result['beta']:.10f}"
                f" | Gamma: {result['gamma']:.6f}"
                f" | Duration: "
                f"{result['infectious_duration']:.2f} days"
                f" | RMSE: {result['rmse']:.6f}"
            )

            self.ax_curves.clear()

            for i, city in enumerate(cities):

                line, = self.ax_curves.plot(
                    days,
                    result["fitted_I"][:, i],
                    label=city
                )

                self.ax_curves.scatter(
                    days,
                    I[:, i],
                    color=line.get_color(),
                    s=10
                )

            self.style_curves("Spatial parameter estimation")

            self.draw_network(
                I[-1],
                S[-1] + I[-1] + R[-1]
            )

            self.day_label.setText(
                f"Last observed day: {days[-1]:g}"
            )

            self.predict_button.setEnabled(True)

            self.status.setText(
                "Parameter estimation successful."
            )

            self.canvas.draw_idle()

        except Exception as error:

            QMessageBox.critical(
                self, "Estimation error", str(error)
            )

    def forecast(self):

        if self.result is None:
            return

        try:

            days, cities, S, I, R, M = self.dataset

            t, Sf, If, Rf = predict_network_future(
                days, S, I, R,
                self.result["beta"],
                self.result["gamma"],
                M,
                self.future_days.value()
            )

            self.forecast_data = (t, Sf, If, Rf)

            self.ax_curves.clear()

            for i, city in enumerate(cities):

                line, = self.ax_curves.plot(
                    days,
                    self.result["fitted_I"][:, i],
                    label=city
                )

                color = line.get_color()

                self.ax_curves.scatter(
                    days,
                    I[:, i],
                    color=color,
                    s=10
                )

                self.ax_curves.plot(
                    t,
                    If[:, i],
                    color=color,
                    linestyle="--",
                    linewidth=2
                )

            self.ax_curves.axvspan(
                t[0], t[-1],
                color="green",
                alpha=0.05
            )

            self.time_line = self.ax_curves.axvline(
                t[0],
                color="black",
                linestyle=":"
            )

            self.style_curves("Spatial epidemic prediction")

            self.slider.blockSignals(True)

            self.slider.setRange(0, len(t) - 1)
            self.slider.setValue(0)

            self.slider.blockSignals(False)

            self.slider.setEnabled(True)

            self.update_network(0)

        except Exception as error:

            QMessageBox.critical(
                self, "Prediction error", str(error)
            )

    def draw_network(self, infected, population):

        days, cities, S, I, R, M = self.dataset

        ax = self.ax_network

        ax.clear()

        n = len(cities)

        # Dynamic circular graph layout

        angles = np.linspace(
            0, 2 * np.pi, n, endpoint=False
        ) + np.pi / 2

        x = np.cos(angles)
        y = np.sin(angles)
        for radius in (.35,.7,1.05,1.35):
            ax.add_patch(Circle((0,0),radius,fill=False,edgecolor="#65417c",linestyle=":",alpha=.55,zorder=0))

        # Mobility connections

        for i in range(n):

            for j in range(i + 1, n):

                if M[i, j] > 0:

                    ax.plot(
                        [x[i], x[j]],
                        [y[i], y[j]],
                        color="#a879c8",
                        linewidth=1 + min(30 * M[i, j], 6),
                        alpha=0.6
                    )

        fractions = np.divide(
            infected,
            population,
            out=np.zeros_like(infected),
            where=population > 0
        )

        # City nodes

        for i, city in enumerate(cities):

            level = np.clip(
                fractions[i] / 0.15, 0, 1
            )

            color = __import__('matplotlib').colormaps['RdYlGn_r'](level)

            ax.scatter(
                x[i], y[i],
                s=max(240,min(1200,6000/n)),
                color="#211a28",
                edgecolors=[color], linewidths=2,
                zorder=3
            )

            ax.text(
                x[i], y[i],
                f"{fractions[i] * 100:.1f}%",
                ha="center",
                va="center",
                color="white",
                fontweight="bold",
                zorder=4
            )

            ax.annotate(
                city, (x[i], y[i]),
                xytext=(0,-max(240,min(1200,6000/n))**.5/2-5),
                textcoords="offset points", va="top",
                ha="center",
                fontsize=10,
                fontweight="bold"
            )

        ax.set_xlim(-1.45, 1.45)
        ax.set_ylim(-1.45, 1.45)

        ax.set_aspect("equal")

        ax.set_title("BIOHAZARD RADAR | Infection prevalence")

        ax.axis("off")

    def update_network(self, index):

        if self.forecast_data is None:
            return

        t, S, I, R = self.forecast_data

        population = S[index] + I[index] + R[index]

        self.draw_network(I[index], population)

        day = t[index]

        self.time_line.set_xdata([day, day])

        self.day_label.setText(
            f"Simulation day: {day:g}"
        )

        self.status.setText(
            f"Total infected: {I[index].sum():.0f}"
            f" | Total population: {population.sum():.0f}"
        )

        self.canvas.draw_idle()

    def style_curves(self, title):

        self.ax_curves.set_title(title)

        self.ax_curves.set_xlabel("Time (days)")

        self.ax_curves.set_ylabel("Infected individuals")

        self.ax_curves.legend()

        self.ax_curves.grid(alpha=0.3)


if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")

    window = NetworkCalibrationView()

    window.showMaximized()

    sys.exit(app.exec())