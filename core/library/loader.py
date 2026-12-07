from core.db.database import GameRepo
from core.library.game_library import GameLibrary
from core.models.game_info import GameInfo
import core.models.config as config


def load_game_library(repo: GameRepo, library: GameLibrary) -> None:
    """用数据库中已持久化的数据填充内存游戏库。"""
    for genre in repo.load_genres():
        if library.get_game_genre(genre.name) is None:
            library.add_game_genre(genre)

    for tag in repo.load_tags():
        if library.get_game_tag(tag.name) is None:
            library.add_game_tag(tag)

    for dimension_id, description in repo.load_dimensions():
        if library.get_dimension(dimension_id) is None:
            library.create_dimension(dimension_id)
        dimension = library.get_dimension(dimension_id)
        if dimension is not None:
            dimension.description = description

    games = repo.load_games()
    for game in games:
        if library.get_game(game.id) is None:
            library.add_game(game)

    _load_game_dimensions(repo, library)
    _derive_ready_games(library, games)


def _load_game_dimensions(repo: GameRepo, library: GameLibrary) -> None:
    rows_by_dimension: dict[str, list[tuple[str, int, int, str]]] = {}
    for game_id, dimension_id, tier, cluster, comment in repo.load_game_dimension_rows():
        rows_by_dimension.setdefault(dimension_id, []).append(
            (game_id, tier, cluster, comment)
        )

    for dimension_id, rows in rows_by_dimension.items():
        dimension = library.get_dimension(dimension_id)
        if dimension is None:
            raise ValueError(f"数据库中引用了不存在的评价维度 {dimension_id}")

        tier_clusters: list[list[list[str]]] = [
            [[]] for _ in range(config.TIER_NUM)
        ]
        ready_games: list[str] = []
        comments: dict[str, str] = {}
        for game_id, tier, cluster, comment in rows:
            if tier == -1 and cluster == -1:
                ready_games.append(game_id)
                comments[game_id] = comment
                continue
            if not 0 <= tier < config.TIER_NUM or cluster < 0:
                raise ValueError(
                    f"游戏 {game_id} 在维度 {dimension_id} 的挡位/簇越界: ({tier}, {cluster})"
                )
            while len(tier_clusters[tier]) <= cluster:
                tier_clusters[tier].append([])
            tier_clusters[tier][cluster].append(game_id)
            comments[game_id] = comment

        dimension.tier_clusters = tier_clusters
        dimension.ready_games = ready_games
        dimension.comments = comments


def _derive_ready_games(library: GameLibrary, games: list[GameInfo]) -> None:
    """为旧数据补全未评分游戏：游戏属于该维度但既未评分也不在 ready。"""
    for game in games:
        dimension_ids = library.get_game_dimensions(game)
        if dimension_ids is None:
            continue
        seen: set[str] = set()
        for dimension_id in dimension_ids:
            if dimension_id in seen:
                continue
            seen.add(dimension_id)
            dimension = library.get_dimension(dimension_id)
            if dimension is None:
                continue
            if dimension.get_game_evaluation(game.id) is not None:
                continue
            dimension.ready_games.append(game.id)
