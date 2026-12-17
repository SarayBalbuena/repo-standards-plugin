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
  - **Entonces** falla y lista ese commit; `feat(entries): add delete dialog`, `fix: something` y `Merge branch 'main'` pasan. `derived`: "el formato del commit igual para los dos"

- [ ] **AC-05: Hook local de commit** `layer: regression`
  - **Dado** `.githooks/commit-msg` del esqueleto
  - **Cuando** el mensaje es `Fix: Capital`, `feat: ends with period.` o `update readme`
  - **Entonces** sale con código 1; con `feat(entries): add delete dialog`, `fix: something` o `Merge branch 'main'` sale con 0. `derived`

- [ ] **AC-06: Claude no hace commit ni push en main** `layer: regression` `critical`
  - **Dado** el hook `block-main-commit.sh` del plugin
  - **Cuando** Claude ejecuta `git commit` o `git push -u origin HEAD` estando en `main`, o `git push origin main` desde cualquier rama
  - **Entonces** sale con código 2 y el mensaje "Blocked: never …"; en una rama de feature, `git commit` y `git push -u origin HEAD` salen con 0. `derived`

- [ ] **AC-07: Esqueleto con bootstrap-repo** `layer: ac`
  - **Dado** un repo sin alguno de los ficheros del esqueleto
  - **Cuando** se ejecuta `/repo-standards:bootstrap-repo`
  - **Entonces** se crea la rama `chore/repo-standards`, se añaden los ficheros que faltan conservando lo propio del repo, y se abre un PR `[CHORE] - Adopt the shared repo standards` sin merge. `derived`: "el esqueleto etc"

- [ ] **AC-08: Consolidación de Dependabot reutilizable** `layer: ac`
  - **Dado** un repo que llama a `dependabot-consolidate.yml@v1` con `secrets: inherit` y tiene `CLAUDE_CODE_OAUTH_TOKEN`
  - **Cuando** el miércoles a las 08:00 UTC hay PR abiertos de Dependabot
  - **Entonces** se abre un único PR `[CHORE] - Consolidate dependency updates (YYYY-MM-DD)`, se cierran los PR incluidos y el PR consolidado no se mergea. Con 0 PR de Dependabot el job `consolidate` no corre. `derived`: "tema de consolidacion del dependabot"

- [ ] **AC-09: CI común** `layer: ac`
  - **Dado** un repo que llama a `ci-node-pnpm.yml@v1`
  - **Cuando** se abre un PR
  - **Entonces** corren `pnpm audit --prod --audit-level=high`, lint, build y `pnpm exec vitest run` (o el `test-command` dado), en ese orden. `derived`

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
- [ ] El ruleset `main` está activo en cada repo migrado (sustituye al ruleset `main` desactivado que tienen hoy backend y frontend).
