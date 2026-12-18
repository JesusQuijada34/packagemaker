---
name: release
description: Preparar un release de Package Maker: verificar versión canónica, compilar FlatCube y BlindCube, ejecutar pruebas, actualizar changelog, crear tag y publicar sin force push.
---

# Release

## Condiciones

No prepares un release si:

- hay bugs críticos o de alta prioridad pendientes;
- hay reportes nuevos en los últimos 7 días;
- la suite o `pyflakes` fallan;
- la compilación no es reproducible;
- el changelog no está actualizado;
- hay cambios de engine sin aprobación/autoaprobación registrada.

## 1. Versión

Comprueba `details.xml` y la ley canónica:

```bash
python packagemaker.py --app-version
python packagemaker.py --list-engines
```

El nombre debe ser `publisher.appname.vX.x[.z]-YY.MM-HH.MM-Platform`.

## 2. Compilar los dos formatos

BlindCube v2:

```bash
python packagemaker.py --buildthis . --engine blindcube
```

FlatCube v1:

```bash
python packagemaker.py --buildthis . --engine flatcube
```

Cada motor fija su backend (BlindCube → `nuitka`, FlatCube → `pyinstaller`), así
que un `--compiler` distinto se ignora con un aviso. Para compilar con `zipapp`
(CI sin `patchelf`) omite `--engine`:

```bash
python packagemaker.py --buildthis . --compiler zipapp
```

Paquete propio del repositorio:

```bash
python scripts/ci_build.py
```

## 3. Verificar

```bash
python packagemaker.py --inspect dist/<archivo>.iflapp
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
python -m pyflakes $(git ls-files '*.py')
```

Comprueba que ambos formatos existen, que la cabecera y la firma son válidas y
que el payload no filtra texto en claro.

## 4. Changelog y tag

- Actualiza `CHANGELOG.md` con lo corregido, quién lo reportó y el issue/caso.
- Crea el tag con el nombre canónico de la versión.
- Publica solo si todos los pasos anteriores pasan.
- Nunca uses force push ni reescribas el historial.
