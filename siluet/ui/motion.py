"""Hareket: kısa, girdiyi hiç engellemeyen geçişler ve derinlik yardımcıları.

Kurallar: her animasyon en çok ~400 ms sürer; durum değişikliği (sayfa, değer) hemen
uygulanır, animasyon yalnız görünüşü yetiştirir. Hareket şu durumlarda kapalıdır:
SILUET_NO_ANIMATION=1, ekransız/minimal Qt platformu (testler, ekran görüntüsü aracı)
ve işletim sistemi arayüz efektlerini kapattıysa (Windows, macOS).
"""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import (
    QAbstractAnimation, QEasingCurve, QEvent, QObject, QParallelAnimationGroup, QPoint, QPropertyAnimation,
    QSequentialAnimationGroup, Qt, QVariantAnimation,
)
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QWidget

from .theme import tokens

FAST, MEDIUM, SLOW = 160, 260, 380
_HEADLESS = {"offscreen", "minimal", "vnc"}


def enabled() -> bool:
    """Hareket açık mı? Her çağrıda yeniden bakılır (ortam değişkeni sonradan değişebilir)."""
    if os.environ.get("SILUET_NO_ANIMATION", "").strip() not in {"", "0"}:
        return False
    app = QApplication.instance()
    if app is None or app.platformName() in _HEADLESS:
        return False
    # Linux'ta genel tema bu ayarı hiç bildirmez (hep kapalı görünür); orada yalnız ortam değişkeni geçerli.
    if sys.platform in {"win32", "darwin"} and not QApplication.isEffectEnabled(Qt.UIEffect.UI_General):
        return False
    return True


# -- sayfa geçişi --
def slide_in(widget: QWidget, direction: int, distance: int = 28, duration: int = MEDIUM) -> None:
    """Yeni görünen sayfayı yandan kaydırıp soldurarak getirir. direction: +1 sağdan, -1 soldan."""
    previous = getattr(widget, "_siluet_transition", None)
    if previous is not None:
        previous.stop()
        _finish_slide(widget)
    if not enabled() or direction == 0 or not widget.isVisible():
        return
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    home = widget.pos()
    group = QParallelAnimationGroup(widget)
    fade = QPropertyAnimation(effect, b"opacity", group)
    fade.setDuration(duration)
    fade.setStartValue(0.0)
    fade.setEndValue(1.0)
    fade.setEasingCurve(QEasingCurve.OutCubic)
    slide = QPropertyAnimation(widget, b"pos", group)
    slide.setDuration(duration)
    slide.setStartValue(home + QPoint(direction * distance, 0))
    slide.setEndValue(home)
    slide.setEasingCurve(QEasingCurve.OutCubic)
    group.addAnimation(fade)
    group.addAnimation(slide)
    group.finished.connect(lambda w=widget: _finish_slide(w))
    widget._siluet_transition = group
    widget._siluet_home = home
    widget.move(home + QPoint(direction * distance, 0))
    group.start()


def _finish_slide(widget: QWidget) -> None:
    widget._siluet_transition = None
    home = getattr(widget, "_siluet_home", None)
    if home is not None:
        widget.move(home)
    if isinstance(widget.graphicsEffect(), QGraphicsOpacityEffect):
        widget.setGraphicsEffect(None)


# -- sıralı beliriş --
def stagger(widgets: list[QWidget], step: int = 45, duration: int = 220) -> None:
    """Parçaları sırayla soldurarak belirtir (toplam ≤ ~400 ms). Kendi efekti (ör. gölgesi)
    olan parçalara dokunulmaz; tek widget'ta yalnız bir grafik efekti olabilir."""
    if not enabled():
        return
    widgets = [w for w in widgets if w.isVisible() and w.graphicsEffect() is None]
    if not widgets:
        return
    step = min(step, max(0, (400 - duration) // max(len(widgets) - 1, 1)))
    for index, widget in enumerate(widgets):
        fade_in(widget, index * step, duration)


def fade_in(widget: QWidget, delay: int, duration: int = 220) -> None:
    """Widget'ı delay ms sonra soldurarak belirtir; bitince efekt kaldırılır."""
    if not enabled() or widget.graphicsEffect() is not None:
        return
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    sequence = QSequentialAnimationGroup(widget)
    if delay > 0:
        sequence.addPause(delay)
    fade = QPropertyAnimation(effect, b"opacity")
    fade.setDuration(duration)
    fade.setStartValue(0.0)
    fade.setEndValue(1.0)
    fade.setEasingCurve(QEasingCurve.OutCubic)
    sequence.addAnimation(fade)
    sequence.finished.connect(lambda w=widget, e=effect: _drop_effect(w, e))
    sequence.start(QAbstractAnimation.DeleteWhenStopped)


def _drop_effect(widget: QWidget, effect) -> None:
    if widget.graphicsEffect() is effect:
        widget.setGraphicsEffect(None)


# -- derinlik: yumuşak gölge ve üzerine gelince kalkma --
def shadow(widget: QWidget, blur: float = 22, y: float = 4, strength: float = 1.0) -> QGraphicsDropShadowEffect:
    """Widget'a tema renginde yumuşak bir gölge verir."""
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y)
    effect.setColor(shadow_color(strength))
    widget.setGraphicsEffect(effect)
    return effect


def glow(widget: QWidget, blur: float = 60, y: float = 10, strength: float = 1.0) -> QGraphicsDropShadowEffect:
    """Zinober ışıma: vurgu renginde, yumuşak ve geniş bir gölge (amblemin arkası gibi)."""
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y)
    effect.setColor(shadow_color(strength * 1.5, accent=True))
    widget.setGraphicsEffect(effect)
    return effect


def shadow_color(strength: float = 1.0, accent: bool = False) -> QColor:
    tok = tokens()
    color = QColor(tok["accent"] if accent else tok["shadow"])
    base = QColor(tok["shadow"]).alphaF()
    color.setAlphaF(min(1.0, base * strength) if not accent else min(1.0, 0.32 * strength))
    return color


class HoverLift(QObject):
    """Üzerine gelince gölgeyi büyütüp hafifçe vurgu rengine kaydırır (≤ 200 ms)."""

    def __init__(self, widget: QWidget, rest: tuple[float, float] = (22, 5), lifted: tuple[float, float] = (34, 10),
                 accent: bool = False, accent_rest: bool = False) -> None:
        super().__init__(widget)
        self.widget = widget
        self.rest, self.lifted, self.accent, self.accent_rest = rest, lifted, accent, accent_rest
        self.effect = shadow(widget, rest[0], rest[1])
        self._value = 0.0
        self._apply(0.0)
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(FAST + 40)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._apply)
        widget.installEventFilter(self)

    def _apply(self, value) -> None:
        self._value = float(value)
        v = self._value
        self.effect.setBlurRadius(self.rest[0] + (self.lifted[0] - self.rest[0]) * v)
        self.effect.setOffset(0, self.rest[1] + (self.lifted[1] - self.rest[1]) * v)
        rest_color = shadow_color(0.7, accent=True) if self.accent_rest else shadow_color(1.0)
        if self.accent:
            target = shadow_color(1.0, accent=True)
            color = QColor(
                round(rest_color.red() + (target.red() - rest_color.red()) * v),
                round(rest_color.green() + (target.green() - rest_color.green()) * v),
                round(rest_color.blue() + (target.blue() - rest_color.blue()) * v),
            )
            color.setAlphaF(rest_color.alphaF() + (target.alphaF() - rest_color.alphaF()) * v)
        else:
            color = shadow_color(1.0 + 0.5 * v)
        if not self.widget.isEnabled():
            color.setAlphaF(color.alphaF() * 0.3)
        self.effect.setColor(color)

    def _go(self, target: float) -> None:
        if not enabled():
            self.anim.stop()
            self._apply(target)
            return
        self.anim.stop()
        self.anim.setStartValue(self._value)
        self.anim.setEndValue(target)
        self.anim.start()

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        kind = event.type()
        if kind == QEvent.Enter and self.widget.isEnabled():
            self._go(1.0)
        elif kind == QEvent.Leave:
            self._go(0.0)
        elif kind == QEvent.EnabledChange:
            self._go(1.0 if self.widget.isEnabled() and self.widget.underMouse() else 0.0)
            self._apply(self._value)
        elif kind == QEvent.MouseButtonPress:
            self._go(0.35)
        elif kind == QEvent.MouseButtonRelease:
            self._go(1.0 if self.widget.underMouse() else 0.0)
        return False


def lift_on_hover(widget: QWidget, **kwargs) -> HoverLift:
    return HoverLift(widget, **kwargs)


class ValueTween(QObject):
    """Sayısal bir değeri hedefe yumuşakça yaklaştırır; her adımda callback(değer) çağrılır."""

    def __init__(self, callback, duration: int = SLOW - 80, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.callback = callback
        self.value = 0.0
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(duration)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._step)

    def _step(self, value) -> None:
        self.value = float(value)
        self.callback(self.value)

    def set_target(self, target: float, animate: bool = True) -> None:
        self.anim.stop()
        if not animate or not enabled() or target < self.value:
            self.value = float(target)
            self.callback(self.value)
            return
        self.anim.setStartValue(self.value)
        self.anim.setEndValue(float(target))
        self.anim.start()

    def is_running(self) -> bool:
        return self.anim.state() == QAbstractAnimation.Running
