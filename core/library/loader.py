from core.db.database import GameRepo
from core.library.game_library import GameLibrary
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

    for game in repo.load_games():
        if library.get_game(game.id) is None:
            library.add_game(game)

    _load_game_dimensions(repo, library)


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
        comments: dict[str, str] = {}
        for game_id, tier, cluster, comment in rows:
            if not 0 <= tier < config.TIER_NUM:
                raise ValueError(
                    f"游戏 {game_id} 在维度 {dimension_id} 的分档 {tier} 越界"
                )
            if cluster < 0:
                raise ValueError(
                    f"游戏 {game_id} 在维度 {dimension_id} 的分簇 {cluster} 越界"
                )
            while len(tier_clusters[tier]) <= cluster:
                tier_clusters[tier].append([])
            tier_clusters[tier][cluster].append(game_id)
            comments[game_id] = comment

        dimension.tier_clusters = tier_clusters
        dimension.comments = comments
