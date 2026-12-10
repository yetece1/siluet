"""Amblem ve hareket: testlerde hareket kapalı, durum değişiklikleri anında."""
from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QLabel

from siluet.ui import motion
from siluet.ui.emblem import ROWS, EmblemWidget, paint_emblem, ridge_progress, row_progress
from siluet.ui.widgets import FadeStack, ProgressRing


def test_motion_off_when_headless(qapp, monkeypatch):
    assert qapp.platformName() == "offscreen"
    assert not motion.enabled()


def test_env_var_disables_motion(monkeypatch):
    monkeypatch.setenv("SILUET_NO_ANIMATION", "1")
    assert not motion.enabled()


def test_intro_schedule_ends_complete():
    assert ridge_progress(0.0, 0) == 0.0 and row_progress(0.0, 0) == 0.0
    assert all(ridge_progress(1.0, i) == 1.0 for i in range(4))
    assert all(row_progress(1.0, i) == 1.0 for i in range(len(ROWS)))
    # Satırlar sırtlardan sonra başlar.
    assert row_progress(0.4, 0) == 0.0 and ridge_progress(0.4, 0) == 1.0


def test_emblem_paints_every_frame(qapp):
    image = QImage(64, 64, QImage.Format_ARGB32)
    for mode in ("light", "dark"):
        for step in range(11):
            image.fill(QColor(0, 0, 0, 0))
            p = QPainter(image)
            paint_emblem(p, QRectF(0, 0, 64, 64), mode, t=step / 10, check=step / 10)
            p.end()
    assert image.pixelColor(32, 32).alpha() > 0


def test_emblem_widget_shows_final_state_without_motion(qtbot):
    widget = EmblemWidget(48, intro_on_show=True)
    qtbot.addWidget(widget)
    widget.show()
    assert widget._t == 1.0
    widget.play_done()
    assert widget._check == 1.0 and widget._rows == 1.0


def test_fade_stack_switches_immediately(qtbot):
    stack = FadeStack()
    qtbot.addWidget(stack)
    pages = [QLabel(str(i)) for i in range(3)]
    for page in pages:
        stack.addWidget(page)
    stack.show()
    stack.setCurrentIndex(2)
    assert stack.currentIndex() == 2 and pages[2].graphicsEffect() is None
    stack.setCurrentWidget(pages[1])
    assert stack.currentWidget() is pages[1]
    stack.set_current(pages[0], animate=False)
    assert stack.currentIndex() == 0


def test_progress_ring_jumps_to_value_without_motion(qtbot):
    ring = ProgressRing()
    qtbot.addWidget(ring)
    ring.set_progress(3, 4)
    assert ring.shown == 0.75
    ring.set_progress(0, 4)
    assert ring.shown == 0.0
