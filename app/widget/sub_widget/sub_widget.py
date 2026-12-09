from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, pyqtSignal

class GRSubWidget(QWidget):
    """用于定义主窗口的子串口"""
    editFinished = pyqtSignal()

    def __init__(self, /, parent = None, flags = Qt.WindowType.Widget):
        super().__init__(parent, flags)

    def init_sub_widget(self, service):
        """每次主窗口打开该窗口时调用"""
        pass