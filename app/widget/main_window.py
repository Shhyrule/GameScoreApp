from PyQt6.QtWidgets import QMainWindow
from app.ui.ui_mainwindow import Ui_MainWindow

class GRMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setWindowTitle("GR")

        self._set_left_bar_visible(True)

        self.ui.showPushButton.clicked.connect(
            lambda checked: self._set_left_bar_visible(True)
        )
        self.ui.hidePushButton.clicked.connect(
            lambda checked: self._set_left_bar_visible(False)
        )

    def _set_left_bar_visible(self, visiblity: bool):
        """显示或隐藏侧边栏"""
        self.ui.modeListWidget.setVisible(visiblity)
        self.ui.settingPushButton.setVisible(visiblity)
        self.ui.hidePushButton.setVisible(visiblity)

        self.ui.showPushButton.setVisible(not visiblity)
        