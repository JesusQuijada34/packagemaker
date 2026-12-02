---
name: i18n
description: Traducir la interfaz y el CLI de Package Maker con tr(), catálogos lang/*.json, capas curadas y pruebas de idioma.
---

# Internacionalización

## Regla

Ningún texto visible se escribe a mano: usa `tr("clave")`. Las claves viven en
`lang/es.json` y `lang/en.json`; los otros doce idiomas se generan desde las
capas curadas de `tools/translations_*.py`.

## Añadir una cadena

1. Añade la clave a `lang/es.json` y `lang/en.json`.
2. Añade la traducción curada en el módulo correspondiente
   (`tools/translations_curated.py`, `translations_editor.py`,
   `translations_cli.py`, `translations_cli_help.py`, etc.).
3. Regenera los catálogos:

   ```bash
   python tools/generate_lang_files.py
   ```

4. Añade o actualiza la prueba de idioma.

## CLI

`argparse` resuelve `--help` dentro de `parse()`. El idioma del CLI debe
inicializarse en `CLIHandler.__init__` antes de construir el parser
(`_init_cli_language()`), no en `handle_cli_action()`.

## Idiomas

14 catálogos: es, en, fr, de, it, pt, nl, pl, tr, ru, zh, ja, ko, ar. El respaldo
de una clave que no existe es el inglés; nunca el español en una interfaz no
española.

## Pruebas

```bash
QT_QPA_PLATFORM=offscreen python -m pytest \
  tests/test_cli_help_i18n.py \
  tests/test_cli_i18n.py \
  tests/test_editor_ui_i18n.py \
  tests/test_live_language_switch.py \
  tests/test_i18n_curated.py -q
```

Las pruebas deben funcionar sin red: si dependen de una traducción automática,
el fallo es real.
