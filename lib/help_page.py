# -*- coding: utf-8 -*-
"""Página de ayuda global de la aplicación (Q-021, issue #11).

Una sola página con los temas de todas las áreas —crear, interfaz, artefactos,
nombres, compilar, aislar, blindar, actualizar, comandos, reportar y glosario—,
un índice que salta a cada tema y un buscador que filtra por título y cuerpo.
Los textos viven en ``lang/*.json`` bajo ``help.*`` para que se traduzcan como
el resto de la interfaz; aquí sólo se decide qué temas hay y cómo se pintan.

Todo el color sale de ``lib/design_tokens``.
"""

from __future__ import annotations

import html
from typing import Dict, List, Tuple

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import (
        QFrame,
        QLabel,
        QLineEdit,
        QScrollArea,
        QVBoxLayout,
        QWidget,
    )

    PYQT6_AVAILABLE = True
except ImportError:  # pragma: no cover - entorno sin Qt (CLI headless)
    PYQT6_AVAILABLE = False

    class QWidget:  # type: ignore[no-redef]
        def __init__(self, *args, **kwargs):
            pass


from lib.design_tokens import (
    ACCENT,
    CONTENT_PADDING,
    LIGHT_TEXT,
    LIGHT_TEXT_MUTED,
    TEXT,
    TEXT_DIM,
    TEXT_SOFT,
    card_qss,
    input_qss,
    scrollbar_qss,
    theme_is_dark,
)
from lib.i18n import tr
from lib.fluent_theme import apply_widget_style
from lib.page_action_bar import install_page_action_bar


def _intro_qss(dark: "bool | None" = None) -> str:
    dark = theme_is_dark() if dark is None else bool(dark)
    return f"color:{TEXT_DIM if dark else LIGHT_TEXT_MUTED};font-size:12px;"


def _empty_qss(dark: "bool | None" = None) -> str:
    dark = theme_is_dark() if dark is None else bool(dark)
    return f"color:{TEXT_DIM if dark else LIGHT_TEXT_MUTED};font-size:13px;"


def _card_title_qss(dark: "bool | None" = None) -> str:
    dark = theme_is_dark() if dark is None else bool(dark)
    return f"color:{TEXT if dark else LIGHT_TEXT};font-size:15px;font-weight:600;"


def _body_qss(dark: "bool | None" = None) -> str:
    dark = theme_is_dark() if dark is None else bool(dark)
    return f"color:{TEXT_SOFT if dark else LIGHT_TEXT_MUTED};font-size:13px;"

#: Temas de la ayuda, en el orden en que aparecen.
TOPIC_IDS: Tuple[str, ...] = (
    "start",
    "interface",
    "artifacts",
    "naming",
    "build",
    "sandbox",
    "harden",
    "updates",
    "cli",
    "report",
    "glossary",
)


class HelpPage(QWidget):
    """Ayuda de toda la aplicación con buscador por tema."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HelpPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(
            CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING
        )
        outer.setSpacing(10)

        self.action_bar, self.bar_title = install_page_action_bar(
            outer, tr("sidebar.help")
        )

        self.search_input = QLineEdit()
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setPlaceholderText(tr("help.search_placeholder"))
        apply_widget_style(self.search_input, input_qss)
        self.search_input.textChanged.connect(self._apply_filter)
        outer.addWidget(self.search_input)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.scroll.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}" + scrollbar_qss()
        )
        # Sin esto el viewport pinta el color base de la paleta y deja una
        # banda distinta del resto de la página (mismo defecto que issue #10).
        self.scroll.viewport().setAutoFillBackground(False)
        self.scroll.viewport().setStyleSheet("background:transparent;")
        outer.addWidget(self.scroll, 1)

        body = QWidget()
        body.setObjectName("HelpBody")
        body.setStyleSheet("background:transparent;")
        self.scroll.setWidget(body)

        self._body_layout = QVBoxLayout(body)
        self._body_layout.setContentsMargins(0, 0, 0, 0)
        self._body_layout.setSpacing(16)

        self.intro_label = QLabel(tr("help.intro"))
        self.intro_label.setWordWrap(True)
        apply_widget_style(self.intro_label, _intro_qss)
        self._body_layout.addWidget(self.intro_label)

        self.index_label = QLabel()
        self.index_label.setObjectName("HelpIndex")
        self.index_label.setWordWrap(True)
        self.index_label.setTextFormat(Qt.TextFormat.RichText)
        self.index_label.setOpenExternalLinks(False)
        self.index_label.linkActivated.connect(self._jump_to)
        apply_widget_style(self.index_label, _intro_qss)
        self._body_layout.addWidget(self.index_label)

        self._cards: Dict[str, Tuple[QFrame, QLabel, QLabel]] = {}
        for topic_id in TOPIC_IDS:
            self._cards[topic_id] = self._build_card(topic_id)
        self._render_index()

        self.empty_label = QLabel(tr("help.empty"))
        self.empty_label.setWordWrap(True)
        apply_widget_style(self.empty_label, _empty_qss)
        self.empty_label.setVisible(False)
        self._body_layout.addWidget(self.empty_label)
        self._body_layout.addStretch(1)

    # ── construcción ────────────────────────────────────────────────────────

    def _build_card(self, topic_id: str) -> Tuple[QFrame, QLabel, QLabel]:
        card = QFrame()
        card.setObjectName(f"HelpCard_{topic_id}")
        apply_widget_style(card, card_qss)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)

        title = QLabel(tr(f"help.topics.{topic_id}.title"))
        title.setWordWrap(True)
        apply_widget_style(title, _card_title_qss)
        layout.addWidget(title)

        body = QLabel(tr(f"help.topics.{topic_id}.body"))
        body.setWordWrap(True)
        apply_widget_style(body, _body_qss)
        layout.addWidget(body)

        self._body_layout.addWidget(card)
        return card, title, body

    # ── índice ──────────────────────────────────────────────────────────────

    def _render_index(self, visible_ids: "List[str] | None" = None) -> None:
        ids = list(self._cards) if visible_ids is None else list(visible_ids)
        if not ids:
            self.index_label.setVisible(False)
            return
        links = " · ".join(
            f'<a href="{topic_id}" style="color:{ACCENT};text-decoration:none;">'
            f"{html.escape(self._cards[topic_id][1].text())}</a>"
            for topic_id in ids
        )
        self.index_label.setText(f"{html.escape(tr('help.index'))}: {links}")
        self.index_label.setVisible(True)

    def _jump_to(self, topic_id: str) -> None:
        entry = self._cards.get(topic_id)
        if entry is None:
            return
        card = entry[0]
        if card.isHidden() and self.search_input.text():
            self.search_input.clear()
        bar = self.scroll.verticalScrollBar()
        bar.setValue(max(bar.minimum(), card.y() - 8))

    # ── buscador ────────────────────────────────────────────────────────────

    def _apply_filter(self, text: str = "") -> None:
        needle = (text or "").strip().casefold()
        visible: List[str] = []
        for topic_id, (card, title, body) in self._cards.items():
            matches = not needle or needle in (
                f"{title.text()}\n{body.text()}".casefold()
            )
            card.setVisible(matches)
            if matches:
                visible.append(topic_id)
        self._render_index(visible)
        self.empty_label.setVisible(not visible)

    # ── idioma ──────────────────────────────────────────────────────────────

    def retranslate(self) -> None:
        """Reaplica los textos al idioma activo."""
        self.bar_title.setText(tr("sidebar.help"))
        self.search_input.setPlaceholderText(tr("help.search_placeholder"))
        self.intro_label.setText(tr("help.intro"))
        self.empty_label.setText(tr("help.empty"))
        for topic_id, (_card, title, body) in self._cards.items():
            title.setText(tr(f"help.topics.{topic_id}.title"))
            body.setText(tr(f"help.topics.{topic_id}.body"))
        self._apply_filter(self.search_input.text())

    # ── inspección (pruebas y accesibilidad) ────────────────────────────────

    def topic_ids(self) -> List[str]:
        return list(self._cards)

    def visible_topic_ids(self) -> List[str]:
        # ``isVisible`` es falso mientras la ventana no se muestra; ``isHidden``
        # refleja sólo el estado propio del widget.
        return [tid for tid, (card, _t, _b) in self._cards.items() if not card.isHidden()]
