"""Başlangıç ekranı: yeni proje, proje aç, son projeler."""
from __future__ import annotations

import html
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget,
)

from . import icons, motion
from .emblem import EmblemWidget
from .i18n import t
from .theme import tokens


def eyebrow(text: str) -> QLabel:
    label = QLabel(text.upper())
    label.setObjectName("eyebrow")
    return label


def rule() -> QFrame:
    line = QFrame()
    line.setObjectName("rule")
    return line


def headline_html(tagline: str, accent_word: str, accent: str) -> str:
    """Başlık iki satır: virgülden sonra satır atlanır, vurgu kelimesi zinober."""
    text = html.escape(tagline)
    first, sep, rest = text.partition(", ")
    if sep:
        text = f"{first},<br>{rest}"
    word = html.escape(accent_word)
    if word and word in text:
        text = text.replace(word, f'<span style="color:{accent}">{word}</span>', 1)
    return text


class ActionCard(QPushButton):
    """İki satırlı büyük eylem düğmesi: numara, başlık ve açıklama."""

    def __init__(self, icon_name: str, title: str, hint: str, primary: bool = False) -> None:
        super().__init__()
        tok = tokens()
        self.setObjectName("action_card")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(150)
        layout = QGridLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setVerticalSpacing(6)
        tile = QLabel()
        tile.setFixedSize(44, 44)
        tile.setAlignment(Qt.AlignCenter)
        self.setProperty("primary", primary)
        tile.setPixmap(icons.pixmap(icon_name, tok["on_accent"] if primary else tok["ink"], 20))
        if primary:
            tile.setObjectName("accent_tile")
            tile.setStyleSheet("border-radius: 14px;")
        else:
            tile.setStyleSheet(f"background: {tok['sunken']}; border-radius: 14px;")
        heading = QLabel(title)
        heading.setObjectName("h2")
        detail = QLabel(hint)
        detail.setObjectName("muted")
        detail.setWordWrap(True)
        arrow = QLabel()
        arrow.setPixmap(icons.pixmap("arrow_right", tok["muted"], 18))
        for widget in (tile, heading, detail, arrow):
            widget.setAttribute(Qt.WA_TransparentForMouseEvents)
        layout.addWidget(tile, 0, 0, Qt.AlignLeft)
        layout.addWidget(arrow, 0, 1, Qt.AlignRight | Qt.AlignTop)
        layout.setRowMinimumHeight(1, 10)
        layout.addWidget(heading, 2, 0, 1, 2)
        layout.addWidget(detail, 3, 0, 1, 2)
        self.title = heading.text()

    def text(self) -> str:  # testler ve erişilebilirlik için başlık
        return self.title


class StartView(QWidget):
    create_requested = Signal()
    open_requested = Signal()
    recent_selected = Signal(Path)

    def __init__(self, parent: QWidget | None = None, intro: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("content")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(52, 40, 56, 36)
        outer.setSpacing(0)
        hero = QHBoxLayout()
        hero.setSpacing(34)
        # Amblem kahraman öğesi: arkasında zinober ışıma; açılışta sırtlar sırayla çizilir,
        # ardından tablo satırları uzar.
        self.emblem = EmblemWidget(140, intro_on_show=intro)
        motion.glow(self.emblem, blur=70, y=14)
        hero.addWidget(self.emblem, 0, Qt.AlignVCenter)
        words = QVBoxLayout()
        words.setSpacing(0)
        words.addStretch(1)
        hero_eyebrow = QLabel(t("start.eyebrow").upper())
        hero_eyebrow.setObjectName("hero_eyebrow")
        words.addWidget(hero_eyebrow)
        words.addSpacing(8)
        self.headline = QLabel(headline_html(t("app.tagline"), t("app.tagline_accent"), tokens()["accent"]))
        self.headline.setObjectName("display")
        self.headline.setTextFormat(Qt.RichText)
        self.headline.setWordWrap(True)
        words.addWidget(self.headline)
        words.addSpacing(10)
        description = QLabel(t("app.description"))
        description.setObjectName("muted")
        description.setWordWrap(True)
        description.setMaximumWidth(620)
        # Ayrı satırda: dikey yerleşim, çocuklarının en dar azami genişliğiyle sınırlanır.
        description_row = QHBoxLayout()
        description_row.addWidget(description, 1)
        description_row.addStretch(0)
        words.addLayout(description_row)
        words.addStretch(1)
        hero.addLayout(words, 1)
        outer.addLayout(hero)
        outer.addSpacing(30)

        actions = QHBoxLayout()
        actions.setSpacing(14)
        self.new_button = ActionCard("plus", t("start.new"), t("start.new_hint"), primary=True)
        self.open_button = ActionCard("folder", t("start.open"), t("start.open_hint"))
        actions.addWidget(self.new_button)
        actions.addWidget(self.open_button)
        motion.lift_on_hover(self.new_button, accent=True)
        motion.lift_on_hover(self.open_button)
        outer.addLayout(actions)
        outer.addSpacing(40)

        outer.addWidget(eyebrow(t("start.recent")))
        outer.addSpacing(8)
        self.recent_list = QListWidget()
        self.recent_list.setIconSize(QSize(18, 18))
        self.recent_list.setObjectName("recent")
        self.recent_list.setFrameShape(QFrame.NoFrame)
        self.recent_list.setCursor(Qt.PointingHandCursor)
        self.recent_empty = QLabel(t("start.recent_empty"))
        self.recent_empty.setObjectName("muted")
        self.recent_empty.setContentsMargins(0, 12, 0, 0)
        outer.addWidget(self.recent_list)
        outer.addWidget(self.recent_empty)
        outer.addStretch(1)

        self.new_button.clicked.connect(self.create_requested)
        self.open_button.clicked.connect(self.open_requested)
        self.recent_list.itemActivated.connect(self._emit_recent)
        self.recent_list.itemClicked.connect(self._emit_recent)

    def _emit_recent(self, item: QListWidgetItem) -> None:
        self.recent_selected.emit(Path(item.data(Qt.UserRole)))

    def set_recent(self, paths: list[Path]) -> None:
        self.recent_list.clear()
        for path in paths:
            item = QListWidgetItem(icons.icon("folder", tokens()["muted"], 18), f"{path.name}\n{path.parent}")
            item.setData(Qt.UserRole, str(path))
            item.setToolTip(str(path))
            self.recent_list.addItem(item)
        self.recent_list.setVisible(bool(paths))
        self.recent_empty.setVisible(not paths)
        row = self.recent_list.sizeHintForRow(0) if paths else 0
        self.recent_list.setFixedHeight(min(len(paths), 6) * max(row, 52) + 4)
