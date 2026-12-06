from PyQt6.QtCore import Qt, pyqtSlot

from app.ui.sub_widget.game_libarary_widget_ui import Ui_Form

from app.widget.component.game_info_label import GameInfoLabel
from .game_info_widget import GameInfoWidget
from app.widget.sub_widget.sub_widget import GRSubWidget
from core.services.library_service import LibraryService

class GameLibraryWidget(GRSubWidget):
    def __init__(self, /, parent=None, flags=Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.gi_labels:list[GameInfoLabel] = []
        self.ui.gameLabelScrollArea.setMinimumWidth(400)

        self.editor = GameInfoWidget(self)
        self.editor.gameEdited.connect(self._on_editor_gameEdited)
        self.ui.editorVerticalLayout.addWidget(self.editor)

        self.ui.dimensionTabWidget.hide()

        self.service:LibraryService = None

    def init_sub_widget(self, service: LibraryService) -> None:
        self.service = service

        for label in self.gi_labels:
            label.close()
            label.deleteLater()
        self.gi_labels.clear()
        for game in service.get_all_games():
            label = GameInfoLabel(self)
            label.set_game_info(game)
            label.clicked.connect(self._on_label_clicked)
            self.ui.gameLabelVerticalLayout.addWidget(label)
            self.gi_labels.append(label)

        self.editor.init_sub_widget(service)
        self.editor.hide()

    pyqtSlot(str)
    def _on_label_clicked(self, game_id: str) -> None:
        self.editor.set_game_info(self.service.get_game(game_id))
        self.editor.show()    

    pyqtSlot()
    def _on_editor_gameEdited(self) -> None:
        game = self.editor.game_info
        game_id:str = game.id
        for label in self.gi_labels:
            if label.get_game_id() == game_id:
                label.set_game_info(game)
