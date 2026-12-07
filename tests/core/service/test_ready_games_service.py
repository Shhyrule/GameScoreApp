import sqlite3

from core.db.database import GameRepo
from core.library.game_library import GameLibrary
from core.library.loader import load_game_library
from core.models.game_info import GameInfo
from core.services.library_service import LibraryService


def _new_service(path):
    repo = GameRepo(path)
    library = GameLibrary()
    load_game_library(repo, library)
    return repo, library, LibraryService(library, repo)


def _game(game_id="G", genre="ARPG"):
    game = GameInfo()
    game.id = game_id
    game.name = "游戏名"
    game.genre = genre
    game.tags = ["game"]
    return game


def _row(repo, game_id, dimension_id):
    return repo._connection.execute(
        "SELECT tier, cluster, comment FROM Game_Dimension "
        "WHERE game_id = ? AND dimension = ?",
        (game_id, dimension_id),
    ).fetchone()


def test_add_game_creates_ready_rows_and_comment_survives_reload(tmp_path):
    path = tmp_path / "db.sqlite"
    repo, library, service = _new_service(path)
    try:
        service.add_game(_game())
        dimension_ids = service.get_game_dimensions(service.get_game("G"))
        assert dimension_ids
        dimension_id = dimension_ids[0]

        for item in dimension_ids:
            dimension = library.get_dimension(item)
            assert dimension is not None
            assert "G" in dimension.ready_games
            assert tuple(_row(repo, "G", item)) == (-1, -1, "")

        service.set_dimension_comment(dimension_id, "G", "未评分备注")
        assert library.get_dimension(dimension_id).comments["G"] == "未评分备注"
        assert tuple(_row(repo, "G", dimension_id)) == (-1, -1, "未评分备注")
    finally:
        repo.close()

    repo, library, service = _new_service(path)
    try:
        dimension_id = service.get_game_dimensions(service.get_game("G"))[0]
        dimension = library.get_dimension(dimension_id)
        assert "G" in dimension.ready_games
        assert dimension.comments["G"] == "未评分备注"
        assert dimension.get_game_evaluation("G") == (-1, -1, None)
    finally:
        repo.close()


def test_rate_ready_game_and_move_back_to_ready(tmp_path):
    path = tmp_path / "db.sqlite"
    repo, library, service = _new_service(path)
    try:
        service.add_game(_game())
        dimension_id = service.get_game_dimensions(service.get_game("G"))[0]
        dimension = library.get_dimension(dimension_id)

        service.insert_game_comment(dimension_id, "G", 0, 0, "评分备注")
        assert "G" not in dimension.ready_games
        assert tuple(_row(repo, "G", dimension_id)) == (0, 0, "评分备注")

        service.set_dimension_comment(dimension_id, "G", "已评分备注")
        assert tuple(_row(repo, "G", dimension_id)) == (0, 0, "已评分备注")

        changes = dimension.move_game_to_ready("G")
        assert changes is not None and changes
        for change in changes:
            repo.apply_dimension_changes(change)
        assert "G" in dimension.ready_games
        assert tuple(_row(repo, "G", dimension_id)) == (-1, -1, "已评分备注")

        service.set_dimension_comment(dimension_id, "G", "新备注")
        assert tuple(_row(repo, "G", dimension_id)) == (-1, -1, "新备注")
    finally:
        repo.close()


def test_loader_derives_ready_for_legacy_rows(tmp_path):
    path = tmp_path / "db.sqlite"
    repo, library, service = _new_service(path)
    try:
        service.add_game(_game())
        dimension_ids = service.get_game_dimensions(service.get_game("G"))
        assert dimension_ids
    finally:
        repo.close()

    conn = sqlite3.connect(path)
    conn.execute("DELETE FROM Game_Dimension WHERE game_id = 'G'")
    conn.commit()
    conn.close()

    repo, library, service = _new_service(path)
    try:
        dimension_ids = service.get_game_dimensions(service.get_game("G"))
        for dimension_id in dimension_ids:
            dimension = library.get_dimension(dimension_id)
            assert "G" in dimension.ready_games
        service.set_dimension_comment(dimension_ids[0], "G", "legacy-ready")
        assert tuple(_row(repo, "G", dimension_ids[0])) == (-1, -1, "legacy-ready")
    finally:
        repo.close()


def test_update_game_moves_ready_membership_between_dimensions(tmp_path):
    path = tmp_path / "db.sqlite"
    repo, library, service = _new_service(path)
    try:
        service.add_game(_game())
        old_dimensions = set(service.get_game_dimensions(service.get_game("G")))
        game = service.get_game("G")
        game.genre = "JRPG"
        service.update_game(game)
        new_dimensions = set(service.get_game_dimensions(service.get_game("G")))
        assert new_dimensions

        for dimension_id in old_dimensions - new_dimensions:
            assert "G" not in library.get_dimension(dimension_id).ready_games
            assert _row(repo, "G", dimension_id) is None
        for dimension_id in new_dimensions:
            assert "G" in library.get_dimension(dimension_id).ready_games
            assert tuple(_row(repo, "G", dimension_id)) == (-1, -1, "")
    finally:
        repo.close()


def test_remove_game_cleans_ready_rows(tmp_path):
    path = tmp_path / "db.sqlite"
    repo, library, service = _new_service(path)
    try:
        service.add_game(_game())
        dimension_ids = service.get_game_dimensions(service.get_game("G"))
        service.remove_game("G")
        assert service.get_game("G") is None
        for dimension_id in dimension_ids:
            assert "G" not in library.get_dimension(dimension_id).ready_games
            assert _row(repo, "G", dimension_id) is None
    finally:
        repo.close()
