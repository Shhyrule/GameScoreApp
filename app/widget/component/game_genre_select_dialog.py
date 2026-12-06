from PyQt6.QtCore import Qt, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import QDialog, QListWidgetItem, QLabel

from app.ui.component.genre_select_dialog_ui import Ui_Dialog

from core.services.library_service import LibraryService
from app.widget.config import BLUE_ROUNDED_LABEL_STYLESHEET as ROUNDED_LABEL_STYLESHEET

class GameGenreSelectDialog(QDialog):
    def __init__(self, /, parent = None, flags = Qt.WindowType.Dialog):
        super().__init__(parent, flags)

        self.ui = Ui_Dialog()
        self.ui.setupUi(self)

        self.ui.idListWidget.itemClicked.connect(self._on_genreIdListWidget_itemClicked)

        self.mainD_labels:list[QLabel] = [self.ui.mDLabel1, self.ui.mDLabel2, self.ui.mDlabel3]
        for label in self.mainD_labels:
            label.setStyleSheet(ROUNDED_LABEL_STYLESHEET)
            label.hide()
        self.subD_labels:list[QLabel] = []

        self.ui.ensurePushButton.clicked.connect(self._on_ensureButtom_clicked)

        self.service: LibraryService = None
        self.selected_id:str = ""
        self.genre_or_tag:bool = True#True表示显示游戏类型；否则显示游戏标签

    def connect_service(self, service:LibraryService, genre_or_tag:bool = True) -> None:
        """初始化时链接数据库"""
        self.service = service

        self.ui.idListWidget.clear()
        self.genre_or_tag = genre_or_tag
        if genre_or_tag:
            genre_ids:list[str] = service.get_all_game_genre_ids()
            self.ui.idListWidget.addItems(genre_ids)
        else:
            tag_ids:list[str] = service.get_all_game_tag_ids()
            tag_ids.remove("game")
            self.ui.idListWidget.addItems(tag_ids)

    def _clear_subD_labels(self) -> None:
        for label in self.subD_labels:
            label.close()
            label.deleteLater()
        self.subD_labels.clear()

    def clear_select(self):
        """清楚选择痕迹"""
        self.selected_id = ""
        self.ui.idListWidget.clearSelection()
        for label in self.mainD_labels:
            label.hide()
        self._clear_subD_labels()

    @pyqtSlot(QListWidgetItem)
    def _on_genreIdListWidget_itemClicked(self, item: QListWidgetItem) -> None:
        self.selected_id:str = str(item.data(Qt.ItemDataRole.DisplayRole))
        if not self.genre_or_tag:
            for label in self.mainD_labels:
                label.hide()

            sub_dimensions:list[str] = self.service.get_game_tag(self.selected_id).dimensions
            self._clear_subD_labels()
            for dimension_id in sub_dimensions:
                label = QLabel()
                label.setStyleSheet(ROUNDED_LABEL_STYLESHEET)
                label.setText(dimension_id)
                self.ui.subDLayout.addWidget(label)
                self.subD_labels.append(label)

            return
        
        genre = self.service.get_game_genre(self.selected_id)
        main_dimensions:list[str] = genre.main_dimensions
        for i, label in enumerate(self.mainD_labels):
            label.setText(main_dimensions[i])
            label.show()

        sub_dimensions:list[str] = genre.sub_dimensions
        self._clear_subD_labels()
        for dimension_id in sub_dimensions:
            label = QLabel()
            label.setStyleSheet(ROUNDED_LABEL_STYLESHEET)
            label.setText(dimension_id)
            self.ui.subDLayout.addWidget(label)
            self.subD_labels.append(label)


    @pyqtSlot()
    def _on_ensureButtom_clicked(self) -> None:
        self.accept()


    