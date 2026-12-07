"""SQLite 持久化仓储，负责数据库初始化与变更落库。"""

import json
import sqlite3
from datetime import date
from pathlib import Path
from types import TracebackType

from core.library.game_library import GameLibrary
from core.library.library_change import (
    ChangeEvent,
    ChangeType,
    DimensionChangeList,
    EntityType,
)
from core.models.game_genre import GameGenre, GameTag
from core.models.game_info import GameInfo

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DB_PATH = _PROJECT_ROOT / "data" / "db" / "game_review.db"
_INIT_DATA_DIR = _PROJECT_ROOT / "data" / "init_data"
_SELECTED_DIMENSION_COUNT = 5

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS Game (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL DEFAULT '',
    genre TEXT NOT NULL,
    selected_dimension1 TEXT NOT NULL DEFAULT '',
    selected_dimension2 TEXT NOT NULL DEFAULT '',
    selected_dimension3 TEXT NOT NULL DEFAULT '',
    selected_dimension4 TEXT NOT NULL DEFAULT '',
    selected_dimension5 TEXT NOT NULL DEFAULT '',
    grade INTEGER NOT NULL DEFAULT -1,
    score REAL NOT NULL DEFAULT 0,
    comment TEXT NOT NULL DEFAULT '',
    last_game_time DATE,
    game_time REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Genre_MainDimension (
    genre_id TEXT NOT NULL,
    dimension TEXT NOT NULL,
    PRIMARY KEY (genre_id, dimension)
);

CREATE TABLE IF NOT EXISTS Genre_SubDimension (
    genre_id TEXT NOT NULL,
    dimension TEXT NOT NULL,
    PRIMARY KEY (genre_id, dimension)
);

CREATE TABLE IF NOT EXISTS Tag_SubDimension (
    tag_id TEXT NOT NULL,
    dimension TEXT NOT NULL,
    PRIMARY KEY (tag_id, dimension)
);

CREATE TABLE IF NOT EXISTS Dimension (
    id TEXT PRIMARY KEY,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS Genre (
    id TEXT PRIMARY KEY,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS Tag (
    id TEXT PRIMARY KEY,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS Game_Tag (
    game_id TEXT NOT NULL,
    tag_id TEXT NOT NULL,
    PRIMARY KEY (game_id, tag_id),
    FOREIGN KEY (game_id) REFERENCES Game(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Game_Dimension (
    game_id TEXT NOT NULL,
    dimension TEXT NOT NULL,
    tier INTEGER NOT NULL,
    cluster INTEGER NOT NULL,
    comment TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (game_id, dimension),
    FOREIGN KEY (game_id) REFERENCES Game(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_game_dimension_dimension
    ON Game_Dimension(dimension);
"""


class GameRepo:
    """基于 SQLite 的持久化仓储，负责初始化数据库并应用库变更。"""

    def __init__(self, db_path: str | Path | None = None):
        self._db_path = Path(db_path) if db_path is not None else _DEFAULT_DB_PATH
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        is_new = not self._db_path.exists() or self._db_path.stat().st_size == 0

        self._connection = sqlite3.connect(self._db_path)
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        try:
            self._connection.executescript(_SCHEMA_SQL)
            self._migrate_schema()
            if is_new:
                self._load_initial_data()
            self._backfill_dimension_ids()
            self._backfill_genre_tag_rows()
        except Exception:
            self._connection.close()
            if is_new:
                self._db_path.unlink(missing_ok=True)
            raise

    def close(self) -> None:
        """关闭数据库连接。"""
        self._connection.close()

    def __enter__(self) -> "GameRepo":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def _load_initial_data(self) -> None:
        genres: dict[str, dict[str, list[str]]] = json.loads(
            (_INIT_DATA_DIR / "game_genres.json").read_text(encoding="utf-8")
        )
        tags: dict[str, list[str]] = json.loads(
            (_INIT_DATA_DIR / "game_tags.json").read_text(encoding="utf-8")
        )

        with self._connection:
            for genre_id, data in genres.items():
                self._connection.executemany(
                    "INSERT INTO Genre_MainDimension (genre_id, dimension) VALUES (?, ?)",
                    [(genre_id, dimension) for dimension in data["main_dimension"]],
                )
                self._connection.executemany(
                    "INSERT INTO Genre_SubDimension (genre_id, dimension) VALUES (?, ?)",
                    [(genre_id, dimension) for dimension in data["sub_dimension"]],
                )
            self._connection.executemany(
                "INSERT INTO Tag_SubDimension (tag_id, dimension) VALUES (?, ?)",
                [
                    (tag_id, dimension)
                    for tag_id, dimensions in tags.items()
                    for dimension in dimensions
                ],
            )

    def _migrate_schema(self) -> None:
        game_columns = {
            row["name"] for row in self._connection.execute("PRAGMA table_info(Game)")
        }
        game_additions = [
            ("name", "TEXT NOT NULL DEFAULT ''"),
            ("score", "REAL NOT NULL DEFAULT 0"),
            ("comment", "TEXT NOT NULL DEFAULT ''"),
            ("last_game_time", "DATE"),
            ("game_time", "REAL NOT NULL DEFAULT 0"),
        ]
        game_dimension_columns = {
            row["name"]
            for row in self._connection.execute("PRAGMA table_info(Game_Dimension)")
        }
        game_dimension_additions = [("comment", "TEXT NOT NULL DEFAULT ''")]
        dimension_columns = {
            row["name"]
            for row in self._connection.execute("PRAGMA table_info(Dimension)")
        }
        dimension_additions = [("description", "TEXT NOT NULL DEFAULT ''")]

        with self._connection:
            for column, definition in game_additions:
                if column not in game_columns:
                    self._connection.execute(
                        f"ALTER TABLE Game ADD COLUMN {column} {definition}"
                    )
            for column, definition in game_dimension_additions:
                if column not in game_dimension_columns:
                    self._connection.execute(
                        f"ALTER TABLE Game_Dimension ADD COLUMN {column} {definition}"
                    )
            for column, definition in dimension_additions:
                if column not in dimension_columns:
                    self._connection.execute(
                        f"ALTER TABLE Dimension ADD COLUMN {column} {definition}"
                    )
            if "name" not in game_columns:
                self._connection.execute("UPDATE Game SET name = id")

    def _backfill_dimension_ids(self) -> None:
        with self._connection:
            self._connection.execute(
                """
                INSERT OR IGNORE INTO Dimension (id)
                SELECT dimension FROM Genre_MainDimension
                UNION SELECT dimension FROM Genre_SubDimension
                UNION SELECT dimension FROM Tag_SubDimension
                UNION SELECT dimension FROM Game_Dimension
                UNION SELECT selected_dimension1 FROM Game WHERE selected_dimension1 != ''
                UNION SELECT selected_dimension2 FROM Game WHERE selected_dimension2 != ''
                UNION SELECT selected_dimension3 FROM Game WHERE selected_dimension3 != ''
                UNION SELECT selected_dimension4 FROM Game WHERE selected_dimension4 != ''
                UNION SELECT selected_dimension5 FROM Game WHERE selected_dimension5 != ''
                """
            )

    def _backfill_genre_tag_rows(self) -> None:
        with self._connection:
            self._connection.execute(
                """
                INSERT OR IGNORE INTO Genre (id, description)
                SELECT genre_id, '' FROM Genre_MainDimension
                UNION SELECT genre_id, '' FROM Genre_SubDimension
                UNION SELECT genre, '' FROM Game
                """
            )
            self._connection.execute(
                """
                INSERT OR IGNORE INTO Tag (id, description)
                SELECT tag_id, '' FROM Tag_SubDimension
                UNION SELECT tag_id, '' FROM Game_Tag
                """
            )

    def apply_change_event(self, event: ChangeEvent, library: GameLibrary) -> None:
        """根据单条变更事件修改数据库，失败时回滚整个事务。"""
        handlers = {
            EntityType.GAME_INFO: self._apply_game_event,
            EntityType.GAME_GENRE: self._apply_genre_event,
            EntityType.GAME_TAG: self._apply_tag_event,
            EntityType.EVALUATION_DIMENSION: self._apply_dimension_event,
        }
        handler = handlers.get(event.entity_type)
        if handler is None:
            raise ValueError(f"不支持的实体类型: {event.entity_type}")

        with self._connection:
            handler(event, library)

    def apply_dimension_changes(self, change: DimensionChangeList) -> None:
        """应用维度评价变更；tier=-1/cluster=-1 表示未评分。DELETE 视为幂等。"""
        if change.change_type is not ChangeType.DELETE:
            ready = change.tier_index == -1 and change.cluster_index == -1
            rated = change.tier_index >= 0 and change.cluster_index >= 0
            if not ready and not rated:
                raise ValueError("tier/cluster 必须同时为 -1 或同时为非负数")

        with self._connection:
            for game_id in change.game_ids:
                if change.change_type is ChangeType.CREATE:
                    self._apply_dimension_create(change, game_id)
                elif change.change_type is ChangeType.UPDATE:
                    self._apply_dimension_update(change, game_id)
                elif change.change_type is ChangeType.DELETE:
                    self._connection.execute(
                        "DELETE FROM Game_Dimension WHERE game_id = ? AND dimension = ?",
                        (game_id, change.dimension_id),
                    )
                else:
                    raise ValueError(f"不支持的变化类型: {change.change_type}")

    def _apply_dimension_create(self, change: DimensionChangeList, game_id: str) -> None:
        comment = change.comment or ""
        row = self._connection.execute(
            "SELECT tier FROM Game_Dimension WHERE game_id = ? AND dimension = ?",
            (game_id, change.dimension_id),
        ).fetchone()
        if row is None:
            self._connection.execute(
                """
                INSERT INTO Game_Dimension
                    (game_id, dimension, tier, cluster, comment)
                VALUES (?, ?, ?, ?, ?)
                """,
                (game_id, change.dimension_id, change.tier_index, change.cluster_index, comment),
            )
            return

        if row["tier"] != -1:
            raise ValueError(f"游戏 {game_id} 在维度 {change.dimension_id} 已有评分")
        self._connection.execute(
            """
            UPDATE Game_Dimension
            SET tier = ?, cluster = ?, comment = ?
            WHERE game_id = ? AND dimension = ?
            """,
            (change.tier_index, change.cluster_index, comment, game_id, change.dimension_id),
        )

    def _apply_dimension_update(self, change: DimensionChangeList, game_id: str) -> None:
        if change.tier_index == -1:
            comment = change.comment or ""
            row = self._connection.execute(
                "SELECT 1 FROM Game_Dimension WHERE game_id = ? AND dimension = ?",
                (game_id, change.dimension_id),
            ).fetchone()
            if row is None:
                self._connection.execute(
                    """
                    INSERT INTO Game_Dimension
                        (game_id, dimension, tier, cluster, comment)
                    VALUES (?, ?, -1, -1, ?)
                    """,
                    (game_id, change.dimension_id, comment),
                )
            else:
                self._connection.execute(
                    """
                    UPDATE Game_Dimension
                    SET tier = -1, cluster = -1, comment = ?
                    WHERE game_id = ? AND dimension = ?
                    """,
                    (comment, game_id, change.dimension_id),
                )
            return

        if change.comment is None:
            cursor = self._connection.execute(
                """
                UPDATE Game_Dimension
                SET tier = ?, cluster = ?
                WHERE game_id = ? AND dimension = ?
                """,
                (change.tier_index, change.cluster_index, game_id, change.dimension_id),
            )
        else:
            cursor = self._connection.execute(
                """
                UPDATE Game_Dimension
                SET tier = ?, cluster = ?, comment = ?
                WHERE game_id = ? AND dimension = ?
                """,
                (change.tier_index, change.cluster_index, change.comment, game_id, change.dimension_id),
            )
        if cursor.rowcount == 0:
            raise ValueError(
                f"游戏 {game_id} 在维度 {change.dimension_id} 上没有可更新的评价"
            )

    def load_genres(self) -> list[GameGenre]:
        """读取全部游戏类型及其描述、主/次评价维度。"""
        descriptions = {
            row["id"]: row["description"]
            for row in self._connection.execute(
                "SELECT id, description FROM Genre ORDER BY rowid"
            )
        }
        main_dimensions: dict[str, list[str]] = {}
        sub_dimensions: dict[str, list[str]] = {}
        genre_ids: dict[str, None] = dict.fromkeys(descriptions)

        for row in self._connection.execute(
            "SELECT genre_id, dimension FROM Genre_MainDimension ORDER BY rowid"
        ):
            genre_ids.setdefault(row["genre_id"], None)
            main_dimensions.setdefault(row["genre_id"], []).append(row["dimension"])
        for row in self._connection.execute(
            "SELECT genre_id, dimension FROM Genre_SubDimension ORDER BY rowid"
        ):
            genre_ids.setdefault(row["genre_id"], None)
            sub_dimensions.setdefault(row["genre_id"], []).append(row["dimension"])
        for row in self._connection.execute("SELECT DISTINCT genre FROM Game"):
            genre_ids.setdefault(row["genre"], None)

        genres: list[GameGenre] = []
        for genre_id in genre_ids:
            genre = GameGenre()
            genre.name = genre_id
            genre.description = descriptions.get(genre_id, "")
            genre.main_dimensions = main_dimensions.get(genre_id, [])
            genre.sub_dimensions = sub_dimensions.get(genre_id, [])
            genres.append(genre)
        return genres

    def load_tags(self) -> list[GameTag]:
        """读取全部游戏标签及其描述、评价维度。"""
        descriptions = {
            row["id"]: row["description"]
            for row in self._connection.execute(
                "SELECT id, description FROM Tag ORDER BY rowid"
            )
        }
        dimensions_by_tag: dict[str, list[str]] = {}
        tag_ids: dict[str, None] = dict.fromkeys(descriptions)

        for row in self._connection.execute(
            "SELECT tag_id, dimension FROM Tag_SubDimension ORDER BY rowid"
        ):
            tag_ids.setdefault(row["tag_id"], None)
            dimensions_by_tag.setdefault(row["tag_id"], []).append(row["dimension"])
        for row in self._connection.execute("SELECT DISTINCT tag_id FROM Game_Tag"):
            tag_ids.setdefault(row["tag_id"], None)

        tags: list[GameTag] = []
        for tag_id in tag_ids:
            tag = GameTag()
            tag.name = tag_id
            tag.description = descriptions.get(tag_id, "")
            tag.dimensions = dimensions_by_tag.get(tag_id, [])
            tags.append(tag)
        return tags

    def load_dimensions(self) -> list[tuple[str, str]]:
        """读取全部评价维度，返回 (id, description)。"""
        rows = self._connection.execute(
            "SELECT id, description FROM Dimension ORDER BY id"
        )
        return [(row["id"], row["description"]) for row in rows]

    def load_dimension_ids(self) -> list[str]:
        """读取数据库中已知的全部评价维度名称。"""
        return [dimension_id for dimension_id, _ in self.load_dimensions()]

    def load_game_dimension_rows(self) -> list[tuple[str, str, int, int, str]]:
        """读取全部维度评价，返回 (game_id, dimension, tier, cluster, comment)。"""
        rows = self._connection.execute(
            """
            SELECT game_id, dimension, tier, cluster, comment
            FROM Game_Dimension
            ORDER BY dimension, tier, cluster, rowid
            """
        )
        return [
            (
                row["game_id"],
                row["dimension"],
                row["tier"],
                row["cluster"],
                row["comment"],
            )
            for row in rows
        ]

    def load_games(self) -> list[GameInfo]:
        """读取全部游戏及其标签、可选维度与总评档位。"""
        tags_by_game: dict[str, list[str]] = {}
        for row in self._connection.execute(
            "SELECT game_id, tag_id FROM Game_Tag ORDER BY rowid"
        ):
            tags_by_game.setdefault(row["game_id"], []).append(row["tag_id"])

        games: list[GameInfo] = []
        rows = self._connection.execute(
            """
            SELECT id, name, genre,
                   selected_dimension1, selected_dimension2, selected_dimension3,
                   selected_dimension4, selected_dimension5,
                   grade, score, comment, last_game_time, game_time
            FROM Game ORDER BY rowid
            """
        )
        for row in rows:
            game = GameInfo()
            game.id = row["id"]
            game.name = row["name"]
            game.genre = row["genre"]
            game.tags = tags_by_game.get(game.id, [])
            game.selected_dimensions = [
                row[f"selected_dimension{index}"]
                for index in range(1, _SELECTED_DIMENSION_COUNT + 1)
                if row[f"selected_dimension{index}"] != ""
            ]
            game.grade = row["grade"]
            game.score = row["score"]
            game.comment = row["comment"]
            last_game_time = row["last_game_time"]
            game.last_game_time = (
                date.fromisoformat(last_game_time) if last_game_time else None
            )
            game.game_time = row["game_time"]
            games.append(game)
        return games

    def _apply_game_event(self, event: ChangeEvent, library: GameLibrary) -> None:
        if event.change_type is ChangeType.DELETE:
            cursor = self._connection.execute(
                "DELETE FROM Game WHERE id = ?", (event.entity_id,)
            )
            if cursor.rowcount == 0:
                raise ValueError(f"游戏 {event.entity_id} 不存在")
            return

        game = library.get_game(event.entity_id)
        if game is None:
            raise ValueError(f"游戏库中不存在游戏 {event.entity_id}")
        self._validate_game(game)

        if event.change_type is ChangeType.CREATE:
            self._connection.execute(
                """
                INSERT INTO Game (
                    id, name, genre,
                    selected_dimension1, selected_dimension2, selected_dimension3,
                    selected_dimension4, selected_dimension5,
                    grade, score, comment, last_game_time, game_time
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                self._game_values(game),
            )
        elif event.change_type is ChangeType.UPDATE:
            cursor = self._connection.execute(
                """
                UPDATE Game
                SET name = ?, genre = ?,
                    selected_dimension1 = ?, selected_dimension2 = ?,
                    selected_dimension3 = ?, selected_dimension4 = ?,
                    selected_dimension5 = ?, grade = ?,
                    score = ?, comment = ?, last_game_time = ?, game_time = ?
                WHERE id = ?
                """,
                (*self._game_values(game)[1:], game.id),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"游戏 {event.entity_id} 不存在")
        else:
            raise ValueError(f"不支持的变化类型: {event.change_type}")

        self._replace_game_tags(game)

    def _apply_genre_event(self, event: ChangeEvent, library: GameLibrary) -> None:
        genre_id = event.entity_id
        if event.change_type is ChangeType.DELETE:
            if not self._genre_exists(genre_id):
                raise ValueError(f"游戏类型 {genre_id} 不存在")
            row = self._connection.execute(
                "SELECT 1 FROM Game WHERE genre = ? LIMIT 1", (genre_id,)
            ).fetchone()
            if row is not None:
                raise ValueError(f"游戏类型 {genre_id} 仍被游戏引用，不能删除")
            self._delete_genre_dimensions(genre_id)
            self._connection.execute("DELETE FROM Genre WHERE id = ?", (genre_id,))
            return

        genre = library.get_game_genre(genre_id)
        if genre is None:
            raise ValueError(f"游戏库中不存在游戏类型 {genre_id}")

        if event.change_type is ChangeType.CREATE:
            if self._genre_exists(genre_id):
                raise ValueError(f"游戏类型 {genre_id} 已存在")
            self._connection.execute(
                "INSERT INTO Genre (id, description) VALUES (?, ?)",
                (genre_id, genre.description),
            )
        elif event.change_type is ChangeType.UPDATE:
            if not self._genre_exists(genre_id):
                raise ValueError(f"游戏类型 {genre_id} 不存在")
            self._connection.execute(
                "UPDATE Genre SET description = ? WHERE id = ?",
                (genre.description, genre_id),
            )
            self._delete_genre_dimensions(genre_id)
        else:
            raise ValueError(f"不支持的变化类型: {event.change_type}")

        self._insert_genre_dimensions(genre)

    def _apply_tag_event(self, event: ChangeEvent, library: GameLibrary) -> None:
        tag_id = event.entity_id
        if event.change_type is ChangeType.DELETE:
            if not self._tag_exists(tag_id):
                raise ValueError(f"游戏标签 {tag_id} 不存在")
            self._connection.execute("DELETE FROM Game_Tag WHERE tag_id = ?", (tag_id,))
            self._connection.execute(
                "DELETE FROM Tag_SubDimension WHERE tag_id = ?", (tag_id,)
            )
            self._connection.execute("DELETE FROM Tag WHERE id = ?", (tag_id,))
            return

        tag = library.get_game_tag(tag_id)
        if tag is None:
            raise ValueError(f"游戏库中不存在游戏标签 {tag_id}")

        if event.change_type is ChangeType.CREATE:
            if self._tag_exists(tag_id):
                raise ValueError(f"游戏标签 {tag_id} 已存在")
            self._connection.execute(
                "INSERT INTO Tag (id, description) VALUES (?, ?)",
                (tag_id, tag.description),
            )
        elif event.change_type is ChangeType.UPDATE:
            if not self._tag_exists(tag_id):
                raise ValueError(f"游戏标签 {tag_id} 不存在")
            self._connection.execute(
                "UPDATE Tag SET description = ? WHERE id = ?",
                (tag.description, tag_id),
            )
            self._connection.execute(
                "DELETE FROM Tag_SubDimension WHERE tag_id = ?", (tag_id,)
            )
        else:
            raise ValueError(f"不支持的变化类型: {event.change_type}")

        self._connection.executemany(
            "INSERT INTO Tag_SubDimension (tag_id, dimension) VALUES (?, ?)",
            [(tag.name, dimension) for dimension in tag.dimensions],
        )

    def _apply_dimension_event(self, event: ChangeEvent, library: GameLibrary) -> None:
        dimension_id = event.entity_id
        if event.change_type is ChangeType.DELETE:
            if not self._dimension_exists(dimension_id):
                raise ValueError(f"评价维度 {dimension_id} 不存在")
            self._connection.execute("DELETE FROM Dimension WHERE id = ?", (dimension_id,))
            self._connection.execute(
                "DELETE FROM Game_Dimension WHERE dimension = ?", (dimension_id,)
            )
            return

        dimension = library.get_dimension(dimension_id)
        if dimension is None:
            raise ValueError(f"游戏库中不存在评价维度 {dimension_id}")

        if event.change_type is ChangeType.CREATE:
            self._connection.execute(
                "INSERT INTO Dimension (id, description) VALUES (?, ?)",
                (dimension_id, dimension.description),
            )
        elif event.change_type is ChangeType.UPDATE:
            if not self._dimension_exists(dimension_id):
                raise ValueError(f"评价维度 {dimension_id} 不存在")
            self._connection.execute(
                "UPDATE Dimension SET description = ? WHERE id = ?",
                (dimension.description, dimension_id),
            )
        else:
            raise ValueError(f"不支持的变化类型: {event.change_type}")

    def _dimension_exists(self, dimension_id: str) -> bool:
        row = self._connection.execute(
            "SELECT 1 FROM Dimension WHERE id = ?", (dimension_id,)
        ).fetchone()
        return row is not None

    def _validate_game(self, game: GameInfo) -> None:
        if len(game.selected_dimensions) > _SELECTED_DIMENSION_COUNT:
            raise ValueError(
                f"游戏 {game.id} 的可选维度不能超过 {_SELECTED_DIMENSION_COUNT} 个"
            )
        if any(dimension == "" for dimension in game.selected_dimensions):
            raise ValueError(f"游戏 {game.id} 的可选维度不能为空字符串")
        if len(set(game.selected_dimensions)) != len(game.selected_dimensions):
            raise ValueError(f"游戏 {game.id} 的可选维度不能重复")

    def _selected_dimension_values(self, game: GameInfo) -> list[str]:
        values = game.selected_dimensions.copy()
        values.extend([""] * (_SELECTED_DIMENSION_COUNT - len(values)))
        return values

    def _game_values(
        self, game: GameInfo
    ) -> tuple[
        str, str, str, str, str, str, str, str, int, float, str, str | None, float
    ]:
        selected = self._selected_dimension_values(game)
        return (
            game.id,
            game.name,
            game.genre,
            selected[0],
            selected[1],
            selected[2],
            selected[3],
            selected[4],
            game.grade,
            game.score,
            game.comment,
            game.last_game_time.isoformat()
            if game.last_game_time is not None
            else None,
            game.game_time,
        )

    def _replace_game_tags(self, game: GameInfo) -> None:
        self._connection.execute("DELETE FROM Game_Tag WHERE game_id = ?", (game.id,))
        self._connection.executemany(
            "INSERT INTO Game_Tag (game_id, tag_id) VALUES (?, ?)",
            [(game.id, tag_id) for tag_id in game.tags],
        )

    def _insert_genre_dimensions(self, genre: GameGenre) -> None:
        self._connection.executemany(
            "INSERT INTO Genre_MainDimension (genre_id, dimension) VALUES (?, ?)",
            [(genre.name, dimension) for dimension in genre.main_dimensions],
        )
        self._connection.executemany(
            "INSERT INTO Genre_SubDimension (genre_id, dimension) VALUES (?, ?)",
            [(genre.name, dimension) for dimension in genre.sub_dimensions],
        )

    def _delete_genre_dimensions(self, genre_id: str) -> None:
        self._connection.execute(
            "DELETE FROM Genre_MainDimension WHERE genre_id = ?", (genre_id,)
        )
        self._connection.execute(
            "DELETE FROM Genre_SubDimension WHERE genre_id = ?", (genre_id,)
        )

    def _genre_exists(self, genre_id: str) -> bool:
        row = self._connection.execute(
            """
            SELECT 1 FROM Genre WHERE id = ?
            UNION ALL
            SELECT 1 FROM Genre_MainDimension WHERE genre_id = ?
            UNION ALL
            SELECT 1 FROM Genre_SubDimension WHERE genre_id = ?
            UNION ALL
            SELECT 1 FROM Game WHERE genre = ?
            LIMIT 1
            """,
            (genre_id, genre_id, genre_id, genre_id),
        ).fetchone()
        return row is not None

    def _tag_exists(self, tag_id: str) -> bool:
        row = self._connection.execute(
            """
            SELECT 1 FROM Tag WHERE id = ?
            UNION ALL
            SELECT 1 FROM Tag_SubDimension WHERE tag_id = ?
            UNION ALL
            SELECT 1 FROM Game_Tag WHERE tag_id = ?
            LIMIT 1
            """,
            (tag_id, tag_id, tag_id),
        ).fetchone()
        return row is not None
