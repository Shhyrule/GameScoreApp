import core.models.config as config
from core.library.library_change import DimensionChangeList, ChangeType

class EvaluationDimension:
    """定义游戏的评价维度"""
    def __init__(self):
        self.name = ""
        self.description = ""
        self.tier_clusters: list[list[list[str]]] = [[[]] for _ in range(config.TIER_NUM)] #维度内的分档和分簇内的所有游戏id
        self.comments: dict[str, str] = {}

    def to_lines(self) -> list[str]:
        ans = []
        for tier_index in range(config.TIER_NUM):
            ans.append(config.TIER_BOUNDS[tier_index].name)
            clusters = self.tier_clusters[tier_index]
            for j, cluster in enumerate(clusters):
                ans.append(f"{config.TIER_BOUNDS[tier_index].name}{j + 1} {cluster}")  
        return ans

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

        #第一档的区间左右闭合
        if tier_index == 0:
            cluster_num -= 1
        #次档的区间左开右闭
        else:
            cluster_index += 1
        return max_score - (max_score - min_score) / cluster_num * cluster_index

    def insert_game(self, game_id: str, tier_index: int, cluster_index: int, comment: str = "") -> DimensionChangeList|None:
        """将游戏插入目标簇，如果插入失败返回None"""
        if not 0 <= tier_index < config.TIER_NUM or not 0 <= cluster_index < self.get_cluster_num(tier_index):
            return None
        self.tier_clusters[tier_index][cluster_index].append(game_id)
        self.comments[game_id] = comment
        return DimensionChangeList(
            self.name, tier_index, cluster_index, [game_id], ChangeType.CREATE, comment
        )

    def insert_and_create_worst_cluster(self, game_id: str, tier_index: int, comment: str = "") -> DimensionChangeList|None:
        """在指定挡位创建一个新的最差簇并插入游戏"""
        if not 0 <= tier_index < config.TIER_NUM:
            return None
        self.tier_clusters[tier_index].append([game_id])
        self.comments[game_id] = comment
        return DimensionChangeList(
            self.name, 
            tier_index, 
            self.get_cluster_num(tier_index) - 1,
            [game_id],
            ChangeType.CREATE,
            comment
        )

    def insert_and_shift_clusters(self, game_id: str, tier_index: int, cluster_index: int, comment: str = "") -> list[DimensionChangeList]|None:
        """将指定簇及之后的游戏降低一簇并把新游戏插入原簇"""
        if not 0 <= tier_index < config.TIER_NUM or not 0 <= cluster_index < self.get_cluster_num(tier_index):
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
        self.comments[game_id] = comment
        ans.append(DimensionChangeList(
            self.name, tier_index, cluster_index, [game_id], ChangeType.CREATE, comment
        ))
        return ans

    def remove_game(self, game_id: str) -> None|list[DimensionChangeList]:
        """移除指定的游戏，找不到游戏时返回None；找到游戏且导致整个簇被清空时返回True，否则返回False。注意移动游戏到某簇用move_game_to_cluster方法"""
        for tier_index in range(len(self.tier_clusters)):
            tier = self.tier_clusters[tier_index]
            for cluster_index in range(len(tier)):
                cluster = tier[cluster_index]
                if game_id not in cluster:
                    continue

                ans: list[DimensionChangeList] = []
                # 1. 从簇中移除该游戏
                cluster.remove(game_id)
                self.comments.pop(game_id, None)
                ans.append(DimensionChangeList(
                    self.name,
                    tier_index,
                    cluster_index,
                    [game_id],
                    ChangeType.DELETE,
                ))
                # 2. 簇被清空且不是首簇：删除该簇，后续簇整体前移
                if not cluster and cluster_index != 0:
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
        return None

    def move_game_to_cluster(self, game_id: str, new_cluster_index: int) -> None|list[DimensionChangeList]:
        """将游戏移植同档内某簇"""
        for tier_index, tier in enumerate(self.tier_clusters):
            for cluster_index, cluster in enumerate(tier):
                if not game_id in cluster:
                    continue

                if cluster_index == new_cluster_index or not 0 <= new_cluster_index < self.get_cluster_num(tier_index):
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
    
    def get_game_score(self, game_id: str) -> float | None:
        """获取指定游戏的赋分"""
        for tier_index, tier in enumerate(self.tier_clusters):
            for cluster_index, cluster in enumerate(tier):
                if game_id in cluster:
                    return self.get_score(tier_index, cluster_index)
        return None

    def get_game_evaluation(self, game_id: str) -> tuple[int, int, float] | None:
        """返回指定游戏的分档、分簇和赋分"""
        for tier_index, tier in enumerate(self.tier_clusters):
            for cluster_index, cluster in enumerate(tier):
                if game_id in cluster:
                    return tier_index, cluster_index, self.get_score(tier_index, cluster_index)
        return None
    