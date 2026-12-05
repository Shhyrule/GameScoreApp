import sys
from PyQt6.QtWidgets import QApplication

from core.bootstrap import build_library_service
from app.widget.main_window import GRMainWindow

app = QApplication(sys.argv)
main_window = GRMainWindow()
main_window.show()
sys.exit(app.exec())