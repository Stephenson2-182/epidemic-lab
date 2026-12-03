import sys
import csv
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QFormLayout, QGroupBox, QLabel, QPushButton, QDoubleSpinBox, QSpinBox,
    QSlider, QMessageBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QFileDialog)
from matplotlib.figure import Figure
from matplotlib.patches import Circle
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from network_model import simulate_network
from network_data_loader import load_network_dataset
from network_estimation import estimate_network_parameters, predict_network_future


class NetworkView(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Epidemic Lab - Spatial propagation')
        self.t = self.I = self.N = None
        self.names = []
        self.mobility_matrix = np.zeros((0, 0))
        self.history = None
        self.fit = None
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 5, 8, 5)
        layout.setSpacing(5)
        title = QLabel('SPATIAL OUTBREAK SIMULATION')
        title.setStyleSheet('font-size: 24px; font-weight: bold;')
        layout.addWidget(title)
        layout.addWidget(QLabel('Define your own populations and weighted mobility connections.'))
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        panel = QVBoxLayout()
        body.addLayout(panel, 1)
        self.nodes = self.make_table(['Node name', 'S(0)', 'I(0)', 'R(0)'])
        panel.addWidget(QLabel('Initial populations'))
        panel.addWidget(self.nodes, 2)
        self.row_buttons(panel, self.nodes, ['','0','0','0'], 'node')
        self.edges = self.make_table(['Source', 'Target', 'Weight'])
        panel.addWidget(QLabel('Mobility connections (undirected)'))
        panel.addWidget(self.edges, 2)
        self.row_buttons(panel, self.edges, ['','','0.01'], 'connection')
        load = QPushButton('Import network CSV files')
        load.clicked.connect(self.import_csv)
        panel.addWidget(load)
        self.estimate_button = QPushButton("Estimate parameters (import history if needed)")
        self.estimate_button.setEnabled(True)
        self.estimate_button.clicked.connect(self.calibrate)
        panel.addWidget(self.estimate_button)
        self.fit_label = QLabel("Manual parameters | Import historical CSV to estimate.")
        self.fit_label.setWordWrap(True)
        panel.addWidget(self.fit_label)
        group = QGroupBox('Simulation parameters')
        form = QFormLayout(group)
        self.beta = QDoubleSpinBox(); self.beta.setDecimals(10); self.beta.setRange(0, 1); self.beta.setSingleStep(0.000001); self.beta.setValue(0.00004)
        self.gamma = QDoubleSpinBox(); self.gamma.setDecimals(6); self.gamma.setRange(0, 10); self.gamma.setValue(0.2)
        self.mobility = QDoubleSpinBox(); self.mobility.setRange(0, 5); self.mobility.setValue(1)
        self.days = QSpinBox(); self.days.setRange(1, 365); self.days.setValue(100)
        for label, widget in [('Beta', self.beta), ('Gamma', self.gamma), ('Mobility multiplier', self.mobility), ('Days', self.days)]:
            form.addRow(label, widget)
        panel.addWidget(group)
        run = QPushButton('Run simulation'); run.setObjectName('primary'); run.clicked.connect(self.run_simulation); panel.addWidget(run)
        right = QVBoxLayout(); body.addLayout(right, 3)
        self.figure = Figure(constrained_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumSize(100, 100)
        self.ax_network = self.figure.add_subplot(121)
        self.ax_curves = self.figure.add_subplot(122)
        right.addWidget(NavigationToolbar2QT(self.canvas, self)); right.addWidget(self.canvas, 1)
        self.day_label = QLabel('Day: -'); layout.addWidget(self.day_label)
        self.slider = QSlider(Qt.Orientation.Horizontal); self.slider.setEnabled(False)
        self.slider.valueChanged.connect(self.update_network); layout.addWidget(self.slider)
        self.status = QLabel('Add nodes or import CSV files to begin.'); layout.addWidget(self.status)
        self.draw_network(np.array([])); self.canvas.draw_idle()
        self.nodes.itemChanged.connect(self.configuration_changed)
        self.edges.itemChanged.connect(self.configuration_changed)
        for widget in (self.beta, self.gamma, self.mobility, self.days):
            widget.valueChanged.connect(self.invalidate)

    def make_table(self, headers):
        table = QTableWidget(0, len(headers)); table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        return table

    def row_buttons(self, panel, table, defaults, noun):
        row = QHBoxLayout()
        add = QPushButton('Add ' + noun); remove = QPushButton('Remove selected')
        add.clicked.connect(lambda: self.add_row(table, defaults))
        remove.clicked.connect(lambda: self.remove_rows(table))
        row.addWidget(add); row.addWidget(remove); panel.addLayout(row)

    def add_row(self, table, values):
        row = table.rowCount(); table.insertRow(row)
        for col, value in enumerate(values): table.setItem(row, col, QTableWidgetItem(str(value)))

    def remove_rows(self, table):
        for row in sorted({i.row() for i in table.selectedIndexes()}, reverse=True): table.removeRow(row)
        self.configuration_changed()

    def configuration_changed(self, *args):
        self.history = self.fit = None
        self.estimate_button.setEnabled(True)
        self.fit_label.setText("Manual parameters | Configuration edited.")
        self.invalidate()

    def invalidate(self, *args):
        self.t = self.I = self.N = None
        self.slider.setEnabled(False)
        self.names = []; self.mobility_matrix = np.zeros((0, 0))
        self.ax_curves.clear(); self.draw_network(np.array([])); self.canvas.draw_idle()
        self.day_label.setText('Day: -'); self.status.setText('Configuration changed. Run simulation.')

    def read_rows(self, table):
        return [[table.item(i,j).text().strip() if table.item(i,j) else '' for j in range(table.columnCount())] for i in range(table.rowCount())]

    def configuration(self):
        rows = self.read_rows(self.nodes)
        names = [row[0] for row in rows]
        if len(names) < 2 or any(not name for name in names) or len(set(names)) != len(names):
            raise ValueError('Enter at least two nodes with unique, nonempty names.')
        values = np.array([[float(x) for x in row[1:]] for row in rows])
        if not np.all(np.isfinite(values)) or np.any(values < 0) or np.any(values.sum(axis=1) <= 0):
            raise ValueError('Populations must be finite, nonnegative, with positive total per node.')
        matrix = np.zeros((len(names), len(names))); seen = set()
        for source, target, raw in self.read_rows(self.edges):
            if source not in names or target not in names or source == target:
                raise ValueError('Each connection must join two different existing nodes.')
            i,j = names.index(source), names.index(target); edge = tuple(sorted((i,j)))
            weight = float(raw)
            if edge in seen or not np.isfinite(weight) or weight < 0:
                raise ValueError('Connections must be unique and weights finite and nonnegative.')
            seen.add(edge); matrix[i,j] = matrix[j,i] = weight
        return names, values, matrix

    def import_csv(self, checked=False, historical_only=False):
        epidemic, _ = QFileDialog.getOpenFileName(self, ('Select HISTORICAL CSV (day,city,S,I,R)' if historical_only else 'Select initial populations or epidemic observations CSV'), '', 'CSV (*.csv)')
        if not epidemic: return
        mobility, _ = QFileDialog.getOpenFileName(self, 'Select mobility CSV', '', 'CSV (*.csv)')
        if not mobility: return
        try:
            with open(epidemic, encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f)
                columns = set(reader.fieldnames or [])
                if 'day' in columns:
                    days, names, S, I, R, M = load_network_dataset(epidemic, mobility)
                else:
                    if historical_only:
                        raise ValueError('Estimation requires historical CSV columns: day,city,S,I,R. Select historical_nodes.csv, not nodes_example.csv.')
                    key = 'node' if 'node' in columns else 'city'
                    if not {key, 'S', 'I', 'R'}.issubset(columns):
                        raise ValueError('Expected node,S,I,R columns.')
                    rows = list(reader)
                    names = [row[key].strip() for row in rows]
                    if len(names) < 2 or any(not n for n in names) or len(set(names)) != len(names):
                        raise ValueError('At least two unique nonempty node names are required.')
                    values = np.array([[float(row[k]) for k in ('S','I','R')] for row in rows])
                    if not np.all(np.isfinite(values)) or np.any(values < 0) or np.any(values.sum(axis=1) <= 0):
                        raise ValueError('Invalid initial populations.')
                    S, I, R = (values[:, j][None, :] for j in range(3))
                    days = np.array([0.0])
                    M = np.zeros((len(names), len(names)))
                    seen = set()
                    with open(mobility, encoding='utf-8-sig', newline='') as mf:
                        mr = csv.DictReader(mf)
                        if not {'source','target','weight'}.issubset(mr.fieldnames or []):
                            raise ValueError('Expected source,target,weight columns.')
                        for row in mr:
                            a, b = row['source'].strip(), row['target'].strip()
                            if a not in names or b not in names or a == b:
                                raise ValueError('Invalid mobility endpoints.')
                            i, j = names.index(a), names.index(b)
                            edge = tuple(sorted((i,j)))
                            w = float(row['weight'])
                            if edge in seen or not np.isfinite(w) or w < 0:
                                raise ValueError('Duplicate connection or invalid weight.')
                            seen.add(edge)
                            M[i,j] = M[j,i] = w
            self.nodes.setRowCount(0); self.edges.setRowCount(0)
            for i,name in enumerate(names): self.add_row(self.nodes, [name,S[-1,i],I[-1,i],R[-1,i]])
            for i in range(len(names)):
                for j in range(i+1,len(names)):
                    if M[i,j] > 0: self.add_row(self.edges,[names[i],names[j],M[i,j]])
            self.history = (days, names, S, I, R, M) if len(days) >= 3 else None
            self.fit = None
            self.estimate_button.setEnabled(True)
            self.fit_label.setText("Historical data ready for estimation." if self.history is not None else "Initial populations only. Click Estimate to import historical observations.")
            self.invalidate(); self.status.setText(f'Imported {len(names)} nodes at day {days[-1]:g}.')
        except Exception as error:
            QMessageBox.critical(self,'Import error',f'{error}\nEpidemic: {epidemic}\nMobility: {mobility}')

    def calibrate(self):
        if self.history is None:
            self.import_csv(historical_only=True)
            if self.history is None:
                return
        try:
            days, names, S, I, R, M = self.history
            result = estimate_network_parameters(days, S, I, R, M)
            if not result['success']:
                raise RuntimeError(result['message'])
            for widget, value in ((self.beta, result['beta']), (self.gamma, result['gamma'])):
                if not np.isfinite(value) or value < widget.minimum() or value > widget.maximum():
                    raise ValueError('Estimated parameter outside supported input range.')
                widget.setValue(value)
            self.mobility.setValue(1)
            self.fit = result
            self.fit_label.setText(f"Estimated beta: {result['beta']:.10g} | gamma: {result['gamma']:.6g} | RMSE: {result['rmse']:.4g}")
            self.ax_curves.clear()
            for i, name in enumerate(names):
                line, = self.ax_curves.plot(days, result['fitted_I'][:, i], label=name)
                self.ax_curves.scatter(days, I[:, i], color=line.get_color(), s=12)
            self.ax_curves.set(title='Historical fit', xlabel='Day', ylabel='Infected individuals')
            self.ax_curves.legend(); self.ax_curves.grid(alpha=.3)
            self.canvas.draw_idle()
            self.status.setText('Estimation successful. Run simulation to forecast from the last observation.')
        except Exception as error:
            QMessageBox.critical(self, 'Estimation error', str(error))

    def run_simulation(self):
        try:
            names, values, matrix = self.configuration()
            matrix *= self.mobility.value()
            t,S,I,R = simulate_network(*values.T, self.beta.value(), self.gamma.value(), matrix, self.days.value())
            if self.history is not None:
                t = t + self.history[0][-1]
            N = S + I + R
            if not np.all(np.isfinite(N)) or not np.allclose(N.sum(axis=1), values.sum()):
                raise RuntimeError('Population conservation failed.')
            self.names, self.mobility_matrix = names, matrix
            self.t,self.I,self.N = t,I,N
            self.ax_curves.clear()
            for i,name in enumerate(names): self.ax_curves.plot(t,I[:,i],label=name,linewidth=2)
            self.ax_curves.set(title='Infections by node',xlabel='Time (days)',ylabel='Infected individuals')
            self.ax_curves.legend(); self.ax_curves.grid(alpha=.3)
            self.time_line = self.ax_curves.axvline(t[0],color='gray',linestyle=':')
            self.slider.blockSignals(True); self.slider.setRange(0,len(t)-1); self.slider.setValue(0); self.slider.blockSignals(False)
            self.slider.setEnabled(True); self.update_network(0)
        except Exception as error:
            self.invalidate(); QMessageBox.critical(self,'Simulation error',str(error))

    def draw_network(self, fractions):
        ax = self.ax_network; ax.clear(); ax.axis('off'); ax.set_aspect('equal'); ax.set_title('BIOHAZARD RADAR | Infection prevalence')
        n = len(self.names)
        if not n:
            ax.text(.5,.5,'No simulated network',ha='center',va='center',transform=ax.transAxes); return
        angles = np.linspace(0,2*np.pi,n,endpoint=False)+np.pi/2
        x,y = np.cos(angles),np.sin(angles)
        for radius in (.35,.7,1.05,1.35):
            ax.add_patch(Circle((0,0),radius,fill=False,edgecolor="#65417c",linestyle=":",alpha=.55,zorder=0))
        for i in range(n):
            for j in range(i+1,n):
                w = self.mobility_matrix[i,j]
                if w>0: ax.plot([x[i],x[j]],[y[i],y[j]],color='#a879c8',linewidth=1+min(30*w,6),alpha=.6)
        for i,name in enumerate(self.names):
            level = np.clip(fractions[i]/.15,0,1)
            size = max(240,min(1200,6000/n))
            color = __import__('matplotlib').colormaps['RdYlGn_r'](level)
            ax.scatter(x[i],y[i],s=size*1.35,color=color,alpha=.15,zorder=2)
            ax.scatter(x[i],y[i],s=size,color='#211a28',edgecolors=[color],linewidths=2,zorder=3)
            ax.text(x[i],y[i],f'{fractions[i]*100:.1f}%',ha='center',va='center',color='white',fontsize=8,zorder=4)
            ax.annotate(name,(x[i],y[i]),xytext=(0,-size**.5/2-5),textcoords='offset points',ha='center',va='top',fontsize=9,zorder=5)
        ax.set_xlim(-1.5,1.5); ax.set_ylim(-1.5,1.5)

    def update_network(self,index):
        if self.I is None: return
        infected = self.I[index]; population = self.N[index]
        fractions = np.divide(infected,population,out=np.zeros_like(infected,dtype=float),where=population>0)
        self.draw_network(fractions); day = self.t[index]; self.time_line.set_xdata([day,day])
        self.day_label.setText(f'Day: {day:g}')
        self.status.setText(f'Total infected: {infected.sum():.0f} | Total population: {population.sum():.0f} | Most affected node: {self.names[np.argmax(fractions)]}')
        self.canvas.draw_idle()


if __name__ == '__main__':
    app = QApplication(sys.argv); app.setStyle('Fusion')
    window = NetworkView(); window.showMaximized(); sys.exit(app.exec())
