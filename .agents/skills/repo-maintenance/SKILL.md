---
name: repo-maintenance
description: Mantener la cola y la documentación de Package Maker: bugs.md, CHANGELOG.md, CONFIRM.MD, archivos históricos y ciclo pull/push/revisión.
---

# Mantenimiento del repositorio

## Cola activa

- `bugs.md`: solo pendientes. Nada de "Corregido", "Resuelto" ni "En
  observación".
- `docs/bugs_resueltos.md`: índice compacto de resueltos. El detalle vive en
  `CHANGELOG.md` y en el issue.
- `docs/bugs_en_observacion.md`: casos en observación.
- `docs/archive/`: bitácora de ciclos e historial completo de `CONFIRM.MD`. No
  se lee en los ciclos.

## Changelog obligatorio

Antes de purgar un bug de `bugs.md`, debe existir su entrada en
`CHANGELOG.md` con ID, usuario, fecha, causa, solución, pruebas y commit. Si
falta, no se purga.

## Autoaprobación

El bot `owner-proxy` puede aprobar en nombre del propietario **cualquier cambio
del proyecto**, incluidos los de engine, si cumple las restricciones duras:

- basado en el repo y sus estándares;
- con causa/beneficio claro, pruebas y documentación;
- sin tocar credenciales, CI, permisos, datos de usuarios ni secretos;
- sin acciones destructivas, force push ni reescritura de historial;
- con suite y `pyflakes` verdes.

Marca `[x] AUTO (owner-proxy)` y firma con `[auto-owner-proxy]`. Si algo viola
las restricciones, no lo autoapruebes: déjalo en `CONFIRM.MD`.

## Ciclo de publicación

1. `git fetch origin main`
2. `git pull --no-rebase origin main`
3. Trabaja, prueba, commit.
4. `git push origin main`.
5. `git fetch`; comprueba `git status --short` y
   `git log HEAD..origin/main --oneline` vacíos.
6. Revisa el diff y vuelve a probar. Repite si hay cambios.

Nunca crees ramas, nunca rebasees y nunca uses force push.
