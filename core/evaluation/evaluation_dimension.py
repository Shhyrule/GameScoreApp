import core.evaluation.config as config

class EvaluationDimension:
    """定义游戏的评价维度"""
    def __init__(self):
        self.name = ""
        self.tier_clusters: list[list[list[str]]] = [[[]] for _ in range(config.TIER_NUM)] #维度内的分档和分簇内的所有游戏id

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

    def insert_game(self, game_id: str, tier_index: int, cluster_index: int) -> bool:
        """将游戏插入目标簇，如果插入失败返回false"""
        if not 0 <= tier_index < config.TIER_NUM or not 0 <= cluster_index < self.get_cluster_num(tier_index):
            return False
        self.tier_clusters[tier_index][cluster_index].append(game_id)
        return True

    def insert_and_create_worst_cluster(self, game_id: str, tier_index: int) -> bool:
        """在指定挡位创建一个新的最差簇并插入游戏"""
        if not 0 <= tier_index < config.TIER_NUM:
            return False
        self.tier_clusters[tier_index].append([game_id])
        return True

    def insert_and_shift_clusters(self, game_id: str, tier_index: int, cluster_index: int) -> bool:
        """将指定簇及之后的游戏降低一簇并把新游戏插入原簇"""
        if not 0 <= tier_index < config.TIER_NUM or not 0 <= cluster_index < self.get_cluster_num(tier_index):
            return False
        self.tier_clusters[tier_index].insert(cluster_index, [game_id])
        return True

    def remove_game(self, game_id: str):
        """移除指定的游戏"""
        for i in range(len(self.tier_clusters)):
            tier = self.tier_clusters[i]
            for j in range(len(tier)):
                cluster = tier[j]
                if game_id in cluster:
                    cluster.remove(game_id)
                    if j != 0 and len(cluster) == 0:
                        tier.pop(j)
                    return 


    

    