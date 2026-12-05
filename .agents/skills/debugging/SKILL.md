---
name: debugging
description: Resolver problemas de Package Maker con método: reproducir, aislar, encontrar la causa raíz, aplicar la corrección mínima, probar y registrar en el changelog.
---

# Depuración

## Método

1. **Define el síntoma:** qué se esperaba, qué pasó, versión, plataforma y
   pasos. Si falta información, pide la mínima necesaria.
2. **Reproduce:** busca el caso más pequeño. Guarda el comando y la salida.
   Si no puedes reproducir, documenta el bloqueo; no inventes la causa.
3. **Recoge evidencia:** stack trace, logs, `git log`, `git blame`,
   `git log -S '<cadena>'`, `git bisect` y las pruebas existentes.
4. **Formula hipótesis:** escríbelas y prueba una cada vez.
5. **Aísla la causa:** reduce el caso, instrumenta temporalmente o compara una
   versión buena con una mala.
6. **Escribe la prueba primero:** debe fallar antes y pasar después.
7. **Corrige lo mínimo:** no mezcles refactors ni mejoras con el arreglo.
8. **Verifica:** suite completa, `pyflakes`, `py_compile` y el caso original.
9. **Registra:** `CHANGELOG.md` con ID, usuario, fecha, causa, solución, pruebas
   y commit; la cola vive en los issues, no hay fichero que purgar.

## Comandos

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
python -m pyflakes $(git ls-files '*.py')
python -m py_compile $(git ls-files '*.py')
```

## Reglas

- No apliques parches de usuarios externos tal cual.
- No cambies el comportamiento del engine sin pruebas y documentación.
- No dejes el árbol roto: si no puedes terminar, revierte o guarda un commit
  local no publicado y documenta qué falta.
- No hagas force push ni reescribas `main`.
