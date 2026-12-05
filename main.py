import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication

from core.bootstrap import build_library_service
from app.widget.main_window import GRMainWindow

QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
    Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
)

app = QApplication(sys.argv)
main_window = GRMainWindow()
main_window.show()
sys.exit(app.exec())