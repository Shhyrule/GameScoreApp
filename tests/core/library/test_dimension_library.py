#注意：由于core模块经过改动，此测试不保证依然有效

# -*- coding: utf-8 -*-
"""
test_insert_flow.py

只插入前五个游戏（埃尔登法环、巫师3、黑神话悟空、只狼、影之刃零），
全部通过 EvaluationDimension 的公开方法构建簇，不直接赋值 tier_clusters。

调用约定（本文件严格遵守）：
1. 某档首款游戏用 insert_game(tier, 0)。
2. insert_and_create_worst_cluster 只在该档首簇已有游戏、往末尾追加新簇时使用。
3. insert_and_shift_clusters 只在目标簇非空时使用。
这样不会制造中间空簇。

注意：
- 按当前 config.py 的区间计算：A[90,100]、B[75,90]、C[60,75]、D[60,60]。
  若已改为 B[80,90]、C[60,80]，结果会不同。
- 对 GameLibrary.get_game_total_review 的两处笔误做了最小 patch。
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
        if game.id != game_id:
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


MAIN_DIMENSIONS = ["成长与装备", "世界设计", "战斗手感"]
ALL_DIMENSIONS = [
    "成长与装备", "世界设计", "战斗手感",
    "美术", "音乐", "战斗深度", "沉浸感", "剧情", "内容量", "可重复游玩",
]

# 每个游戏：名称、可选维度（5 个）、每个维度的插入操作
# 操作格式：(维度名, 方法名, 参数元组)
GAMES = [
    {
        "name": "埃尔登法环",
        "selected": ["美术", "音乐", "战斗深度", "沉浸感", "内容量"],
        "ops": [
            ("成长与装备", "insert_game", (0, 0)),
            ("世界设计", "insert_game", (0, 0)),
            ("战斗手感", "insert_game", (1, 0)),
            ("美术", "insert_game", (0, 0)),
            ("音乐", "insert_game", (2, 0)),
            ("战斗深度", "insert_game", (1, 0)),
            ("沉浸感", "insert_game", (0, 0)),
            ("内容量", "insert_game", (0, 0)),
        ],
    },
    {
        "name": "巫师3",
        "selected": ["美术", "音乐", "剧情", "沉浸感", "内容量"],
        "ops": [
            ("成长与装备", "insert_game", (1, 0)),
            ("世界设计", "insert_game", (1, 0)),
            ("战斗手感", "insert_game", (2, 0)),
            ("美术", "insert_game", (0, 0)),
            ("音乐", "insert_game", (0, 0)),
            ("剧情", "insert_game", (0, 0)),
            ("沉浸感", "insert_and_shift_clusters", (0, 0)),
            ("内容量", "insert_and_shift_clusters", (0, 0)),
        ],
    },
    {
        "name": "黑神话悟空",
        "selected": ["美术", "音乐", "战斗深度", "内容量", "可重复游玩"],
        "ops": [
            ("成长与装备", "insert_and_create_worst_cluster", (0,)),
            ("世界设计", "insert_game", (2, 0)),
            # 修复点：A 档首簇为空，黑神话是首款 A 档，直接 insert_game(0,0)
            ("战斗手感", "insert_game", (0, 0)),
            ("美术", "insert_game", (0, 0)),
            ("音乐", "insert_and_create_worst_cluster", (0,)),
            ("战斗深度", "insert_game", (1, 0)),
            ("内容量", "insert_game", (0, 0)),
            ("可重复游玩", "insert_game", (1, 0)),
        ],
    },
    {
        "name": "只狼",
        "selected": ["美术", "音乐", "战斗深度", "可重复游玩", "内容量"],
        "ops": [
            ("成长与装备", "insert_and_create_worst_cluster", (1,)),
            ("世界设计", "insert_and_create_worst_cluster", (0,)),
            # A1 已有黑神话（非空），shift 插入 A1
            ("战斗手感", "insert_and_shift_clusters", (0, 0)),
            ("美术", "insert_and_create_worst_cluster", (0,)),
            ("音乐", "insert_and_create_worst_cluster", (0,)),
            ("战斗深度", "insert_and_create_worst_cluster", (1,)),
            ("可重复游玩", "insert_game", (0, 0)),
            ("内容量", "insert_game", (1, 0)),
        ],
    },
    {
        "name": "影之刃零",
        "selected": ["美术", "音乐", "战斗深度", "内容量", "剧情"],
        "ops": [
            ("成长与装备", "insert_game", (1, 0)),
            ("世界设计", "insert_and_create_worst_cluster", (1,)),
            # A1 已有只狼（非空），直接 append 到 A1 即并列
            ("战斗手感", "insert_game", (0, 0)),
            ("美术", "insert_game", (0, 0)),
            ("音乐", "insert_game", (0, 0)),
            # B2 已有只狼（非空），shift 插入 B2，只狼下挤到 B3
            ("战斗深度", "insert_and_shift_clusters", (1, 1)),
            ("内容量", "insert_and_create_worst_cluster", (0,)),
            ("剧情", "insert_game", (2, 0)),
        ],
    },
]


def print_tier_config():
    print("=" * 72)
    print("当前 config 档位区间：")
    for i, b in enumerate(config.TIER_BOUNDS):
        print(f"  [{i}] {b.name}: [{b.min_score}, {b.max_score}]")


def print_dim_state(lib, dim_name):
    dim = lib._dimensions[dim_name]
    print(f"    {dim_name}：")
    for line in dim.to_lines():
        print(f"      {line}")


def setup(lib):
    print("=" * 72)
    print("[初始化] 创建维度、注册 ARPG 类型")
    for dim_name in ALL_DIMENSIONS:
        lib.create_dimension(dim_name)
    genre = GameGenre()
    genre.name = "ARPG"
    genre.main_dimensions = MAIN_DIMENSIONS.copy()
    genre.sub_dimensions = []
    lib._game_genres["ARPG"] = genre
    print(f"  已创建 {len(ALL_DIMENSIONS)} 个维度；注册类型 ARPG，必选={MAIN_DIMENSIONS}")


def apply_op(lib, game_name, dim_name, method_name, args):
    dim = lib._dimensions[dim_name]
    method = getattr(dim, method_name)
    result = method(game_name, *args)
    print(f"  [{game_name}] {dim_name} ← {method_name}{args}")
    if result is None:
        print("      返回 None（失败）")
    elif isinstance(result, list):
        for change in result:
            print(f"      {change}")
    else:
        print(f"      {result}")
    return result


def insert_games(lib):
    for game_data in GAMES:
        name = game_data["name"]
        print("=" * 72)
        print(f"[插入游戏] {name}  可选维度={game_data['selected']}")
        game = GameInfo()
        game.name = name
        game.genre = "ARPG"
        game.tags = []
        game.selected_dimensions = game_data["selected"].copy()
        lib.add_game(game)
        for dim_name, method_name, args in game_data["ops"]:
            apply_op(lib, name, dim_name, method_name, args)
        print(f"  --- {name} 插入完成，当前各维度状态 ---")
        for dim_name in ALL_DIMENSIONS:
            print_dim_state(lib, dim_name)


def report_total(lib):
    print("=" * 72)
    print("[计算总评]")
    results = []
    for game_data in GAMES:
        name = game_data["name"]
        res = lib.get_game_total_review(name)
        if res is None:
            print(f"  {name}: 返回 None")
            continue
        grade_index, total_score = res
        grade_name = config.TIER_BOUNDS[grade_index].name
        results.append((name, total_score, grade_name))
        print(f"  {name}: 加权分={total_score:.2f}  总档={grade_name}")
    print("=" * 72)
    print("汇总（按加权分降序）")
    results.sort(key=lambda x: -x[1])
    print(f"  {'游戏':<12}{'加权分':<10}{'总档':<6}")
    for name, score, grade in results:
        print(f"  {name:<12}{score:<10.2f}{grade:<6}")


def main():
    print_tier_config()
    lib = GameLibrary()
    setup(lib)
    insert_games(lib)
    report_total(lib)


if __name__ == "__main__":
    main()