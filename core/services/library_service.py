from core.library.game_library import GameLibrary
from core.library.library_change import ChangeEvent, DimensionChangeList
from core.models.game_info import GameInfo
from core.models.evaluation_dimension import EvaluationDimension
from core.models.game_genre import GameGenre, GameTag
from core.db.database import GameRepo
from core.error.error import RecoverableError

class LibraryService:
    """用于封装游戏库和数据库的组合逻辑"""
    def __init__(self, library: GameLibrary, repo: GameRepo):
        self._library = library
        self._repo = repo

    def apply_dimension_changes(self, dc_list: list[DimensionChangeList]) -> None:
        for dc in dc_list:
            self._repo.apply_dimension_changes(dc)

    def _apply_changes_to_repo(self, event: ChangeEvent, dc_list: list[DimensionChangeList]) -> None:
        self._repo.apply_change_event(event, self._library)
        for dc in dc_list:
            self._repo.apply_dimension_changes(dc)

    def _get_game_dimension_ids(self, game: GameInfo) -> list[str]:
        dimension_ids = self._library.get_game_dimensions(game)
        if dimension_ids is None:
            return []
        seen: set[str] = set()
        result: list[str] = []
        for dimension_id in dimension_ids:
            if dimension_id in seen:
                continue
            seen.add(dimension_id)
            result.append(dimension_id)
        return result

    def _ensure_dimension(self, dimension_id: str) -> EvaluationDimension | None:
        dimension = self._library.get_dimension(dimension_id)
        if dimension is not None:
            return dimension
        change = self._library.create_dimension(dimension_id)
        self._repo.apply_change_event(change, self._library)
        return self._library.get_dimension(dimension_id)

    def _add_game_to_ready(self, game_id: str, dimension_id: str) -> None:
        dimension = self._ensure_dimension(dimension_id)
        if dimension is None:
            raise RecoverableError(
                f"(LibraryService._add_game_to_ready)无法创建评价维度{dimension_id}"
            )
        change = dimension.add_ready_game(game_id)
        if change is not None:
            self._repo.apply_dimension_changes(change)

    #region game
    def get_all_games(self) -> list[GameInfo]:
        """拷贝所有游戏信息"""
        return [game.copy() for game in self._library._games]

    def get_game(self, game_id: str) -> GameInfo | None:
        """获取对应游戏的副本，当且仅当游戏不存在时返回None"""
        return self._library.get_game(game_id)

    def get_game_dimensions(self, game: GameInfo) -> list[str] | None:
        """获取游戏的所有评价维度"""
        return self._library.get_game_dimensions(game)

    def get_game_main_dimensions(self, game: GameInfo) -> list[str] | None:
        """获取游戏的主要评价维度"""
        return self._library.get_game_main_dimensions(game)

    def get_game_sub_dimensions(self, game: GameInfo) -> list[str] | None:
        """获取游戏的可选评价维度"""
        return self._library.get_game_sub_dimensions(game)

    def add_game(self, game: GameInfo) -> None:
        """添加游戏到游戏库，同步修改数据库"""
        if self._library.get_game(game.id) is not None:
            raise RecoverableError(f"(LibraryService.add_game)试图插入重复元素{game.id}")
        change:ChangeEvent = self._library.add_game(game)
        self._repo.apply_change_event(change, self._library)
        added_game = self._library.get_game(game.id)
        if added_game is not None:
            for dimension_id in self._get_game_dimension_ids(added_game):
                self._add_game_to_ready(game.id, dimension_id)

    def remove_game(self, game_id: str) -> None:
        """从游戏库中删除游戏，同步修改数据库"""
        changes = self._library.remove_game(game_id)
        if changes is None:
            raise RecoverableError(f"(LibraryService.remove_game)要删除的游戏{game_id}不存在")
        change, dc_list = changes
        self._apply_changes_to_repo(change, dc_list)   

    def update_game(self, game: GameInfo) -> None:
        """更新游戏库中的游戏，同步修改数据库。会自动更新游戏的总评"""    
        changes = self._library.update_game(game)
        if changes is None:
            raise RecoverableError(f"(LibraryService.update_game)要更新的游戏{game.id}不存在")
        change, dc_list = changes
        self._apply_changes_to_repo(change, dc_list)
        updated_game = self._library.get_game(game.id)
        if updated_game is not None:
            for dimension_id in self._get_game_dimension_ids(updated_game):
                self._add_game_to_ready(game.id, dimension_id)

    #endregion

    #region dimensions
    def get_all_dimension_ids(self) -> list[str]:
        """获取所有评价维度的id"""
        return list(self._library._dimensions.keys())

    def get_dimension(self, dimension_id: str) -> EvaluationDimension | None:
        return self._library.get_dimension(dimension_id)

    def set_dimension_comment(self, dimension_id: str, game_id: str, comment: str) -> None:
        """仅修改游戏在某个维度上的备注，支持未评分游戏。"""
        dimension = self._library.get_dimension(dimension_id)
        if dimension is None:
            raise RecoverableError(
                f"(LibraryService.set_dimension_comment)找不到游戏评价维度{dimension_id}"
            )
        change = dimension.set_comment(game_id, comment)
        if change is None:
            raise RecoverableError(
                f"(LibraryService.set_dimension_comment)游戏{game_id}不在维度{dimension_id}中"
            )
        self._repo.apply_dimension_changes(change)

    def insert_game_comment(self, dimension_id:str , game_id: str, tier_index: int, cluster_index: int, comment: str) -> None:
        """将游戏评价为某个维度"""
        dimension = self._library._dimensions.get(dimension_id)
        if dimension is None:
            raise RecoverableError(f"(LibraryService.insert_game_comment)找不到游戏评价维度{dimension_id}")
        changes = dimension.insert_game(game_id, tier_index, cluster_index, comment)
        if changes is None:
            raise RecoverableError(f"(LibraryService.insert_game_comment)({tier_index, cluster_index})不存在")
        self._repo.apply_dimension_changes(changes)

    def insert_game_comment_with_shift(self, dimension_id:str , game_id: str, tier_index: int, cluster_index: int, comment: str) -> None:
        """插入游戏并推下其它游戏"""
        dimension = self._library._dimensions.get(dimension_id)
        if dimension is None:
            raise RecoverableError(f"(LibraryService.insert_game_comment_with_shift)找不到游戏评价维度{dimension_id}")
        changes = dimension.insert_and_shift_clusters(game_id, tier_index, cluster_index, comment)
        if changes is None:
            raise RecoverableError(f"(LibraryService.insert_game_comment_with_shift)({tier_index}, {cluster_index})不存在")
        for change in changes:
            self._repo.apply_dimension_changes(change)

    def push_back_game_comment(self, dimension_id: str, game_id: str, tier_index: int, comment: str) -> None:
        """插入游戏到维度某挡位的底部并新建簇"""
        dimension = self._library._dimensions.get(dimension_id)
        if dimension is None:
            raise RecoverableError(f"(LibraryService.push_back_game_comment)找不到游戏评价维度{dimension_id}")
        change = dimension.insert_and_create_worst_cluster(game_id, tier_index, comment)
        if change is None:
            raise RecoverableError(f"(LibraryService.push_back_game_comment)不存在挡位{tier_index}")
        self._repo.apply_dimension_changes(change)

    def build_dimension(self, dimension_id: str) -> None:
        """新建一个空的评价维度"""
        if dimension_id in self._library._dimensions.keys():
            raise RecoverableError(f"(LibraryService.build_dimension)试图创建重复的评价维度{dimension_id}")
        change = self._library.create_dimension(dimension_id)
        self._repo.apply_change_event(change, self._library)
        
    #endregion

    #region genre

    def get_all_game_genre_ids(self) -> list[str]:
        return list(self._library._game_genres.keys())

    def get_game_genre(self, genre_id: str) -> None | GameGenre:
        return self._library.get_game_genre(genre_id)

    def add_game_genre(self, new_genre: GameGenre) -> None:
        """添加游戏类型"""
        if any(dimension_id for dimension_id in new_genre.main_dimensions if dimension_id in new_genre.sub_dimensions):
            raise RecoverableError(f"(LibraryService.add_game_genre){new_genre.name}必选评价维度和可选评价维度有冲突")
        if not self._library.get_game_genre(new_genre.name) is None:
            raise RecoverableError(f"(LibraryService.add_game_genre)试图插入重复元素{new_genre.name}")
        change = self._library.add_game_genre(new_genre)
        self._repo.apply_change_event(change, self._library)
        for dimension_id in new_genre.main_dimensions + new_genre.sub_dimensions:
            if self._library.get_dimension(dimension_id) is None:
                change = self._library.create_dimension(dimension_id)
                self._repo.apply_change_event(change, self._library)

    def update_game_genre(self, new_genre: GameGenre) -> None:
        """更新游戏类型。不安全：暂未正确处理修改游戏类型数据时游戏的依赖变化""" 
        change = self._library.update_game_genre(new_genre)
        if change is None:
            raise RecoverableError(f"(LibraryService.update_game_genre){new_genre.name}不存在")
        self._repo.apply_change_event(change, self._library)

    def remove_game_genre(self, genre_id: str) -> None:
        """尝试删除游戏类型"""
        if self._library.get_game_genre(genre_id) is None:
            raise RecoverableError(f"(LibraryService.remove_game_genre){genre_id}不存在")
        change = self._library.remove_game_genre(genre_id)
        if change is None:
            raise RecoverableError(f"(LibraryService.remove_game_genre)无法安全地删除{genre_id}")
        self._repo.apply_change_event(change, self._library)

    #endregion
    
    #region tag
    def get_all_game_tag_ids(self) -> list[str]:
        return list(self._library._game_tags.keys())

    def get_game_tag(self, tag_id: str) -> GameTag | None:
        return self._library.get_game_tag(tag_id)

    def add_game_tag(self, new_tag: GameTag) -> None:
        """添加游戏标签"""
        if not self._library.get_game_tag(new_tag.name) is None:
            raise RecoverableError(f"(LibraryService.add_game_tag)试图插入重复元素{new_tag.name}")
        change = self._library.add_game_tag(new_tag)
        self._repo.apply_change_event(change, self._library)

    def update_game_tag(self, tag: GameTag) -> None:
        """更新游戏标签。不安全：暂未正确处理游戏标签变化时游戏的变化"""
        change = self._library.update_game_tag(tag)
        if change is None:
            raise RecoverableError(f"(LibraryService.update_game_tag)找不到{tag.name}")
        self._repo.apply_change_event(change, self._library)

    def remove_game_tag(self, tag_id: str) -> None:
        """删除游戏标签"""
        if self._library.get_game_tag(tag_id) is None:
            raise RecoverableError(f"(LibraryService.remove_game_tag){tag_id}不存在")
        change = self._library.remove_game_tag(tag_id)
        if change is None:
            raise RecoverableError(f"(LibraryService.remove_game_tag)无法安全地删除{tag_id}")
        self._repo.apply_change_event(change, self._library)

    #endregion