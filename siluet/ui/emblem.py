"""Amblem: parmak izinin sol yarısı, sırt uçları sağa düz tablo satırları olarak uzar.

Geometri `packaging/emblem-*.svg` ile birebir aynıdır (128 birimlik görünüm kutusu); burada
QPainter ile çizilir ki açılış animasyonu sırtları tek tek, ardından satırları çizebilsin.
SVG eklentisine veya QtSvg modülüne bağımlılık yoktur.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import motion
from .theme import current_mode, tokens

VIEW = 128.0
CENTER = QPointF(58, 64)
STROKE = 5.0

# Sırtlar içten dışa: (yarıçap, [(başlangıç açısı, tarama)]) — Qt açıları, derece, saat yönü tersine.
_A2_TOP = math.degrees(math.atan2(64 - 54.0, 40.6 - 58))           # (40.6, 54.0)
_A2_BOTTOM = 360 + math.degrees(math.atan2(64 - 66.8, 38.2 - 58))  # (38.2, 66.8)
RIDGES: tuple[tuple[float, tuple[tuple[float, float], ...]], ...] = (
    (10, ((90, 180),)),
    (20, ((90, _A2_TOP - 90), (_A2_BOTTOM, 270 - _A2_BOTTOM))),
    (30, ((90, 180),)),
    (40, ((90, 180),)),
)
# Tablo satırları: (y, başlangıç x, bitiş x) — yukarıdan aşağı.
ROWS: tuple[tuple[float, float, float], ...] = (
    (24, 58, 98), (34, 58, 88), (44, 58, 102), (54, 58, 82), (64, 54, 94),
    (74, 58, 102), (84, 58, 88), (94, 58, 98), (104, 58, 80),
)

RIDGE_TOP, RIDGE_BOTTOM = "#f4704d", "#c9432a"
ROW_START = "#e35536"
TILE = {"dark": ("#24242b", "#0d0d10"), "light": ("#fffdf9", "#ebe6dc")}
INK = {"dark": "#ece8e1", "light": "#18171b"}


def _ease(value: float) -> float:
    value = min(max(value, 0.0), 1.0)
    return 1 - (1 - value) ** 3


def _window(t: float, start: float, length: float) -> float:
    return _ease((t - start) / length) if length > 0 else float(t >= start)


def ridge_progress(t: float, index: int) -> float:
    """Açılışta index'inci sırtın çizilmiş oranı (sırtlar 0–0.55 arasında sırayla)."""
    return _window(t, index * 0.1, 0.25)


def row_progress(t: float, index: int) -> float:
    """Açılışta index'inci satırın uzama oranı (satırlar 0.45–1.0 arasında sırayla)."""
    return _window(t, 0.45 + index * 0.03, 0.31)


def paint_emblem(p: QPainter, rect: QRectF, mode: str | None = None, t: float = 1.0, tile: bool = True,
                 rows: float | None = None, check: float = 0.0) -> None:
    """Amblemi rect içine çizer. t: açılış ilerlemesi (0–1); rows: satırların ayrıca uzama
    oranı (None ise t'den türer); check: tamam rozetinin görünürlüğü (0–1)."""
    mode = mode or current_mode()
    side = min(rect.width(), rect.height())
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(rect.center().x() - side / 2, rect.center().y() - side / 2)
    p.scale(side / VIEW, side / VIEW)

    if tile:
        top, bottom = TILE[mode]
        gradient = QLinearGradient(4, 4, 124, 124)
        gradient.setColorAt(0, QColor(top))
        gradient.setColorAt(1, QColor(bottom))
        p.setPen(QPen(QColor(tokens()["line"]), 0.8))
        p.setBrush(gradient)
        p.drawRoundedRect(QRectF(4, 4, 120, 120), 30, 30)

    for index, (radius, arcs) in enumerate(RIDGES):
        amount = ridge_progress(t, index)
        if amount <= 0:
            continue
        box = QRectF(CENTER.x() - radius, CENTER.y() - radius, 2 * radius, 2 * radius)
        for start, sweep in arcs:
            path = QPainterPath()
            path.arcMoveTo(box, start)
            path.arcTo(box, start, sweep * amount)
            bounds = path.boundingRect()
            gradient = QLinearGradient(0, bounds.top(), 0, max(bounds.bottom(), bounds.top() + 1))
            gradient.setColorAt(0, QColor(RIDGE_TOP))
            gradient.setColorAt(1, QColor(RIDGE_BOTTOM))
            p.setOpacity(min(1.0, amount * 2))
            p.setPen(QPen(gradient, STROKE, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
    p.setOpacity(1.0)

    ink = QColor(INK[mode])
    fade = QLinearGradient(58, 0, 106, 0)
    fade.setColorAt(0, QColor(ROW_START))
    fade.setColorAt(0.55, ink)
    fade.setColorAt(1, ink)
    for index, (y, x0, x1) in enumerate(ROWS):
        amount = row_progress(t, index) if rows is None else _window(rows, index * 0.04, 0.68)
        if amount <= 0:
            continue
        p.setPen(QPen(fade, STROKE, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x0, y), QPointF(x0 + (x1 - x0) * amount, y))

    if check > 0:
        tok = tokens()
        scale = QEasingCurve(QEasingCurve.OutBack).valueForProgress(min(check, 1.0))
        p.translate(104, 104)
        p.scale(scale, scale)
        p.setPen(QPen(QColor(tok["bg"]), 4))
        p.setBrush(QColor(tok["ok"]))
        p.drawEllipse(QPointF(0, 0), 18, 18)
        mark = QPainterPath(QPointF(-8, 0.5))
        mark.lineTo(-2.5, 6)
        mark.lineTo(8.5, -5.5)
        p.setPen(QPen(QColor(tok["bg"]), 4.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(mark)
    p.restore()


class EmblemWidget(QWidget):
    """Amblemi çizen bileşen. play_intro(): sırtlar sırayla, sonra satırlar (~1.2 sn);
    play_done(): satırlar yeniden uzar ve tamam rozeti belirir. Animasyon kapalıysa son
    hâl hemen çizilir."""

    INTRO_MS = 1200
    DONE_MS = 900

    def __init__(self, size: int, tile: bool = True, intro_on_show: bool = False, parent=None) -> None:
        super().__init__(parent)
        self._size = size
        self._tile = tile
        self._t = 1.0
        self._rows: float | None = None
        self._check = 0.0
        self._intro_pending = intro_on_show
        self.setFixedSize(size, size)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._anim = QVariantAnimation(self)
        self._anim.valueChanged.connect(self._on_value)
        self._mode = "intro"

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._size, self._size)

    def _on_value(self, value) -> None:
        value = float(value)
        if self._mode == "intro":
            self._t = value
        else:
            self._rows = min(value / 0.7, 1.0)
            self._check = max(0.0, (value - 0.55) / 0.45)
        self.update()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._intro_pending:
            self._intro_pending = False
            self.play_intro()

    def play_intro(self) -> None:
        self._anim.stop()
        self._mode = "intro"
        self._rows, self._check = None, 0.0
        if not motion.enabled():
            self._t = 1.0
            self.update()
            return
        self._t = 0.0
        self._anim.setDuration(self.INTRO_MS)
        self._anim.setEasingCurve(QEasingCurve.Linear)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def play_done(self) -> None:
        self._anim.stop()
        self._mode = "done"
        self._t = 1.0
        if not motion.enabled():
            self._rows, self._check = 1.0, 1.0
            self.update()
            return
        self._rows, self._check = 0.0, 0.0
        self._anim.setDuration(self.DONE_MS)
        self._anim.setEasingCurve(QEasingCurve.Linear)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def show_done(self) -> None:
        """Tamam rozetli son hâl, animasyonsuz."""
        self._anim.stop()
        self._mode = "done"
        self._t, self._rows, self._check = 1.0, 1.0, 1.0
        self.update()

    def show_plain(self) -> None:
        """Rozetsiz, tam çizilmiş hâl."""
        self._anim.stop()
        self._mode = "intro"
        self._t, self._rows, self._check = 1.0, None, 0.0
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        paint_emblem(p, QRectF(self.rect()), t=self._t, tile=self._tile, rows=self._rows, check=self._check)
        p.end()
