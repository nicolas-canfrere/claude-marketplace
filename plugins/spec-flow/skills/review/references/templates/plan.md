---
feature: <feature>
status: draft
spec: docs/specs/<feature>/spec.md
---

# Plan — <feature>

## Commands
- Run one test file: `<commande>`
- Run the test suite: `<commande>`
- Checks: `<une commande par outil de qualité et par check de la CI>`
- Run locally: `<commande, ou N/A et pourquoi>`

## Test strategy
| Level | Location | Covers |
|---|---|---|
| <unit, integration, contract…> | `<dossier>` | INV-01, SC-02 |

The code carries no spec id and no task id: not in a test name, an annotation or a comment. Each task names the test of each scenario that it implements.

## Files
### Files to touch
| Action | File | Role | Justified by | Task |
|---|---|---|---|---|
| create | `<path>` | | SC-01 | T01 |

### Files not to touch
- `<path ou dossier>` — <pourquoi>

## Definition of Done
- [ ] The test suite passes.
- [ ] Each check of "Commands" passes.
- [ ] Each SC-nn of the spec has the test that its task names.
- [ ] No spec id and no task id in the code: test names, annotations and comments.
- [ ] Each INV-nn of the spec is checked by at least one test.
- [ ] No file outside "Files to touch" changed.
- [ ] No dependency outside section 4.2 of the spec was added.
- [ ] The app starts with the command "Run locally", and the nominal scenario <SC-nn> works by hand: <la requête, la commande ou la page, et le résultat attendu>.
- [ ] <une ligne par règle de contribution du brief : changelog à jour, documentation à jour… Pas de règle sur la PR : `drift` l'applique>
- [ ] <une ligne par contrôle propre à la feature : migration testée dans les deux sens, description publiée d'un contrat à jour…>

## Tasks

Status is one of: `todo`, `in-progress`, `blocked`, `done`. Only `build` changes it.

### T01 — <titre court>
- Status: todo
- Implements: INV-01, SC-01, CON-02
- Files: create `<path>`; modify `<path>` (<quoi>)
- Read first: `<path:line>` — <pourquoi>
- Test first: `<path du test>`
  - <SC-01 : entrée, résultat attendu, nom exact du test, dans le style du repo et sans identifiant>
- Steps:
  1. Write the tests. Run `<commande>`. Expected: fail on <raison>. <Si un test passe déjà avant le code parce que le comportement est déjà vrai, par exemple un 404 sur une route absente : nomme-le et donne la raison>
  2. <étape de code, avec les signatures et les noms exacts>
  3. Run `<commande>`. Expected: pass.
  4. Refactor the code of this task in the listed files: remove duplication, clarify names. Keep the behaviour. Run `<commande>`. Expected: pass.
- Done when: <critère vérifiable>
