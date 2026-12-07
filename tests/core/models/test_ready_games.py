from core.library.library_change import ChangeType
from core.models.evaluation_dimension import EvaluationDimension


def test_ready_game_lifecycle():
    dimension = EvaluationDimension()
    dimension.name = "D"
    dimension.tier_clusters = [[["rated"]], [[]], [[]], [[]]]
    dimension.ready_games = ["ready"]
    dimension.comments = {"rated": "r", "ready": "old"}

    assert dimension.get_game_evaluation("ready") == (-1, -1, None)

    change = dimension.set_comment("ready", "new")
    assert change is not None
    assert change.change_type is ChangeType.UPDATE
    assert (change.tier_index, change.cluster_index) == (-1, -1)
    assert change.comment == "new"
    assert dimension.comments["ready"] == "new"

    change = dimension.insert_game("ready", 0, 0, "rated now")
    assert change is not None
    assert "ready" not in dimension.ready_games
    evaluation = dimension.get_game_evaluation("ready")
    assert evaluation is not None and evaluation[:2] == (0, 0)
    assert dimension.comments["ready"] == "rated now"

    changes = dimension.move_game_to_ready("ready")
    assert changes is not None and changes
    assert changes[0].change_type is ChangeType.UPDATE
    assert (changes[0].tier_index, changes[0].cluster_index) == (-1, -1)
    assert "ready" in dimension.ready_games
    assert dimension.comments["ready"] == "rated now"

    changes = dimension.remove_game("ready")
    assert changes is not None and changes
    assert changes[0].change_type is ChangeType.DELETE
    assert (changes[0].tier_index, changes[0].cluster_index) == (-1, -1)
    assert "ready" not in dimension.ready_games
    assert "ready" not in dimension.comments


def test_add_ready_game_is_idempotent_and_copied():
    dimension = EvaluationDimension()
    dimension.name = "D"
    change = dimension.add_ready_game("g1")
    assert change is not None
    assert change.change_type is ChangeType.CREATE
    assert (change.tier_index, change.cluster_index) == (-1, -1)
    assert dimension.ready_games == ["g1"]
    assert dimension.add_ready_game("g1") is None

    copied = dimension.copy()
    assert copied.ready_games == ["g1"]
    copied.ready_games.append("g2")
    assert dimension.ready_games == ["g1"]


def test_remove_first_cluster_when_other_clusters_remain():
    dimension = EvaluationDimension()
    dimension.name = "D"
    dimension.tier_clusters = [[["a1"], ["b1", "b2"]], [[]], [[]], [[]]]
    changes = dimension.remove_game("a1")
    assert dimension.tier_clusters[0] == [["b1", "b2"]]
    assert changes is not None
    assert changes[0].change_type is ChangeType.DELETE
    assert any(
        change.change_type is ChangeType.UPDATE
        and change.cluster_index == 0
        and change.game_ids == ["b1", "b2"]
        for change in changes
    )
