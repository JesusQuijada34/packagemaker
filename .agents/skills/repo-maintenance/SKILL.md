---
name: repo-maintenance
description: Mantener la cola y la documentación de Package Maker: issues de GitHub, CHANGELOG.md, archivos históricos y ciclo pull/push/revisión.
---

# Mantenimiento del repositorio

## Cola activa: los issues

La cola vive **solo** en los issues de GitHub. No hay ficheros de bugs en el
repositorio: `bugs.md`, `CONFIRM.MD`, `docs/bugs_resueltos.md`,
`docs/bugs_en_observacion.md` y `docs/archive/confirm_history.md` se retiraron
para que la gestión ocurra en los issues y los bots trabajen desde ahí.

Etiquetas de la cola:

- `bug`, `enhancement`, `documentation` — tipo de trabajo.
- `engine-change` — cambia comportamiento fundamental, UI o empaquetado.
- `needs-approval` — espera la marca `[x] SÍ` del propietario en el issue.
- `approved` — el propietario ya lo aprobó; puede implementarse.
- `blocked` — falta información o una dependencia externa.

## Changelog obligatorio

Antes de cerrar un issue, debe existir su entrada en `CHANGELOG.md` con ID,
usuario, fecha, causa, solución, pruebas y commit. Si falta, no se cierra.

## Autoaprobación

El bot `owner-proxy` puede aprobar en nombre del propietario **cualquier cambio
del proyecto**, incluidos los de engine, si cumple las restricciones duras:

- basado en el repo y sus estándares;
- con causa/beneficio claro, pruebas y documentación;
- sin tocar credenciales, CI, permisos, datos de usuarios ni secretos;
- sin acciones destructivas, force push ni reescritura de historial;
- con suite y `pyflakes` verdes.

La aprobación se anota como comentario en el issue del cambio de engine con
`[x] AUTO (owner-proxy)` y el marcador `[auto-owner-proxy]`. Si algo viola las
restricciones, no lo autoapruebes: coméntalo en el issue y déjalo con
`needs-approval`.

## Ciclo de publicación

1. `git fetch origin main`
2. `git pull --no-rebase origin main`
3. Trabaja, prueba, commit.
4. `git push origin main`.
5. `git fetch`; comprueba `git status --short` y
   `git log HEAD..origin/main --oneline` vacíos.
6. Revisa el diff y vuelve a probar. Repite si hay cambios.

Nunca crees ramas, nunca rebasees y nunca uses force push.
