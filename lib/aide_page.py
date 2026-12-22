# -*- coding: utf-8 -*-
"""Página AIDE: chatbot que responde sobre el repositorio con la cuenta del usuario.

El usuario conversa: cada pregunta y cada respuesta se quedan en la
transcripción, y los turnos anteriores viajan al proveedor para que AIDE no
pierda el hilo. El backend (``lib/aide_backend.py``) decide si usa Copilot con
el SDK oficial o un endpoint compatible con OpenAI. Cuando ningún proveedor está
disponible, la página lo dice en claro en vez de fingir que funciona.

Todo el color sale de ``lib/design_tokens`` y todo el texto de ``tr()``.
"""

from __future__ import annotations

import threading
from typing import List, Tuple

try:
    from PyQt6.QtCore import Qt, QTimer, pyqtSignal
    from PyQt6.QtGui import QKeySequence, QShortcut
    from PyQt6.QtWidgets import (
        QCheckBox,
        QComboBox,
        QFrame,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QPlainTextEdit,
        QPushButton,
        QScrollArea,
        QVBoxLayout,
        QWidget,
    )

    PYQT6_AVAILABLE = True
except ImportError:  # pragma: no cover - entorno sin Qt (CLI headless)
    PYQT6_AVAILABLE = False

    # El CLI headless importa ``packagemaker`` sin PyQt6: la clase debe poder
    # definirse igualmente, así que hereda de ``object`` en ese caso.
    class QWidget:  # type: ignore[no-redef]
        def __init__(self, *args, **kwargs):
            pass

    def pyqtSignal(*args, **kwargs):  # type: ignore[no-redef]
        return None


from lib import aide_backend, aide_history
from lib.app_version import read_app_version
from lib.design_tokens import (
    ACCENT,
    CARD_RADIUS,
    CONTENT_PADDING,
    ui_font_stack,
    TEXT,
    TEXT_DIM,
    active_accent,
    checkbox_qss,
    combo_qss,
    scrollbar_qss,
    with_alpha,
)
from lib.fluent_theme import apply_widget_style
from lib.i18n import tr
from lib.live_i18n import bind_key


def _t(key: str, **kwargs) -> str:
    text = tr(key)
    return text.format(**kwargs) if kwargs else text


#: Acento calculado una vez (preferencia del usuario → token). Igual que el
#: resto de páginas: el QSS nunca escribe el acento literal.
ACCENT_COLOR = active_accent() or ACCENT

BUBBLE_MAX_WIDTH = 680


def _bubble_qss(role: str) -> str:
    """Estilo de la burbuja: acento para el usuario, superficie para AIDE."""
    if role == "user":
        background = ACCENT_COLOR
        border = ACCENT_COLOR
        color = "#FFFFFF"
    else:
        background = with_alpha(TEXT, 0.06)
        border = with_alpha(TEXT, 0.12)
        color = TEXT_DIM
    return (
        f"QLabel{{background:{background};border:1px solid {border};"
        f"border-radius:{CARD_RADIUS}px;color:{color};"
        f"padding:10px 14px;font-size:13px;font-family:{ui_font_stack()};}}"
    )


class _Transcript(QWidget):
    """Pila de burbujas con una pista cuando aún no hay conversación."""

    def __init__(self, placeholder: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background:transparent;")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(10)
        self._bubbles: List["QLabel"] = []
        self._rows: List["QWidget"] = []
        self._statuses: dict = {}

        self.placeholder = QLabel(placeholder)
        self.placeholder.setWordWrap(True)
        self.placeholder.setStyleSheet(f"color:{TEXT_DIM};font-size:13px;")
        self._layout.addWidget(self.placeholder)
        self._layout.addStretch(1)

    def add(self, role: str, text: str, markdown: bool = False) -> "QLabel":
        bubble = QLabel()
        if markdown:
            bubble.setTextFormat(Qt.TextFormat.MarkdownText)
        bubble.setText(text)
        bubble.setWordWrap(True)
        bubble.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        bubble.setStyleSheet(_bubble_qss(role))
        bubble.setMaximumWidth(BUBBLE_MAX_WIDTH)

        row = QWidget()
        row.setStyleSheet("background:transparent;")
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        if role == "user":
            line.addStretch(1)
            column = QVBoxLayout()
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(2)
            column.addWidget(bubble, 0, Qt.AlignmentFlag.AlignRight)
            status = QLabel("")
            status.setStyleSheet(f"color:{TEXT_DIM};font-size:11px;")
            status.setVisible(False)
            column.addWidget(status, 0, Qt.AlignmentFlag.AlignRight)
            line.addLayout(column)
            self._statuses[id(bubble)] = status
        else:
            line.addWidget(bubble)
            line.addStretch(1)

        # El último hueco es el ``stretch``: las burbujas van siempre encima.
        self._layout.insertWidget(self._layout.count() - 1, row)
        self._rows.append(row)
        self._bubbles.append(bubble)
        self.placeholder.setVisible(False)
        return bubble

    def set_status(self, bubble: "QLabel", text: str) -> None:
        """Estado real del mensaje: «enviando» o «enviado» (nunca «leído»)."""
        status = self._statuses.get(id(bubble))
        if status is not None:
            status.setText(text)
            status.setVisible(bool(text))

    def status_text(self, bubble: "QLabel") -> str:
        status = self._statuses.get(id(bubble))
        return status.text() if status is not None else ""

    def count(self) -> int:
        return len(self._bubbles)

    def plain_text(self) -> str:
        return "\n\n".join(bubble.text() for bubble in self._bubbles)

    def remove_last(self) -> None:
        if not self._rows:
            return
        row = self._rows.pop()
        bubble = self._bubbles.pop()
        self._statuses.pop(id(bubble), None)
        self._layout.removeWidget(row)
        row.setParent(None)
        row.deleteLater()
        self.placeholder.setVisible(not self._bubbles)

    def clear(self) -> None:
        while self._rows:
            self.remove_last()


class AidePage(QWidget):
    """Página del asistente AIDE."""

    # ``ask_async`` responde desde un hilo daemon y Qt sólo permite tocar
    # widgets desde el hilo de la GUI. El backend entrega aquí y la señal
    # cruza al hilo correcto por conexión en cola.
    answered = pyqtSignal(object)
    # El catálogo de modelos se consulta en `pm-aide-models`; la señal lo
    # devuelve al hilo de la GUI para rellenar el desplegable (issue #85).
    modelsListed = pyqtSignal(object)
    # La tarjeta Configuración → AIDE edita el mismo almacén: avisarle cuando
    # el cambio se haga aquí para que no muestre el estado anterior (issue #35).
    settingsChanged = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settings = aide_backend.get_settings()
        self._busy = False
        self._cancel_event = None
        self._pending_question = ""
        self._pending_bubble = None
        self.history: List[Tuple[str, str]] = []
        self.answered.connect(self._on_answer)
        self.modelsListed.connect(self._on_models_listed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING, CONTENT_PADDING
        )

        from lib.page_action_bar import install_page_action_bar, make_action_button

        self.settings_button = make_action_button(_t("aide.settings"), "secondary")
        bind_key(self.settings_button, "aide.settings")
        self.settings_button.setCheckable(True)
        self.settings_button.toggled.connect(self._toggle_settings)
        self.clear_button = make_action_button(_t("aide.new_chat"), "secondary")
        self.clear_button.clicked.connect(self.clear_conversation)
        self.action_bar, self.bar_title = install_page_action_bar(
            layout,
            _t("sidebar.aide"),
            [self.settings_button, self.clear_button],
        )

        self.status = QLabel("")
        self.status.setWordWrap(True)
        # El estado puede mostrar el mensaje de error del proveedor, que no es
        # HTML: con ``AutoText`` un ``<`` se comía parte del texto.
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)

        self.settings_panel = QFrame()
        self.settings_panel.setObjectName("AideSettings")
        self.settings_panel.setStyleSheet(
            f"QFrame#AideSettings{{background:{with_alpha(TEXT, 0.04)};border:1px solid {with_alpha(TEXT, 0.12)};"
            f"border-radius:{CARD_RADIUS}px;}}"
        )
        self.settings_panel.setVisible(False)
        settings_layout = QVBoxLayout(self.settings_panel)
        settings_layout.setContentsMargins(14, 12, 14, 12)
        settings_layout.setSpacing(8)

        self.provider_combo = QComboBox()
        apply_widget_style(self.provider_combo, combo_qss)
        self.provider_combo.addItem(_t("aide.provider_copilot"), "copilot")
        self.provider_combo.addItem(_t("aide.provider_openai"), "openai")
        index = self.provider_combo.findData(str(self._settings.get("provider")))
        if index >= 0:
            self.provider_combo.setCurrentIndex(index)
        self.provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        settings_layout.addWidget(self.provider_combo)

        # Credenciales del endpoint propio: sin estos campos la opción OpenAI
        # era inalcanzable (el backend siempre respondía «sin URL» / «sin clave»).
        self.endpoint_input = QLineEdit(str(self._settings.get("endpoint") or ""))
        self.endpoint_input.setPlaceholderText("https://api.example.com/v1")
        self.endpoint_input.editingFinished.connect(self._on_credentials_changed)
        settings_layout.addWidget(self.endpoint_input)

        self.key_input = QLineEdit()
        # Nunca se reescribe la clave guardada en el widget: sólo se envía si el
        # usuario escribe una nueva.
        self.key_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_input.setPlaceholderText(_t("aide.api_key_placeholder"))
        self.key_input.editingFinished.connect(self._on_credentials_changed)
        settings_layout.addWidget(self.key_input)

        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        apply_widget_style(self.model_combo, combo_qss)
        self.model_input = self.model_combo.lineEdit()
        self.model_input.setPlaceholderText(aide_backend.DEFAULT_MODEL)
        current_model = str(self._settings.get("model") or "")
        if current_model:
            self.model_combo.addItem(current_model)
        self.model_input.editingFinished.connect(self._on_credentials_changed)
        self.model_combo.activated.connect(lambda _index: self._on_credentials_changed())
        settings_layout.addWidget(self.model_combo)

        layout.addWidget(self.settings_panel)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}" + scrollbar_qss()
        )
        # Sin esto el viewport pinta el color base de la paleta y deja una banda
        # distinta del resto de la página (mismo defecto que issue #10).
        self.scroll.viewport().setAutoFillBackground(False)
        self.scroll.viewport().setStyleSheet("background:transparent;")
        self.transcript = _Transcript(_t("aide.empty_chat"))
        self.scroll.setWidget(self.transcript)
        layout.addWidget(self.scroll, 1)
        self._restore_history()

        self.prompt_input = QPlainTextEdit()
        self.prompt_input.setPlaceholderText(_t("aide.placeholder"))
        self.prompt_input.setFixedHeight(76)
        layout.addWidget(self.prompt_input)

        actions = QHBoxLayout()
        self.context_check = QCheckBox(_t("aide.attach_context"))
        apply_widget_style(self.context_check, checkbox_qss)
        self.context_check.setChecked(bool(self._settings.get("send_context")))
        self.context_check.toggled.connect(self._on_context_toggled)
        actions.addWidget(self.context_check)
        actions.addStretch(1)

        self.send_button = QPushButton(_t("aide.send"))
        self.send_button.clicked.connect(self._on_send)
        actions.addWidget(self.send_button)
        layout.addLayout(actions)

        self._send_shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        self._send_shortcut.activated.connect(self._on_send)

        self._refresh_state()
        self._refresh_available_models()

    # --- catálogo de modelos -------------------------------------------
    def _refresh_available_models(self) -> None:
        """Pide el catálogo real a Copilot sin bloquear la interfaz."""
        if str(self._settings.get("provider") or "copilot") != "copilot":
            return
        aide_backend.models_async(self.modelsListed.emit)

    def _on_models_listed(self, models) -> None:
        models = [str(name) for name in (models or []) if str(name).strip()]
        if not models:
            return
        current = self.model_input.text().strip()
        blocked = self.model_combo.blockSignals(True)
        self.model_combo.clear()
        self.model_combo.addItems(models)
        if current and current not in models:
            # Se conserva lo escrito para que el usuario pueda probar un
            # identificador propio, pero las alternativas ya están a la vista.
            self.model_combo.insertItem(0, current)
            self.model_combo.setCurrentIndex(0)
        elif current:
            self.model_combo.setCurrentText(current)
        else:
            self.model_combo.setCurrentIndex(0)
        self.model_combo.blockSignals(blocked)

    # --- estado ---------------------------------------------------------
    def _refresh_state(self) -> None:
        self._settings = aide_backend.get_settings()
        state = aide_backend.availability(self._settings)
        if state.ok:
            self.status.setText(_t("aide.ready"))
        else:
            self.status.setText(_t(f"aide.state_{state.reason}"))
        self._update_send_enabled()

    def _update_send_enabled(self) -> None:
        state = aide_backend.availability(self._settings)
        # Mientras se espera, el mismo botón cancela: debe seguir activo.
        self.send_button.setEnabled(True if self._busy else state.ok)

    def _toggle_settings(self, checked: bool) -> None:
        self.settings_panel.setVisible(bool(checked))

    def _on_provider_changed(self, _index: int) -> None:
        provider = self.provider_combo.currentData()
        if provider:
            aide_backend.save_settings(aide_provider=str(provider))
            self._refresh_state()
            self._refresh_available_models()
            self.settingsChanged.emit()

    def _on_credentials_changed(self) -> None:
        values = {
            "aide_endpoint": self.endpoint_input.text().strip(),
            "aide_model": self.model_input.text().strip() or aide_backend.DEFAULT_MODEL,
        }
        typed_key = self.key_input.text().strip()
        if typed_key:
            values["aide_api_key"] = typed_key
            self.key_input.clear()
        aide_backend.save_settings(**values)
        self._refresh_state()
        self.settingsChanged.emit()

    def _on_context_toggled(self, checked: bool) -> None:
        aide_backend.save_settings(aide_send_context=bool(checked))
        self.settingsChanged.emit()

    def refresh_settings(self) -> None:
        """Relee los ajustes guardados (Configuración → AIDE) sin pisar lo escrito."""
        previous = self._settings
        self._settings = aide_backend.get_settings()
        provider = str(self._settings.get("provider") or "copilot")
        index = self.provider_combo.findData(provider)
        if index >= 0 and index != self.provider_combo.currentIndex():
            blocked = self.provider_combo.blockSignals(True)
            self.provider_combo.setCurrentIndex(index)
            self.provider_combo.blockSignals(blocked)
        endpoint = str(self._settings.get("endpoint") or "")
        if self.endpoint_input.text().strip() != endpoint:
            self.endpoint_input.setText(endpoint)
        model = str(self._settings.get("model") or "")
        if self.model_input.text().strip() != model:
            self.model_input.setText(model)
        # La clave guardada no se copia al widget: se anuncia en el marcador.
        self.key_input.clear()
        blocked = self.context_check.blockSignals(True)
        self.context_check.setChecked(bool(self._settings.get("send_context")))
        self.context_check.blockSignals(blocked)
        self.key_input.setPlaceholderText(
            _t("aide.api_key_saved")
            if self._settings.get("api_key")
            else _t("aide.api_key_placeholder")
        )
        self._refresh_state()
        if (
            previous.get("provider") != self._settings.get("provider")
            or previous.get("model") != self._settings.get("model")
        ):
            # El catálogo depende de la cuenta y del proveedor: al cambiar
            # cualquiera de los dos se vuelve a consultar (issue #85).
            self._refresh_available_models()

    # --- conversación ---------------------------------------------------
    def _restore_history(self) -> None:
        """Recupera la conversación guardada del usuario activo."""
        self._history_user = aide_history.user_key()
        self.history = aide_history.load_history(self._history_user)
        for question, reply in self.history:
            self.transcript.add("user", question)
            self.transcript.add("assistant", reply, markdown=True)
        if self.history:
            self._scroll_to_bottom()

    def sync_identity(self) -> None:
        """Recarga la conversación si cambió el usuario activo.

        El historial se guarda por cuenta, pero la página se construye una sola
        vez: tras cerrar sesión o entrar con otra cuenta seguía mostrando la
        conversación anterior y la escribía bajo la clave del usuario nuevo.
        """
        if self._busy:
            return
        if aide_history.user_key() == getattr(self, "_history_user", ""):
            return
        self.transcript.clear()
        self.history = []
        self._pending_question = ""
        self._pending_bubble = None
        self._restore_history()

    def showEvent(self, event) -> None:  # noqa: N802 - API de Qt
        super().showEvent(event)
        self.sync_identity()

    def clear_conversation(self) -> None:
        """Vacía la transcripción, el hilo y el historial guardado."""
        self.transcript.clear()
        self.history.clear()
        try:
            # Se borra la cuenta cuya conversación está en pantalla, no la que
            # tenga la sesión en este instante.
            aide_history.clear_history(getattr(self, "_history_user", ""))
        except Exception:
            pass
        self._pending_question = ""
        self._pending_bubble = None
        self._refresh_state()

    def _project_root(self) -> str:
        try:
            from lib.pm_data import get_pm_data

            return str(get_pm_data().get_user("last_project_root", "") or "")
        except Exception:
            return ""

    def _on_send(self) -> None:
        if self._busy:
            self._cancel_pending()
            return
        self.sync_identity()
        message = self.prompt_input.toPlainText().strip()
        if not message:
            self.status.setText(_t("aide.empty_prompt"))
            return
        self._busy = True
        self._cancel_event = threading.Event()
        self._pending_question = message
        self._pending_bubble = self.transcript.add("user", message)
        self.transcript.set_status(self._pending_bubble, _t("aide.status_sending"))
        self._scroll_to_bottom()
        self.prompt_input.clear()
        self.send_button.setText(_t("common.cancel"))
        self.send_button.setEnabled(True)
        self.status.setText(_t("aide.thinking"))
        # El contexto se recolecta en el hilo del backend: recorrer el proyecto
        # aquí congelaba la ventana al enviar (issues #79 y #80).
        context_root = self._project_root() if self.context_check.isChecked() else ""
        aide_backend.ask_async(
            message,
            self.answered.emit,
            context_root=context_root,
            app_version=read_app_version(),
            history=list(self.history),
            cancel_event=self._cancel_event,
        )

    def _cancel_pending(self) -> None:
        """Cancela la espera: retira la burbuja y devuelve el texto al campo.

        La llamada al SDK ya en vuelo no se puede abortar, pero su respuesta se
        descarta en ``ask_async`` cuando el evento está marcado.
        """
        if self._cancel_event is not None:
            self._cancel_event.set()
        self._cancel_event = None
        self._busy = False
        if self._pending_bubble is not None:
            self.transcript.remove_last()
        if self._pending_question:
            self.prompt_input.setPlainText(self._pending_question)
        self._pending_question = ""
        self._pending_bubble = None
        self.status.setText(_t("tui.cancelled"))
        self._restore_send_button()

    def _restore_send_button(self) -> None:
        self.send_button.setText(_t("aide.send"))
        self._update_send_enabled()

    def _scroll_to_bottom(self) -> None:
        """Baja al último mensaje cuando el layout ya recalculó su altura."""
        QTimer.singleShot(0, self._scroll_to_bottom_now)

    def _scroll_to_bottom_now(self) -> None:
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _on_answer(self, answer: aide_backend.Answer) -> None:
        if answer.error_key == "cancelled":
            # La interfaz ya restauró la pregunta al cancelar: no se vuelve a
            # tocar la transcripción ni el campo. Si el usuario ya lanzó otra
            # petición, su botón «Cancelar» se conserva.
            if not self._busy:
                self._restore_send_button()
            return
        self._busy = False
        if answer.ok:
            if self._pending_bubble is not None:
                self.transcript.set_status(
                    self._pending_bubble, _t("aide.status_sent")
                )
            self.transcript.add("assistant", answer.text, markdown=True)
            self._scroll_to_bottom()
            if self._pending_question:
                self.history.append((self._pending_question, answer.text))
                try:
                    # Una sesión que cambia a mitad de la consulta no puede
                    # llevarse los turnos de la cuenta anterior a la nueva.
                    if aide_history.user_key() == getattr(self, "_history_user", ""):
                        aide_history.save_history(
                            self.history, getattr(self, "_history_user", "")
                        )
                except Exception:
                    pass
            self.status.setText(
                _t("aide.answer_from", provider=answer.provider, model=answer.model)
            )
        else:
            # Un fallo no deja un turno a medias en el hilo: se retira la
            # pregunta para que reintentar no duplique burbujas.
            if self._pending_bubble is not None:
                self.transcript.remove_last()
            if self._pending_question:
                self.prompt_input.setPlainText(self._pending_question)
            if answer.error_key:
                self.status.setText(_t(answer.error_key, **answer.error_params))
                if answer.error_key in (
                    "aide.model_unavailable",
                    "aide.model_unavailable_hint",
                ):
                    # El catálogo pudo cambiar o el modelo configurado ya no
                    # existe: se refresca sin bloquear (issue #85).
                    self._refresh_available_models()
            else:
                reason = f"aide.state_{answer.error}"
                translated = tr(reason)
                if translated != reason:
                    self.status.setText(translated)
                else:
                    self.status.setText(_t("aide.error", error=answer.error))
        self._pending_question = ""
        self._pending_bubble = None
        self._cancel_event = None
        self._restore_send_button()

    # --- i18n -----------------------------------------------------------
    def retranslate(self) -> None:
        """Reaplica los textos propios tras cambiar de idioma."""
        self.provider_combo.setItemText(0, _t("aide.provider_copilot"))
        self.provider_combo.setItemText(1, _t("aide.provider_openai"))
        self.prompt_input.setPlaceholderText(_t("aide.placeholder"))
        self.transcript.placeholder.setText(_t("aide.empty_chat"))
        self.context_check.setText(_t("aide.attach_context"))
        self.send_button.setText(_t("common.cancel") if self._busy else _t("aide.send"))
        self.settings_button.setText(_t("aide.settings"))
        self.clear_button.setText(_t("aide.new_chat"))
        self.key_input.setPlaceholderText(
            _t("aide.api_key_saved")
            if self._settings.get("api_key")
            else _t("aide.api_key_placeholder")
        )
        self._refresh_state()
