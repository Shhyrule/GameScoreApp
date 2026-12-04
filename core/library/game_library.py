from core.models.game_info import GameInfo
from core.models.evaluation_dimension import EvaluationDimension
from core.models.game_genre import GameGenre, GameTag, merge_genre_with_tag
from core.library.library_change import ChangeType, EntityType, ChangeEvent, DimensionChangeList
import core.models.config as config

class GameLibrary:
    """游戏数据库，用来存放游戏信息及其评价信息"""
    def __init__(self):
        self._games: list[GameInfo] = []
        self._dimensions: dict[str: EvaluationDimension] = {}
        self._game_genres: dict[str: GameGenre] = {}
        self._game_tags: dict[str: GameTag] = {}

    #region about GameInfo
    def get_game(self, game_id: str) -> GameInfo | None:
        """获取对应游戏数据的副本"""
        for game in self._games:
            if game.name == game_id:
                return game.copy()
        return None

    def add_game(self, new_game: GameInfo) -> ChangeEvent:
        """在游戏库中添加游戏"""
        self._games.append(new_game.copy())
        return ChangeEvent(new_game.name, ChangeType.CREATE, EntityType.GAME_INFO)

    def remove_game(self, game_id: str) -> tuple[ChangeEvent, list[DimensionChangeList]]|None:
        """从游戏库中移除游戏"""
        for game in self._games:
            if game.name  == game_id:
                self._games.remove(game)
                dimension_changes = []
                for _, dimension in self._dimensions.items():
                    changes = dimension.remove_game(game.name)
                    if not changes is None:
                        dimension_changes += changes
                return ChangeEvent(game_id, ChangeType.DELETE, EntityType.GAME_INFO), dimension_changes
        return None

    def get_game_main_dimensions(self, game: GameInfo) -> list[str]|None:
        """获取游戏的所有主评价维度"""
        game_genre: GameGenre = self._game_genres.get(game.genre)
        if game_genre is None:
            return None
        return game_genre.main_dimensions.copy()

    def get_game_sub_dimensions(self, game: GameInfo) -> list[str]|None:
        """获取游戏的所有可选评价维度"""
        game_genre = self._game_genres.get(game.genre)
        if game_genre is None:
            return None
        game_genre = game_genre.copy()
        
        for tag_id in game.tags:
            tag = self._game_tags.get(tag_id)
            if not tag is None:
                game_genre = merge_genre_with_tag(game_genre, tag)
        
        return game_genre.sub_dimensions.copy()

    def get_game_dimensions(self, game: GameInfo) -> list[str] | None:
        """获取游戏的所有评价维度"""
        game_genre = self._game_genres.get(game.genre)
        if game_genre is None:
            return None
        game_genre = game_genre.copy()

        for tag_id in game.tags:
            tag = self._game_tags.get(tag_id)
            if not tag is None:
                game_genre = merge_genre_with_tag(game_genre, tag)

        return game_genre.main_dimensions + game_genre.sub_dimensions

    def update_game(self, new_game: GameInfo) -> tuple[ChangeEvent, list[DimensionChangeList]]|None:
        """更新游戏的值"""
        for i, game in enumerate(self._games):
            game_id:str = game.name
            if game_id != new_game.name:
                continue
            old_dimensions:list[str] = self.get_game_dimensions(game)
            new_dimensions:list[str] = self.get_game_dimensions(new_game)
            if old_dimensions is None or new_dimensions is None:
                self._games[i] = new_game.copy()
                return ChangeEvent(game_id, ChangeType.UPDATE, EntityType.GAME_INFO), []
            
            dimensions_to_remove: list[str] = [
                dimension 
                for dimension in old_dimensions
                if not dimension in new_dimensions
            ]
            dimension_changes = []
            for dimension_id in dimensions_to_remove:
                dimension:EvaluationDimension = self._dimensions.get(dimension_id)
                if dimension is None:
                    continue
                change = dimension.remove_game(game_id)
                if not change is None:
                    dimension_changes += change

            self._games[i] = new_game.copy()
            change = ChangeEvent(game_id, ChangeType.UPDATE, EntityType.GAME_INFO)
            return change, dimension_changes
        return None

    def get_game_dimensional_evaluation(self, game_id: str, dimension_id: str) -> tuple[int, int, float]|None:
        """获取游戏在某个维度的分评"""
        dimension:EvaluationDimension = self._dimensions.get(dimension_id)
        if dimension is None:
            return None
        return dimension.get_game_evaluation(game_id)

    def get_game_total_review(self, game_id: str) -> tuple[int, float]|None:
        """获取游戏的总评价"""
        for game in self._games:
            if game.name != game_id:
                continue
            main_dimensions:list[str] = self.get_game_main_dimensions(game)
            if main_dimensions is None:
                return None
            sub_dimensions:list[str] = game.selected_dimensions
            if len(sub_dimensions) != config.SUB_DIMENSION_NUM:
                return None

            total_score:float = 0.0
            worst_tier_num:int = 0
            dimension_num:int = len(main_dimensions) + len(sub_dimensions)
            for dimension_id in main_dimensions:
                tier_index, _, score = self.get_game_dimensional_evaluation(game_id, dimension_id)
                if score is None:
                    return None
                if tier_index == config.TIER_NUM - 1:
                    worst_tier_num += 1
                total_score += score / dimension_num / 2
            for dimension_id in sub_dimensions:
                evaluation = self.get_game_dimensional_evaluation(game_id, dimension_id)
                if evaluation is None:
                    return None
                tier_index, _, score = evaluation
                if score is None:
                    return None
                if tier_index == config.TIER_NUM - 1:
                    worst_tier_num += 1
                total_score += score / dimension_num / 2
            original_grade = config.score_to_grade(total_score)
            
            return min(config.TIER_NUM - 1, original_grade + worst_tier_num), total_score
        return None
    #endregion

    #region about dimension
    def get_dimension(self, dimension_id: str) -> EvaluationDimension:
        """安全地获取游戏评价维度"""
        return self._dimensions.get(dimension_id) 

    def create_dimension(self, dimension_id: str) -> ChangeEvent:
        """在游戏库中创建新的评价维度，请确保没有存在重复维度"""
        new_dimension = EvaluationDimension()
        new_dimension.name = dimension_id
        self._dimensions[dimension_id] = new_dimension
        return ChangeEvent(dimension_id, ChangeType.CREATE, EntityType.EVALUATION_DIMENSION)
    #endregion

    #region about genre
    def get_game_genre(self, genre_id: str) -> GameGenre | None:
        """返回游戏类型数据的副本"""
        ans = self._game_genres.get(genre_id)
        return ans.copy() if not ans is None else None

    def add_game_genre(self, game_genre: GameGenre) -> ChangeEvent:
        """在游戏库中插入游戏类型，请确保游戏库中没有重复标签，否则会覆盖"""
        self._game_genres[game_genre.name] = game_genre.copy()
        return ChangeEvent(game_genre.name, ChangeType.CREATE, EntityType.GAME_GENRE)

    def update_game_genre(self, game_genre: GameGenre) -> ChangeEvent | None:
        """更新游戏类型"""
        if game_genre.name not in self._game_genres:
            return None
        self._game_genres[game_genre.name] = game_genre.copy()
        return ChangeEvent(game_genre.name, ChangeType.UPDATE, EntityType.GAME_GENRE)

    #endregion

    #region about tag
    def get_game_tag(self, tag_id: str) -> GameTag | None:
        """获取游戏标签的副本"""
        tag = self._game_tags.get(tag_id)
        return tag.copy() if tag is not None else None

    def add_game_tag(self, tag: GameTag) -> ChangeEvent:
        """在游戏库中添加标签,请确保不存在重复标签"""
        self._game_tags[tag.name] = tag.copy()
        return ChangeEvent(tag.name, ChangeType.CREATE, EntityType.GAME_TAG)

    def update_game_tag(self, tag: GameTag) -> ChangeEvent | None:
        """更新游戏标签"""
        if tag.name not in self._game_tags:
            return None
        self._game_tags[tag.name] = tag.copy()
        return ChangeEvent(tag.name, ChangeType.UPDATE, EntityType.GAME_TAG)

    #endregion
