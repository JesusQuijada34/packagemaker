---
name: ui-theme
description: Trabajar la interfaz de Package Maker: tokens de diseño, QSS en source/qss, temas claro/oscuro, action bar, iconos y capturas.
---

# UI y temas

## Fuente única

`lib/design_tokens.py` define paleta, radios, espaciados y tipografía. Ningún
widget debe escribir colores a mano: pide su QSS aquí (`input_qss`,
`primary_button_qss`, `checkbox_qss`, `radio_qss`, `slider_qss`,
`mono_value_qss`, etc.).

## QSS

Los estilos viven en `source/qss/{control}.qss` con marcadores `__NOMBRE__`.
`lib/qss_loader.py` los resuelve. Edita el `.qss`, no el `.py`. Un control con
variantes separa bloques con `/* @role: nombre */` y se lee con
`qss("qpushbutton", role="primary")`.

## Tema claro/oscuro

- `lib/fluent_theme.py` agrupa los QSS por área, pero los valores salen de los
  tokens.
- `lib/page_action_bar.py` debe repintar barras, títulos, subtítulos y botones
  al cambiar de tema (`apply_action_bar_theme(dark)`).
- `lib/app_icons.py` genera SVG; usa `get_sidebar_icon(key, size, dark=...)`.
- `lib/hover_animation.py` reutiliza una sola `QPropertyAnimation`; no la
  recrees por hover.

## Pruebas

```bash
QT_QPA_PLATFORM=offscreen python -m pytest \
  tests/test_action_bar_theme.py \
  tests/test_design_system_phase3.py \
  tests/test_hover_and_tokens.py \
  tests/test_ui_audit_regressions.py -q
```

## Capturas

```bash
QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py
```

Conserva el fallback cuando PyQt6 o `leviathan_ui` no estén disponibles.
