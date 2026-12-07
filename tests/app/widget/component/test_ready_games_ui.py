import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from app.widget.component.dimension_comment_editor import DimensionCommentEditor
from app.widget.component.dimension_ranking_widget import DimensionRankingWidget
from core.models.evaluation_dimension import EvaluationDimension
from core.models.game_info import GameInfo

app = QApplication.instance() or QApplication([])


def _game(game_id: str) -> GameInfo:
    game = GameInfo()
    game.id = game_id
    game.name = game_id
    game.genre = "ARPG"
    return game


def test_ranking_reads_and_writes_ready_games():
    dimension = EvaluationDimension()
    dimension.name = "D"
    dimension.tier_clusters = [[["rated"]], [[]], [[]], [[]]]
    dimension.ready_games = ["ready"]
    dimension.comments = {"ready": "ready-comment"}

    widget = DimensionRankingWidget()
    widget.init_ranking(
        dimension,
        [_game("rated"), _game("ready"), _game("extra")],
    )

    assert widget._ready_ids == ["ready"]
    assert widget._dimension.ready_games == ["ready"]

    widget._drop_on_cluster("ready", 0, 0)
    assert "ready" not in widget._dimension.ready_games
    assert widget._dimension.comments["ready"] == "ready-comment"

    widget._move_to_ready("rated", render=False)
    assert "rated" in widget._dimension.ready_games

    changes = widget.add_ready_game_id("new", "New")
    assert changes
    assert "new" in widget._dimension.ready_games

    saved = EvaluationDimension()
    widget.write_dimension(saved)
    assert saved.ready_games == widget._dimension.ready_games


def test_comment_editor_emits_for_unrated_game():
    editor = DimensionCommentEditor()
    editor.set_comment("D", -1, -1, "未评分备注", False)
    received = []
    editor.saveButtomClicked.connect(lambda *args: received.append(args))
    editor._on_saveButtom_clicked()
    assert received
    assert received[0][0] == "D"
    assert received[0][1:] == (-1, -1, "未评分备注")
