from PySide6.QtCore import QPointF, QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy

ARROW_KEYS = {
    Qt.Key_Left: (-0.02, 0.0),
    Qt.Key_Right: (0.02, 0.0),
    Qt.Key_Up: (0.0, -0.02),
    Qt.Key_Down: (0.0, 0.02),
}


class CropPreview(QLabel):
    """Picture that fills its space and can be moved with the mouse or arrow keys."""

    # Movement to the right and down, as a fraction of the picture's size
    moved = Signal(float, float)

    def __init__(self, text: str):
        super().__init__(text)
        self.last_position: QPointF | None = None
        self.picture = QPixmap()
        # Without this, a picture would keep the window from getting smaller.
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)

    def show_picture(self, picture: QPixmap) -> None:
        self.picture = picture
        ratio = self.devicePixelRatio()
        fitted = picture.scaled(
            (self.contentsRect().size() - QSize(10, 10)) * ratio,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        fitted.setDevicePixelRatio(ratio)
        self.setPixmap(fitted)

    def show_message(self, text: str) -> None:
        self.picture = QPixmap()
        self.setText(text)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self.picture.isNull():
            self.show_picture(self.picture)

    def set_movable(self, movable: bool) -> None:
        self.setFocusPolicy(Qt.StrongFocus if movable else Qt.NoFocus)
        if movable:
            self.setCursor(Qt.OpenHandCursor)
        else:
            self.unsetCursor()
            self.last_position = None

    def is_movable(self) -> bool:
        return self.focusPolicy() != Qt.NoFocus and not self.pixmap().isNull()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.is_movable():
            self.last_position = event.position()

    def mouseMoveEvent(self, event):
        if self.last_position is None:
            return
        change = event.position() - self.last_position
        self.last_position = event.position()
        size = self.pixmap().deviceIndependentSize()
        self.moved.emit(change.x() / size.width(), change.y() / size.height())

    def mouseReleaseEvent(self, event):
        self.last_position = None

    def keyPressEvent(self, event):
        if event.key() in ARROW_KEYS and self.is_movable():
            self.moved.emit(*ARROW_KEYS[event.key()])
        else:
            super().keyPressEvent(event)
