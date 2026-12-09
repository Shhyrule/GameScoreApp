from PyQt6.QtCore import Qt, pyqtSlot, QSize
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMessageBox, QDialog, QVBoxLayout, QDialogButtonBox

from app.ui.sub_widget.game_library_widget_ui import Ui_Form

from app.widget.component.game_info_label import GameInfoLabel
from .game_info_widget import GameInfoWidget
from app.widget.sub_widget.sub_widget import GRSubWidget
from core.services.library_service import LibraryService
from app.resources.recource_path import get_res_path
from app.widget.component.dimension_comment_editor import DimensionCommentEditor
from core.error.error import RecoverableError
from app.widget.component.dimension_ranking_widget import DimensionRankingWidget

class GameLibraryWidget(GRSubWidget):
    """用于管理游戏库中的游戏"""
    def __init__(self, /, parent=None, flags=Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.gi_labels:list[GameInfoLabel] = []
        self.ui.gameLabelScrollArea.setMinimumWidth(400)

        self.editor = GameInfoWidget(self)
        self.editor.gameEdited.connect(self._on_editor_gameEdited)
        self.ui.editorVerticalLayout.addWidget(self.editor)

        self.ui.contentWidget.hide()

        self.ui.deletePushButton.setIcon(QIcon(get_res_path("icons", "Delete.svg")))
        self.ui.deletePushButton.setText("")
        self.ui.deletePushButton.clicked.connect(self._on_deletePushButtom_clicked)
        self.ui.rightArrowPushButtom.setIcon(QIcon(get_res_path("icons", "RightArrow.svg")))
        self.ui.rightArrowPushButtom.setText("")
        self.ui.rightArrowPushButtom.clicked.connect(self._on_rightArrowButtom_clicked)
    
        self.ui.dimensiionScrollArea.setMinimumWidth(300)
        self.ui.dimensiionScrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._dmsc_editors:list[DimensionCommentEditor] = []

        self._dimension_ranking_dialog = QDialog(self)
        self._dimension_ranking_dialog.setMinimumSize(QSize(800, 600))
        dRanking_layout = QVBoxLayout(self._dimension_ranking_dialog)
        self._dRanking_widget = DimensionRankingWidget(self)
        dRanking_layout.addWidget(self._dRanking_widget)
        dialog_buttoms = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
        )
        dialog_buttoms.accepted.connect(self._dimension_ranking_dialog.accept)
        dRanking_layout.addWidget(dialog_buttoms)
        self._dimension_ranking_dialog.setLayout(dRanking_layout)

        self.service:LibraryService = None

    def init_sub_widget(self, service: LibraryService) -> None:
        self.service = service

        self._refresh_game_list()

        self.editor.init_sub_widget(service)
        self.ui.contentWidget.hide()
        self.ui.gameLabelScrollArea.show()

    def _refresh_game_list(self) -> None:
        """刷新游戏列表"""
        for label in self.gi_labels:
            label.close()
            label.deleteLater()
        self.gi_labels.clear()
        for game in self.service.get_all_games():
            label = GameInfoLabel(self)
            label.set_game_info(game)
            label.clicked.connect(self._on_label_clicked)
            self.ui.gameLabelVerticalLayout.addWidget(label)
            self.gi_labels.append(label)

    def _refresh_dimension_list(self) -> None:
        """刷新维度列表，请确保编辑器的game_info已更新"""
        for editor in self._dmsc_editors:
            editor.close()
            editor.deleteLater()
        self._dmsc_editors.clear()

        game = self.editor.game_info.copy()
        game.tags.append("game")
        dimensions: list[str] = self.service.get_game_dimensions(game) or []
        main_dimensions: list[str] = self.service.get_game_main_dimensions(game) or []
        dSelected_num = len(game.selected_dimensions)
    
        for dimension_id in dimensions:
            editor = DimensionCommentEditor()

            dimension = self.service.get_dimension(dimension_id)
            tier = -1
            cluster = -1
            comment = ""
            if dimension is not None:
                review = dimension.get_game_evaluation(game.id)
                if review is not None:
                    tier, cluster, _ = review
                comment = dimension.comments.get(game.id, "")
            editor.set_comment(
                dimension_id, 
                tier, 
                cluster, 
                comment, 
                dimension_id in game.selected_dimensions, 
                dimension_id in main_dimensions
            )
            editor.saveButtomClicked.connect(
                lambda dim_id, tier_index, cluster_index, text, gid=game.id: (
                    self._on_dimension_comment_saved(gid, dim_id, text)
                )
            )
            editor.editingButtomClicked.connect(self._on_dimensionEditingButtom_clicked)
            if dSelected_num == 5 and dimension_id not in game.selected_dimensions:
                editor.set_selectable(False)
            editor.dimensionSelected.connect(self._on_dCommentEditor_dimensionSelected)
            
            self._dmsc_editors.append(editor)
            self.ui.dimensionVerticalLayout.addWidget(editor)

    pyqtSlot(str)
    def _on_label_clicked(self, game_id: str) -> None:
        self.editor.set_game_info(self.service.get_game(game_id))
        self.ui.gameLabelScrollArea.hide()
        self.ui.contentWidget.show()    
        self._refresh_dimension_list()
    
    pyqtSlot(str, str, str)
    def _on_dimension_comment_saved(self, game_id: str, dimension_id: str, comment: str) -> None:
        try:
            self.service.set_dimension_comment(dimension_id, game_id, comment)
        except RecoverableError as exc:
            QMessageBox.warning(self, "错误", str(exc))
            return
        #QTimer.singleShot(0, self._refresh_dimension_list)

    pyqtSlot()
    def _on_editor_gameEdited(self) -> None:
        game_id:str = self.editor.game_info.id
        game = self.service.get_game(game_id)
        for label in self.gi_labels:
            if label.get_game_id() == game_id:
                label.set_game_info(game)
        self._refresh_dimension_list()

    pyqtSlot()
    def _on_rightArrowButtom_clicked(self) -> None:
        self.ui.contentWidget.hide()
        self.ui.gameLabelScrollArea.show()

    pyqtSlot()
    def _on_deletePushButtom_clicked(self) -> None:
        result = QMessageBox.question(
            self, 
            "确认",
            "确定要删除？"
        )
        if result == QMessageBox.StandardButton.Yes:
            self.service.remove_game(self.editor.game_info.id)
            self.init_sub_widget(self.service)

    pyqtSlot(str)
    def _on_dimensionEditingButtom_clicked(self, dimension_id: str):
        self._dRanking_widget.init_ranking(self.service.get_dimension(dimension_id), self.service.get_all_games())
        self._dimension_ranking_dialog.setWindowTitle(dimension_id)
        result = self._dimension_ranking_dialog.exec()
        if result == QDialog.DialogCode.Accepted:
            dimension = self.service.get_dimension(dimension_id)
            changes = self._dRanking_widget.write_dimension(dimension)
            self.service.apply_dimension_changes(changes)
            scroll_value = self.ui.dimensiionScrollArea.verticalScrollBar().value()
            self._refresh_dimension_list()
            self.ui.dimensiionScrollArea.verticalScrollBar().setValue(scroll_value)
            self._refresh_game_list()

    pyqtSlot(str, Qt.CheckState)
    def _on_dCommentEditor_dimensionSelected(self, dimension_id:str, new_state:Qt.CheckState) -> None:
        if new_state == Qt.CheckState.Checked:
            self.editor.game_info.selected_dimensions.append(dimension_id)
        elif new_state == Qt.CheckState.Unchecked:
            self.editor.game_info.selected_dimensions.remove(dimension_id)
        if len(self.editor.game_info.selected_dimensions) == 5:
            for comment_editor in self._dmsc_editors:
                if comment_editor.dimension_id not in self.editor.game_info.selected_dimensions:
                    comment_editor.set_selectable(False)
        elif len(self.editor.game_info.selected_dimensions) == 4:
            for comment_editor in self._dmsc_editors:
                comment_editor.set_selectable(True)