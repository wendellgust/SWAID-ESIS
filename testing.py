from pathlib import Path

import numpy as np
from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget


def _load_logo():
    path = Path(__file__).parent / "LogoFeup.tif"
    if not path.exists():
        return None
    try:
        img = Image.open(path).convert("RGB")
        arr = np.array(img, dtype=np.uint8)
        h, w = arr.shape[:2]
        qimg = QImage(arr.data, w, h, w * 3, QImage.Format_RGB888).copy()
        return QPixmap.fromImage(qimg)
    except Exception:
        return None

_TARGET_FPS = 20
_GOOD_LATENCY_MS = 200
_BAD_LATENCY_MS = 1000


def _mono(size, bold=False):
    f = QFont("Arial", size)
    f.setStyleHint(QFont.Monospace)
    if bold:
        f.setWeight(QFont.Bold)
    return f


class TestingOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setVisible(False)
        self.camera_fps = 0.0
        self.tracking_fps = 0.0
        self.camera_to_ui_ms = 0.0
        self._logo = _load_logo()

    def update_stats(self, camera_fps, tracking_fps, camera_to_ui_ms):
        if self.parent():
            self.setGeometry(self.parent().rect())
        self.camera_fps = camera_fps
        self.tracking_fps = tracking_fps
        self.camera_to_ui_ms = camera_to_ui_ms
        if self.isVisible():
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w, h = self.width(), self.height()

        painter.fillRect(self.rect(), QColor(2, 2, 5, 235))

        # Title
        painter.setPen(QColor("#00d9e8"))
        painter.setFont(_mono(28, bold=True))
        painter.drawText(QRectF(0, 28, w, 64), Qt.AlignCenter, "PERFORMANCE TESTING")

        # Logo (top-right corner)
        if self._logo and not self._logo.isNull():
            logo_h = 58
            logo_w = int(logo_h * self._logo.width() / self._logo.height())
            margin = 18
            painter.drawPixmap(w - logo_w - margin, margin, logo_w, logo_h, self._logo)

        # Divider
        painter.setPen(QPen(QColor("#1a2030"), 1))
        painter.drawLine(60, 102, w - 60, 102)

        metrics = [
            {
                "label": "Camera FPS",
                "value": self.camera_fps,
                "unit": "fps",
                "bar_max": _TARGET_FPS,
                "good": 25.0,
                "bad": 15.0,
                "lower_is_better": False,
            },
            {
                "label": "Hand Tracking FPS",
                "value": self.tracking_fps,
                "unit": "fps",
                "bar_max": _TARGET_FPS,
                "good": 25.0,
                "bad": 15.0,
                "lower_is_better": False,
            },
            {
                "label": "Camera → UI Delay",
                "value": self.camera_to_ui_ms,
                "unit": "ms",
                "bar_max": _BAD_LATENCY_MS,
                "good": _GOOD_LATENCY_MS,
                "bad": _BAD_LATENCY_MS,
                "lower_is_better": True,
            },
        ]

        label_x = 80
        value_x = 400
        unit_x = 540
        bar_w = 220
        bar_h = 12
        bar_x = w - 80 - bar_w
        row_h = 110
        y0 = 148

        for i, m in enumerate(metrics):
            y = y0 + i * row_h
            v = m["value"]
            lower = m["lower_is_better"]

            if lower:
                color = "#00ff25" if v <= m["good"] else "#ff8500" if v <= m["bad"] else "#ff0038"
            else:
                color = "#00ff25" if v >= m["good"] else "#ff8500" if v >= m["bad"] else "#ff0038"

            # Label
            painter.setPen(QColor("#6677aa"))
            painter.setFont(_mono(15))
            painter.drawText(QRectF(label_x, y, 300, 44), Qt.AlignVCenter | Qt.AlignLeft, m["label"])

            # Large value
            painter.setPen(QColor(color))
            painter.setFont(_mono(32, bold=True))
            painter.drawText(QRectF(value_x, y - 6, 130, 52), Qt.AlignVCenter | Qt.AlignRight, f"{v:.1f}")

            # Unit
            painter.setPen(QColor("#445566"))
            painter.setFont(_mono(14))
            painter.drawText(QRectF(unit_x, y, 60, 44), Qt.AlignVCenter | Qt.AlignLeft, m["unit"])

            # Progress bar (track)
            bar_y = y + 50
            painter.setBrush(QColor("#111820"))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h), 5, 5)

            fill = min(1.0, v / max(1.0, m["bar_max"]))

            if fill > 0:
                painter.setBrush(QColor(color))
                painter.drawRoundedRect(QRectF(bar_x, bar_y, bar_w * fill, bar_h), 5, 5)

            # Target tick
            target_x = bar_x + bar_w * min(1.0, m["good"] / max(1.0, m["bar_max"]))
            painter.setPen(QPen(QColor("#ffffff40"), 1))
            painter.drawLine(int(target_x), bar_y - 2, int(target_x), bar_y + bar_h + 2)

        # Footer hint
        painter.setPen(QColor("#334455"))
        painter.setFont(_mono(13))
        painter.drawText(QRectF(0, h - 46, w, 30), Qt.AlignCenter, "Press  [I]  to close")
