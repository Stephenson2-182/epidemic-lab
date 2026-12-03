from matplotlib import rcParams
from cycler import cycler
import math
from PySide6.QtGui import QPalette, QColor, QPainter, QPolygon, QPen
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QWidget

NIGHT      = '#0B0710'
CRYPT      = '#130B1C'
COFFIN     = '#1C1028'
GRAVE      = '#2A1640'
WITCH      = '#4B2370'
PLUM       = '#7A3FB0'
PUMPKIN    = '#FF7518'
EMBER      = '#FFA53D'
CANDY      = '#FFD23F'
SLIME      = '#8CFF3A'
BONE       = '#EDE6D6'
GHOST      = '#B9B0C4'
BLOOD      = '#C3122F'
CRIMSON = PUMPKIN

STYLE = f'''
QWidget {{ background: {NIGHT}; color: {BONE}; font-family: "Segoe UI"; font-size: 12px; }}
QWidget#sidebar {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {CRYPT}, stop:1 #1A0A12);
                   border-right: 2px solid {PUMPKIN}; }}
QLabel {{ background: transparent; }}
QLabel#brand {{ color: {PUMPKIN}; font-family: "Chiller", "Creepster", "Segoe UI"; font-size: 34px; font-weight: 900; }}
QLabel#subtitle, QLabel#footer {{ color: {SLIME}; font-size: 10px; font-style: italic; }}

QPushButton {{ background: {GRAVE}; color: {BONE}; border: 1px solid {WITCH}; border-radius: 8px; padding: 5px 10px; }}
QPushButton:hover {{ background: #3A1D55; border-color: {PUMPKIN}; color: {EMBER}; }}
QPushButton:pressed {{ background: {PLUM}; color: {NIGHT}; }}
QPushButton:disabled {{ color: #6A5F75; background: #160E1F; border-color: #2A1F35; }}

QPushButton#navButton {{ background: {COFFIN}; color: {GHOST}; border: 1px solid {WITCH};
                         padding: 9px; text-align: left; font-weight: bold; }}
QPushButton#navButton:hover {{ color: {EMBER}; border-color: {PUMPKIN}; }}
QPushButton#navButton:checked {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #5A2A08, stop:1 {COFFIN});
                                 color: {CANDY}; border: 1px solid {PUMPKIN}; border-left: 5px solid {PUMPKIN}; }}

QPushButton#primary {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {EMBER}, stop:1 {PUMPKIN});
                       color: {NIGHT}; border: 2px solid #2B1200; border-radius: 10px; font-weight: bold; }}
QPushButton#primary:hover {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {CANDY}, stop:1 {EMBER});
                             border-color: {SLIME}; }}
QPushButton#primary:disabled {{ background: #2A1A12; color: #7A6455; border-color: #3A2A20; }}

QGroupBox {{ border: 1px solid {WITCH}; border-radius: 10px; margin-top: 12px; padding-top: 10px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {PUMPKIN}; font-weight: bold; }}

QTableWidget, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit {{
    background: {COFFIN}; color: {BONE}; border: 1px solid {WITCH}; border-radius: 5px;
    selection-background-color: {PUMPKIN}; selection-color: {NIGHT}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QTextEdit:focus {{ border: 1px solid {SLIME}; }}
QComboBox QAbstractItemView {{ background: {COFFIN}; color: {BONE}; selection-background-color: {PUMPKIN}; selection-color: {NIGHT}; }}

QHeaderView::section {{ background: #2B1640; color: {EMBER}; padding: 4px; border: 0; border-bottom: 2px solid {PUMPKIN}; font-weight: bold; }}
QTableWidget {{ gridline-color: #34204A; alternate-background-color: #170D22; }}

QTabWidget::pane {{ border: 1px solid {WITCH}; border-radius: 6px; }}
QTabBar::tab {{ background: {COFFIN}; color: {GHOST}; padding: 8px 14px; border-top-left-radius: 8px; border-top-right-radius: 8px; }}
QTabBar::tab:hover {{ color: {EMBER}; }}
QTabBar::tab:selected {{ background: #2A1640; color: {PUMPKIN}; border-bottom: 3px solid {PUMPKIN}; }}

QSlider::groove:horizontal {{ height: 6px; background: {WITCH}; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {SLIME}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {PUMPKIN}; border: 2px solid #2B1200; width: 16px; margin: -6px 0; border-radius: 9px; }}

QCheckBox::indicator, QRadioButton::indicator {{ width: 14px; height: 14px; border: 1px solid {WITCH}; background: {COFFIN}; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{ background: {PUMPKIN}; border-color: {EMBER}; }}
QRadioButton::indicator {{ border-radius: 7px; }}

QProgressBar {{ background: {COFFIN}; border: 1px solid {WITCH}; border-radius: 6px; text-align: center; color: {BONE}; }}
QProgressBar::chunk {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {PUMPKIN}, stop:1 {SLIME}); border-radius: 5px; }}

QToolBar {{ background: {CRYPT}; border: none; border-bottom: 1px solid {WITCH}; }}
QToolButton:hover {{ background: #3A1D55; }}
QMenu {{ background: {COFFIN}; color: {BONE}; border: 1px solid {PUMPKIN}; }}
QMenu::item:selected {{ background: {PUMPKIN}; color: {NIGHT}; }}

QScrollBar:vertical {{ background: #0F0816; width: 10px; margin: 0; }}
QScrollBar:horizontal {{ background: #0F0816; height: 10px; margin: 0; }}
QScrollBar::handle {{ background: {PLUM}; border-radius: 5px; min-height: 20px; min-width: 20px; }}
QScrollBar::handle:hover {{ background: {PUMPKIN}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QToolTip {{ background: {COFFIN}; color: {CANDY}; border: 1px solid {PUMPKIN}; padding: 4px; }}
'''


def _bat(cx, cy, s=1.0):
    pts = [(-8, 0), (-5, -4), (-3, -1), (-1, -3), (0, -2), (1, -3), (3, -1),
           (5, -4), (8, 0), (5, 1), (3, 0), (1, 2), (0, 3), (-1, 2), (-3, 0), (-5, 1)]
    return QPolygon([QPoint(int(cx + x * s), int(cy + y * s)) for x, y in pts])


class HazardStrip(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(18)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.fillRect(self.rect(), QColor(PUMPKIN))
        painter.fillRect(0, 0, w, 3, QColor(CANDY))
        painter.fillRect(0, h - 3, w, 3, QColor('#C04A00'))

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(NIGHT))
        step = 22
        for x in range(-step, w + step, step):
            painter.drawPolygon(QPolygon([QPoint(x, 0), QPoint(x + 11, 0), QPoint(x + 5, 7)]))
            painter.drawPolygon(QPolygon([QPoint(x + 11, h), QPoint(x + 22, h), QPoint(x + 16, h - 7)]))

        painter.setBrush(QColor(NIGHT))
        for i, x in enumerate(range(60, w, 170)):
            painter.drawPolygon(_bat(x, h // 2 + (1 if i % 2 else -1), 0.9))

        painter.setBrush(QColor(SLIME))
        for x in range(35, w, 130):
            painter.drawRect(x, h - 3, 2, 3)
            painter.drawEllipse(QPoint(x + 1, h - 1), 2, 2)

        painter.end()


class SpiderWeb(QWidget):
    def __init__(self, size=70, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        s = self.width()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(GHOST), 1))
        angles = [0, 18, 36, 54, 72, 90]
        for a in angles:
            r = math.radians(a)
            p.drawLine(0, 0, int(s * math.cos(r)), int(s * math.sin(r)))
        for ring in (0.25, 0.45, 0.65, 0.85):
            pts = [QPoint(int(s * ring * math.cos(math.radians(a))),
                          int(s * ring * math.sin(math.radians(a)))) for a in angles]
            for a_pt, b_pt in zip(pts, pts[1:]):
                p.drawLine(a_pt, b_pt)
        sx, sy = int(s * 0.62), int(s * 0.78)
        p.drawLine(sx, int(s * 0.45), sx, sy)
        p.setPen(QPen(QColor(NIGHT), 1))
        p.setBrush(QColor(NIGHT))
        p.drawEllipse(QPoint(sx, sy), 4, 5)
        p.setPen(QPen(QColor(BONE), 1))
        for dx in (-1, 1):
            for dy in (-3, -1, 1, 3):
                p.drawLine(sx, sy + dy, sx + dx * 7, sy + dy + (dy // 2))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(BLOOD))
        p.drawEllipse(QPoint(sx - 1, sy - 2), 1, 1)
        p.drawEllipse(QPoint(sx + 1, sy - 2), 1, 1)
        p.end()


def apply_theme(app):
    app.setStyle('Fusion')
    palette = QPalette()
    colors = {
        'Window': NIGHT, 'WindowText': BONE,
        'Base': COFFIN, 'AlternateBase': '#170D22',
        'Text': BONE, 'Button': GRAVE,
        'ButtonText': BONE, 'Highlight': PUMPKIN,
        'HighlightedText': NIGHT, 'ToolTipBase': COFFIN,
        'ToolTipText': CANDY, 'Link': SLIME, 'BrightText': CANDY,
        'PlaceholderText': '#7E7290',
    }
    for role, color in colors.items():
        palette.setColor(getattr(QPalette.ColorRole, role), QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
    rcParams.update({
        'figure.facecolor': NIGHT, 'axes.facecolor': '#120A1A',
        'axes.edgecolor': WITCH, 'axes.labelcolor': BONE,
        'text.color': BONE, 'xtick.color': GHOST,
        'ytick.color': GHOST, 'grid.color': '#2E1C40',
        'grid.linestyle': ':', 'axes.grid': True,
        'legend.facecolor': COFFIN, 'legend.edgecolor': PUMPKIN,
        'axes.titlecolor': PUMPKIN, 'axes.titleweight': 'bold',
        'axes.prop_cycle': cycler(color=[PUMPKIN, SLIME, PLUM, CANDY, BONE, BLOOD]),
        'lines.linewidth': 2,
        'font.size': 10,
    })
