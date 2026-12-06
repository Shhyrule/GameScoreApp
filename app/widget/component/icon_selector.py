import os
import shutil
from pathlib import Path

from PyQt6.QtCore import QMimeData, Qt, QRectF
from PyQt6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDragMoveEvent,
    QDropEvent,
    QImageReader,
    QImageWriter,
    QMouseEvent,
    QPaintEvent,
    QPainter,
    QPen,
    QPixmap,
    QPainterPath
)
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QWidget

from core.config import ROOT_PATH

ICON_PATH = os.path.join(ROOT_PATH, "data", "icons")


def _get_supported_suffixes() -> tuple[str, ...]:
    readable = {
        fmt.data().decode("ascii").lower()
        for fmt in QImageReader.supportedImageFormats()
    }
    writable = {
        fmt.data().decode("ascii").lower()
        for fmt in QImageWriter.supportedImageFormats()
    }
    return tuple(f".{suffix}" for suffix in sorted(readable & writable))

_SUPPORTED_SUFFIXES = _get_supported_suffixes()
_IMAGE_FILTER = "图片 (" + " ".join(f"*{suffix}" for suffix in _SUPPORTED_SUFFIXES) + ")"
_INVALID_FILENAME_CHARS = set('<>:"/\\|?*')


class IconSelector(QWidget):
    """用于选择、保存并显示游戏图标的窗口组件。"""

    def __init__(
        self,
        parent=None,
        flags: Qt.WindowType = Qt.WindowType.Widget,
    ):
        super().__init__(parent, flags)  # type: ignore[arg-type]
        self.icon_name: str = ""  # 保存和加载时的图片名
        self.icon_prefix: str = "icon_"  # 保存和加载图片时额外添加的前缀
        self.width_height_radio: float = 2  # 显示时允许的长边/短边最大比例，仅显示裁剪
        self._icon_path: Path | None = None

        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(80, 80)
        self.setToolTip("点击选择图片，或将图片拖到此处")

    def refresh_icon(self) -> None:
        """根据 icon_name 重新从 ICON_PATH 加载图片，供外部调用。"""
        self._icon_path = None
        if self._is_valid_icon_name():
            for suffix in _SUPPORTED_SUFFIXES:
                candidate = self._build_icon_path(suffix)
                if candidate.is_file():
                    self._icon_path = candidate
                    break
        self.update()

    def mousePressEvent(self, event: QMouseEvent | None) -> None:
        if event is not None and event.button() == Qt.MouseButton.LeftButton:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "选择图片",
                "",
                _IMAGE_FILTER,
            )
            if file_path:
                self._apply_icon(Path(file_path))
            event.accept()
            return
        if event is not None:
            super().mousePressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent | None) -> None:
        if event is not None and self._first_supported_path(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dragMoveEvent(self, event: QDragMoveEvent | None) -> None:
        if event is not None and self._first_supported_path(event.mimeData()) is not None:
            event.acceptProposedAction()
        elif event is not None:
            event.ignore()

    def dropEvent(self, event: QDropEvent | None) -> None:
        if event is None:
            return
        source = self._first_supported_path(event.mimeData())
        if source is None:
            event.ignore()
            return
        if self._apply_icon(source):
            event.acceptProposedAction()
        else:
            event.ignore()

    def paintEvent(self, event: QPaintEvent | None) -> None:
        painter = QPainter(self)

        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect().adjusted(1, 1, -1, -1)

        if self._icon_path is not None and self._icon_path.is_file():
            pixmap = QPixmap(str(self._icon_path))
            if not pixmap.isNull():
                pixmap = self._crop_to_ratio(pixmap)
                scaled = pixmap.scaled(
                    rect.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                x = rect.x() + (rect.width() - scaled.width()) // 2
                y = rect.y() + (rect.height() - scaled.height()) // 2
                image_rect = QRectF(x, y, scaled.width(), scaled.height())
                clip_path = QPainterPath()
                clip_path.addRoundedRect(image_rect, 6, 6)
                painter.setClipPath(clip_path)
                painter.drawPixmap(x, y, scaled)
                painter.end()
                return
        
        painter.setPen(QPen(QColor(150, 150, 150), 1, Qt.PenStyle.DashLine))
        painter.drawRoundedRect(rect, 6, 6)

        painter.drawText(
            rect,
            Qt.AlignmentFlag.AlignCenter,
            "+",
        )
        painter.end()

    def _crop_to_ratio(self, pixmap: QPixmap) -> QPixmap:
        width = pixmap.width()
        height = pixmap.height()
        if width <= 0 or height <= 0:
            return pixmap

        limit = max(float(self.width_height_radio), 1.0)
        if width > height:
            max_width = max(1, min(width, round(height * limit)))
            if max_width < width:
                x = (width - max_width) // 2
                return pixmap.copy(x, 0, max_width, height)
        elif height > width:
            max_height = max(1, min(height, round(width * limit)))
            if max_height < height:
                y = (height - max_height) // 2
                return pixmap.copy(0, y, width, max_height)
        return pixmap

    def _apply_icon(self, source: Path) -> bool:
        suffix = source.suffix.lower()
        if suffix not in _SUPPORTED_SUFFIXES:
            self._show_error("不支持的图片格式")
            return False
        if not self._is_valid_icon_name():
            self._show_error("请先设置合法的 icon_name（不能为空或包含路径/非法字符）")
            return False

        destination = self._build_icon_path(suffix)
        previous_path = self._icon_path
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if source.resolve() != destination.resolve():
                shutil.copy2(source, destination)
        except OSError as exc:
            self._show_error(f"保存图片失败：{exc}")
            return False

        if previous_path is not None and previous_path.suffix.lower() != suffix:
            try:
                previous_path.unlink(missing_ok=True)
            except OSError as exc:
                self._show_error(f"新图片已保存，但删除旧图片失败：{exc}")

        self._icon_path = destination
        self.update()
        return True

    def _build_icon_path(self, suffix: str) -> Path:
        filename = f"{self.icon_prefix}_{self.icon_name}{suffix}"
        return Path(ICON_PATH) / filename

    def _is_valid_icon_name(self) -> bool:
        if not self.icon_name or self.icon_name in {".", ".."}:
            return False
        if Path(self.icon_name).name != self.icon_name:
            return False
        return not any(
            char in _INVALID_FILENAME_CHARS or ord(char) < 32 or ord(char) == 127
            for char in self.icon_name
        )

    def _first_supported_path(self, mime_data: QMimeData | None) -> Path | None:
        if mime_data is None or not mime_data.hasUrls():
            return None
        for url in mime_data.urls():
            if not url.isLocalFile():
                continue
            path = Path(url.toLocalFile())
            if path.is_file() and path.suffix.lower() in _SUPPORTED_SUFFIXES:
                return path
        return None

    def _show_error(self, message: str) -> None:
        QMessageBox.warning(self, "图片选择", message)
