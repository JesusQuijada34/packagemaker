# -*- coding: utf-8 -*-
"""Retraducción en vivo de la interfaz.

Las páginas se construyen una sola vez con ``tr()``, así que cambiar de idioma
sólo retraducía los pocos widgets que ``apply_ui_language()`` conocía. En vez
de reconstruir las páginas —lo que borraría lo que el usuario lleva escrito en
los formularios— este módulo resuelve el texto visible de cada widget a su
clave y lo vuelve a traducir en el idioma activo.

La resolución es por valor: se indexan las traducciones de *todos* los idiomas,
de modo que da igual si el texto está en español, inglés o japonés; siempre se
encuentra la clave. Los textos que no son una traducción (rutas, versiones,
números, nombres propios) no están en el índice y se dejan intactos.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from lib.file_ops import read_json_tolerant
from lib.i18n import tr

_INDEX_CACHE: Optional[Dict[str, str]] = None
#: ``(prefijo_literal, sufijo_literal, literal_más_largo, patrón, clave,
#: marcadores)``. El patrón se compila sólo cuando las comprobaciones baratas de
#: texto ya encajan: compilar de golpe las ~2.100 plantillas de los catorce
#: catálogos costaba medio segundo en el arranque (issue #29).
_TEMPLATE_CACHE: Optional[
    List[Tuple[str, str, str, str, str, Tuple[str, ...]]]
] = None
_COMPILED_TEMPLATES: Dict[str, "re.Pattern[str]"] = {}
#: ``clave -> {textos que la representan en cualquier idioma}``. Sirve para
#: comprobar que una clave fijada con ``bind_key()`` sigue describiendo el texto
#: actual antes de aplicarla.
_KEY_TEXTS_CACHE: Optional[Dict[str, set]] = None
_BOUND_ATTR = "_pm_i18n_keys"


def _lang_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "lang"


def _flatten(data, prefix: str = "") -> Iterator[Tuple[str, str]]:
    for key, value in data.items():
        full = f"{prefix}{key}"
        if isinstance(value, dict):
            yield from _flatten(value, full + ".")
        elif isinstance(value, str):
            yield full, value


def _canonical_keys() -> Optional[set]:
    """Claves del catálogo español, que es la lista canónica de claves.

    Sólo se indexan textos de claves que existen aquí: una clave sobrante en
    otro catálogo (p. ej. una entrada plana ``report.auto_send`` dentro del
    objeto ``report``) no debe ganar el índice por valor y devolver una clave
    que el catálogo activo resuelve al texto del idioma equivocado.
    """
    try:
        data = read_json_tolerant(_lang_dir() / "es.json")
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    data.pop("_meta", None)
    return {key for key, _text in _flatten(data)}


def reverse_index() -> Dict[str, str]:
    """Mapa ``texto traducido`` -> ``clave`` para todos los idiomas.

    Cuando dos claves comparten el mismo texto gana la primera por orden
    alfabético de fichero, que es determinista y basta: el resultado visible es
    el mismo para ambas.
    """
    global _INDEX_CACHE
    if _INDEX_CACHE is not None:
        return _INDEX_CACHE

    canonical = _canonical_keys()
    index: Dict[str, str] = {}
    for path in sorted(_lang_dir().glob("*.json")):
        try:
            data = read_json_tolerant(path)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        data.pop("_meta", None)
        for key, text in _flatten(data):
            if canonical is not None and key not in canonical:
                continue
            if not text.strip():
                continue
            index.setdefault(text, key)
            # Los textos con salto de línea se comparan también sin él: Qt
            # devuelve el texto tal cual, pero algunos builders lo recortan.
            collapsed = " ".join(text.split())
            if collapsed != text:
                index.setdefault(collapsed, key)
    _INDEX_CACHE = index
    return index


def invalidate_cache() -> None:
    global _INDEX_CACHE, _TEMPLATE_CACHE, _KEY_TEXTS_CACHE
    _INDEX_CACHE = None
    _TEMPLATE_CACHE = None
    _KEY_TEXTS_CACHE = None
    _COMPILED_TEMPLATES.clear()


_PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")


def template_index() -> List[Tuple[str, str, str, str, str, Tuple[str, ...]]]:
    """Plantillas de traducción (``Versión {version}``) listas para comparar.

    Los textos construidos con ``tr(...).format(...)`` no aparecen tal cual en
    los ficheros de idioma, así que se indexan como expresión regular. Cada
    grupo captura el valor interpolado junto al nombre del marcador: al
    retraducir hay que volver a rellenarlo, no basta con instalar la plantilla.

    Cada entrada es ``(prefijo, sufijo, literal_más_largo, patrón, clave,
    marcadores)``. El patrón se compila en ``_template_match`` sólo si el texto
    supera las comprobaciones baratas (empezar y terminar por los literales y
    contener el literal más largo); así una cadena que no es plantilla no paga
    la compilación de todo el catálogo.
    """
    global _TEMPLATE_CACHE
    if _TEMPLATE_CACHE is not None:
        return _TEMPLATE_CACHE

    entries: List[Tuple[str, str, str, str, str, Tuple[str, ...]]] = []
    seen = set()
    canonical = _canonical_keys()
    for path in sorted(_lang_dir().glob("*.json")):
        try:
            data = read_json_tolerant(path)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        data.pop("_meta", None)
        for key, text in _flatten(data):
            if canonical is not None and key not in canonical:
                continue
            if not _PLACEHOLDER.search(text) or (key, text) in seen:
                continue
            seen.add((key, text))
            names: List[str] = []
            parts: List[str] = []
            literals: List[str] = []
            segments = re.split(r"(\{[A-Za-z_][A-Za-z0-9_]*\})", text)
            for part in segments:
                if not part:
                    continue
                if _PLACEHOLDER.fullmatch(part):
                    names.append(part[1:-1])
                    parts.append("(.+?)")
                else:
                    literals.append(part)
                    parts.append(re.escape(part))
            prefix = segments[0] if segments[0] and not _PLACEHOLDER.fullmatch(segments[0]) else ""
            suffix = segments[-1] if segments[-1] and not _PLACEHOLDER.fullmatch(segments[-1]) else ""
            needle = max(literals, key=len) if literals else ""
            entries.append(
                (prefix, suffix, needle, f"^{''.join(parts)}$", key, tuple(names))
            )
    # Las plantillas más largas primero: "Versión {version}" antes que "{x}".
    entries.sort(key=lambda item: -len(item[3]))
    _TEMPLATE_CACHE = entries
    return entries


def _compiled_template(source: str) -> "re.Pattern[str]":
    pattern = _COMPILED_TEMPLATES.get(source)
    if pattern is None:
        pattern = re.compile(source, re.DOTALL)
        _COMPILED_TEMPLATES[source] = pattern
    return pattern


def _template_match(text: str) -> Tuple[Optional[str], Dict[str, str]]:
    """Clave y valores interpolados de ``text`` si encaja con una plantilla."""
    for prefix, suffix, needle, source, key, names in template_index():
        if prefix and not text.startswith(prefix):
            continue
        if suffix and not text.endswith(suffix):
            continue
        if needle and needle not in text:
            continue
        if len(text) < len(prefix) + len(suffix) + len(names):
            continue
        match = _compiled_template(source).match(text)
        if match:
            return key, dict(zip(names, match.groups()))
    return None, {}


def key_for(text: str) -> Optional[str]:
    """Clave de traducción cuyo valor es ``text``, si la hay."""
    if not text:
        return None
    index = reverse_index()
    found = index.get(text)
    if found is None:
        found = index.get(" ".join(text.split()))
    if found is not None:
        return found
    key, _values = _template_match(text)
    return key


def _key_texts() -> Dict[str, set]:
    """``clave -> textos`` de todos los catálogos, para validar una clave fijada."""
    global _KEY_TEXTS_CACHE
    if _KEY_TEXTS_CACHE is not None:
        return _KEY_TEXTS_CACHE

    canonical = _canonical_keys()
    texts: Dict[str, set] = {}
    for path in sorted(_lang_dir().glob("*.json")):
        try:
            data = read_json_tolerant(path)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        data.pop("_meta", None)
        for key, text in _flatten(data):
            if canonical is not None and key not in canonical:
                continue
            if not text.strip():
                continue
            values = texts.setdefault(key, set())
            values.add(text)
            collapsed = " ".join(text.split())
            if collapsed != text:
                values.add(collapsed)
    _KEY_TEXTS_CACHE = texts
    return texts


def bind_key(widget, key: str, slot: object = "text") -> None:
    """Fija la clave de traducción del texto ``slot`` de ``widget``.

    La resolución por valor es ambigua cuando dos claves comparten el mismo
    texto en un idioma pero no en otro: «Salir» es ``github.logout`` («Sign
    out») y también ``updater.exit`` («Exit»). Sin la clave, retraducir el
    botón de cierre de sesión elegía la clave hermana. ``slot`` es ``"text"``,
    ``"placeholder"``, ``"tooltip"``, ``("item", índice)`` o ``("tab", índice)``.
    """
    if not key:
        return
    _bound_keys(widget)[slot] = str(key)


def _bound_keys(widget) -> Dict[object, str]:
    try:
        keys = getattr(widget, _BOUND_ATTR, None)
    except RuntimeError:
        return {}
    if not isinstance(keys, dict):
        keys = {}
        try:
            setattr(widget, _BOUND_ATTR, keys)
        except (AttributeError, RuntimeError):
            return {}
    return keys


def _bound_translation(widget, slot: object, current: str) -> Optional[str]:
    """Traducción del texto actual según la clave fijada, si sigue encajando.

    La clave sólo se aplica cuando el texto actual es una traducción conocida
    de ella (o una plantilla con los mismos marcadores). Así una etiqueta que
    cambia de contenido (estado de compilación, mensaje de error) no queda
    clavada en la clave que tenía al crearse.
    """
    key = _bound_keys(widget).get(slot)
    if not key or not current:
        return None
    target = tr(key)
    if not target:
        return None
    texts = _key_texts().get(key, ())
    if current in texts or " ".join(current.split()) in texts:
        return target
    _matched, values = _template_match(current)
    names = set(_PLACEHOLDER.findall(target))
    if values and names and names == set(values):
        try:
            return target.format(**values)
        except (KeyError, IndexError, ValueError):
            return None
    return None


def translated_text(text: str) -> Optional[str]:
    """Traducción de ``text`` conservando los valores de sus marcadores.

    Un texto construido con ``tr(...).format(...)`` no es igual a la plantilla
    del catálogo: retraducirlo instalando ``tr(key)`` a secas cambiaba
    «Versión 3.2.7-26.05-20.13» por «Versión {version}» (y el arranque llama a
    ``apply_ui_language()``, así que la página Acerca de nacía rota). Aquí se
    recuperan los valores del texto actual y se reinyectan en la plantilla del
    idioma nuevo.

    Devuelve ``None`` cuando el texto no es una traducción conocida o la
    plantilla destino no puede rellenarse; en ese caso el widget no se toca.
    """
    if not text:
        return None
    index = reverse_index()
    key = index.get(text)
    if key is None:
        key = index.get(" ".join(text.split()))
    if key is not None:
        target = tr(key)
        return target or None
    key, values = _template_match(text)
    if key is None:
        return None
    template = tr(key)
    if not template:
        return None
    if not values:
        return template
    try:
        return template.format(**values)
    except (KeyError, IndexError, ValueError):
        return None


def _real_attr(widget, name: str) -> bool:
    """¿``name`` existe de verdad en el widget?

    ``hasattr`` no sirve: clases como ``WipeWindow`` implementan ``__getattr__``
    para devolver un manejador que lanza ``AttributeError``, así que todo
    atributo "existe" hasta que se llama. Se exige que venga de la clase.
    """
    for klass in type(widget).__mro__:
        if name in vars(klass):
            return True
    return False


def _text_slots(widget) -> List[Tuple[str, object, object]]:
    """Propiedades de texto de un widget: ``(nombre, getter, setter)``.

    Se omiten los valores que escribe el usuario (``QLineEdit.text``,
    editores de texto) para no pisar nunca su contenido; de ellos sólo se
    retraduce el marcador de posición.
    """
    slots: List[Tuple[str, object, object]] = []

    if (
        _real_attr(widget, "text")
        and _real_attr(widget, "setText")
        and not _real_attr(widget, "toPlainText")
        and not _is_editable_field(widget)
    ):
        slots.append(("text", widget.text, widget.setText))

    if _real_attr(widget, "placeholderText") and _real_attr(widget, "setPlaceholderText"):
        slots.append(("placeholder", widget.placeholderText, widget.setPlaceholderText))

    if _real_attr(widget, "toolTip") and _real_attr(widget, "setToolTip"):
        slots.append(("tooltip", widget.toolTip, widget.setToolTip))

    return slots


def _is_editable_field(widget) -> bool:
    try:
        from PyQt6.QtWidgets import (
            QComboBox,
            QLineEdit,
            QPlainTextEdit,
            QTextEdit,
        )
    except ImportError:  # pragma: no cover - sin Qt no hay UI que traducir
        return False
    return isinstance(widget, (QLineEdit, QTextEdit, QPlainTextEdit, QComboBox))


def _combo_items(widget) -> List[Tuple[int, str]]:
    from PyQt6.QtWidgets import QComboBox

    if not isinstance(widget, QComboBox):
        return []
    return [(i, widget.itemText(i)) for i in range(widget.count())]


def _tab_items(widget) -> List[Tuple[int, str]]:
    from PyQt6.QtWidgets import QTabWidget

    if not isinstance(widget, QTabWidget):
        return []
    return [(i, widget.tabText(i)) for i in range(widget.count())]


def retranslate_widget(widget) -> int:
    """Retraduce un widget. Devuelve cuántos textos cambiaron."""
    changed = 0
    for name, getter, setter in _text_slots(widget):
        try:
            current = getter()
        except (RuntimeError, AttributeError):
            return changed  # widget C++ destruido o atributo falso
        target = _bound_translation(widget, name, current)
        if target is None:
            target = translated_text(current)
        if target is None or target == current:
            continue
        setter(target)
        changed += 1

    from PyQt6.QtWidgets import QComboBox

    if isinstance(widget, QComboBox):
        for i, current in _combo_items(widget):
            target = _bound_translation(widget, ("item", i), current)
            if target is None:
                target = translated_text(current)
            if target is None or target == current:
                continue
            widget.setItemText(i, target)
            changed += 1

    for i, current in _tab_items(widget):
        target = _bound_translation(widget, ("tab", i), current)
        if target is None:
            target = translated_text(current)
        if target is None or target == current:
            continue
        widget.setTabText(i, target)
        changed += 1

    return changed


def retranslate_tree(root) -> int:
    """Retraduce ``root`` y todos sus descendientes."""
    total = retranslate_widget(root)
    for child in root.findChildren(object):
        if not _real_attr(child, "metaObject"):
            continue
        try:
            total += retranslate_widget(child)
        except (RuntimeError, AttributeError):
            continue  # widget destruido a mitad del recorrido
    return total
