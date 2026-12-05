from PyQt6.QtCore import Qt
from datetime import datetime

from app.ui.sub_widget.game_info_editor_ui import Ui_Form

from .sub_widget import GRSubWidget
from app.widget.component.icon_selector import IconSelector

class GameInfoWidget(GRSubWidget):
    def __init__(self, /, parent = None, flags = Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.icon_selector = IconSelector(self)
        self.icon_selector.setMinimumHeight(200)
        self.ui.layoutIconSelector.addWidget(self.icon_selector)
        self.icon_selector.icon_prefix = "GameIcon"

        self.game_id = ""

    def init_sub_widget(self, service):
        super().init_sub_widget(service)

        self.game_id = datetime.now().strftime("%Y%m%d%H%M%S")

        self.icon_selector.icon_name = self.game_id
        print(self.game_id)

