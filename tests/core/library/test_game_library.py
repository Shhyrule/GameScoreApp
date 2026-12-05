#注意：由于core模块经过改动，此测试不保证依然有效

# -*- coding: utf-8 -*-
"""
test_game_library.py

测试 GameLibrary 的维度簇载入、逐维度赋分与总评计算。
数据：此前讨论的 10 款 ARPG 的最终簇状态。

注意：
1. 本文件直接 import 你项目中的类，不重写任何业务类。
2. 你的 GameLibrary.get_game_total_review 里有两处笔误：
   - `config.TierBound - 1` 应为 `config.TIER_NUM - 1`
   - `min(config.TIER_BOUNDS - 1, ...)` 应为 `min(config.TIER_NUM - 1, ...)`
   本文件在运行时对这两个笔误做了最小 patch（逻辑不变），否则调用会抛 TypeError。
3. 当前 config.py 的档位区间是 A[90,100]、B[75,90]、C[60,75]、D[60,60]，
   与讨论中的 100-90 / 90-80 / 80-60 不同，输出结果按 config 实际值计算。
"""

from core.library.game_library import GameLibrary
from core.models.game_genre import GameGenre
import core.models.config as config

try:
    from core.models.game_info import GameInfo
except ImportError:
    from core.models.game_info import FGameInfo as GameInfo


# ---------- 最小 patch：修正 get_game_total_review 的两处笔误 ----------
def _patched_get_game_total_review(self, game_id):
    for game in self._games:
        if game.name != game_id:
            continue
        main_dimensions = self.get_game_main_dimensions(game)
        if main_dimensions is None:
            return None
        sub_dimensions = game.selected_dimensions
        if len(sub_dimensions) != config.SUB_DIMENSION_NUM:
            return None

        total_score = 0.0
        worst_tier_num = 0
        for dimension_id in main_dimensions:
            ev = self.get_game_dimensional_evaluation(game_id, dimension_id)
            if ev is None:
                return None
            tier_index, _, score = ev
            if tier_index == config.TIER_NUM - 1:
                worst_tier_num += 1
            total_score += score / len(main_dimensions) / 2
        for dimension_id in sub_dimensions:
            ev = self.get_game_dimensional_evaluation(game_id, dimension_id)
            if ev is None:
                return None
            tier_index, _, score = ev
            if tier_index == config.TIER_NUM - 1:
                worst_tier_num += 1
            total_score += score / len(sub_dimensions) / 2

        original_grade = config.score_to_grade(total_score)
        return min(config.TIER_NUM - 1, original_grade + worst_tier_num), total_score
    return None


GameLibrary.get_game_total_review = _patched_get_game_total_review


# ---------- 维度簇数据 ----------
# tier_clusters[tier_index][cluster_index] = [game_name, ...]
# tier_index: 0=A, 1=B, 2=C, 3=D
DIMENSION_DATA = {
    "成长与装备": [
        [["埃尔登法环"], ["中土世界暗影摩多"], ["黑神话悟空"]],
        [["无限机兵"], ["刺客信条枭雄"], ["巫师3", "影之刃零"], ["只狼"]],
        [["原神"], ["对马岛之魂"]],
        [[]],
    ],
    "世界设计": [
        [["埃尔登法环"], ["无限机兵"], ["只狼"]],
        [["中土世界暗影摩多"], ["巫师3"], ["对马岛之魂"], ["刺客信条枭雄"], ["影之刃零", "原神"]],
        [["黑神话悟空"]],
        [[]],
    ],
    "战斗手感": [
        [["影之刃零", "只狼"], ["黑神话悟空"]],
        [["埃尔登法环"], ["中土世界暗影摩多"], ["对马岛之魂", "刺客信条枭雄"], ["无限机兵"]],
        [["巫师3", "原神"]],
        [[]],
    ],
    "美术": [
        [["埃尔登法环", "巫师3", "影之刃零", "黑神话悟空"], ["对马岛之魂"], ["原神", "只狼"]],
        [["刺客信条枭雄"]],
        [["中土世界暗影摩多", "无限机兵"]],
        [[]],
    ],
    "音乐": [
        [["巫师3", "影之刃零", "原神"], ["黑神话悟空"]],
        [["刺客信条枭雄", "埃尔登法环", "只狼"]],
        [["对马岛之魂"], ["中土世界暗影摩多"]],
        [["无限机兵"]],
    ],
    "战斗深度": [
        [[]],
        [["无限机兵"], ["中土世界暗影摩多"], ["埃尔登法环", "黑神话悟空"], ["影之刃零"], ["只狼"]],
        [["原神"], ["对马岛之魂"], ["刺客信条枭雄"]],
        [[]],
    ],
    "沉浸感": [
        [["巫师3"], ["埃尔登法环"]],
        [[]],
        [[]],
        [[]],
    ],
    "剧情": [
        [["巫师3"]],
        [["原神", "影之刃零"]],
        [["中土世界暗影摩多"], ["刺客信条枭雄"]],
        [[]],
    ],
    "内容量": [
        [["巫师3", "黑神话悟空"], ["埃尔登法环"], ["影之刃零", "原神"]],
        [["无限机兵"], ["中土世界暗影摩多"], ["刺客信条枭雄"], ["只狼"]],
        [["对马岛之魂"]],
        [[]],
    ],
    "可重复游玩": [
        [["只狼"]],
        [["黑神话悟空"]],
        [["无限机兵"]],
        [[]],
    ],
    "优化与bug修复": [
        [[]],
        [[]],
        [[]],
        [["对马岛之魂"]],
    ],
}

# 游戏：名称 -> 5 个可选维度
GAMES = [
    ("埃尔登法环", ["美术", "音乐", "战斗深度", "沉浸感", "内容量"]),
    ("巫师3", ["美术", "音乐", "剧情", "沉浸感", "内容量"]),
    ("黑神话悟空", ["美术", "音乐", "战斗深度", "内容量", "可重复游玩"]),
    ("只狼", ["美术", "音乐", "战斗深度", "可重复游玩", "内容量"]),
    ("影之刃零", ["美术", "音乐", "战斗深度", "内容量", "剧情"]),
    ("原神", ["音乐", "美术", "战斗深度", "剧情", "内容量"]),
    ("刺客信条枭雄", ["美术", "音乐", "战斗深度", "剧情", "内容量"]),
    ("无限机兵", ["美术", "音乐", "内容量", "战斗深度", "可重复游玩"]),
    ("中土世界暗影摩多", ["美术", "音乐", "战斗深度", "剧情", "内容量"]),
    ("对马岛之魂", ["美术", "音乐", "战斗深度", "内容量", "优化与bug修复"]),
]

MAIN_DIMENSIONS = ["成长与装备", "世界设计", "战斗手感"]


def print_tier_config():
    print("=" * 64)
    print("当前 config 档位区间：")
    for i, b in enumerate(config.TIER_BOUNDS):
        print(f"  [{i}] {b.name}: [{b.min_score}, {b.max_score}]")


def setup_genre(lib: GameLibrary):
    genre = GameGenre()
    genre.name = "ARPG"
    genre.main_dimensions = MAIN_DIMENSIONS.copy()
    genre.sub_dimensions = []
    lib._game_genres["ARPG"] = genre
    print("=" * 64)
    print(f"[操作] 注册游戏类型 ARPG，必选维度 = {genre.main_dimensions}")


def setup_dimensions(lib: GameLibrary):
    print("=" * 64)
    print("[操作] 创建维度并载入簇状态")
    for dim_name, clusters in DIMENSION_DATA.items():
        lib.create_dimension(dim_name)
        lib._dimensions[dim_name].tier_clusters = clusters
        print(f"\n  维度：{dim_name}")
        for line in lib._dimensions[dim_name].to_lines():
            print("    " + line)


def add_games(lib: GameLibrary):
    print("=" * 64)
    print("[操作] 添加游戏")
    for name, selected in GAMES:
        game = GameInfo()
        game.name = name
        game.genre = "ARPG"
        game.tags = []
        game.selected_dimensions = selected.copy()
        event = lib.add_game(game)
        print(f"  添加 {name}: {event}  可选维度={selected}")


def report_scores(lib: GameLibrary):
    print("=" * 64)
    print("[操作] 逐维度赋分抽查")
    checks = [
        ("成长与装备", 0, 0), ("成长与装备", 1, 0), ("成长与装备", 1, 3),
        ("音乐", 2, 0), ("音乐", 3, 0), ("优化与bug修复", 3, 0),
    ]
    for dim_name, tier, cluster in checks:
        dim = lib._dimensions[dim_name]
        score = dim.get_score(tier, cluster)
        print(f"  {dim_name} 档{tier}簇{cluster} = {score}")


def report_total(lib: GameLibrary):
    print("=" * 64)
    print("[操作] 计算每款游戏的总评")
    results = []
    for name, _ in GAMES:
        try:
            res = lib.get_game_total_review(name)
        except Exception as e:
            print(f"  {name}: 调用异常 {type(e).__name__}: {e}")
            continue
        if res is None:
            print(f"  {name}: 返回 None")
            continue
        grade_index, total_score = res
        grade_name = config.TIER_BOUNDS[grade_index].name
        results.append((name, total_score, grade_name))
        print(f"  {name}: 加权分={total_score:.2f}  总档={grade_name}")

    print("=" * 64)
    print("汇总（按加权分降序）")
    results.sort(key=lambda x: -x[1])
    print(f"  {'游戏':<12}{'加权分':<10}{'总档':<6}")
    for name, score, grade in results:
        print(f"  {name:<12}{score:<10.2f}{grade:<6}")


def main():
    print_tier_config()
    lib = GameLibrary()
    setup_genre(lib)
    setup_dimensions(lib)
    add_games(lib)
    report_scores(lib)
    report_total(lib)


if __name__ == "__main__":
    main()