from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget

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
    def __init__(self, /, parent = None, flags = Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.setMinimumHeight(100)
        self.setMinimumWidth(400)

        self.icon_selector = IconSelector(self)
        self.icon_selector.width_height_radio = 2
        self.icon_selector.icon_prefix = "GameIcon"
        self.icon_selector.refresh_icon()
        self.icon_selector.setFixedWidth(160)
        self.icon_selector.setFixedHeight(80)
        self.icon_selector.setEnabled(False)
        self.icon_selector.setAcceptDrops(False)
        self.icon_selector.setToolTip(None)
        self.ui.iconVerticalLayout.addWidget(self.icon_selector)

        game = GameInfo()
        game.id = "20261206155326"
        game.name = "Pvz"
        game.genre = "XXO"
        game.game_time = 3.1215926
        game.last_game_time = date.today()
        game.grade = 3
        self.set_game_info(game)

    def set_game_info(self, game: GameInfo) -> None:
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