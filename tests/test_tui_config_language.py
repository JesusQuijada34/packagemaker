# -*- coding: utf-8 -*-
"""La configuración del TUI no debe cambiar el idioma sin querer.

``_screen_config`` pedía la carpeta de proyectos y después el idioma con el
primer elemento de la lista como valor por defecto. Aceptar los valores
sugeridos para cambiar sólo la carpeta guardaba «es» aunque el idioma actual
fuera otro.
"""
import unittest
from unittest.mock import patch

from lib import tui

_LANGS = [("es", "Español"), ("en", "English"), ("fr", "Français")]


class _Store:
    def __init__(self, language: str):
        self.values = {"base_dir": "/tmp/projects", "language": language}
        self.saved = []

    def get_user(self, key, default=None):
        return self.values.get(key, default)

    def set_user(self, key, value):
        self.saved.append((key, value))

    def save(self):
        return True


class TuiConfigLanguageTests(unittest.TestCase):
    def _run_config(self, language: str, chosen_idx=None):
        store = _Store(language)
        choices = []

        def fake_choice(label, options, default=0):
            choices.append((label, list(options), default))
            return default if chosen_idx is None else chosen_idx

        with patch("lib.tui._clear"), patch("lib.tui._banner"), \
             patch("lib.tui._info"), patch("lib.tui._ok"), \
             patch("lib.tui._err"), patch("lib.tui._warn"), \
             patch("lib.tui._pause"), \
             patch("lib.tui._apply_language"), \
             patch("lib.tui._prompt", side_effect=lambda label, default="": default), \
             patch("lib.tui._prompt_choice", side_effect=fake_choice), \
             patch("lib.tui._prompt_bool", side_effect=lambda label, default=True: default), \
             patch("lib.i18n.get_available_languages", return_value=list(_LANGS)), \
             patch("lib.pm_data.get_pm_data", return_value=store):
            tui._screen_config()

        return store, choices

    def test_accepting_defaults_keeps_the_current_language(self):
        store, choices = self._run_config("en")

        self.assertEqual(choices[1][2], 1, choices)
        self.assertIn(("language", "en"), store.saved)

    def test_selecting_another_language_still_saves_it(self):
        store, _ = self._run_config("en", chosen_idx=2)

        self.assertIn(("language", "fr"), store.saved)

    def test_language_code_is_normalized_before_locating_it(self):
        store, choices = self._run_config("EN")

        self.assertEqual(choices[1][2], 1, choices)
        self.assertIn(("language", "en"), store.saved)

    def test_unknown_language_falls_back_to_the_first_option(self):
        store, choices = self._run_config("xx")

        self.assertEqual(choices[1][2], 0, choices)
        self.assertIn(("language", "es"), store.saved)


if __name__ == "__main__":
    unittest.main()
