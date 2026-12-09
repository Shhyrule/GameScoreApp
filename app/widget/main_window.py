from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtWidgets import QMainWindow, QWidget, QListWidget, QListWidgetItem
from PyQt6.QtGui import QIcon
from app.ui.main_window_ui import Ui_MainWindow

from app.resources.recource_path import get_res_path
from .main_window_config import WIDGET_LIST
from .sub_widget.sub_widget import GRSubWidget
from core.services.library_service import LibraryService
from core.bootstrap import build_library_service

class GRMainWindow(QMainWindow):
    def __init__(self):
        self.service = build_library_service()

        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setWindowTitle("GR")

        self._set_left_bar_visible(True)

        self.ui.hidePushButton.setIcon(QIcon(get_res_path("icons", "LeftArrow.svg")))
        self.ui.showPushButton.setIcon(QIcon(get_res_path("icons", "RightArrow.svg")))
        self.ui.settingPushButton.setIcon(QIcon(get_res_path("icons", "Setting.svg")))

        self._main_widget = QWidget(self)
        self.ui.stackedWidget.addWidget(self._main_widget)

        self.widgets:list[GRSubWidget] = []
        for i, widget_info in enumerate(WIDGET_LIST):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.DisplayRole, widget_info[0])
            item.setData(Qt.ItemDataRole.UserRole + 1, i)
            widget:GRSubWidget = widget_info[1](self)
            widget.editFinished.connect(self._on_subWidget_editFinished)
            self.widgets.append(widget)
            self.ui.stackedWidget.addWidget(widget)
            self.ui.modeListWidget.addItem(item)
        self.ui.modeListWidget.itemClicked.connect(self._on_modeWidgetList_clicked)

        self.ui.showPushButton.clicked.connect(lambda checked: self._set_left_bar_visible(True))
        self.ui.hidePushButton.clicked.connect(lambda checked: self._set_left_bar_visible(False))

    def _set_left_bar_visible(self, visiblity: bool):
        """显示或隐藏侧边栏"""
        self.ui.modeListWidget.setVisible(visiblity)
        self.ui.settingPushButton.setVisible(visiblity)
        self.ui.hidePushButton.setVisible(visiblity)

        self.ui.showPushButton.setVisible(not visiblity)

    @pyqtSlot(QListWidgetItem)
    def _on_modeWidgetList_clicked(self, item: QListWidgetItem) -> None:
        widget_index: int = int(item.data(Qt.ItemDataRole.UserRole + 1))
        widget:GRSubWidget = self.widgets[widget_index]
        widget.init_sub_widget(self.service)
        self.ui.stackedWidget.setCurrentWidget(self.widgets[widget_index])

    @pyqtSlot()
    def _on_subWidget_editFinished(self):
        self.ui.stackedWidget.setCurrentWidget(self._main_widget)