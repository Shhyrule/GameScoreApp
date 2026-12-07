import copy
import core.models.config as config
from core.library.library_change import DimensionChangeList, ChangeType

class EvaluationDimension:
    """定义游戏的评价维度"""
    def __init__(self):
        self.name = ""
        self.description = ""
        self.tier_clusters: list[list[list[str]]] = [[[]] for _ in range(config.TIER_NUM)] #维度内的分档和分簇内的所有游戏id
        self.ready_games:list[str] = []
        self.comments: dict[str, str] = {}

    def __copy__(self):
        new_one = EvaluationDimension()
        new_one.name = self.name
        new_one.description = self.description
        new_one.tier_clusters = [
            [cluster.copy() for cluster in tier] for tier in self.tier_clusters
        ]
        new_one.ready_games = self.ready_games.copy()
        new_one.comments = self.comments.copy()
        return new_one

    def copy(self):
        return copy.copy(self)

    def to_lines(self) -> list[str]:
        ans = []
        for tier_index in range(config.TIER_NUM):
            ans.append(config.TIER_BOUNDS[tier_index].name)
            clusters = self.tier_clusters[tier_index]
            for j, cluster in enumerate(clusters):
                ans.append(f"{config.TIER_BOUNDS[tier_index].name}{j + 1} {cluster}")  
        if self.ready_games:
            ans.append(f"待选 {self.ready_games}")
        return ans

    def _find_location(self, game_id: str) -> tuple[int, int] | None:
        for tier_index, tier in enumerate(self.tier_clusters):
            for cluster_index, cluster in enumerate(tier):
                if game_id in cluster:
                    return tier_index, cluster_index
        return None

    def get_cluster_num(self, tier_index: int) -> int | None:
        """获取分档内簇的数量"""
        if not 0 <= tier_index < config.TIER_NUM:
            return None
        return len(self.tier_clusters[tier_index])

    def get_score(self, tier_index: int, cluster_index: int) -> float | None:
        """获取分档内簇的赋分"""
        cluster_num = self.get_cluster_num(tier_index)
        if cluster_num is None:
            return None
        cluster_num = max(cluster_num, 3)
        min_score = config.get_min_score(tier_index)
        max_score = config.get_max_score(tier_index)
        if min_score is None or max_score is None:
            return None

        #第一档的区间左右闭合
        if tier_index == 0:
            cluster_num -= 1
        #次档的区间左开右闭
        else:
            cluster_index += 1
        return max_score - (max_score - min_score) / cluster_num * cluster_index
        

    def insert_game(self, game_id: str, tier_index: int, cluster_index: int, comment: str = "") -> DimensionChangeList|None:
        """将游戏插入目标簇，如果插入失败返回None"""
        cluster_num = self.get_cluster_num(tier_index)
        if cluster_num is None or not 0 <= cluster_index < cluster_num:
            return None
        self.tier_clusters[tier_index][cluster_index].append(game_id)
        if game_id in self.ready_games:
            self.ready_games.remove(game_id)
        self.comments[game_id] = comment
        return DimensionChangeList(
            self.name, tier_index, cluster_index, [game_id], ChangeType.CREATE, comment
        )

    def insert_and_create_worst_cluster(self, game_id: str, tier_index: int, comment: str = "") -> DimensionChangeList|None:
        """在指定挡位创建一个新的最差簇并插入游戏"""
        if not 0 <= tier_index < config.TIER_NUM:
            return None
        self.tier_clusters[tier_index].append([game_id])
        if game_id in self.ready_games:
            self.ready_games.remove(game_id)
        self.comments[game_id] = comment
        cluster_num = self.get_cluster_num(tier_index) or 0
        return DimensionChangeList(
            self.name, 
            tier_index, 
            cluster_num - 1,
            [game_id],
            ChangeType.CREATE,
            comment
        )

    def insert_and_shift_clusters(self, game_id: str, tier_index: int, cluster_index: int, comment: str = "") -> list[DimensionChangeList]|None:
        """将指定簇及之后的游戏降低一簇并把新游戏插入原簇"""
        cluster_num = self.get_cluster_num(tier_index)
        if cluster_num is None or not 0 <= cluster_index < cluster_num:
            return None
        ans = []
        for index, cluster in enumerate(self.tier_clusters[tier_index]):
            if index < cluster_index:
                continue
            update_changes = DimensionChangeList(
                self.name, 
                tier_index,
                index + 1,
                cluster.copy(),
                ChangeType.UPDATE
            )
            ans.append(update_changes)
        self.tier_clusters[tier_index].insert(cluster_index, [game_id])
        if game_id in self.ready_games:
            self.ready_games.remove(game_id)
        self.comments[game_id] = comment
        ans.append(DimensionChangeList(
            self.name, tier_index, cluster_index, [game_id], ChangeType.CREATE, comment
        ))
        return ans

    def remove_game(self, game_id: str) -> None|list[DimensionChangeList]:
        """移除指定游戏；找不到返回 None。簇变空且该档还有其它簇时删除该簇并前移后续簇。"""
        for tier_index in range(len(self.tier_clusters)):
            tier = self.tier_clusters[tier_index]
            for cluster_index in range(len(tier)):
                cluster = tier[cluster_index]
                if game_id not in cluster:
                    continue

                ans: list[DimensionChangeList] = []
                # 1. 从簇中移除该游戏
                cluster.remove(game_id)
                if game_id in self.ready_games:
                    self.ready_games.remove(game_id)
                self.comments.pop(game_id, None)
                ans.append(DimensionChangeList(
                    self.name,
                    tier_index,
                    cluster_index,
                    [game_id],
                    ChangeType.DELETE,
                ))
                # 2. 簇被清空且该档还有其它簇：删除该簇，后续簇整体前移
                if not cluster and len(tier) > 1:
                    tier.pop(cluster_index)
                    for idx in range(cluster_index, len(tier)):
                        ans.append(DimensionChangeList(
                            self.name,
                            tier_index,
                            idx,
                            tier[idx].copy(),
                            ChangeType.UPDATE,
                        ))
                return ans
        if game_id in self.ready_games:
            self.ready_games.remove(game_id)
            self.comments.pop(game_id, None)
            return [DimensionChangeList(
                self.name, -1, -1, [game_id], ChangeType.DELETE
            )]
        return None

    def move_game_to_cluster(self, game_id: str, new_cluster_index: int) -> None|list[DimensionChangeList]:
        """将游戏移植同档内某簇"""
        for tier_index, tier in enumerate(self.tier_clusters):
            for cluster_index, cluster in enumerate(tier):
                if not game_id in cluster:
                    continue

                cluster_num = self.get_cluster_num(tier_index)
                if cluster_num is None or cluster_index == new_cluster_index or not 0 <= new_cluster_index < cluster_num:
                    return None

                ans = []
                cluster.remove(game_id)
                tier[new_cluster_index].append(game_id)
                ans.append(DimensionChangeList(self.name, tier_index, new_cluster_index, [game_id], ChangeType.UPDATE))
                if cluster:
                    return ans
                tier.pop(cluster_index)
                for i in range(cluster_index, len(tier)):
                    ans.append(DimensionChangeList(self.name, tier_index, cluster_index, tier[i].copy(), ChangeType.UPDATE))
                return ans
        return None                          
    
    def add_ready_game(self, game_id: str, comment: str = "") -> DimensionChangeList | None:
        """把游戏加入未评分集合；已评分或已在未评分集合时返回 None。"""
        if self._find_location(game_id) is not None or game_id in self.ready_games:
            return None
        self.ready_games.append(game_id)
        if comment or game_id not in self.comments:
            self.comments[game_id] = comment
        return DimensionChangeList(
            self.name, -1, -1, [game_id], ChangeType.CREATE, comment
        )

    def move_game_to_ready(self, game_id: str) -> list[DimensionChangeList] | None:
        """把已评分游戏移入未评分集合，保留备注并返回变化。"""
        location = self._find_location(game_id)
        if location is None:
            if game_id in self.ready_games:
                return []
            return None

        tier_index, cluster_index = location
        tier = self.tier_clusters[tier_index]
        cluster = tier[cluster_index]
        comment = self.comments.get(game_id, "")

        ans: list[DimensionChangeList] = []
        cluster.remove(game_id)
        ans.append(DimensionChangeList(
            self.name, -1, -1, [game_id], ChangeType.UPDATE, comment
        ))
        if not cluster and len(tier) > 1:
            tier.pop(cluster_index)
            for idx in range(cluster_index, len(tier)):
                ans.append(DimensionChangeList(
                    self.name, tier_index, idx, tier[idx].copy(), ChangeType.UPDATE
                ))
        if game_id not in self.ready_games:
            self.ready_games.append(game_id)
        return ans

    def set_comment(self, game_id: str, comment: str) -> DimensionChangeList | None:
        """仅修改游戏在该维度的备注，支持已评分和未评分游戏。"""
        location = self._find_location(game_id)
        if location is None:
            if game_id not in self.ready_games:
                return None
            self.comments[game_id] = comment
            return DimensionChangeList(
                self.name, -1, -1, [game_id], ChangeType.UPDATE, comment
            )
        tier_index, cluster_index = location
        self.comments[game_id] = comment
        return DimensionChangeList(
            self.name, tier_index, cluster_index, [game_id], ChangeType.UPDATE, comment
        )

    def get_game_score(self, game_id: str) -> float | None:
        """获取指定游戏的赋分"""
        for tier_index, tier in enumerate(self.tier_clusters):
            for cluster_index, cluster in enumerate(tier):
                if game_id in cluster:
                    return self.get_score(tier_index, cluster_index)
        return None

    def get_game_evaluation(self, game_id: str) -> tuple[int, int, float | None] | None:
        """返回指定游戏的分档、分簇和赋分；未评分返回 (-1, -1, None)。"""
        location = self._find_location(game_id)
        if location is not None:
            tier_index, cluster_index = location
            return tier_index, cluster_index, self.get_score(tier_index, cluster_index)
        if game_id in self.ready_games:
            return -1, -1, None
        return None
    