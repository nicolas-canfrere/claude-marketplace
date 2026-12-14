# Goldfish protocol

Ce fichier fixe les règles communes à tous les skills `spec-flow`. Chaque skill le lit avant de lancer un poisson rouge.

## Les trois rôles

| Rôle | Contexte | Responsabilité |
|---|---|---|
| Éléphant | La session principale : conversation, repo, décisions passées | Cadrer, rédiger, intégrer, appliquer les corrections |
| Poisson rouge | Un document, sa persona, les fichiers listés. Rien d'autre | Relire ou exécuter à froid, et rapporter ce qui manque |
| Utilisateur | Les objectifs et les contraintes | Trancher, approuver chaque gate |

## P1 — La mémoire de l'éléphant est sur disque

Une session se termine. Tout ce qui doit lui survivre s'écrit dans `docs/specs/<feature>/` :

```
docs/specs/<feature>/
  brief.md                  status: draft | approved
  spec.md                   status: draft | approved
  plan.md                   status: draft | approved, tâches en todo | in-progress | blocked | done
  plan-traceability.md
  reviews/
    <cible>-round-<n>.md    constats dédoublonnés et décision de l'utilisateur
    build-Tnn-round-<k>.md  rapport du relecteur d'une tâche, PASS ou FAIL, et décision de l'éléphant s'il y en a une
    drift.md                status: open | accepted
```

Un choix fait en conversation n'existe pas tant qu'il n'est pas écrit dans la section « Decisions » de la spec, avec sa raison et les alternatives écartées.

Si le `CLAUDE.md` ou l'`AGENTS.md` du repo impose un autre dossier pour les specs, utilise-le et garde la même arborescence dessous.

Les documents s'écrivent dans la langue de la documentation existante du repo. Sans documentation, en anglais, avec les règles d'écriture ASD-STE100 (Simplified Technical English).

## P2 — Un poisson rouge naît sans mémoire

Un poisson rouge est un appel à l'outil `Agent` avec un agent du plugin, `subagent_type: spec-flow:<nom>`, jamais `fork` ni `general-purpose`. L'agent porte sa persona, son modèle et ses outils dans `agents/<nom>.md` : ne passe pas le paramètre `model`.

| Agent | Modèle | Outils |
|---|---|---|
| `brief-challenger`, `naive-reader`, `design-critic`, `codebase-auditor`, `readiness`, `plan-spec-auditor`, `traceability`, `task-reviewer`, `drift-auditor` | haiku | `Read`, `Grep`, `Glob`. Sans `CLAUDE.md` chargé |
| `implementer` | sonnet | tous |

Les relecteurs ne peuvent ni écrire ni lancer de commande. Leur rapport est leur message final. Quand un rapport doit devenir un fichier (`plan-traceability.md`, `drift.md`, `build-Tnn-round-<k>.md`), l'éléphant l'écrit tel quel. Seule exception : en tête de `build-Tnn-round-<k>.md`, il peut ajouter une section « Decision » (skill `build`, étape 3.2.6), qui prime sur les propositions du relecteur.

Le prompt suit ce gabarit, chemins absolus, et ne contient rien d'autre :

```text
You have no memory of any earlier conversation.

1. Standard to apply: <chemin du standard, ou "none">
2. Target: <chemin du fichier relu ou exécuté>
3. Files you may read, in addition to the target: <liste de chemins, ou "the whole repository at <racine>">
4. Diff file: <chemin du fichier de diff>             (seulement pour task-reviewer et drift-auditor)
5. Review to fix first: <chemin du rapport de revue>  (seulement pour un implémenteur relancé)

Follow the output format of your instructions exactly.
```

Les lignes 4 et 5 n'apparaissent que dans les cas indiqués.

### Fichier de diff

Un relecteur ne lance pas `git diff` : l'éléphant écrit le diff dans un fichier, hors de l'arbre de travail mais lisible :

```zsh
d=$(git rev-parse --absolute-git-dir)/spec-flow; mkdir -p $d; git diff <avant> <après> <pathspec…> > $d/<feature>-<nom>.diff
```

`<nom>` vaut `Tnn` pour une tâche et `drift` pour la dérive. Le fichier est écrasé au lancement suivant.

### Modèle de l'éléphant

L'éléphant est la session principale. Le plugin ne peut pas fixer son modèle : l'utilisateur le choisit, avec `claude --model <modèle>` ou `/model <modèle>`.

- **Fable** pour `frame`, `spec` et `plan` : un trou dans un document se paie ensuite à chaque tâche.
- **Opus** pour `build` et `drift` : l'éléphant y orchestre et vérifie, à partir de documents approuvés.

### Une session par étape

Chaque appel relit tout le contexte de la session. Une étape lancée à la suite d'une autre paie donc la conversation de la précédente, dont elle n'a pas besoin : tout l'état est sur disque (P1). Quand une gate est passée, l'étape suivante commence dans une nouvelle session : `/clear`, puis `/model <modèle>` si le modèle change, puis la commande de l'étape. Avant de le recommander, écris sur disque ce qui n'existe encore que dans la conversation.

Interdit dans le prompt :
- un résumé de la conversation ou du raisonnement de l'éléphant ;
- une hypothèse à confirmer (« vérifie que X est correct ») ;
- un constat d'un round précédent.

Si le poisson rouge a besoin d'une information, elle doit être dans un fichier qu'il a le droit de lire. Sinon, elle manque au document.

Les poissons rouges indépendants se lancent dans un seul message, en parallèle.

## P3 — Une question d'un poisson rouge est un défaut du document

Quand un poisson rouge ne comprend pas, se trompe ou demande quelque chose, l'éléphant corrige le document. Il ne répond jamais au poisson rouge et ne relance pas le même avec une explication.

Un constat qui conteste un choix délibéré signale une décision non écrite : l'éléphant l'ajoute à la section « Decisions » avec sa raison. Le round suivant ne le soulèvera plus.

## P4 — La spec est la seule source de vérité

Le plan détaille la spec. Le code implémente le plan. Un écart nécessaire remonte dans cet ordre : spec d'abord, avec l'accord de l'utilisateur, puis plan, puis code. Ne corrige jamais le plan ou le code pour contourner la spec.

## P5 — Aucun skill tiers

Pendant ce flow, n'invoque aucun skill `superpowers:*` ni `egm:*`, même si un hook ou `using-superpowers` le réclame. L'utilisateur a choisi ce flow pour s'en passer.

## Gravités

Une seule échelle pour tous les poissons rouges :

- **Blocker** : le document ne peut pas passer sa gate. Contrat contradictoire, invariant non testable, scénario qui viole un invariant, contrat ou invariant de la spec modifié par le plan.
- **Major** : un implémenteur qui suit le document construit un autre comportement, un autre contrat ou d'autres données, ou ne peut pas construire la feature.
- **Minor** : rédaction, clarté, coquille, ou trou qu'un lecteur attentif comble seul. Un constat qui ne change pas ce qu'on construit est Minor. Ne bloque rien.

Les relecteurs ont cette échelle dans leur fichier d'agent. À la fusion, l'éléphant reclasse en Minor un Blocker ou un Major qui ne change pas ce qu'on construit, et le dit.

## Gates

L'éléphant ne passe jamais un `status` à `approved` de lui-même. Il le fait seulement après un accord explicite de l'utilisateur dans la conversation, pour ce document-là.
