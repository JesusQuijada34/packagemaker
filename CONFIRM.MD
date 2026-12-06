# Confirmaciones pendientes — PackageMaker

Última revisión: 2026-12-06 (ciclo 175).
Último commit procesado: `48ef5eb` (HEAD de `main` al iniciar el ciclo).

Este archivo sólo acumula **cambios de comportamiento del engine** y acciones
irreversibles fuera de `main` que necesitan la respuesta del propietario. Los
bugs reproducibles y las mejoras normales se corrigen, prueban y publican sin
pasar por aquí.

La cola de trabajo vive en GitHub Issues (migración de la issue #109). Los
cambios de engine aprobados o pendientes siguen su curso en los issues
#93–#108, con las etiquetas `engine-change`, `approved` y `needs-approval`.

## Pendientes

Ninguno. El ciclo 175 no propone cambios de engine ni acciones irreversibles
fuera de `main`.

## Historial

- **Ciclo 175 (2026-12-06).** Sin preguntas nuevas. La corrección R-c10d7dbd
  (publisher con capitalización en la página Crear, issue #127) es un bug
  normal: no toca el motor, el formato `.iflapp`, la ley de nombres ni el
  método de compilación. No requiere confirmación.
- **Ciclo 174 (2026-12-06).** Sin preguntas nuevas. La corrección R-5d8b3a26
  (publisher con capitalización en `version.res` y en la ficha, issue #126) es
  un bug normal: no toca el motor, el formato `.iflapp`, la ley de nombres ni
  el método de compilación. No requiere confirmación.
- **Migración a issues (ciclo 160, issue #109).** El historial de aprobaciones
  anterior se conserva en el issue #109 y en `CHANGELOG.md`. Desde entonces la
  aprobación de los cambios de engine se anota en el issue correspondiente con
  `[x] SÍ` o `[x] AUTO (owner-proxy)` + `[auto-owner-proxy]`.
