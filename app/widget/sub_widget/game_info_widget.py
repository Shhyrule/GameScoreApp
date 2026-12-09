from PyQt6.QtCore import Qt, QSize, QDate, pyqtSlot, QTimer, pyqtSignal, QPoint
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QDialog, QMessageBox, QPushButton
from datetime import datetime, date

from app.ui.sub_widget.game_info_editor_ui import Ui_Form

from .sub_widget import GRSubWidget
from app.widget.component.icon_selector import IconSelector

from core.services.library_service import LibraryService
from core.models.game_info import GameInfo
from app.resources.recource_path import get_res_path
from app.widget.component.game_genre_select_dialog import GameGenreSelectDialog

class GameInfoWidget(GRSubWidget):
    """用来编辑游戏信息的基础窗口"""
    gameEdited = pyqtSignal()

    def __init__(self, /, parent = None, flags = Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        #region init ui
        self.icon_selector = IconSelector(self)
        self.icon_selector.setMinimumHeight(200)
        self.ui.layoutIconSelector.addWidget(self.icon_selector)
        self.icon_selector.icon_prefix = "GameIcon"

        self.ui.lastGameTimeDateEdit.setDate(QDate.currentDate())

        self.ui.gameTimeDoubleSpinBox.setMinimum(0)
        self.ui.gameTimeDoubleSpinBox.setMaximum(1e7)

        self.ui.genrePushButton.setText("未选择")
        self.genreSelectDialog = GameGenreSelectDialog(self)
        self.ui.genrePushButton.clicked.connect(self._on_genrePushButton_clicked)

        self.tag_buttoms:list[QPushButton] = []
        self.ui.pushButtomNewTag.setText("")
        self.ui.pushButtomNewTag.setFixedSize(QSize(30, 30))
        self.ui.pushButtomNewTag.setIconSize(QSize(30, 30))
        self.ui.pushButtomNewTag.setIcon(QIcon(get_res_path("icons", "Add.svg")))
        self.tagSelectDialog = GameGenreSelectDialog(self)
        self.ui.pushButtomNewTag.clicked.connect(self._on_pushButtomNewTag_clicked)

        self.ui.ensurePushButton.clicked.connect(self._on_ensurePushButtom_clicked)
        #endregion
  
        self.game_info:GameInfo = GameInfo()
        self.service:LibraryService

    def set_game_info(self, game: GameInfo) -> None:
        """重设游戏信息"""
        self.game_info = game.copy()

        self.icon_selector.icon_name = game.id
        self.icon_selector.refresh_icon()

        self.ui.nameLineEdit.setText(game.name)
        pdate = game.last_game_time
        qdate = QDate(pdate.year, pdate.month, pdate.day)
        self.ui.lastGameTimeDateEdit.setDate(qdate)
        self.ui.gameTimeDoubleSpinBox.setValue(game.game_time)
        self.ui.genrePushButton.setText(game.genre)
        self.ui.totalCommentTextEdit.setText(game.comment)
        for buttom in self.tag_buttoms:
            buttom.close()
            buttom.deleteLater()
        self.tag_buttoms.clear()
        self.game_info.tags.clear()

        tag_ids = game.tags.copy()
        for tag_id in tag_ids:
            if tag_id != "game":
                self._add_tag(tag_id)
    
    def init_sub_widget(self, service:LibraryService) -> None:
        super().init_sub_widget(service)
        self.service = service

        game_info = GameInfo()
        game_info.last_game_time = date.today()
        game_info.id = datetime.now().strftime("%Y%m%d%H%M%S")
        self.set_game_info(game_info)

        self.icon_selector.icon_name = self.game_info.id

        self.genreSelectDialog.connect_service(service)
        self.tagSelectDialog.connect_service(service, False)

    @pyqtSlot()
    def _on_genrePushButton_clicked(self):
        result = self.genreSelectDialog.exec()
        genre_id:str = self.genreSelectDialog.selected_id
        if result == QDialog.DialogCode.Accepted and genre_id:
            self.ui.genrePushButton.setText(genre_id)
            self.game_info.genre = genre_id

    def _add_tag(self, tag_id: str) -> None:
        tag_cnt = len(self.game_info.tags)
        new_buttom = QPushButton()
        new_buttom.setText(tag_id)
        new_buttom.clicked.connect(lambda checked = False, tag_id = tag_id:self._on_tagPushButtom_clicked(tag_id))
        new_buttom.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        new_buttom.customContextMenuRequested.connect(lambda point, tag_id = tag_id:self._on_tagButton_rightClicked(tag_id))
        self.ui.horizontalLayoutTagButtom.addWidget(new_buttom)
        self.tag_buttoms.append(new_buttom)
        self.ui.scrollArea.widget().adjustSize()
        QTimer.singleShot(0, lambda: self.ui.scrollArea.horizontalScrollBar().setValue(self.ui.scrollArea.horizontalScrollBar().maximum()))
        
        self.game_info.tags.append(tag_id)

    def _on_tagButton_rightClicked(self, tag_id: str):
        self.game_info.tags.remove(tag_id)
        for button in self.tag_buttoms:
            if button.text() == tag_id:
                button.close()
                button.deleteLater()
                self.tag_buttoms.remove(button)

    @pyqtSlot()
    def _on_pushButtomNewTag_clicked(self):
        self.tagSelectDialog.clear_select()
        result = self.tagSelectDialog.exec()
        tag_id:str = self.tagSelectDialog.selected_id
        if result == QDialog.DialogCode.Accepted and tag_id:
            if tag_id in self.game_info.tags:
                QMessageBox.warning(self, "错误", "不能包含重复tag")
                return
            self._add_tag(tag_id)
            

    def _on_tagPushButtom_clicked(self, tag_id: str):
        self.tagSelectDialog.clear_select()
        result = self.tagSelectDialog.exec()
        new_tag_id:str = self.tagSelectDialog.selected_id
        if tag_id == new_tag_id:
            return 
        if result == QDialog.DialogCode.Accepted:
            if any(ti for i, ti in enumerate(self.game_info.tags) if ti == new_tag_id):
                QMessageBox.warning(self, "错误", "不允许重复标签")
                return
            self.game_info.tags.remove(tag_id)
            self.game_info.tags.append(new_tag_id)
            for button in self.tag_buttoms:
                if button.text() == tag_id:
                    button.setText(new_tag_id)
                    button.clicked.disconnect()
                    button.clicked.connect(lambda checked = False, tag_id = new_tag_id:self._on_tagPushButtom_clicked(tag_id))

    @pyqtSlot()
    def _on_ensurePushButtom_clicked(self):
        if not self.game_info.genre:
            QMessageBox.warning(self, "warning", "游戏类型不能为空！")
            return 
        self.game_info.name = self.ui.nameLineEdit.text()
        qdate = self.ui.lastGameTimeDateEdit.date()
        pydate = date(qdate.year(), qdate.month(), qdate.day())
        self.game_info.last_game_time = pydate
        self.game_info.game_time = self.ui.gameTimeDoubleSpinBox.value()
        self.game_info.comment = self.ui.totalCommentTextEdit.toPlainText()
        if not "game" in self.game_info.tags:
            self.game_info.tags.append("game") 

        if self.service.get_game(self.game_info.id) is None:
            self.service.add_game(self.game_info)
            QMessageBox.information(self, "成功", "创建成功！")
        else:
            self.service.update_game(self.game_info)
            QMessageBox.information(self, "成功", "修改成功!")

        self.game_info.tags.remove("game")

        self.gameEdited.emit()
        self.editFinished.emit()