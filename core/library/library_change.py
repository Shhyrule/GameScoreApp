from enum import Enum
from dataclasses import dataclass

class ChangeType(Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"

class EntityType(Enum):
    GAME_INFO = "game_info"
    GAME_GENRE = "game_genre"
    GAME_TAG = "game_tag"
    EVALUATION_DIMENSION = "evaluation_dimension"

@dataclass
class ChangeEvent:
    """数据管理类向数据库类传递的单条修改事件"""
    entity_id: str
    change_type: ChangeType
    entity_type: EntityType

    def __str__(self):
        return f"(ChangeEvent)Trying to {self.change_type.value} {self.entity_type.value} {self.entity_id}"

@dataclass
class DimensionChangeList:
    """表示将游戏id列表中的所有游戏在该维度的评价都修改为指定的挡位和簇"""
    dimension_id: str
    tier_index: int
    cluster_index: int
    game_ids: list[str]
    change_type: ChangeType
    comment: str | None = None

    def __str__(self):
        return f"(DimensionChangeList)Trying to {self.change_type.value} {self.game_ids} at ({self.tier_index}, {self.cluster_index}) of {self.dimension_id}"
