---
name: testing
description: Ejecutar y escribir pruebas de Package Maker: suite completa, modo offscreen, pyflakes, py_compile, pruebas dirigidas y regresiones de UI.
---

# Pruebas

## Preparar

```bash
python -m pip install -r lib/requirements-dev.txt
```

## Suite completa

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
```

## Pruebas dirigidas

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/test_canonical_law_and_structure.py -q
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q -k "splash or cli"
```

## Análisis estático

```bash
python -m pyflakes $(git ls-files '*.py')
python -m py_compile $(git ls-files '*.py')
```

`pyflakes` debe salir limpio. Para limpiar imports muertos:

```bash
python -m autoflake --in-place --remove-all-unused-imports <archivos>
```

## UI sin pantalla

Usa `QT_QPA_PLATFORM=offscreen`. Si PyQt6 no está instalado, las pruebas de UI
se saltan: instala `PyQt6` para ejecutarlas de verdad.

## Escribir una prueba

1. Reproduce el fallo con el caso más pequeño.
2. Escribe la prueba que falla con el código actual.
3. Aplica la corrección mínima.
4. Comprueba que la prueba pasa y que la suite no retrocede.
5. Prueba también el caso límite y el idioma/tema si aplica.

No uses mocks salvo que sea imprescindible; prueba rutas reales.

## Fallos comunes

- **`ModuleNotFoundError: PyQt6`:** instala `lib/requirements.txt`.
- **`libGL.so.1` / `xcb`:** instala `libegl1 libgl1 libxkbcommon-x11-0`.
- **Build sandbox:** `PM_BUILD_ISOLATION=0` para tests que no deben crear venv.
- **Red:** las pruebas de i18n deben funcionar sin red; si no, el fallo es real.
