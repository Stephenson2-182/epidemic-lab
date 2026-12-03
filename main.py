import sys
import ctypes
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout,
    QVBoxLayout, QLabel, QPushButton, QStackedWidget, QButtonGroup, QSplashScreen)
from halloween_theme import apply_theme, HazardStrip
from app import MainWindow
from calibration_view import CalibrationView
from network_view import NetworkView
from network_calibration_view import NetworkCalibrationView

ASSETS = Path(__file__).resolve().parent / 'assets'

def dark_title_bar(window):
    if sys.platform != 'win32':
        return
    try:
        hwnd = ctypes.c_void_p(int(window.winId()))
        value = ctypes.c_int(1)
        dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
        for attribute in (20, 19):
            if dwm(hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
        # Windows 11: override the system accent caption color where supported.
        caption = ctypes.c_uint(0x00151010)
        dwm(hwnd, 35, ctypes.byref(caption), ctypes.sizeof(caption))
    except (AttributeError, OSError, ValueError):
        pass

class EpidemicLab(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Epidemic Lab | The Outbreak Protocol')
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)
        header = QHBoxLayout()
        header.setSpacing(10)
        brand = QLabel()
        pix = QPixmap(str(ASSETS / 'icon.png'))
        if not pix.isNull():
            brand.setPixmap(pix.scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            brand.setText('☣')
            brand.setObjectName('brand')
        header.addWidget(brand)
        identity = QVBoxLayout()
        identity.setSpacing(0)
        title = QLabel('EPIDEMIC <span style="color:#ff1e42">LAB</span>')
        title.setStyleSheet('color:#eeeef2;font-size:24px;font-weight:800;')
        subtitle = QLabel('THE OUTBREAK PROTOCOL  //  KIROWEEN 2026')
        subtitle.setObjectName('subtitle')
        identity.addWidget(title)
        identity.addWidget(subtitle)
        header.addLayout(identity)
        header.addStretch()
        offline = QLabel('●  OFFLINE SYSTEM READY')
        offline.setStyleSheet('color:#a3e635;font-weight:bold;')
        header.addWidget(offline)
        layout.addLayout(header)
        layout.addWidget(HazardStrip())
        nav = QHBoxLayout()
        self.buttons = QButtonGroup(self)
        self.buttons.setExclusive(True)
        self.pages = QStackedWidget()
        self.sir_view = MainWindow()
        self.calibration_view = CalibrationView()
        self.network_view = NetworkView()
        self.network_calibration_view = NetworkCalibrationView()
        names = ['01  /  SIR CONTROL', '02  /  PATHOGEN CALIBRATION',
                 '03  /  OUTBREAK NETWORK', '04  /  SPATIAL FORECAST']
        views = [self.sir_view, self.calibration_view, self.network_view,
                 self.network_calibration_view]
        for index, (name, view) in enumerate(zip(names, views)):
            self.pages.addWidget(view)
            button = QPushButton(name)
            button.setObjectName('navButton')
            button.setCheckable(True)
            self.buttons.addButton(button, index)
            nav.addWidget(button, 1)
            if index == 0:
                button.setChecked(True)
        self.buttons.idClicked.connect(self.pages.setCurrentIndex)
        layout.addLayout(nav)
        layout.addWidget(self.pages, 1)
        footer = QLabel('☣  CONTAINMENT SIMULATION   //   FICTIONAL LAB ENVIRONMENT   •   OFFLINE COMPUTATION')
        footer.setObjectName('footer')
        layout.addWidget(footer)

if __name__ == '__main__':
    if sys.platform == 'win32':
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('EpidemicLab.OutbreakProtocol')
        except (AttributeError, OSError):
            pass
    app = QApplication(sys.argv)
    apply_theme(app)
    app.setWindowIcon(QIcon(str(ASSETS / 'icon.png')))
    pix = QPixmap(str(ASSETS / 'logo.png'))
    splash = None
    if not pix.isNull():
        screen = app.primaryScreen().availableGeometry()
        splash = QSplashScreen(pix.scaled(min(850, int(screen.width()*.8)), int(screen.height()*.8), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        splash.show()
        app.processEvents()
    window = EpidemicLab()
    dark_title_bar(window)
    def reveal():
        window.showMaximized()
        dark_title_bar(window)
        if splash is not None:
            splash.finish(window)
    QTimer.singleShot(1200 if splash is not None else 0, reveal)
    sys.exit(app.exec())
