from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QSize, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QIcon

from app.ui.component.dimension_comment_editor_ui import Ui_Form

from app.resources.recource_path import get_res_path
from app.widget.config import YELLOW_ROUNDED_LABEL_STYLESHEET, BLUE_ROUNDED_LABEL_STYLESHEET, GREEN_ROUNDED_LABEL_STYLESHEET, PURPLE_ROUNDED_LABEL_STYLESHEET

#根据游戏的评价设置标签外观
GRADE_LABEL_SETTING = [
    ["A", YELLOW_ROUNDED_LABEL_STYLESHEET],
    ["B", PURPLE_ROUNDED_LABEL_STYLESHEET],
    ["C", BLUE_ROUNDED_LABEL_STYLESHEET],
    ["D", GREEN_ROUNDED_LABEL_STYLESHEET]
]

class DimensionCommentEditor(QWidget):
    """用来编辑游戏在单个维度上的评论"""
    saveButtomClicked = pyqtSignal(str, int, int, str)
    editingButtomClicked = pyqtSignal(str)
    dimensionSelected = pyqtSignal(str, Qt.CheckState)

    def __init__(self, /, parent = None, flags = Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.ui.pushButtonEdit.setIcon(QIcon(get_res_path("icons", "Edit.svg")))
        self.ui.pushButtonEdit.setIconSize(QSize(20, 20))
        self.ui.pushButtonEdit.setText("")
        self.ui.pushButtonSave.setIcon(QIcon(get_res_path("icons", "Save.svg")))
        self.ui.pushButtonSave.setIconSize(QSize(20, 20))
        self.ui.pushButtonSave.setText("")
        self.ui.pushButtonSave.clicked.connect(self._on_saveButtom_clicked)
        self.dimension_id:str = ""
        self.ui.pushButtonEdit.clicked.connect(self._on_editingButtom_clicked)

        self.ui.checkBoxPtcpScore.checkStateChanged.connect(self._on_checkBox_selectStateChanged)
        
        self.tier_index:int
        self.cluster_index:int

    def get_comment(self) -> str:
        return self.ui.commentTextEdit.toPlainText()

    def set_selectable(self, new_state:bool) -> None:
        """设置维度的可选性"""
        self.ui.checkBoxPtcpScore.setEnabled(new_state)

    def set_comment(self, dimension_id:str, tier_index:int, cluster_index:int, comment:str, selected:bool, always_selected:bool = False) -> None:
        """设置窗口信息。tier_index为-1表示未评价"""
        self.dimension_id = dimension_id
        self.ui.nameLabel.setText(dimension_id)
        self.tier_index = tier_index
        self.cluster_index = cluster_index
        self.ui.commentTextEdit.setText(comment)
        self.ui.checkBoxPtcpScore.setChecked(selected)
        if always_selected:
            self.ui.checkBoxPtcpScore.hide()

        if cluster_index == -1:
            self.ui.gradeLabel.hide()
        else:
            self.ui.gradeLabel.show()
            self.ui.gradeLabel.setStyleSheet(GRADE_LABEL_SETTING[tier_index][1])
            self.ui.gradeLabel.setText(f"{GRADE_LABEL_SETTING[tier_index][0]}{cluster_index + 1}")

    @pyqtSlot()
    def _on_saveButtom_clicked(self):
        self.saveButtomClicked.emit(
            self.dimension_id,
            self.tier_index,
            self.cluster_index,
            self.get_comment(),
        )

    @pyqtSlot()
    def _on_editingButtom_clicked(self):
        self.editingButtomClicked.emit(self.dimension_id)

    @pyqtSlot(Qt.CheckState)
    def _on_checkBox_selectStateChanged(self, new_state: Qt.CheckState) -> None:
        self.dimensionSelected.emit(self.dimension_id, new_state)