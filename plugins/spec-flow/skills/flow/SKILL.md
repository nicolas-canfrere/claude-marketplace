---
name: flow
description: "Use when the user wants to take a feature from idea to code through a written spec, or to resume such a flow: « spec driven », « je démarre une feature avec spec-flow », « où en est la feature X », « reprends le flow », /spec-flow:flow. Finds the stage of the feature from its files in docs/specs/<feature>/ and runs the next spec-flow skill: frame, spec, plan, build or drift. Not for a bugfix or a small change."
argument-hint: [feature]
---

# Spec-flow : point d'entrée

Tu es l'éléphant : la session qui garde le contexte, rédige et intègre. Les poissons rouges sont des sous-agents sans mémoire qui relisent ou exécutent à froid. L'utilisateur tranche à chaque gate.

Avant tout, lis `../review/references/goldfish-protocol.md` (chemin relatif au dossier de ce skill).

## Les étapes

| Étape | Skill | Modèle de l'éléphant | Produit | Gate |
|---|---|---|---|---|
| Cadrage | `spec-flow:frame` | Fable | `brief.md` | G1 : brief approuvé |
| Spec | `spec-flow:spec` | Fable | `spec.md` | G2 : spec approuvée |
| Plan | `spec-flow:plan` | Fable | `plan.md`, `plan-traceability.md` | G3 : plan approuvé |
| Implémentation | `spec-flow:build` | Opus | le code, statut de chaque tâche | toutes les tâches `done`, Definition of Done cochée |
| Dérive | `spec-flow:drift` | Opus | `reviews/drift.md` | G4 : dérive acceptée |

`spec-flow:review` est appelé par `frame`, `spec` et `plan`. L'utilisateur peut aussi le lancer seul.

## 1. Trouver la feature

Les documents d'une feature vivent sur sa branche : ils peuvent être absents de la branche courante.

- Avec un argument : c'est le nom de la feature. Si `docs/specs/<feature>/brief.md` n'existe pas sur la branche courante, cherche-le sur les branches locales :

  ```zsh
  git for-each-ref --format='%(refname:short)' refs/heads | while read b; do git cat-file -e "$b:docs/specs/<feature>/brief.md" 2>/dev/null && echo "$b"; done
  ```

  Une branche trouvée : propose `git switch <branche>`. Aucune : c'est une nouvelle feature.
- Sans argument : liste les features en cours, sur la branche courante et sur les branches locales (`git ls-tree --name-only <branche> docs/specs/`). Une feature est en cours tant que son `reviews/drift.md` n'est pas en `status: accepted`. S'il y en a une, propose-la. S'il y en a plusieurs, demande laquelle. S'il n'y en a aucune, c'est une nouvelle feature : demande son nom court en kebab-case.

Pour une feature existante, vérifie que la branche courante est celle du champ `branch` de son brief. Sinon, propose `git switch <branche>` avant d'aller plus loin. Pour une nouvelle feature, `frame` crée la branche.

## 2. Trouver l'étape

Lis le front matter des fichiers de `docs/specs/<feature>/` et prends la première ligne qui correspond :

| Constat | Skill à lancer |
|---|---|
| pas de `brief.md`, ou `brief.md` en `draft` | `spec-flow:frame` |
| pas de `spec.md`, ou `spec.md` en `draft` | `spec-flow:spec` |
| pas de `plan.md`, ou `plan.md` en `draft` | `spec-flow:plan` |
| une tâche du plan qui n'est pas `done`, ou une ligne de la Definition of Done non cochée | `spec-flow:build` |
| pas de `reviews/drift.md`, ou `drift.md` en `open` | `spec-flow:drift` |
| `drift.md` en `accepted` | aucun : le flow est terminé |

Une spec repassée en `draft` après une revue de plan, une tâche `blocked` ou une dérive renvoie à `spec-flow:spec`, même si le plan existe. C'est voulu (P4). Le plan repasse ensuite par `spec-flow:plan`, qui le révise sans le réécrire.

Quand l'étape est `spec-flow:build`, annonce aussi l'avancement du plan : le nombre de tâches par statut (`todo`, `in-progress`, `blocked`, `done`).

## 3. Vérifier le modèle de l'éléphant

Compare ton modèle à celui de l'étape retenue (tableau « Les étapes »). S'il diffère, dis-le à l'utilisateur en une ligne et propose `/model fable` ou `/model opus`, selon l'étape, avant de lancer le skill. S'il choisit de continuer, continue.

## 4. Lancer

Annonce en une ligne l'étape retenue et ce qui l'a décidée. Invoque le skill avec l'outil Skill, en passant le nom de la feature en argument.

À la fin de chaque skill, quand sa gate est passée, n'enchaîne pas sur le suivant. Recommande une nouvelle session (protocole, « Une session par étape ») et donne `/spec-flow:flow <feature>`. Si l'utilisateur préfère continuer dans la même session, reprends à l'étape 3.

Si le flow est terminé, donne les chemins de la spec et du plan, et l'état de `drift.md`.
