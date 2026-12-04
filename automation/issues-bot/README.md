# Bot de issues

## Diagnóstico

La app **sí envía** los issues y GitHub **sí entrega** los eventos:

- Los issues recientes `#76` y `#77` existen en el repo con la etiqueta
  `app-report` (creados por `JesusQuijada34`).
- La GitHub App `openhands-ai` está instalada para todas las repos del usuario y
  está suscrita a `issues`, `issue_comment`, `pull_request`, `push`, etc.

El fallo está en la automatización que procesa el evento:

```text
Local plugin path does not exist:
/tmp/automation-ac8c88e1-3da9-46a3-b0ed-06eb1338547c-finish-required
```

Esa automatización (`ac8c88e1-3da9-46a3-b0ed-06eb1338547c`) usa un **plugin
local** en `/tmp`. Los plugins locales solo sirven en un Agent Canvas local y el
directorio temporal desaparece; en Cloud no se pueden usar. Por eso el evento
llega, pero el run muere antes de arrancar y el bot no comenta ni cierra.

## Solución recomendada: prompt preset

El prompt preset no usa plugins ni rutas locales. El servicio empaqueta el
prompt y lo ejecuta en el sandbox.

```bash
# 1. Clave nueva de OpenHands (la anterior caducó: HTTP 401)
export OPENHANDS_API_KEY="..."

# 2. Ver la automatización rota y sus runs
python scripts/setup_issues_automation.py list
python scripts/setup_issues_automation.py show ac8c88e1-3da9-46a3-b0ed-06eb1338547c
python scripts/setup_issues_automation.py runs ac8c88e1-3da9-46a3-b0ed-06eb1338547c

# 3. Crear el reemplazo permanente
python scripts/setup_issues_automation.py create

# 4. Desactivar la rota (no se borra)
python scripts/setup_issues_automation.py disable ac8c88e1-3da9-46a3-b0ed-06eb1338547c --yes
```

También puedes hacer las dos cosas en un paso:

```bash
python scripts/setup_issues_automation.py replace ac8c88e1-3da9-46a3-b0ed-06eb1338547c --yes
```

El script crea un prompt preset con:

- Trigger `github`: `issues.opened` y `issue_comment.created`.
- Filtro `repository.full_name == 'JesusQuijada34/packagemaker'`.
- Repo clonado en `main`.
- Timeout de una hora.

## Verificar

1. `python scripts/setup_issues_automation.py list` muestra la automatización
   nueva como `enabled=true`.
2. `python scripts/setup_issues_automation.py runs <id>` muestra runs
   `COMPLETED` o `FAILED` con `error_detail`.
3. Abre un issue de prueba con la etiqueta `app-report`.
4. En menos de un minuto debe aparecer el comentario de acuse con
   `<!-- openhands-reply -->` y la divulgación de IA.
5. Si el run falla, revisa `error_detail`; si es `401`, la clave de OpenHands
   está caducada. Si es un error de plugin, la automatización sigue apuntando a
   una ruta local.

## Si prefieres plugin-spec

No uses `/tmp` ni un directorio sin commit. Crea el plugin en un repo remoto
(`github:JesusQuijada34/packagemaker` con `repo_path`) y verifica que
`.plugin/plugin.json` y `commands/<comando>.md` existan en `main`. El prompt
preset de este directorio es la opción más simple y no depende de plugins.
