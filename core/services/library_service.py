from core.library.game_library import GameLibrary
from core.library.library_change import ChangeEvent, DimensionChangeList,ChangeType, EntityType
from core.models.game_info import GameInfo
from core.db.database import GameRepo

class LibraryService:
    def __init__(self, library: GameLibrary, repo: GameRepo):
        self._library = library
        self._repo = repo

    def _apply_changes_to_repo(self, event: ChangeEvent, dc_list: list[DimensionChangeList]):
        self._repo.apply_change_event(event, self._library)
        for dc in dc_list:
            self._repo.apply_dimension_changes(dc)

    #region game
    def add_game(self, game: GameInfo) -> None:
        change:ChangeEvent = self._library.add_game(game)
        self._repo.apply_change_event(change, self._library)

    def remove_game(self, game_id: str) -> None:
        changes = self._library.remove_game(game_id)
        if changes is None:
            return None
        change, dc_list = changes
        self._apply_changes_to_repo(change, dc_list)

    def update_game(self, game: GameInfo) -> None:
        changes = self._library.update_game(game)
        if changes is None:
            return None
        change, dc_list = changes
        self._apply_changes_to_repo(change, dc_list)

    #endregion
    