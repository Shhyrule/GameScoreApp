from core.db.database import GameRepo
from core.library.game_library import GameLibrary
from core.library.loader import load_game_library
from core.services.library_service import LibraryService

def build_library_service() -> LibraryService:
    repo = GameRepo()
    library = GameLibrary()
    load_game_library(repo, library)
    service = LibraryService(library, repo)
    return service
