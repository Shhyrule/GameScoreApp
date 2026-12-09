from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QMouseEvent

from datetime import date

from app.ui.component.game_info_label_ui import Ui_Form

from app.widget.component.icon_selector  import IconSelector
from core.models.game_info import GameInfo
from app.widget.config import YELLOW_ROUNDED_LABEL_STYLESHEET, BLUE_ROUNDED_LABEL_STYLESHEET, GREEN_ROUNDED_LABEL_STYLESHEET, PURPLE_ROUNDED_LABEL_STYLESHEET

#根据游戏的评价设置标签外观
GRADE_LABEL_SETTING = [
    ["A", YELLOW_ROUNDED_LABEL_STYLESHEET],
    ["B", PURPLE_ROUNDED_LABEL_STYLESHEET],
    ["C", BLUE_ROUNDED_LABEL_STYLESHEET],
    ["D", GREEN_ROUNDED_LABEL_STYLESHEET]
]

class GameInfoLabel(QWidget):
    """用于显示游戏简要信息的标签类。可用于按钮"""
    clicked = pyqtSignal(str)
    def __init__(self, /, parent = None, flags = Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.setMinimumHeight(70)
        self.setMinimumWidth(300)

        self.icon_selector = IconSelector(self)
        self.icon_selector.width_height_radio = 2
        self.icon_selector.icon_prefix = "GameIcon"
        self.icon_selector.refresh_icon()
        self.icon_selector.setFixedWidth(120)
        self.icon_selector.setFixedHeight(60)
        self.icon_selector.setEnabled(False)
        self.icon_selector.setAcceptDrops(False)
        self.icon_selector.setToolTip(None)
        self.ui.iconVerticalLayout.addWidget(self.icon_selector)

    def get_game_id(self) -> str:
        """获取游戏的id"""
        return self.icon_selector.icon_name

    def set_game_info(self, game: GameInfo) -> None:
        """根据游戏信息更新游戏标签"""
        self.icon_selector.icon_name = game.id
        self.icon_selector.refresh_icon()
        self.ui.nameLabel.setText(game.name)
        self.ui.genreLabel.setText(game.genre)
        self.ui.timeLabel.setText(f"{game.game_time:.2f}h")
        self.ui.lastTimeLabel.setText(game.last_game_time.strftime("%Y-%m-%d"))   

        if game.grade == -1:
            self.ui.scoreLabel.hide()
        else:
            self.ui.scoreLabel.show()
            self.ui.scoreLabel.setText(GRADE_LABEL_SETTING[game.grade][0])
            self.ui.scoreLabel.setStyleSheet(GRADE_LABEL_SETTING[game.grade][1])
            self.ui.scoreLabel.setToolTip(f"{game.score:.1f}")

    def mousePressEvent(self, event: QMouseEvent | None):
        if event is not None and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.icon_selector.icon_name)
        if event is not None:
            super().mousePressEvent(event)