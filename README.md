# repo-standards

Plugin de Claude Code y workflows de GitHub con las normas comunes de mis repos: pull requests, commits, ramas, consolidación de Dependabot y el esqueleto de `.github`.

## Normas

- **Ramas**: `<tipo>/<descripcion-en-kebab>`. Nunca se hace commit ni push en `main`.
- **Commits**: Conventional Commits, `tipo(scope): resumen en minúsculas`, con scope opcional y sin punto final.
- **Títulos de PR**: `[TIPO] - Resumen`. Es el commit que queda en `main` tras el squash.
- **Cuerpo de PR**: la plantilla del repo, con `Context`, `List of changes` y `Type of change` marcado.
- **Tipos**: `feat`, `fix`, `refactor`, `style`, `test`, `docs`, `chore` y `perf`.
- **Merge**: siempre lo hace una persona. Ni los skills ni los workflows hacen merge.
- **Ramas mergeadas**: se borran solas (*Automatically delete head branches*). En los PR apilados, GitHub mueve el PR hijo a `main`.

## Qué incluye

| Pieza | Dónde | Qué hace |
| --- | --- | --- |
| `create-pull-request` | skill | Rama, commits, verificación, push y PR según las normas |
| `consolidate-dependabot` | skill | Une los PR de Dependabot en uno, arregla lo que rompen y cierra los originales |
| `bootstrap-repo` | skill | Instala el esqueleto en un repo o compara uno existente con él |
| `block_main.py` | hook | Bloquea a Claude los commits en `main` y los push a `main`. Analiza cada subcomando por separado (`cd`, `git -C`, heredocs), con tests en `tests/` |
| `pr-conventions.yml` | workflow reutilizable | Comprueba título, rama, cuerpo y commits del PR |
| `ci-node-pnpm.yml` | workflow reutilizable | lint → build → test, con `pnpm audit` y cobertura opcional |
| `dependabot-consolidate.yml` | workflow reutilizable | Ejecuta `consolidate-dependabot` con `claude-code-action` |
| `templates/` | ficheros | Plantilla de PR, `dependabot.yml`, workflows que llaman a los reutilizables, git hooks, reglas `deny` y el ruleset que protege `main` |

## Issues

Lo pendiente vive en issues de GitHub, nunca en notas sueltas.

| Momento | Qué se hace |
| --- | --- |
| Algo se deja para luego ("déjalo como TODO") | Issue con la etiqueta `todo` en el repo donde va el trabajo, con la plantilla `.github/ISSUE_TEMPLATE/todo.md`: contexto, causa, qué decidir, alternativa mientras tanto y cuándo está hecho. |
| Se empieza a trabajar en ella | Se asigna, lleva la etiqueta `in progress` y la rama es `<tipo>/<número>-<descripcion>`, por ejemplo `fix/78-extra-surnames`. |
| El PR la termina | `Closes #<número>` en el cuerpo: GitHub la cierra al mergear. |
| El PR hace solo una parte | `Refs #<número>` y, tras el merge, un comentario en la issue con lo hecho y lo que falta. |
| Se para sin terminar | Se quita `in progress` y se comenta dónde quedó. |
| Se hizo por otro lado o se descarta | Se cierra como `completed` o `not planned`, con un comentario que lo explica. |

`pr-conventions` lo comprueba: si la rama empieza por un número, el PR tiene que enlazar esa issue con `Closes`, `Fixes`, `Resolves` o `Refs`.

## Normas propias de cada repo

Cada repo puede tener `.claude/repo-standards.md` (plantilla en `templates/claude/repo-standards.md`) con lo que solo vale para él: comandos, pasos antes del commit, scopes, secciones extra del PR, cuidados al actualizar dependencias y convenciones de código. Los skills lo leen antes de actuar.

- Añade o endurece normas; nunca relaja las comunes (nada en `main`, sin force push, sin merge salvo petición, formato comprobado en CI).
- Sustituye a las copias de los skills dentro del repo: `bootstrap-repo` pasa lo propio de esas copias a este fichero y las quita, para que siempre se use la versión del plugin.

## Instalación

```bash
claude plugin marketplace add SarayBalbuena/saray-plugins
claude plugin install repo-standards@saray-plugins --scope user
```

En cada repo, ejecuta `/repo-standards:bootstrap-repo`. Añade lo que falte, conserva lo propio del repo y abre un PR.

## Workflows reutilizables

Cada repo solo tiene un fichero corto que llama a la versión fijada:

```yaml
jobs:
  conventions:
    uses: SarayBalbuena/repo-standards-plugin/.github/workflows/pr-conventions.yml@v1
```

La consolidación de Dependabot necesita, en cada repo, el secreto `CLAUDE_CODE_OAUTH_TOKEN` (`claude setup-token`). El secreto `DEPENDABOT_PR_TOKEN` es opcional: con un PAT, el CI se ejecuta en el PR consolidado.

## Protección de `main`

`templates/github/ruleset-main.json` es un *ruleset* de GitHub para la rama por defecto:

- No se puede borrar la rama ni hacer force push.
- Todo cambio entra por un PR, con merge por squash y las conversaciones resueltas.
- Los checks `verify / verify` y `conventions / conventions` tienen que estar en verde y al día con `main`.
- No exige aprobaciones, así que puedes mergear tus propios PR.

`bootstrap-repo` lo aplica después de migrar el repo, porque antes esos checks no existen. A mano se puede importar en *Settings → Rules → Rulesets → New ruleset → Import a ruleset*, o aplicar con:

```bash
gh api --method POST repos/<owner>/<repo>/rulesets --input templates/github/ruleset-main.json
```

## Versiones

Los repos usan la etiqueta `v1`. Un cambio compatible mueve `v1`, y un cambio que rompe crea `v2`.
