from collections.abc import Callable
from pathlib import Path

import core.models.config as config
from PyQt6.QtCore import QByteArray, QMimeData, QPoint, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import (
    QColor,
    QDrag,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QIcon,
    QMouseEvent,
    QPaintEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QLayout,
    QSizePolicy,
    QWidget,
)

from app.ui.component.dimension_ranking_widget_ui import Ui_Form
from app.resources.recource_path import get_res_path
from app.widget.component.icon_selector import ICON_PATH
from core.library.library_change import DimensionChangeList
from core.models.evaluation_dimension import EvaluationDimension
from core.models.game_info import GameInfo

GAME_ICON_PREFIX = "GameIcon"
GAME_ICON_ASPECT = 2.0
GAME_ICON_MIN_WIDTH = 120  # 可调整：游戏图片/标签的最小宽度
GAME_ICON_HEIGHT = max(40, GAME_ICON_MIN_WIDTH // 2)
GAME_ICON_CORNER_RADIUS = 6
GAME_MIME_TYPE = "application/x-game-ranking-id"
SINGLE_CLUSTER_TIER_INDEX = 3


def _game_id_from_mime(mime: QMimeData | None) -> str | None:
    if mime is None or not mime.hasFormat(GAME_MIME_TYPE):
        return None
    data = mime.data(GAME_MIME_TYPE)
    if data.isEmpty():
        return None
    try:
        return data.data().decode("utf-8")
    except UnicodeDecodeError:
        return None


def _find_game_icon(game_id: str) -> Path | None:
    directory = Path(ICON_PATH)
    if not directory.is_dir():
        return None
    stem = f"{GAME_ICON_PREFIX}_{game_id}"
    try:
        paths = sorted(directory.iterdir(), key=lambda path: path.name)
    except OSError:
        return None
    for path in paths:
        if path.is_file() and path.stem == stem:
            return path
    return None


def _crop_to_ratio(pixmap: QPixmap, ratio: float) -> QPixmap:
    width = pixmap.width()
    height = pixmap.height()
    if width <= 0 or height <= 0:
        return pixmap

    if width > height:
        max_width = max(1, min(width, round(height * ratio)))
        if max_width < width:
            return pixmap.copy((width - max_width) // 2, 0, max_width, height)
    elif height > width:
        max_height = max(1, min(height, round(width * ratio)))
        if max_height < height:
            return pixmap.copy(0, (height - max_height) // 2, width, max_height)
    return pixmap


def _copy_dimension(dimension: EvaluationDimension) -> EvaluationDimension:
    new_dimension = EvaluationDimension()
    new_dimension.name = dimension.name
    new_dimension.description = dimension.description
    new_dimension.tier_clusters = [
        [cluster.copy() for cluster in tier] for tier in dimension.tier_clusters
    ]
    new_dimension.ready_games = dimension.ready_games.copy()
    new_dimension.comments = dimension.comments.copy()
    return new_dimension


def _placeholder_game(game_id: str) -> GameInfo:
    game = GameInfo()
    game.id = game_id
    game.name = ""
    return game


def _clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()
            continue
        child_layout = item.layout()
        if child_layout is not None:
            _clear_layout(child_layout)
            child_layout.deleteLater()


class _FlowLayout(QLayout):
    def __init__(
        self,
        parent: QWidget | None = None,
        margin: int = 0,
        spacing: int = 4,
    ):
        super().__init__(parent)
        self._items = []
        self.setContentsMargins(margin, margin, margin, margin)
        self.setSpacing(spacing)

    def addItem(self, item) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return Qt.Orientation.Horizontal

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect: QRect) -> None:
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize(0, 0)
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(
            margins.left() + margins.right(),
            margins.top() + margins.bottom(),
        )
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        margins = self.contentsMargins()
        effective_rect = rect.adjusted(
            margins.left(),
            margins.top(),
            -margins.right(),
            -margins.bottom(),
        )
        x = effective_rect.x()
        y = effective_rect.y()
        line_height = 0
        for item in self._items:
            widget = item.widget()
            if item.isEmpty() or (
                widget is not None and widget.isHidden()
            ):
                continue
            hint = item.sizeHint()
            next_x = x + hint.width() + self.spacing()
            if (
                next_x - self.spacing() > effective_rect.right()
                and line_height > 0
            ):
                x = effective_rect.x()
                y = y + line_height + self.spacing()
                next_x = x + hint.width() + self.spacing()
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x = next_x
            line_height = max(line_height, hint.height())
        return y + line_height - rect.y() + margins.bottom()


class _FlowContainer(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)  # type: ignore[arg-type]
        self.flow = _FlowLayout(self)
        policy = QSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum
        )
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self.flow.heightForWidth(width)


class _RankingGameLabel(QWidget):
    def __init__(
        self,
        game: GameInfo,
        parent: QWidget | None = None,
        on_drag_finished: Callable[[str, bool], None] | None = None,
    ):
        super().__init__(parent)  # type: ignore[arg-type]
        self._game = game.copy()
        self._drag_start: QPoint | None = None
        self._drag_finished_callback = on_drag_finished

        self.setMinimumWidth(GAME_ICON_MIN_WIDTH)
        self.setFixedHeight(GAME_ICON_HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip(self._game.name or "未命名游戏")

    def sizeHint(self) -> QSize:
        return QSize(GAME_ICON_MIN_WIDTH, GAME_ICON_HEIGHT)

    def mousePressEvent(self, event: QMouseEvent | None) -> None:
        if event is not None and event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position().toPoint()
            event.accept()
            return
        if event is not None:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent | None) -> None:
        if (
            event is not None
            and self._drag_start is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            distance = (
                event.position().toPoint() - self._drag_start
            ).manhattanLength()
            if distance >= QApplication.startDragDistance():
                self._drag_start = None
                self._start_drag()
                return
        if event is not None:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent | None) -> None:
        self._drag_start = None
        if event is not None:
            super().mouseReleaseEvent(event)

    def paintEvent(self, event: QPaintEvent | None) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect().adjusted(1, 1, -1, -1)

        icon_path = _find_game_icon(self._game.id)
        if icon_path is not None:
            pixmap = QPixmap(str(icon_path))
            if not pixmap.isNull():
                pixmap = _crop_to_ratio(pixmap, GAME_ICON_ASPECT)
                scaled = pixmap.scaled(
                    rect.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                x = rect.x() + (rect.width() - scaled.width()) // 2
                y = rect.y() + (rect.height() - scaled.height()) // 2
                image_rect = QRectF(x, y, scaled.width(), scaled.height())
                clip_path = QPainterPath()
                clip_path.addRoundedRect(
                    image_rect, GAME_ICON_CORNER_RADIUS, GAME_ICON_CORNER_RADIUS
                )
                painter.setClipPath(clip_path)
                painter.drawPixmap(x, y, scaled)
                painter.end()
                return

        painter.setPen(QPen(QColor(150, 150, 150), 1, Qt.PenStyle.DashLine))
        painter.drawRoundedRect(
            rect, GAME_ICON_CORNER_RADIUS, GAME_ICON_CORNER_RADIUS
        )
        text = self._game.name or "未命名游戏"
        painter.drawText(
            rect.adjusted(4, 4, -4, -4),
            Qt.AlignmentFlag.AlignCenter,
            text,
        )
        painter.end()

    def _start_drag(self) -> None:
        drag = QDrag(self)
        mime_data = QMimeData()
        mime_data.setData(
            GAME_MIME_TYPE, QByteArray(self._game.id.encode("utf-8"))
        )
        mime_data.setText(self._game.id)
        drag.setMimeData(mime_data)
        drag.setPixmap(self.grab())
        drag.setHotSpot(self.rect().center())

        action = drag.exec(Qt.DropAction.MoveAction)
        if self._drag_finished_callback is not None:
            self._drag_finished_callback(
                self._game.id, action != Qt.DropAction.IgnoreAction
            )


class _DropZone(QWidget):
    def __init__(
        self,
        text: str,
        on_drop: Callable[[str], None] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)  # type: ignore[arg-type]
        self._text = text
        self._on_drop = on_drop
        self.setAcceptDrops(True)
        self.setMinimumHeight(24)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def handle_drop(self, game_id: str) -> None:
        if self._on_drop is not None:
            self._on_drop(game_id)

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        if event is not None and _game_id_from_mime(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent | None) -> None:
        if event is not None and _game_id_from_mime(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dropEvent(self, event: QDropEvent | None) -> None:
        if event is None:
            return
        game_id = _game_id_from_mime(event.mimeData())
        if game_id is None:
            event.ignore()
            return
        self.handle_drop(game_id)
        event.acceptProposedAction()

    def paintEvent(self, event: QPaintEvent | None) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect().adjusted(1, 1, -1, -1)
        painter.setPen(QPen(QColor(160, 160, 160), 1, Qt.PenStyle.DashLine))
        painter.drawRoundedRect(rect, 4, 4)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._text)
        painter.end()


class _ClusterWidget(QFrame):
    def __init__(
        self,
        title: str,
        on_drop: Callable[[str], None] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)  # type: ignore[arg-type]
        self._on_drop = on_drop
        self.setObjectName("clusterFrame")
        self.setStyleSheet(
            "QFrame#clusterFrame {"
            " background-color: #f5f5f5;"
            " border: 1px solid #d0d0d0;"
            " border-radius: 6px;"
            "}"
        )
        self.setAcceptDrops(True)
        self.setMinimumHeight(GAME_ICON_HEIGHT + 8)
        policy = QSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum
        )
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

        self._flow = _FlowLayout(self)
        self._flow.setContentsMargins(8, 4, 8, 4)
        self._flow.setSpacing(6)
        self._has_games = False

        title_label = QLabel(title, self)
        title_label.setFixedWidth(34)
        title_label.setStyleSheet("color: #666; font-weight: bold;")
        self._flow.addWidget(title_label)

        self._empty_label = QLabel("空簇", self)
        self._empty_label.setStyleSheet("color: #999;")
        self._flow.addWidget(self._empty_label)

    def add_game(self, game_widget: QWidget) -> None:
        if not self._has_games:
            self._has_games = True
            self._empty_label.hide()
            self._flow.removeWidget(self._empty_label)
        self._flow.addWidget(game_widget)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._flow.heightForWidth(width)

    def handle_drop(self, game_id: str) -> None:
        if self._on_drop is not None:
            self._on_drop(game_id)

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        if event is not None and _game_id_from_mime(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent | None) -> None:
        if event is not None and _game_id_from_mime(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dropEvent(self, event: QDropEvent | None) -> None:
        if event is None:
            return
        game_id = _game_id_from_mime(event.mimeData())
        if game_id is None:
            event.ignore()
            return
        self.handle_drop(game_id)
        event.acceptProposedAction()


class DimensionRankingWidget(QWidget):
    """用于在维度内排序游戏的窗口"""

    def __init__(self, /, parent=None, flags=Qt.WindowType.Widget):
        super().__init__(parent, flags)

        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.ui.pushButtonSave.setText("")
        self.ui.pushButtonSave.setIcon(QIcon(get_res_path("icons", "Save.svg")))
        self.ui.pushButtonSave.setIconSize(QSize(40, 40))

        self._dimension: EvaluationDimension | None = None
        self._games: dict[str, GameInfo] = {}
        self._ready_ids: list[str] = []
        self._changes: list[DimensionChangeList] = []
        self._comment_cache: dict[str, str] = {}
        self._tier_layouts = [
            self.ui.verticalLayoutA,
            self.ui.verticalLayoutB,
            self.ui.verticalLayoutC,
            self.ui.verticalLayoutD,
        ]

        for layout in self._tier_layouts:
            layout.setSpacing(4)
        self.ui.verticalLayoutReady.setSpacing(4)
        self.setAcceptDrops(True)

    def hide_saving_buttom(self):
        self.ui.pushButtonSave.hide()

    def init_ranking(
        self, dimension: EvaluationDimension, games: list[GameInfo]
    ) -> None:
        """复制维度并初始化排序界面；games 仅用于查询游戏名和图标。"""
        self._dimension = _copy_dimension(dimension)
        self._games = {}
        self._comment_cache = {}
        self._changes = []

        ranked_ids = {
            game_id
            for tier in self._dimension.tier_clusters
            for cluster in tier
            for game_id in cluster
        }
        for game in games:
            self._games[game.id] = game.copy()
        for game_id in ranked_ids:
            self._games.setdefault(game_id, _placeholder_game(game_id))

        self._ready_ids = []
        seen_ids: set[str] = set()
        for game_id in self._dimension.ready_games:
            if game_id in ranked_ids or game_id in seen_ids:
                continue
            seen_ids.add(game_id)
            self._ready_ids.append(game_id)
            self._games.setdefault(game_id, _placeholder_game(game_id))
        self._dimension.ready_games = self._ready_ids.copy()

        self._render()

    def write_dimension(
        self, dimension: EvaluationDimension
    ) -> list[DimensionChangeList]:
        """把当前界面状态写入 dimension，返回并清空累计变化。"""
        if self._dimension is None:
            return []
        dimension.tier_clusters = [
            [cluster.copy() for cluster in tier]
            for tier in self._dimension.tier_clusters
        ]
        dimension.ready_games = self._dimension.ready_games.copy()
        dimension.comments = self._dimension.comments.copy()
        changes = self._changes.copy()
        self._changes.clear()
        return changes

    def add_ready_game_id(
        self, game_id: str, game_name: str
    ) -> list[DimensionChangeList]:
        """把游戏加入待选区域；若它已在维度中则先移出。"""
        game = self._games.get(game_id)
        if game is None:
            game = _placeholder_game(game_id)
            self._games[game_id] = game
        game.name = game_name

        local_changes = self._move_or_add_ready(game_id)
        self._mark_ready(game_id)
        self._render()
        return local_changes

    def _create_game_label(self, game_id: str) -> _RankingGameLabel:
        game = self._games.get(game_id)
        if game is None:
            game = _placeholder_game(game_id)
            self._games[game_id] = game
        return _RankingGameLabel(game, self, self._on_drag_finished)

    def _render(self) -> None:
        if self._dimension is not None:
            for tier_index, layout in enumerate(self._tier_layouts):
                _clear_layout(layout)
                if tier_index >= len(self._dimension.tier_clusters):
                    continue
                tier_name = (
                    config.TIER_BOUNDS[tier_index].name
                    if tier_index < len(config.TIER_BOUNDS)
                    else str(tier_index + 1)
                )
                clusters = self._dimension.tier_clusters[tier_index]
                tier_has_games = any(cluster for cluster in clusters)
                single_cluster_tier = tier_index == SINGLE_CLUSTER_TIER_INDEX
                for cluster_index, cluster in enumerate(clusters):
                    if not single_cluster_tier and tier_has_games:
                        before = _DropZone(
                            f"{tier_name}{cluster_index + 1} 前",
                            lambda game_id, t=tier_index, c=cluster_index: (
                                self._drop_before_cluster(game_id, t, c)
                            ),
                            self,
                        )
                        layout.addWidget(before)

                    cluster_widget = _ClusterWidget(
                        f"{tier_name}{cluster_index + 1}",
                        lambda game_id, t=tier_index, c=cluster_index: (
                            self._drop_on_cluster(game_id, t, c)
                        ),
                        self,
                    )
                    for game_id in cluster:
                        cluster_widget.add_game(
                            self._create_game_label(game_id)
                        )
                    layout.addWidget(cluster_widget)

                if not single_cluster_tier and tier_has_games:
                    bottom = _DropZone(
                        f"{tier_name} 末尾新增簇",
                        lambda game_id, t=tier_index: self._drop_at_tier_bottom(
                            game_id, t
                        ),
                        self,
                    )
                    layout.addWidget(bottom)

        self._render_ready()

    def _render_ready(self) -> None:
        layout = self.ui.verticalLayoutReady
        _clear_layout(layout)
        zone = _DropZone(
            "拖到这里移出分档",
            lambda game_id: self._move_to_ready(game_id, render=False),
            self,
        )
        layout.addWidget(zone)
        flow_container = _FlowContainer(self)
        for game_id in self._ready_ids:
            flow_container.flow.addWidget(self._create_game_label(game_id))
        layout.addWidget(flow_container)

    def _on_drag_finished(self, game_id: str, accepted: bool) -> None:
        if not accepted:
            self._move_to_ready(game_id, render=False)
        self._render()

    def _move_to_ready(self, game_id: str, render: bool = True) -> None:
        self._move_or_add_ready(game_id)
        self._mark_ready(game_id)
        if render:
            self._render()

    def _move_or_add_ready(self, game_id: str) -> list[DimensionChangeList]:
        if self._dimension is None:
            return []
        changes = self._dimension.move_game_to_ready(game_id)
        if changes is None:
            return self._record(self._dimension.add_ready_game(game_id))
        self._record(changes)
        return changes

    def _drop_on_cluster(
        self, game_id: str, tier_index: int, cluster_index: int
    ) -> None:
        if self._dimension is None:
            return
        cluster_num = self._dimension.get_cluster_num(tier_index)
        if cluster_num is None or not 0 <= cluster_index < cluster_num:
            return

        source = self._find_location(game_id)
        if source == (tier_index, cluster_index):
            return

        comment = self._comment_for(game_id)
        target_cluster = cluster_index
        if source is not None:
            source_tier, source_cluster = source
            will_delete = (
                source_tier == tier_index
                and source_cluster < target_cluster
                and len(
                    self._dimension.tier_clusters[source_tier][source_cluster]
                )
                == 1
            )
            self._remove_from_dimension(game_id)
            if will_delete:
                target_cluster -= 1

        cluster_num = self._dimension.get_cluster_num(tier_index)
        if (
            cluster_num is None
            or target_cluster < 0
            or target_cluster >= cluster_num
        ):
            self._move_or_add_ready(game_id)
            self._mark_ready(game_id)
            return

        change = self._dimension.insert_game(
            game_id, tier_index, target_cluster, comment
        )
        if change is None:
            self._move_or_add_ready(game_id)
            self._mark_ready(game_id)
            return
        self._record(change)
        self._unmark_ready(game_id)

    def _drop_before_cluster(
        self, game_id: str, tier_index: int, cluster_index: int
    ) -> None:
        if self._dimension is None:
            return
        cluster_num = self._dimension.get_cluster_num(tier_index)
        if cluster_num is None or not 0 <= cluster_index < cluster_num:
            return
        if tier_index == SINGLE_CLUSTER_TIER_INDEX:
            if cluster_num > 0:
                self._drop_on_cluster(game_id, tier_index, 0)
            return

        source = self._find_location(game_id)
        comment = self._comment_for(game_id)
        target_cluster = cluster_index
        if source is not None:
            source_tier, source_cluster = source
            will_delete = (
                source_tier == tier_index
                and source_cluster < target_cluster
                and len(
                    self._dimension.tier_clusters[source_tier][source_cluster]
                )
                == 1
            )
            self._remove_from_dimension(game_id)
            if will_delete:
                target_cluster -= 1

        target_cluster = max(target_cluster, 0)
        cluster_num = self._dimension.get_cluster_num(tier_index)
        if cluster_num is None:
            return
        if target_cluster < cluster_num:
            self._record(
                self._dimension.insert_and_shift_clusters(
                    game_id, tier_index, target_cluster, comment
                )
            )
        else:
            self._record(
                self._dimension.insert_and_create_worst_cluster(
                    game_id, tier_index, comment
                )
            )
        self._unmark_ready(game_id)

    def _drop_at_tier_bottom(self, game_id: str, tier_index: int) -> None:
        if self._dimension is None:
            return
        if not 0 <= tier_index < len(self._dimension.tier_clusters):
            return
        if tier_index == SINGLE_CLUSTER_TIER_INDEX:
            self._drop_on_cluster(game_id, tier_index, 0)
            return

        comment = self._comment_for(game_id)
        if self._find_location(game_id) is not None:
            self._remove_from_dimension(game_id)
        self._record(
            self._dimension.insert_and_create_worst_cluster(
                game_id, tier_index, comment
            )
        )
        self._unmark_ready(game_id)

    def _find_location(self, game_id: str) -> tuple[int, int] | None:
        if self._dimension is None:
            return None
        for tier_index, tier in enumerate(self._dimension.tier_clusters):
            for cluster_index, cluster in enumerate(tier):
                if game_id in cluster:
                    return tier_index, cluster_index
        return None

    def _comment_for(self, game_id: str) -> str:
        if self._dimension is None:
            return ""
        return self._comment_cache.get(
            game_id, self._dimension.comments.get(game_id, "")
        )

    def _remove_from_dimension(
        self, game_id: str
    ) -> list[DimensionChangeList]:
        if self._dimension is None:
            return []
        comment = self._dimension.comments.get(game_id)
        if comment is not None:
            self._comment_cache[game_id] = comment
        return self._record(self._dimension.remove_game(game_id))

    def _record(
        self,
        changes: DimensionChangeList
        | list[DimensionChangeList]
        | None,
    ) -> list[DimensionChangeList]:
        if changes is None:
            return []
        if isinstance(changes, list):
            self._changes.extend(changes)
            return changes
        self._changes.append(changes)
        return [changes]

    def _mark_ready(self, game_id: str) -> None:
        self._games.setdefault(game_id, _placeholder_game(game_id))
        if game_id not in self._ready_ids:
            self._ready_ids.append(game_id)
        if (
            self._dimension is not None
            and game_id not in self._dimension.ready_games
        ):
            self._dimension.ready_games.append(game_id)

    def _unmark_ready(self, game_id: str) -> None:
        if game_id in self._ready_ids:
            self._ready_ids.remove(game_id)
        if (
            self._dimension is not None
            and game_id in self._dimension.ready_games
        ):
            self._dimension.ready_games.remove(game_id)

    def _dispatch_drop(self, game_id: str, position: QPoint) -> None:
        widget = self.childAt(position)
        while widget is not None and widget is not self:
            if isinstance(widget, _DropZone):
                widget.handle_drop(game_id)
                return
            if isinstance(widget, _ClusterWidget):
                widget.handle_drop(game_id)
                return
            widget = widget.parentWidget()
        self._move_to_ready(game_id, render=False)

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        if event is not None and _game_id_from_mime(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent | None) -> None:
        if event is not None and _game_id_from_mime(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dropEvent(self, event: QDropEvent | None) -> None:
        if event is None:
            return
        game_id = _game_id_from_mime(event.mimeData())
        if game_id is None:
            event.ignore()
            return
        self._dispatch_drop(game_id, event.position().toPoint())
        event.acceptProposedAction()
