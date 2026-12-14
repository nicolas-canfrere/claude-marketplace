# spec-flow

Un workflow de spec driven design pour Claude Code : une feature passe de l'idée au code par une spec écrite, relue et approuvée avant la première ligne de code.

Le workflow repose sur le modèle **éléphant et poisson rouge** :

- l'**éléphant** est la session qui garde le contexte et qui rédige ;
- les **poissons rouges** sont des sous-agents sans mémoire, qui relisent ou exécutent à froid ;
- l'**utilisateur** tranche à chaque étape.

Le plugin n'utilise aucun skill tiers : ni Superpowers, ni EGM.

## Sommaire

1. [Le modèle éléphant et poisson rouge](#1-le-modèle-éléphant-et-poisson-rouge)
2. [Démarrage rapide](#2-démarrage-rapide)
3. [Vue d'ensemble du flow](#3-vue-densemble-du-flow)
4. [Les fichiers produits](#4-les-fichiers-produits)
5. [Les cinq principes](#5-les-cinq-principes)
6. [Les étapes en détail](#6-les-étapes-en-détail)
7. [Les relecteurs](#7-les-relecteurs)
8. [Gravités, rounds et convergence](#8-gravités-rounds-et-convergence)
9. [Quand un écart remonte](#9-quand-un-écart-remonte)
10. [Reprendre un flow interrompu](#10-reprendre-un-flow-interrompu)
11. [Personnaliser](#11-personnaliser)
12. [Limites connues](#12-limites-connues)
13. [Organisation du plugin](#13-organisation-du-plugin)

---

## 1. Le modèle éléphant et poisson rouge

### Le problème

L'agent qui rédige une spec connaît tout le contexte de la conversation. C'est ce qui le rend utile, et c'est aussi ce qui l'aveugle. Il ne voit pas ce qui manque au document, parce que le contexte comble les trous à sa place. Le même biais touche l'humain qui a mené la discussion.

Le développeur qui implémentera la feature n'aura pas ce contexte, qu'il soit humain ou agent. Il n'aura que le document.

### La réponse

Les deux besoins sont séparés en deux rôles :

| Rôle              | Ce qu'il sait                                                | Ce qu'il fait                                                                              |
|-------------------|--------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| **Éléphant**      | Tout : la conversation, le repo, les décisions passées       | Il cadre la feature, rédige les documents, intègre les retours et applique les corrections |
| **Poisson rouge** | Un document, sa persona, une liste de fichiers. Rien d'autre | Il relit ou exécute à froid et rapporte ce qui lui manque                                  |
| **Utilisateur**   | Les objectifs et les contraintes                             | Il tranche chaque constat et approuve chaque gate                                          |

Un poisson rouge reproduit la situation du futur lecteur. S'il bute, le futur lecteur butera aussi. D'où la règle centrale du flow : **une question d'un poisson rouge est un défaut du document**. L'éléphant corrige le document, il ne répond pas au poisson rouge.

### Où le modèle s'applique

Le modèle ne sert pas qu'à la relecture. Il s'applique à chaque étape où un document doit tenir seul :

| Étape          | Ce que l'éléphant produit | Ce que fait le poisson rouge                                                      |
|----------------|---------------------------|-----------------------------------------------------------------------------------|
| Cadrage        | Un brief                  | Il relève les hypothèses implicites                                               |
| Spec           | Une spec                  | Quatre relecteurs la relisent, chacun sous un angle, en huit agents au round 1     |
| Plan           | Un plan                   | Un auditeur le compare à la spec, un autre agent dresse la matrice de traçabilité |
| Implémentation | Une tâche du plan         | Un agent implémente la tâche à partir du plan seul, un autre relit son diff       |
| Dérive         | Le code livré             | Un agent compare la spec au code                                                  |

À l'implémentation, le modèle sert de test du plan. Si un implémenteur sans mémoire ne peut pas exécuter la tâche, c'est que la tâche est incomplète.

---

## 2. Démarrage rapide

### Installation

Pour l'essayer sans l'installer :

```bash
claude --plugin-dir /chemin/vers/spec-flow
```

Une fois le plugin publié dans une marketplace :

```bash
claude plugin install spec-flow@<marketplace>
```

### Lancer une feature

```text
/spec-flow:flow webhook-delivery
```

`flow` regarde l'état de `docs/specs/webhook-delivery/` et lance l'étape suivante. Sans argument, il propose les features en cours.

Chaque étape se lance aussi seule :

```text
/spec-flow:frame  <feature>
/spec-flow:spec   <feature>
/spec-flow:review <brief|spec|plan> <feature>
/spec-flow:plan   <feature>
/spec-flow:build  <feature>
/spec-flow:drift  <feature>
```

### Quand ne pas l'utiliser

Le flow ne vaut pas son coût pour un bugfix, un refactor local ou un changement de quelques lignes. `frame` le détecte et s'arrête.

---

## 3. Vue d'ensemble du flow

```mermaid
flowchart TD
    A([Idée]) --> F[frame<br/>cadrage]
    F --> RB{{review brief<br/>brief-challenger}}
    RB --> G1{G1<br/>brief approuvé ?}
    G1 -- non --> F
    G1 -- oui --> S[spec<br/>rédaction]
    S --> RS{{review spec<br/>4 relecteurs}}
    RS --> G2{G2<br/>spec approuvée ?}
    G2 -- non --> S
    G2 -- oui --> P[plan<br/>découpage en tâches]
    P --> RP{{review plan<br/>plan-spec-auditor}}
    RP -- écart dans la spec --> S
    RP --> T{{traceability}}
    T --> G3{G3<br/>plan approuvé ?}
    G3 -- non --> P
    G3 -- oui --> B[build<br/>tâche par tâche]
    B -- tâche bloquée par la spec --> S
    B --> D{{drift<br/>drift-auditor}}
    D -- corriger le code --> B
    D -- corriger la spec --> S
    D --> G4{G4<br/>dérive acceptée ?}
    G4 -- oui --> Z([PR])
```

Les rectangles sont des étapes de l'éléphant, les hexagones des poissons rouges, les losanges des gates humaines.

| Étape          | Skill   | Entrée exigée             | Produit                           | Gate                                   |
|----------------|---------|---------------------------|-----------------------------------|----------------------------------------|
| Cadrage        | `frame` | rien                      | `brief.md`                        | **G1** : brief approuvé                |
| Spec           | `spec`  | brief approuvé            | `spec.md`                         | **G2** : spec approuvée                |
| Plan           | `plan`  | spec approuvée            | `plan.md`, `plan-traceability.md` | **G3** : plan approuvé                 |
| Implémentation | `build` | plan approuvé             | le code, le statut des tâches     | tâches `done`, Definition of Done cochée |
| Dérive         | `drift` | tâches `done`, Definition of Done cochée | `reviews/drift.md` | **G4** : dérive acceptée               |

Chaque skill vérifie son entrée. Si elle manque, il le dit, donne la commande de l'étape précédente et s'arrête.

---

## 4. Les fichiers produits

### Arborescence

```text
docs/specs/<feature>/
├── brief.md                  status: draft | approved   branch: <branche>
├── spec.md                   status: draft | approved
├── plan.md                   status: draft | approved   base: <sha>
├── plan-traceability.md
└── reviews/
    ├── brief-round-1.md
    ├── spec-round-1.md
    ├── spec-round-2.md
    ├── plan-round-1.md
    ├── build-T03-round-1.md  un par relecture de tâche, PASS ou FAIL
    └── drift.md              status: open | accepted
```

Si le `CLAUDE.md` ou l'`AGENTS.md` du repo impose un autre dossier pour les specs, le flow l'utilise et garde la même arborescence dessous.

Les documents s'écrivent dans la langue de la documentation existante du repo. Si le repo n'a pas de documentation, ils sont en anglais, avec les règles ASD-STE100 (Simplified Technical English).

### Le rôle de chaque fichier

| Fichier | Contenu | Qui l'écrit | Qui le lit |
|---|---|---|---|
| `brief.md` | Le problème, les utilisateurs, le critère de succès, le périmètre, les contraintes, l'approche retenue et les approches écartées, l'outillage du repo, le code concerné | L'éléphant (`frame`) | `brief-challenger`, puis l'éléphant (`spec`) |
| `spec.md` | La seule source de vérité de la feature (voir ci-dessous) | L'éléphant (`spec`) | Tous les poissons rouges qui suivent |
| `plan.md` | Le comment : commandes, stratégie de test, fichiers à toucher et à ne pas toucher, Definition of Done, tâches `T01`, `T02`… | L'éléphant (`plan`) | `plan-spec-auditor`, `traceability`, l'implémenteur, `task-reviewer` |
| `plan-traceability.md` | Une ligne par invariant et par scénario : tâches, tests, statut `covered`, `partial` ou `missing` | Le poisson rouge `traceability` | L'éléphant et l'utilisateur, à la gate G3 |
| `reviews/<type>-round-<n>.md` | Les constats fusionnés d'un round de revue et la décision prise pour chacun | L'éléphant (`review`) | L'utilisateur, et l'historique |
| `reviews/build-Tnn-round-<k>.md` | Le rapport d'un `task-reviewer`, PASS ou FAIL, précédé d'une section « Decision » quand l'éléphant retient une autre correction | L'éléphant (`build`) | L'implémenteur relancé sur cette tâche, et l'historique des Minor |
| `reviews/drift.md` | Les divergences entre la spec et le code, puis tes décisions | Le poisson rouge `drift-auditor`, puis l'éléphant | L'utilisateur, à la gate G4 |

### La structure de la spec

La spec dit pourquoi et quoi. Ses sections suivent l'ordre pourquoi → quoi → contraintes → comment → vérification :

```text
front matter                  status, state, created, completed, brief, ticket, services, depends-on
1. Intent                     problème, objectif observable de l'extérieur, non-objectifs
2. Glossary                   terme, définition, nom dans le code (ou "new")
3. Invariants                 INV-nn, métier puis techniques : une règle MUST / MUST NEVER,
                              et la colonne "Verified by" (scénarios ou test précis)
4. Constraints                stack et conventions imposées, dépendances permises et interdites,
                              décisions DEC-nn, chacune avec son ADR (lien, new ou none)
5. Contracts                  CON-nn : API synchrones, messages et événements, persistance,
                              plus l'impact sur les autres services
6. Design                     composants, responsabilités, path:line du code existant,
                              schémas Mermaid : composants, flux nominal, états
7. Scenarios                  SC-nn en Gherkin, chacun avec "Verifies: INV-nn"
8. Risks, observability       risques et parades, logs, métriques, corrélation,
   and rollout                feature flag, ordre de déploiement, rollback
9. Open questions             Q-nn : blocking | non-blocking | resolved
   and assumptions
```

Le front matter porte deux champs d'état distincts :

| Champ | Valeurs | Sens | Qui l'écrit |
|---|---|---|---|
| `status` | `draft`, `approved` | L'approbation du document, à la gate G2 | `spec`, `drift` quand la spec est corrigée |
| `state` | `pending`, `in-progress`, `done` | L'avancement de la feature | `spec` à la création (`pending`), `build` au démarrage (`in-progress`), `drift` à la gate G4 (`done`) |

`created` prend la date de création de la spec. `completed` vaut `none`, puis la date de la gate G4.

Les schémas de la section 6.1 donnent une vue rapide de ce qui va être construit : les composants nouveaux et modifiés, le flux du scénario nominal, et le cycle de vie quand la feature en change un. Ils sont en Mermaid, rendu par GitHub et la plupart des éditeurs. Un schéma illustre le texte : `naive-reader` signale un schéma qui le contredit.

Trois règles structurent la spec :

- **Invariants et scénarios.** Un invariant est une règle qui ne doit jamais être violée. Un scénario est un exemple qui en vérifie au moins un. Un scénario qui ne vérifie aucun invariant révèle un invariant manquant. En cas de contradiction, l'invariant l'emporte : l'implémenteur s'arrête et le signale.
- **Pas de trou silencieux.** Une section sans objet contient `N/A` et une ligne qui dit pourquoi. Aucune section n'est supprimée.
- **Questions à statut.** Une question `blocking` empêche l'approbation. Une question `non-blocking` porte l'hypothèse retenue. Une question `resolved` porte sa réponse, que la spec intègre.

La spec ne contient ni liste de fichiers, ni ordre d'étapes, ni commande de test : tout cela appartient au plan.

### La structure du plan

```text
front matter                  status, spec, base (écrit par build)
Commands                      un fichier de test, toute la suite, chaque outil de qualité
Test strategy                 niveau, emplacement, identifiants couverts
Files
  Files to touch              action, fichier, rôle, identifiants qui le justifient, tâche
  Files not to touch          ce qu'un implémenteur serait tenté de modifier, et pourquoi
Definition of Done            cases vérifiables par une commande ou un diff
Tasks                         T01, T02… chacune test d'abord
```

### Les identifiants

| Préfixe | Désigne | Portée | Stabilité |
|---|---|---|---|
| `INV-nn` | Un invariant | La spec | Ne change jamais. Un numéro supprimé n'est jamais réutilisé |
| `SC-nn` | Un scénario | La spec | Idem |
| `CON-nn` | Un contrat : API, message, événement, structure persistée, fichier | La spec | Idem |
| `DEC-nn` | Une décision | La spec | Idem |
| `Q-nn` | Une question ouverte ou une hypothèse | La spec | Idem |
| `Tnn` | Une tâche | Le plan | Stable pendant le build |
| `<B\|S\|P><n>-Fk` | Un constat de revue : le document (brief, spec, plan), le round, le numéro | Un round | Unique dans toute la revue, par exemple `S2-F1` |
| `Xn` | Une divergence de dérive | `drift.md` | Stable dans le fichier |

Ces identifiants sont la colle du flow :
- une tâche cite les `INV`, `SC` et `CON` qu'elle implémente ;
- le plan nomme le test de chaque `SC-nn` : son fichier et son nom exact ;
- la matrice de traçabilité relie les `INV` et les `SC` aux `T` et aux tests ;
- une divergence de dérive cite l'identifiant qu'elle concerne.

Aucun de ces identifiants n'entre dans le code : ni nom de test, ni annotation, ni commentaire. Ils repartent de 01 à chaque spec : un `SC-01` laissé dans un test répondrait aussi au `SC-01` de la feature suivante, et la vérification passerait à tort.

Pendant la revue, tu réponds par codes : « applique S2-F1 à S2-F4, écarte S2-F5 ». Une réponse sans préfixe vise le round en cours.

### Le statut des tâches

Chaque tâche du plan porte un champ `- Status:`, que seul l'éléphant change, dans `build` :

```mermaid
stateDiagram-v2
    [*] --> todo
    todo --> in_progress: lancement de l'implémenteur
    in_progress --> done: relecture PASS et vérification par l'éléphant
    in_progress --> blocked: trou dans la spec, ou deux échecs de relecture
    blocked --> todo: spec corrigée et plan révisé, ou décision de l'utilisateur
    done --> todo: Definition of Done en échec, ou spec changée qui invalide la tâche
```

| Status | Sens | Ligne ajoutée à la tâche |
|---|---|---|
| `todo` | Pas commencée | |
| `in-progress` | Un implémenteur travaille dessus | `- Started from: <sha d'arbre>` : la photo avant |
| `blocked` | Elle attend une décision prise hors de la boucle | `- Blocked by: <question, Q-nn ou rapport de relecture>` |
| `done` | Implémentée, relue, vérifiée par l'éléphant | `Started from` est retiré |

Ce statut sert de tableau de bord : `flow` annonce le nombre de tâches par statut quand il reprend sur `build`. Il sert aussi à la reprise. La première tâche qui n'est pas `done` dit où reprendre, et son statut dit comment :
- une tâche `in-progress` trouvée au démarrage a été interrompue. L'arbre de travail peut contenir un travail partiel : l'éléphant te montre ce qui a changé depuis `Started from`, puis propose de relancer un implémenteur sur l'état actuel. Il ne jette jamais ce travail de lui-même ;
- une tâche `blocked` arrête `build`. L'éléphant te dit ce qui la bloque.

Les cases de la Definition of Done se cochent à la fin de `build`, une par une, chacune après sa vérification.

---

## 5. Les cinq principes

Ils sont définis dans `skills/review/references/goldfish-protocol.md`. Chaque skill lit ce fichier avant de commencer.

### P1 — La mémoire de l'éléphant est sur disque

L'éléphant se souvient de tout pendant la session, mais une session finit toujours par se terminer. Tout ce qui doit lui survivre s'écrit donc dans `docs/specs/<feature>/`.

En pratique, un choix fait en conversation n'existe pas tant qu'il n'est pas écrit dans la section « Decisions » de la spec, avec sa raison et les alternatives écartées. Grâce à cette règle, le flow se reprend dans une nouvelle session sans perte.

### P2 — Un poisson rouge naît sans mémoire

Un poisson rouge est un agent du plugin, déclaré dans `agents/<nom>.md` et lancé avec l'outil `Agent` et `subagent_type: spec-flow:<nom>`. Ce n'est jamais un `fork`, qui hériterait du contexte. Le fichier de l'agent porte trois choses :

- **sa persona**, dans le corps du fichier ;
- **son modèle** : `haiku` pour les neuf relecteurs, `sonnet` pour l'implémenteur ;
- **ses outils** : les relecteurs n'ont que `Read`, `Grep` et `Glob`, et démarrent sans `CLAUDE.md` chargé (`omitClaudeMd: true`). Ils ne peuvent ni écrire ni lancer de commande : leur rapport est leur message final. Quand ce rapport doit devenir un fichier, l'éléphant l'écrit tel quel. Seule exception : il peut ajouter une section « Decision » en tête du rapport d'un `task-reviewer`.

Le prompt suit un gabarit fixe et ne contient que des chemins :

```text
You have no memory of any earlier conversation.

1. Standard to apply: <standard, ou "none">
2. Target: <fichier relu ou exécuté>
3. Files you may read, in addition to the target: <liste, ou "the whole repository at <racine>">
4. Diff file: <fichier de diff>                      (task-reviewer et drift-auditor)
5. Review to fix first: <rapport de revue>           (implémenteur relancé)

Follow the output format of your instructions exactly.
```

Comme un relecteur ne peut pas lancer `git diff`, l'éléphant écrit le diff dans un fichier sous le dossier git du repo, hors de l'arbre de travail : `$(git rev-parse --absolute-git-dir)/spec-flow/<feature>-<Tnn|drift>.diff`.

Trois choses sont interdites dans ce prompt :

- un résumé de la conversation ou du raisonnement de l'éléphant ;
- une hypothèse à confirmer, comme « vérifie que X est correct ». Un agent à qui l'on tend une hypothèse a tendance à la confirmer ;
- un constat d'un round précédent.

Si le poisson rouge a besoin d'une information, elle doit être dans un fichier qu'il a le droit de lire. Sinon, c'est qu'elle manque au document.

Chaque round crée de nouveaux agents. Un agent relancé avec `SendMessage` garde ce qu'il a lu : ce n'est plus un poisson rouge.

**Et l'éléphant ?** Ce n'est pas un agent : c'est la session principale, la seule qui a la conversation avec toi. Le plugin ne peut pas fixer son modèle. Le champ `model` d'un SKILL.md ne vaut que pour le tour où tu tapes la commande, et pas quand un skill en lance un autre. Choisis-le donc toi-même, avec `claude --model <modèle>` ou `/model <modèle>` : Fable pour `frame`, `spec` et `plan`, Opus pour `build` et `drift`. `flow` compare ton modèle à celui de l'étape et te prévient s'ils diffèrent.

### P3 — Une question d'un poisson rouge est un défaut du document

L'éléphant corrige le document. Il ne répond jamais au poisson rouge, et ne relance pas le même agent avec une explication.

Un cas revient souvent : le constat conteste un choix fait exprès. Cela veut dire que la décision n'est pas écrite. L'éléphant l'ajoute à la section « Decisions » avec sa raison, et le round suivant ne la soulèvera plus. Le rejet d'un constat finit donc lui aussi dans le document, pas dans la conversation.

### P4 — La spec est la seule source de vérité

Le plan détaille la spec et le code implémente le plan. Un écart nécessaire remonte toujours dans le même ordre :

```text
spec  →  plan  →  code
```

On corrige d'abord la spec, avec l'accord de l'utilisateur. On refait ensuite le plan, puis le code. On ne contourne jamais la spec dans le plan ou dans le code, même quand le contournement a l'air meilleur. La section 9 décrit les cas concrets.

### P5 — Aucun skill tiers

Pendant le flow, l'éléphant n'invoque aucun skill `superpowers:*` ni `egm:*`, même si un hook le réclame. Le hook de démarrage de Superpowers pousse `brainstorming` à chaque session, et cette règle sert à lui résister.

### Les gates

L'éléphant ne passe jamais un `status` à `approved` de lui-même. Il le fait seulement quand l'utilisateur a donné son accord explicite, dans la conversation, pour ce document-là.

---

## 6. Les étapes en détail

### 6.1 `flow` — le point d'entrée

**Rôle.** Il trouve l'étape où en est une feature et lance le skill qui suit.

**Fonctionnement.**

1. Il trouve la feature. Ses documents vivent sur sa branche, donc ils peuvent être absents de la branche courante :
   - avec un argument, c'est son nom. Si son brief n'est pas sur la branche courante, il le cherche sur les branches locales et propose de basculer sur celle qui le contient ;
   - sans argument, il liste les features en cours, c'est-à-dire celles dont `drift.md` n'est pas `accepted`, sur la branche courante et sur les branches locales. Il te propose de choisir ;
   - s'il n'y en a aucune, c'est une nouvelle feature : il te demande son nom court en kebab-case.
2. Pour une feature existante, il vérifie que tu es sur la branche du champ `branch` du brief. Sinon, il propose `git switch`.
3. Il lit le front matter des fichiers et applique la table de la [section 10](#10-reprendre-un-flow-interrompu).
4. Il annonce en une ligne l'étape retenue et ce qui l'a décidée, puis invoque le skill avec l'outil Skill.

À la fin de chaque gate, il recommande une nouvelle session pour l'étape suivante : `/clear`, puis `/model` si le modèle change. Chaque appel relit tout le contexte de la session, et tout l'état est sur disque : continuer dans la même session coûte plus sans rien apporter. Tu peux quand même choisir de continuer.

### 6.2 `frame` — le cadrage

**Rôle.** Accumuler le contexte et l'écrire dans un brief qui tient seul.

**Fonctionnement.**

1. **Point de départ.**
   - Il prend ou propose le nom de la feature.
   - Si un brief existe déjà, il le reprend au lieu de repartir de zéro.
   - Il lit les règles du repo (`CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, ADRs, configuration de la CI) pour relever la stack, les commandes de test et de qualité, le lancement en local, les règles de contribution et les conventions. Ce relevé va dans la section « Repository tooling » du brief, chaque ligne avec sa source, ou `none found`. Il survit ainsi à la session (P1), et `plan` le reprend au lieu de le refaire.
   - Si la demande est trop petite pour le flow, il s'arrête.
   - **Il se place sur la branche de la feature**, avant d'explorer et d'écrire quoi que ce soit. Voir ci-dessous.
2. **Explorer avant de demander.** L'éléphant lit lui-même le code de la zone : les points d'entrée, les modules voisins, une feature comparable. Il cherche ce qui peut être réutilisé et note chaque fait avec son `path:line`. Il ne pose jamais une question dont la réponse est dans le repo.
3. **Questionner.** Une question à la fois, avec l'option recommandée en premier. Les questions couvrent, dans cet ordre :
   1. le problème, et qui le rencontre ;
   2. le critère de succès ;
   3. le périmètre ;
   4. les contraintes.

   L'éléphant propose ensuite deux ou trois approches, avec leurs coûts et sa recommandation. Tu choisis.
4. **Écrire `brief.md`** en `status: draft`. Le brief ne contient que ce que tu as dit ou ce que le repo prouve. Une supposition de l'éléphant va dans « Open questions ».
5. **Revue à froid** par `review brief`, avec le relecteur `brief-challenger`.
6. **Gate G1.** Si tu donnes ton accord, le brief passe en `status: approved`.

**La branche de la feature.** Tous les documents de la feature et son code vivent sur une seule branche, que `frame` crée au démarrage :

- **Feature existante** : `frame` bascule sur la branche du champ `branch` du brief.
- **Nouvelle feature** :
  1. Si l'arbre de travail a des modifications, `frame` s'arrête et te demande quoi en faire : les commiter, les mettre de côté, ou les emporter.
  2. Le nom suit la convention du repo (`CONTRIBUTING.md`, `CLAUDE.md`, `AGENTS.md`, ou les branches distantes récentes), sinon `feature/<feature>`.
  3. La base est la branche par défaut à jour (`origin/<défaut>` après `git fetch`). Si tu es déjà sur une autre branche, `frame` te demande s'il faut partir d'elle, et recommande la branche par défaut.
  4. `frame` crée la branche avec `git switch -c`, l'annonce, et écrit son nom dans le champ `branch` du brief.

La branche n'est jamais poussée par le flow.

### 6.3 `spec` — la rédaction

**Rôle.** Transformer le brief en une spec qu'un développeur sans accès à l'éléphant peut implémenter. La spec doit passer le standard `spec-standard.md`.

**Fonctionnement.**

1. **Vérifier l'entrée** : le brief doit être approuvé. Si `spec.md` existe déjà, la rédaction reprend à la première section incomplète.
2. **Rédiger**, avec le squelette décrit en [section 4](#la-structure-de-la-spec). L'éléphant te demande d'abord comment tu veux relire : d'un bloc, avec la liste des choix qui ne viennent pas du brief, ou section par section, en attendant ton retour après chacune des sections 1 à 8. Il ne change pas de mode sans te le demander. Il écrit le fichier au fil de l'eau, si bien qu'une interruption ne perd rien.
3. **Respecter les règles de rédaction :**
   - les identifiants sont stables ;
   - un invariant est une seule règle testable, et chaque scénario vérifie au moins un invariant ;
   - les scénarios couvrent le nominal, les erreurs, les cas limites, et le rejeu et la concurrence pour un traitement asynchrone ;
   - une section sans objet contient `N/A` et sa raison ;
   - chaque affirmation sur le code est vérifiée avant d'être écrite ;
   - chaque choix fait avec toi devient un `DEC-nn` ;
   - une décision ne contredit aucune ADR du repo, sauf si son champ « Supersedes » la nomme. Quand le repo tient des ADR, une décision qui vaut au-delà de la feature, ou qui remplace une ADR, porte `ADR: new` ;
   - un terme garde un seul sens ;
   - la spec dit quoi et pourquoi, pas comment ;
   - elle reste proportionnée : un scénario par branche de comportement, une ligne pour un cas que le code existant règle déjà, et une correction de revue précise le texte au lieu d'en ajouter.
4. **Revue à froid** par `review spec`, quand aucune question n'est `blocking`. Quand un constat demande un arbitrage, l'éléphant te pose la question, une à la fois, et écrit ta réponse dans la spec.
5. **Gate G2.** L'éléphant montre ce qui a changé depuis la première version, les questions `non-blocking` avec leur hypothèse, et les écarts que tu as acceptés. Si tu donnes ton accord, la spec passe en `status: approved`. Il propose ensuite une PR avec le brief et la spec seuls, pour une relecture humaine avant le plan.

### 6.4 `review` — la revue par les poissons rouges

**Rôle.** C'est le cœur du modèle. `frame`, `spec` et `plan` l'appellent, et tu peux aussi le lancer seul. L'éléphant ne relit pas à la place des relecteurs : il fusionne leurs constats, tu tranches, il applique.

**Fonctionnement.**

```mermaid
sequenceDiagram
    participant E as Éléphant
    participant G as Poissons rouges (N en parallèle)
    participant U as Utilisateur
    loop jusqu'à convergence, 3 rounds au plus
        E->>G: gabarit P2 (chemins seulement)
        G-->>E: rapports (constats + verdict)
        E->>E: vérifie les preuves, fusionne, numérote S2-F1…
        E->>U: constats Blocker et Major un par un, Minor groupés, avec recommandation
        U-->>E: « applique S2-F1 à S2-F4, écarte S2-F5 »
        E->>E: écrit reviews/<type>-round-<n>.md
        E->>E: applique au document
    end
    E->>U: bilan (rounds, constats ouverts, état)
```

1. **Cible et relecteurs.** Ils dépendent du type de document :

   | Type | Relecteurs | Standard | Fichiers lisibles |
   |---|---|---|---|
   | `brief` | `brief-challenger` | aucun | tout le repo |
   | `spec` | `naive-reader`, `design-critic`, `codebase-auditor`, `readiness` | `spec-standard.md` | `naive-reader` : la spec seule. Les autres : tout le repo |
   | `plan` | `plan-spec-auditor` | `plan-standard.md` | la spec et tout le repo |

2. **Lancement.** Un agent par relecteur, tous dans un seul message, donc en parallèle. Au round 1 de la spec, `design-critic` et `naive-reader` sont lancés en trois copies chacun (voir [section 7](#pourquoi-quatre-relecteurs-pour-la-spec)). Le rapport revient comme message final de l'agent : pendant une revue, aucun poisson rouge n'écrit de fichier.
3. **Fusion.**
   - L'éléphant écarte un constat de `codebase-auditor` qui n'a pas de preuve `path:line`.
   - Il vérifie lui-même chaque preuve citée. Une preuve fausse écarte le constat.
   - Il fusionne les constats qui visent le même passage pour le même problème, en gardant la gravité la plus haute.
   - Il reclasse en Minor un Blocker ou un Major qui ne change pas ce qu'on construit, comme une contradiction de texte que le reste du document tranche. Au premier essai, le round 4 de la spec comptait encore cinq Major, qui n'étaient que des contradictions de texte : sans ce reclassement, la revue ne converge pas.
   - Il numérote les constats `S2-F1`, `S2-F2`…, dans l'ordre Blocker, Major, Minor. Le code porte le document (`B`, `S` ou `P`) et le round : au premier essai, une réponse qui reprenait les codes du round 1 a visé par erreur les constats du round 2.
4. **Recommandation.** Pour chaque constat, l'éléphant recommande une issue parmi quatre :

   | Recommandation | Quand | Effet |
   |---|---|---|
   | **appliquer** | Le constat est juste | L'éléphant modifie le document, selon la proposition ou une meilleure variante |
   | **décision à écrire** | Le constat conteste un choix délibéré | L'éléphant ajoute ou complète un `DEC-nn` (P3) |
   | **remonter à la spec** | Revue de plan : c'est la spec qui est fausse ou incomplète | La spec repasse en `draft`, la revue du plan s'arrête (P4) |
   | **écarter** | Le constat est faux | L'éléphant le justifie, preuve à l'appui |

5. **Arbitrage.** Les Blocker et les Major te sont présentés un par un, et un Blocker ou un Major auquel tu ne réponds pas n'est pas appliqué. Les Minor arrivent en une liste groupée, chacun avec la décision de l'éléphant, que tu peux changer. Quand un round ne contient que des Minor, l'éléphant les traite sans attendre, puis te montre la liste.
6. **Compte rendu.** L'éléphant écrit `reviews/<type>-round-<n>.md` : une ligne par constat, avec sa décision (`applied`, `decision written (DEC-nn)`, `moved to spec` ou `rejected: <raison>`).
7. **Boucle.** Voir la [section 8](#8-gravités-rounds-et-convergence).
8. **Retour.** `review` ne change jamais le `status` du document. La gate appartient au skill qui l'a appelé.

### 6.5 `plan` — le plan d'implémentation

**Rôle.** Découper la spec en tâches qu'un poisson rouge exécutera une par une. Pour chaque tâche, il ne saura que trois choses : la tâche, les sections de spec qu'elle cite et les fichiers qu'elle liste. Le plan doit passer le standard `plan-standard.md`.

**Fonctionnement.**

1. **Vérifier l'entrée** : la spec doit être approuvée. L'éléphant reprend les commandes de la section « Repository tooling » du brief, après les avoir vérifiées dans le repo. Il corrige une commande fausse dans le brief. Il relève aussi dans le repo :
   - les niveaux de test et leur emplacement ;
   - un test existant de la zone, pour reprendre sa structure et la façon dont ses tests sont nommés.

   Si `plan.md` existe déjà, c'est une révision après un changement de la spec (P4) : l'éléphant ne réécrit pas le plan. Il corrige les tâches touchées. Une tâche `done` invalidée repasse à `todo`, et il te le dit. Une tâche `blocked` dont la cause est levée repasse à `todo`. Le plan repasse en `draft`, puis en revue.
2. **Écrire `plan.md`**, avec les sections décrites en [section 4](#la-structure-du-plan) :
   - **Test strategy** dit où vit chaque niveau de test et quels identifiants il couvre ;
   - **Files to touch** est l'union des fichiers de toutes les tâches, chacun justifié par un identifiant. Un fichier absent de cette liste ne sera pas modifié ;
   - **Files not to touch** nomme ce qu'un implémenteur serait tenté de modifier : un module voisin, un fichier généré, du code partagé avec d'autres équipes ;
   - **Definition of Done** reprend des contrôles génériques, auxquels s'ajoutent ceux propres à la feature. Les contrôles génériques sont : suite verte, checks verts, chaque `SC-nn` avec le test que sa tâche nomme, aucun identifiant de spec ni de tâche dans le code, chaque `INV-nn` vérifié par au moins un test, aucun fichier hors liste, aucune dépendance hors de la section 4.2 de la spec, l'app lancée en local avec le scénario nominal joué à la main, et une ligne par règle de contribution du brief, sauf celles qui portent sur la PR : elles ne se vérifient qu'une fois la PR ouverte, et `drift` les applique. « Commands » a une commande pour chaque check de la CI. Une règle de contribution qui demande de modifier un fichier, comme un changelog, se fait dans une tâche. Une décision `ADR: new` a aussi sa tâche, qui écrit l'ADR au format du repo, et sa ligne dans la Definition of Done. Une migration testée dans les deux sens est un exemple de contrôle propre à la feature.

   Chaque tâche suit ce format :

   ```markdown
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
   ```

   Les règles :
   - une tâche porte un seul comportement ;
   - elle cite ses identifiants ;
   - elle se suffit à elle-même : jamais de « comme dans T03 » ;
   - les noms sont donnés exactement ;
   - elle ne dépend que des tâches au-dessus d'elle ;
   - chaque `SC-nn` a un test dans une tâche, et chaque `INV-nn` est vérifié par au moins un test ;
   - elle nomme le test de chaque scénario, et ne fait entrer aucun identifiant dans le code ;
   - elle ne prépare rien pour une tâche suivante : tout ce qu'elle crée est lu par un de ses tests, et son code passe les checks sans celui d'une tâche suivante ;
   - si elle rend atteignable un chemin qu'une tâche suivante sécurise, elle écrit une garde, que cette tâche retire ;
   - un fichier de données lu par un test vit dans les dossiers de tests ;
   - un comportement constaté par un essai cite le code exécuté, la version et l'étendue de l'essai.

   Le plan ne change aucun invariant, contrat ni décision, et n'ajoute aucune dépendance que la spec n'autorise pas. Si la spec bloque, l'éléphant s'arrête et le signale.
3. **Revue plan contre spec** par `review plan`. Si un constat remonte à la spec, `plan` s'arrête aussi.
4. **Matrice de traçabilité.** Un poisson rouge `traceability` lit la spec et le plan, et rien d'autre. Il rend une matrice, que l'éléphant écrit telle quelle dans `plan-traceability.md`, avec une ligne par invariant et par scénario :
   - un scénario est `covered` quand une tâche nomme son test ;
   - un invariant est `covered` quand chaque entrée de sa colonne « Verified by » a un test.

   Une ligne `partial` ou `missing` se corrige dans le plan. On relance ensuite la revue du plan, puis la matrice.
5. **Gate G3.** L'éléphant montre le nombre de tâches, la matrice, les fichiers à ne pas toucher et les écarts acceptés. Si tu donnes ton accord, le plan passe en `status: approved`.

### 6.6 `build` — l'implémentation

**Rôle.** Exécuter le plan sans que l'éléphant écrive le code lui-même. Un poisson rouge implémente chaque tâche et un autre la relit.

**Préparation.**

1. Le plan doit être approuvé.
2. L'éléphant vérifie que tu es sur la branche du champ `branch` du brief. Sinon, il donne la commande `git switch` et s'arrête.
3. Il écrit `base: <sha de HEAD>` dans le front matter du plan. C'est la référence du contrôle de dérive.
4. Il lance une fois toute la suite de tests. Les tests en échec deviennent les échecs connus. S'il y en a, il te les montre et te demande s'il faut continuer avec eux.
5. Il annonce qu'il commitera après chaque tâche validée. Si tu refuses, il ne commite pas.

**La photo de l'arbre de travail.** Pour isoler le diff d'une tâche sans commiter, l'éléphant photographie l'arbre de travail avant et après la tâche :

```zsh
idx=$(mktemp -u); GIT_INDEX_FILE=$idx git add -A && GIT_INDEX_FILE=$idx git write-tree; rm -f $idx
```

La commande passe par un index temporaire :
- l'index du repo n'est pas modifié ;
- les fichiers non suivis sont inclus, ceux de `.gitignore` sont exclus ;
- la sortie est un sha d'arbre.

Le diff d'une tâche est alors `git diff <arbre avant> <arbre après>`.

**La boucle, pour la première tâche qui n'est pas `done`, puis les suivantes :**

```mermaid
flowchart TD
    A[photo avant<br/>status: in-progress] --> I[implémenteur<br/>poisson rouge]
    I -->|BLOCKED| C{trou dans ?}
    C -->|le plan| CP[corriger la tâche<br/>avec l'utilisateur si besoin] --> I
    C -->|la spec| STOP([status: blocked<br/>arrêt : P4])
    I -->|DONE| B[photo après]
    B --> V[l'éléphant lance lui-même<br/>toute la suite et les checks]
    V -->|nouvel échec| W
    V -->|vert| R[task-reviewer<br/>poisson rouge]
    R -->|FAIL, moins de 2 échecs| W[écrire reviews/build-Tnn-round-k.md] --> I
    R -->|FAIL, 2 échecs| U([status: blocked<br/>l'utilisateur décide])
    R -->|PASS| K[status: done<br/>commit, sauf refus]
    K --> N([tâche suivante])
```

1. **L'implémenteur** (agent `spec-flow:implementer`, sous Sonnet) :
   - il lit la tâche, les sections « Test strategy », « Files not to touch » et « Commands » du plan, les éléments de spec cités, la section 4.2 de la spec et les fichiers à lire ;
   - il écrit les tests, chacun sous le nom que la tâche donne, et vérifie qu'ils échouent pour la raison attendue. Un test peut passer avant le code si le comportement qu'il vérifie est déjà vrai, par exemple un 404 sur une route qui n'existe pas encore : il le signale dans son rapport ;
   - il écrit le code et vérifie que les tests passent ;
   - il remanie le code de la tâche dans les fichiers listés, sans changer son comportement, et relance les tests ;
   - il lance les checks sur ses fichiers.

   Il suit neuf règles :
   - il ne traite que sa tâche ;
   - il ne modifie que les fichiers listés par la tâche, et jamais un fichier de « Files not to touch » ;
   - un invariant l'emporte sur un scénario ou une étape. En cas de contradiction, il s'arrête ;
   - il n'ajoute aucune dépendance que la spec n'autorise pas ;
   - il ne devine pas ;
   - il ne modifie ni la spec ni le plan ;
   - il ne commite pas ;
   - il suit les règles du repo ;
   - il n'écrit aucun identifiant de spec ni de tâche dans le code.

   Si l'une de ces règles l'empêche d'avancer, ou si rien ne tranche un choix, il répond `BLOCKED` avec sa question.
2. **Le cas `BLOCKED`** signale un trou. S'il est dans le plan (P3), l'éléphant corrige la tâche, puis relance un nouvel implémenteur à partir de la même photo. La tâche reste `in-progress`. S'il est dans la spec (P4), la tâche passe à `blocked`, la spec et le plan repassent en `draft`, et la boucle s'arrête.
3. **Le relecteur** (agent `spec-flow:task-reviewer`) lit la tâche, les éléments de spec cités et le fichier de diff. Il ne lance rien : l'éléphant a déjà lancé les tests et les checks, à l'étape 5, et le relecteur ne signale pas ce qu'un check détecte. Il vérifie aussi trois points : les fichiers modifiés restent dans la liste, aucun invariant n'est cassé, aucune dépendance interdite n'est ajoutée. Son verdict est FAIL s'il trouve un Blocker ou un Major.
4. **Le rapport et le cas FAIL.** L'éléphant écrit chaque rapport dans un fichier, PASS ou FAIL, et vérifie chaque preuve `path:line`, Minor compris, avant d'appliquer ou de relayer un constat. Une preuve fausse écarte le constat. S'il retient une autre correction que celle du relecteur, il l'écrit en tête du fichier, sous « Decision ». Un nouvel implémenteur reçoit ce fichier comme rapport à corriger en premier : la tâche et la décision priment sur les propositions du relecteur. Après deux échecs, la tâche passe à `blocked`, et l'éléphant s'arrête et te montre les constats.
5. **La vérification**, avant la relecture. L'éléphant ne passe rien à `done` sur la foi d'un rapport. Il lance lui-même toute la suite de tests et les checks. Il le fait avant le relecteur, qui ne peut rien lancer : au premier essai, un relecteur a rendu un FAIL en devinant une erreur de PHPStan que l'outil ne produisait pas. Une régression se voit donc à la tâche qui la cause, pas à la Definition of Done. Un test en échec qui n'est pas un échec connu compte comme un verdict FAIL.
6. **Le compte rendu.** Une ligne par tâche : les fichiers touchés et les Minor laissés ouverts.

Si un hook du repo refuse un commit, l'éléphant ne le contourne jamais : sa sortie compte comme un verdict FAIL.

Les tâches passent une par une, sans parallélisme, parce qu'elles partagent l'arbre de travail.

**Fin : la Definition of Done.** L'éléphant vérifie lui-même chaque case du plan, puis la coche :

| Case | Vérification |
|---|---|
| Tests et checks | Il lance les commandes de « Commands » et montre leur résultat réel |
| Chaque `SC-nn` a un test | Il vérifie que le test nommé par la tâche existe |
| Aucun identifiant dans le code | Il cherche les identifiants de spec dans les lignes ajoutées depuis `base` |
| Aucun fichier hors liste | Il compare `git diff --name-only <base> <photo> -- . ':!docs/specs/<feature>'` à « Files to touch » |
| Aucune dépendance hors spec | Il compare les manifestes de dépendances entre `base` et la photo à la section 4.2 de la spec |
| Lancement en local | Il démarre l'app avec « Run locally », joue le scénario nominal comme la case l'indique, montre le résultat réel, puis arrête l'app |
| Règles de contribution | Il vérifie chacune dans le diff |
| Contrôles propres à la feature | La commande que la case indique |

Une case qui échoue renvoie à la tâche en cause, qui repasse à `todo`. Un fichier modifié hors liste sans raison est retiré. S'il est nécessaire, le plan l'ajoute, avec ton accord.

### 6.7 `drift` — le contrôle de dérive

**Rôle.** Comparer la spec approuvée au code livré. L'éléphant sait pourquoi le code s'est écarté en route, et c'est justement pour ça qu'il ne fait pas la comparaison lui-même. Un poisson rouge la fait : il ne connaît que la spec et le code.

**Fonctionnement.**

1. **Vérifier l'entrée** : toutes les tâches et toutes les cases de la Definition of Done doivent être cochées. L'éléphant relève `base` dans le plan.
2. **Photographier** l'arbre de travail.
3. **Lancer `drift-auditor`.**
   - Il lit la spec, puis le diff `git diff <base> <photo> -- . ':!docs/specs/<feature>'`.
   - Il n'a pas le droit de lire le plan, la matrice ni les revues : il compare la spec au code, pas au plan.
   - Il rend un rapport, que l'éléphant écrit tel quel dans `reviews/drift.md` en `status: open`, avec une ligne par divergence : identifiant, type, ce que dit la spec, ce que fait le code, preuve.
   - Il retrouve le test de chaque scénario par ce qu'il vérifie, dans les tests du diff, et cherche les chemins de code qui cassent un invariant. Il ne cherche pas d'identifiant dans le code.
   - Les types de divergence sont :
     - `missing` : aucun code pour l'identifiant ;
     - `untested` : aucun test ne vérifie le scénario ;
     - `invariant` : un chemin de code casse l'invariant ;
     - `contract` : le code s'écarte d'un contrat ;
     - `behaviour` : le code ne fait pas ce que dit un scénario ;
     - `decision` : le code s'écarte d'une décision ;
     - `dependency` : une dépendance non autorisée par la section 4.2 ;
     - `convention` : du code qui casse une convention de la section 4.1 ou une règle du repo ;
     - `undocumented` : du code qu'aucun identifiant ne décrit.
   - Il ne dit pas qui a raison.
4. **Arbitrage.** L'éléphant vérifie chaque preuve, puis recommande, pour chaque `Xn` :

   | Recommandation | Quand | Effet |
   |---|---|---|
   | **corriger le code** | Le code s'écarte d'un invariant, d'un scénario ou d'un contrat sans raison valable, ou un scénario n'a pas de test | Une nouvelle tâche en `todo` s'ajoute au plan. On relance ensuite `build`, puis `drift` |
   | **corriger la spec** | Le code a raison | La spec décrit le code livré. Un invariant, un scénario ou un contrat modifié reçoit un `DEC-nn` qui explique pourquoi. Si ce `DEC-nn` porte `ADR: new`, une tâche en `todo` qui écrit l'ADR s'ajoute au plan, avec sa ligne dans la Definition of Done. Elle doit être approuvée de nouveau |
   | **accepter** | L'écart est sans effet | L'éléphant le justifie |

5. **Gate G4.** Quand chaque divergence est décidée et appliquée, `drift.md` passe en `status: accepted`. L'éléphant fait le bilan et propose d'ouvrir la PR. Sa description suit le modèle de PR du repo et ses règles de contribution.

---

## 7. Les relecteurs

Chaque relecteur est un agent du plugin, dans `agents/<nom>.md`. Sa persona est en anglais et suit la même structure :

- **Core mandates** : les règles du poisson rouge. Il ne modifie rien, ne fait pas d'hypothèse et ne commente pas ses actions. Un relecteur rend cinq constats au plus, les plus graves d'abord, et compte ceux qu'il n'a pas rendus ;
- **Role** : qui il joue ;
- **Instructions** : quoi lire, dans quel ordre ;
- **Audit vectors** : les catégories de défauts qu'il cherche ;
- **Output format** : un format fixe, qui se termine par un verdict `PASS` ou `FAIL`.

Tous tournent sous **Haiku** avec `Read`, `Grep` et `Glob`, sauf `implementer`, qui tourne sous **Sonnet** avec tous les outils.

| Agent | Étape | Il joue | Il lit | Il cherche |
|---|---|---|---|---|
| `brief-challenger` | frame | Un product engineer qui doit écrire la spec à partir du brief | Le brief, le repo | Les hypothèses implicites, un problème flou, un succès flou, un périmètre flou, les affirmations fausses sur le repo, l'outillage du repo manquant ou sans source |
| `naive-reader` | spec | Un développeur arrivé aujourd'hui, qui doit expliquer la feature demain | **La spec seule** | Les termes non définis, les contradictions, les ambiguïtés, les renvois implicites (« comme discuté »), les synonymes. Il commence par résumer la feature en trois phrases. S'il n'y arrive pas, c'est un Blocker |
| `design-critic` | spec | Un architecte qui maintiendra la feature cinq ans | La spec, le code cité | Les décisions sans raison, une alternative plus simple, le périmètre superflu, la spec qui en dit trop, les objectifs non couverts, le couplage caché, les modes de panne |
| `codebase-auditor` | spec | Quelqu'un qui connaît le repo | La spec, tout le repo | Les affirmations fausses sur le code, la réutilisation manquée, les conventions cassées, les liens faux du glossaire vers le code, les décisions qui contredisent une ADR ou qui en demandent une, les appelants et les consommateurs oubliés. **Une preuve `path:line` obligatoire** |
| `readiness` | spec | Un développeur qui implémente seul demain | La spec, le code cité | Les invariants non testables ou vérifiés par rien, les scénarios orphelins ou manquants (erreurs, cas limites, rejeu, concurrence), les contrats incomplets, l'impact oublié sur d'autres services, le manque d'opérabilité, les sections supprimées ou `N/A` sans raison, les questions `blocking` |
| `plan-spec-auditor` | plan | Le propriétaire de la spec | La spec, l'outillage du brief, le plan, le code cité | La couverture des `SC` et des `INV`, le périmètre en trop, la dérive de contrat, d'invariant, de décision ou de dépendance (toujours Blocker), les fichiers hors liste ou interdits, un check de la CI sans commande, une Definition of Done invérifiable ou sans ligne pour le lancement en local et les règles de contribution, les tâches qui ne tiennent pas seules, le mauvais ordre, un identifiant demandé dans le code, ce qu'une tâche prépare pour une suivante et un état intermédiaire sans garde (toujours Major) |
| `traceability` | plan | Un ingénieur qualité | **La spec et le plan seuls** | Il produit la matrice `INV` et `SC` → tâches → tests |
| `implementer` | build | Un développeur qui reçoit une tâche | La tâche, la spec, le repo | Il implémente, test d'abord, dans les fichiers listés, sans casser d'invariant ni ajouter de dépendance interdite, ou il répond `BLOCKED` |
| `task-reviewer` | build | Un relecteur qui ignore l'intention de l'implémenteur | La tâche, la spec, le diff, les règles du repo | Une tâche non faite, une dérive de contrat, un invariant cassé, du périmètre en trop, un fichier hors liste, une dépendance interdite, des tests faibles ou mal nommés, un identifiant de spec dans le code, la dette de design que le remaniement aurait dû retirer, un remaniement qui change le comportement, des défauts, des conventions cassées |
| `drift-auditor` | drift | Un comparateur neutre | La spec, le diff depuis `base`, les règles du repo, le repo **sans le plan** | Le code manquant, les scénarios sans test, les invariants cassés, les écarts de contrat, de comportement, de décision, de dépendance ou de convention, le code non documenté |

### Pourquoi quatre relecteurs pour la spec

Chacun simule un lecteur différent, et leurs angles se recouvrent peu :

- `naive-reader` teste si le texte se comprend seul. C'est pour ça qu'il ne lit que la spec ;
- `design-critic` teste si le design est le bon ;
- `codebase-auditor` teste si la spec dit vrai sur le code ;
- `readiness` teste si l'on peut se lancer sans poser de question.

Un constat soulevé par plusieurs d'entre eux est fusionné, et la liste de ses relecteurs est gardée.

### Pourquoi trois copies au round 1

Au round 1 de la spec, `design-critic` et `naive-reader` tournent en trois copies, `codebase-auditor` et `readiness` en une seule. L'éléphant fait l'union de leurs constats.

Le choix vient d'une mesure : cinq copies de chaque relecteur, lancées sur la première version d'une spec réelle.

- **Une copie ne voit qu'une partie des défauts.** Le défaut le plus grave de cette spec n'a été vu que par une copie de `design-critic` sur cinq. Les copies réunies ont trouvé au round 1 des défauts qu'un relecteur seul n'avait vus qu'aux rounds 2 et 3.
- **Le nombre de copies ne mesure pas la gravité.** Les constats soulevés par toutes les copies étaient les plus visibles : un scénario de concurrence demandé à chaque round, une coquille du glossaire. Les défauts de fond n'avaient qu'une voix. La gravité reste donc celle du relecteur, reclassée par l'éléphant.
- **Le rapport coût sur valeur diffère selon le relecteur.** `naive-reader` ne lit que la spec et coûte peu. `design-critic` apporte le plus de défauts de fond. Une copie de `codebase-auditor` lit le double de tokens pour surtout des Minor de citation, et `readiness` recoupe les deux autres.
- **Les copies ne remplacent pas les rounds suivants.** Cinq copies ont toutes manqué un défaut qu'un relecteur seul avait trouvé.

---

## 8. Gravités, rounds et convergence

### L'échelle de gravité

Une seule échelle sert pour tous les poissons rouges :

| Gravité | Sens | Effet |
|---|---|---|
| **Blocker** | Le document ne peut pas passer sa gate : un contrat contradictoire, un invariant non testable, un scénario qui viole un invariant, un contrat ou un invariant de la spec modifié par le plan | Verdict FAIL |
| **Major** | Un implémenteur qui suit le document construit un autre comportement, un autre contrat ou d'autres données, ou ne peut pas construire la feature | Verdict FAIL |
| **Minor** | Rédaction, clarté, coquille, ou trou qu'un lecteur attentif comble seul. Un constat qui ne change pas ce qu'on construit est Minor | Ne bloque rien |

### La convergence

- Un nouveau round part si le round précédent a **appliqué** au moins un Blocker ou un Major. Il le fait avec de nouveaux agents, pour vérifier que la correction tient et n'a rien cassé.
- La revue a convergé quand un round n'applique ni Blocker ni Major.
- Après trois rounds sans convergence, l'éléphant s'arrête. Il montre ce qui revient d'un round à l'autre et te laisse trois choix : continuer, accepter les écarts ouverts, ou retravailler le document.

Un constat que tu écartes ne relance pas de round. S'il conteste un choix délibéré, ce choix devient un `DEC-nn`, et les rounds suivants le liront dans la spec (P3).

---

## 9. Quand un écart remonte

Le principe P4 se traduit par trois chemins de retour. Dans les trois cas, la spec repasse par une approbation explicite avant que l'on reparte vers l'aval.

| D'où | Déclencheur | Ce qui se passe |
|---|---|---|
| Revue du plan | Un constat montre que la spec est fausse ou incomplète | Avec ton accord, l'éléphant modifie la spec et la repasse en `draft`. La revue du plan et `plan` s'arrêtent. On repasse ensuite par `review spec`, G2, puis `plan` |
| Build | Un implémenteur répond `BLOCKED`, et le trou est dans la spec | La boucle s'arrête. On corrige la spec, on repasse sa gate, puis le plan, puis on reprend `build` à la tâche bloquée |
| Dérive | Tu décides que le code a raison | La spec est modifiée pour décrire le code, avec un `DEC-nn` qui explique pourquoi. Tu l'approuves de nouveau |

Le chemin inverse, quand le code doit changer, passe toujours par une tâche du plan. On n'écrit jamais de correctif hors plan.

---

## 10. Reprendre un flow interrompu

Comme tout l'état est sur disque (P1), `/spec-flow:flow <feature>` reprend dans une nouvelle session. Il prend la première ligne qui correspond :

| Constat | Skill lancé |
|---|---|
| Pas de `brief.md`, ou brief en `draft` | `frame` |
| Pas de `spec.md`, ou spec en `draft` | `spec` |
| Pas de `plan.md`, ou plan en `draft` | `plan` |
| Une tâche qui n'est pas `done`, ou une case de la Definition of Done non cochée | `build` |
| Pas de `drift.md`, ou `drift.md` en `open` | `drift` |
| `drift.md` en `accepted` | Aucun : le flow est terminé |

Une spec repassée en `draft` renvoie à `spec` même si le plan existe déjà. C'est voulu (P4).

Chaque skill sait aussi reprendre son propre travail :
- `frame` reprend le brief existant ;
- `spec` reprend à la première section incomplète ;
- `build` reprend à la première tâche qui n'est pas `done`, selon son statut.

---

## 11. Personnaliser

### Ajouter un relecteur à la revue de spec

1. Crée `agents/<nom>.md`, sur le modèle d'un relecteur existant. Recopie le front matter (`model`, `tools`, `omitClaudeMd`) : il garantit que le relecteur ne peut qu'observer. Garde dans le corps les sections Core mandates, Role, Instructions, Audit vectors et Output format, l'échelle de gravité commune, et le verdict `PASS` ou `FAIL`.
2. Ajoute son nom dans la colonne « Agents » de la ligne `spec` du tableau de `skills/review/SKILL.md`. Précise ses fichiers lisibles s'ils diffèrent de « tout le repo ».

### Changer un gabarit

Les gabarits du brief, de la spec et du plan sont dans `skills/review/references/templates/`. Tu peux changer leurs textes d'aide et ajouter des champs. Renuméroter ou renommer une section de la spec ou du plan demande aussi de mettre à jour les standards et les agents qui la citent : cherche son numéro (par exemple `section 4.2`) ou son titre (par exemple `Files not to touch`) dans `agents/` et `skills/`.

### Changer le modèle d'un agent

Modifie le champ `model` de `agents/<nom>.md` : `haiku`, `sonnet`, `opus` ou `fable`. Si un relecteur sous Haiku manque des constats graves, c'est le premier réglage à essayer. Si l'implémenteur sous Sonnet répond souvent `BLOCKED` ou échoue souvent à la relecture sur des tâches bien écrites, repasse-le sous `opus`.

### Changer les exigences de qualité

Les standards de `skills/review/references/standards/` définissent ce qu'est une spec prête, ou un plan fidèle. Les relecteurs les lisent à chaque round. Une exigence ajoutée là s'applique donc dès la revue suivante.

### Changer le dossier des specs

Le dossier `docs/specs/` est celui par défaut. Un `CLAUDE.md` ou un `AGENTS.md` de repo qui impose un autre dossier a priorité.

---

## 12. Limites connues

- **Pas encore éprouvé.** Le flow n'a été lancé de bout en bout sur aucune feature réelle. Seule la photo de l'arbre de travail a été testée, dans un repo jetable.
- **Coût en tokens.** Le round 1 de la revue de spec lance huit agents, et les rounds suivants quatre. Une tâche du build en lance au moins deux : un implémenteur et un relecteur. Elle en lance quatre après deux échecs de relecture, et un de plus à chaque implémenteur qui répond `BLOCKED`. Le flow se justifie pour une feature qui demande des décisions de design, pas pour un petit changement.
- **Build séquentiel.** Les tâches passent une par une, parce qu'elles partagent l'arbre de travail.
- **Fichiers générés.** La photo inclut tout fichier non ignoré par `.gitignore`. Un artefact de build non ignoré entre donc dans le diff relu.
- **Isolation des poissons rouges.** Les outils empêchent un relecteur d'écrire ou de lancer une commande. En revanche, la liste des fichiers qu'il a le droit de lire n'est imposée que par le prompt : `Read` ouvre n'importe quel fichier. `naive-reader`, `traceability` et `drift-auditor` restent dans leur périmètre par discipline, pas par contrainte.
- **Relecteurs sous Haiku.** C'est un choix délibéré, que le premier essai réel devra valider. Les relecteurs qui raisonnent le plus sont `design-critic`, `codebase-auditor`, `plan-spec-auditor` et `drift-auditor`. Ce sont eux qu'il faudra surveiller.
- **Modèle de l'éléphant.** Il dépend de la session, pas du plugin.
- **Hooks tiers.** Tant que Superpowers est installé, son hook de démarrage continue de réclamer `brainstorming`. La règle P5 lui résiste, mais la seule vraie solution est de désinstaller Superpowers.

---

## 13. Organisation du plugin

```text
spec-flow/
├── .claude-plugin/plugin.json
├── README.md
├── agents/                         les poissons rouges (voir ci-dessous)
└── skills/
    ├── flow/SKILL.md                 point d'entrée, détection de l'étape
    ├── frame/SKILL.md                cadrage → brief.md, G1
    ├── spec/SKILL.md                 rédaction → spec.md, G2
    ├── review/
    │   ├── SKILL.md                  revue générique par poissons rouges
    │   └── references/
    │       ├── goldfish-protocol.md  P1 à P5, gabarit de prompt, gravités, gates
    │       ├── standards/
    │       │   ├── spec-standard.md
    │       │   └── plan-standard.md
    │       └── templates/            gabarits des documents produits
    │           ├── brief.md
    │           ├── spec.md
    │           └── plan.md
    ├── plan/SKILL.md                 plan → plan.md, traçabilité, G3
    ├── build/SKILL.md                implémentation tâche par tâche
    └── drift/SKILL.md                contrôle de dérive, G4
```

Les agents sont à la racine du plugin :

```text
spec-flow/agents/                     haiku, Read/Grep/Glob, sans CLAUDE.md
├── brief-challenger.md
├── naive-reader.md
├── design-critic.md
├── codebase-auditor.md
├── readiness.md
├── plan-spec-auditor.md
├── traceability.md
├── task-reviewer.md
├── drift-auditor.md
└── implementer.md                    sonnet, tous les outils
```

Les skills trouvent les références partagées par un chemin relatif à leur propre dossier : `../review/references/…`.
