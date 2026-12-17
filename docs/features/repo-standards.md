# Feature: repo-standards

**Estado**: En progreso | **Última actualización**: 2026-12-17
**Alcance**: ruta/pantalla: plugin de Claude Code (skills, hook) + workflows reutilizables de GitHub + `templates/` | mercados/variantes: repos de la cuenta `SarayBalbuena` con Node + pnpm (hoy `wind-tunnel-registry-backend` y `wind-tunnel-registry-frontend`) | dispositivos: no aplica (CLI y GitHub Actions)
**Fuente**: petición del usuario

## Historia de Usuario
- **Como** dueña de varios repos
- **Quiero** las mismas normas de PR, commits, ramas, CI y Dependabot en todos, desde cualquier terminal
- **Para** no copiar ficheros a mano ni que cada repo se desvíe

## Criterios de Aceptación
<!-- layer: ac = comprobable en GitHub/Claude Code real · regression = test automático del repo · manual = lo juzga una persona -->
- [ ] **AC-01: Título de PR** `layer: ac` `critical`
  - **Dado** un PR a `main` en un repo que llama a `pr-conventions.yml@v1`
  - **Cuando** el título es `fix: algo`, `[FEAT] -  doble espacio` o `[FEAT] - Termina en punto.`
  - **Entonces** el job `conventions` falla con el error "Title must look like '[FEAT] - Short summary'…"; con `[FIX] - Import sessions` o `[CHORE][FEAT] - Setup swagger` pasa. `derived`: "para tener las mismas normas"

- [ ] **AC-02: Rama del PR** `layer: ac`
  - **Dado** un PR a `main`
  - **Cuando** la rama es `Fix/Foo` o `feature-x`
  - **Entonces** el check falla con "Branch must be <type>/<kebab-desc>"; con `fix/own-accounts-same-name` pasa. `derived`

- [ ] **AC-03: Cuerpo del PR** `layer: ac`
  - **Dado** un PR a `main`
  - **Cuando** el cuerpo no tiene `## Context` o `## List of changes`, contiene `Fixes feature` o `Please include a short summary`, o no tiene ninguna casilla `- [x]`
  - **Entonces** el check falla con el error de esa sección. `derived`

- [ ] **AC-04: Formato de commit unificado** `layer: ac` `critical`
  - **Dado** un PR con un commit `Update readme` o `Fix: Capital`
  - **Cuando** corre el check
  - **Entonces** falla y lista ese commit; `feat(entries): add delete dialog`, `fix: something`, `Merge branch 'main'`, `Revert "feat: add x"`, `fixup! feat: add x` y `squash! feat: add x` pasan; `Revert stuff` falla. `derived`: "el formato del commit igual para los dos"
  - *Revisión 2026-12-17*: el CI acepta las mismas excepciones que el hook local (`Revert "`, `fixup! `, `squash! `), que antes rechazaba.

- [ ] **AC-05: Hook local de commit** `layer: regression`
  - **Dado** `.githooks/commit-msg` del esqueleto
  - **Cuando** el mensaje es `Fix: Capital`, `feat: ends with period.` o `update readme`
  - **Entonces** sale con código 1; con `feat(entries): add delete dialog`, `fix: something`, `Merge branch 'main'`, `Revert "feat: add x"`, `fixup! feat: add x` o `squash! feat: add x` sale con 0; con `Revert stuff` sale con 1. `tests/test_hooks.py` comprueba que el hook y el CI aceptan y rechazan los mismos mensajes. `derived`
  - *Revisión 2026-12-17*: `Revert` solo está exento con el formato de `git revert` (`Revert "…"`).

- [ ] **AC-06: Claude no hace commit ni push en main** `layer: regression` `critical`
  - **Dado** el hook `hooks/block_main.py` del plugin, que analiza cada subcomando en el directorio donde corre (`cd <repo> &&`, `git -C <repo>`)
  - **Cuando** Claude ejecuta `git commit` o `git push -u origin HEAD` en un repo en `main`, o `git push origin main`, `HEAD:main`, `+main` o `--all` desde cualquier rama
  - **Entonces** sale con código 2 y el mensaje "Blocked: never …"; en una rama de feature, `git commit` y `git push -u origin HEAD` salen con 0, igual que `git push origin v1` desde `main`, `git push -u origin HEAD; gh pr create --base main` y el texto de heredocs o comillas que mencione `git push origin main`. `derived`
  - *Revisión 2026-12-17*: antes se saltaba con `git -C` y `cd … &&`, y bloqueaba `gh pr create --base main` en el mismo comando que un push.

- [ ] **AC-07: Esqueleto con bootstrap-repo** `layer: ac`
  - **Dado** un repo sin alguno de los ficheros del esqueleto
  - **Cuando** se ejecuta `/repo-standards:bootstrap-repo`
  - **Entonces** se crea la rama `chore/repo-standards`, se añaden los ficheros que faltan conservando lo propio del repo, y se abre un PR `[CHORE] - Adopt the shared repo standards` sin merge. `derived`: "el esqueleto etc"

- [ ] **AC-08: Consolidación de Dependabot reutilizable** `layer: ac`
  - **Dado** un repo que llama a `dependabot-consolidate.yml@v1` con `secrets: inherit` y tiene `CLAUDE_CODE_OAUTH_TOKEN`
  - **Cuando** el miércoles a las 08:00 UTC hay PR abiertos de Dependabot
  - **Entonces** se abre un único PR `[CHORE] - Consolidate dependency updates (YYYY-MM-DD)`, se cierran los PR incluidos y el PR consolidado no se mergea. Con 0 PR de Dependabot el job `consolidate` no corre. `derived`: "tema de consolidacion del dependabot"
  - *Revisión 2026-12-17*: si al terminar no hay ningún PR `chore/dependabot-updates-*` abierto, el job falla con "No open chore/dependabot-updates-* PR after the run…"; sin `DEPENDABOT_PR_TOKEN` avisa de que el CI no correrá en el PR. Antes terminaba en verde sin PR (backend, run 50069519293).

- [ ] **AC-09: CI común** `layer: ac`
  - **Dado** un repo que llama a `ci-node-pnpm.yml@v1`
  - **Cuando** se abre un PR
  - **Entonces** corren con Node 24 (o el `node-version` dado) `pnpm audit --prod --audit-level=high`, lint, build y `pnpm exec vitest run` (o el `test-command` dado), en ese orden, con acciones que corren en Node 24 (`actions/checkout@v5`, `actions/setup-node@v5`, `pnpm/action-setup@v5`), sin el aviso de Node 20. `derived`
  - *Revisión 2026-12-17*: Node 22 → 24 por defecto. "hay que subir node, está en la 20 y eso vulnerable"

- [ ] **AC-15: Las ramas mergeadas se borran solas** `layer: ac`
  - **Dado** un repo con *Automatically delete head branches* activado (`delete_branch_on_merge: true`), como hace `bootstrap-repo` tras pedir confirmación
  - **Cuando** se hace squash and merge de un PR
  - **Entonces** su rama desaparece del remoto sin `--delete-branch`; si otro PR estaba apilado encima, GitHub lo mueve a `main` en vez de cerrarlo. `derived`: "las ramas se tienen que borrar solas cuando se hace squash and merge"

- [ ] **AC-16: CI del propio plugin** `layer: ac`
  - **Dado** un PR a `main` en `repo-standards-plugin`
  - **Cuando** corre `Plugin CI`
  - **Entonces** ejecuta `python3 -m unittest discover -s tests`, comprueba que todos los JSON y YAML se leen y ejecuta `claude plugin validate .`; si algo falla, el job `verify` falla. `derived`

- [ ] **AC-17: Normas propias del repo** `layer: ac`
  - **Dado** un repo con `.claude/repo-standards.md` que pide, por ejemplo, `pnpm lint:fix` antes de lint y el skill `verify-code` antes de cada commit
  - **Cuando** se ejecuta `repo-standards:create-pull-request` o `consolidate-dependabot`
  - **Entonces** el skill lee ese fichero antes de actuar y ejecuta esos pasos y comandos además de los comunes; si el fichero pidiera relajar una regla dura (commit en `main`, force push, merge sin petición), aplica la regla dura y lo dice. `derived`: "se añade algo que haya algún archivo para añadir las normas propias extendidas"

- [ ] **AC-18: Sin copias de los skills comunes** `layer: ac`
  - **Dado** un repo con copias propias de `create-pull-request` o `consolidate-dependabot` en `.claude/skills/`
  - **Cuando** se ejecuta `bootstrap-repo` y el usuario lo acepta
  - **Entonces** todo lo propio de esas copias pasa a `.claude/repo-standards.md` y las copias se borran, de modo que se usan los skills del plugin. `derived`: "las skills repetidas deben utilizar lo nuevo"

- [ ] **AC-19: Ciclo de vida de las issues** `layer: ac`
  - **Dado** trabajo pendiente en uno de los repos
  - **Cuando** se deja para luego, se empieza, se termina con un PR, se hace solo en parte o se descarta
  - **Entonces** hay una issue con la etiqueta `todo` (plantilla `.github/ISSUE_TEMPLATE/todo.md`); al empezar se asigna y lleva `in progress` y la rama es `<tipo>/<número>-…`; el PR que la termina dice `Closes #<número>` y el merge la cierra; uno parcial dice `Refs #<número>` y deja un comentario con lo que falta; si se descarta se cierra como `not planned` con el motivo. `derived`: "para el tema de las issues cuando ya se hayan hecho o se estén haciendo pon normas donde toca"

- [ ] **AC-20: El CI exige enlazar la issue** `layer: regression`
  - **Dado** un PR desde `fix/78-extra-surnames`
  - **Cuando** corre `pr-conventions`
  - **Entonces** falla con "Branch is for issue #78: add 'Closes #78' (or 'Refs #78' …)" si el cuerpo no tiene `Closes|Fixes|Resolves|Refs #78`; `Closes #789` no cuenta; una rama sin número al principio no lo exige. `derived`

- [ ] **AC-21: Review before the PR** `layer: ac`
  - **Given** a change ready to commit in any of the repos
  - **When** Claude opens the PR with `create-pull-request`
  - **Then** before the commit the repo's reviewer agent runs (or `/code-review` if the repo has none), its findings are fixed in the same branch, and the PR body says the review ran and what it found. `derived`: "this should go in the plugins so the backend does it too"

- [ ] **AC-22: Everything written in English** `layer: ac`
  - **Given** a user who asks in Spanish or any other language
  - **When** Claude writes commits, PR titles and bodies, issues, docs, acceptance criteria or code comments through these skills
  - **Then** all of it is in English; only Claude's replies to the user follow the user's language. `derived`: "it has to always write it in English, even if I ask in Spanish"

## Edge Cases y Validaciones
- [ ] **AC-10: PR de bots** `layer: ac`
  - **Dado** un PR abierto por `dependabot[bot]` u otro `*[bot]`
  - **Cuando** corre `pr-conventions`
  - **Entonces** termina en éxito con "Bot PR, skipped.". `derived`

- [ ] **AC-11: Versión del plugin en la consolidación** `layer: ac`
  - **Dado** `plugin-ref: v1`
  - **Cuando** corre la consolidación
  - **Entonces** se instala el plugin desde un checkout local de `SarayBalbuena/repo-standards-plugin` en `v1` (`plugin_marketplaces: ./.repo-standards-plugin`), porque `claude-code-action` solo acepta URLs que terminan en `.git`. `derived`

- [ ] **AC-12: Solo repos propios y sin nada ajeno** `layer: manual`
  - **Dado** el contenido del plugin
  - **Cuando** se revisa
  - **Entonces** no contiene skills ni referencias de Bluebox ni de otra organización. `derived`: "solo mis repos de aqui … nada de seat code"

- [ ] **AC-13: Protección de main** `layer: ac` `critical`
  - **Dado** un repo migrado al que se aplica `templates/github/ruleset-main.json`
  - **Cuando** se intenta borrar `main`, hacer force push a `main`, hacer push directo a `main`, o mergear un PR con `verify / verify` o `conventions / conventions` en rojo, desactualizado o sin squash
  - **Entonces** GitHub lo rechaza; un PR con los dos checks en verde, al día y con squash se mergea sin aprobaciones. `gh api repos/<owner>/<repo>/rules/branches/main` lista `deletion`, `non_fast_forward`, `pull_request` y `required_status_checks`. `derived`: "también debería proteger las ramas me haces un .json de configuración"

- [ ] **AC-14: No se aplica antes de migrar** `layer: manual`
  - **Dado** un repo cuyos checks aún se llaman `test` o `conventions`
  - **Cuando** se ejecuta `bootstrap-repo`
  - **Entonces** no aplica el ruleset hasta que `ci.yml` y `pr-conventions.yml` llaman a los workflows comunes en `main`, y pide confirmación antes de aplicarlo. `derived`

## Comprobaciones manuales
- [ ] `claude plugin validate .` pasa (hoy: solo aviso de icono ausente).
- [ ] `delete_branch_on_merge` es `true` en backend, frontend y los repos de plugins.
- [ ] El ruleset `main` está activo en cada repo migrado (sustituye al ruleset `main` desactivado que tienen hoy backend y frontend).
