---
name: build
description: "Use when a spec-flow plan is approved and its tasks must be implemented: « implémente le plan », « lance le build », « reprends l'implémentation », /spec-flow:build. Runs each task with a fresh goldfish implementer that writes the tests first, has each diff reviewed by another goldfish, tracks each task as todo, in-progress, blocked or done in the plan, and resumes at the first task that is not done."
argument-hint: <feature>
---

# Implémentation tâche par tâche

Tu es l'éléphant. Tu n'écris pas le code toi-même : un poisson rouge implémente chaque tâche à partir du plan seul. S'il bloque, c'est le plan qui est incomplet (P3).

Avant tout, lis `../review/references/goldfish-protocol.md` (chemin relatif au dossier de ce skill).

## 1. Entrée

1. Lis `docs/specs/<feature>/plan.md`. S'il manque ou n'est pas en `status: approved`, dis-le, donne `/spec-flow:plan <feature>` et arrête-toi.
2. Vérifie que la branche courante est celle du champ `branch` du brief. Sinon, dis-le, donne la commande `git switch <branche>` et arrête-toi.
3. Si le front matter du plan n'a pas de champ `base`, ajoute `base: <sha de HEAD>`. Le contrôle de dérive compare le code à ce commit. Si la spec est en `state: pending`, passe-la en `state: in-progress`. Ce champ suit l'avancement de la feature : il ne change pas le `status` d'approbation de la spec.
4. Lance une fois toute la suite de tests de « Commands ». Note les tests en échec : ce sont les échecs connus. S'il y en a, montre-les à l'utilisateur et demande s'il faut continuer avec eux.
5. Annonce que tu commites après chaque tâche validée. Si l'utilisateur refuse, tu ne commites pas.

## 2. Photographier l'arbre de travail

Pour isoler le diff d'une tâche sans commiter, prends une photo de l'arbre de travail, fichiers non suivis compris, sans toucher à l'index du repo :

```zsh
idx=$(mktemp -u); GIT_INDEX_FILE=$idx git add -A && GIT_INDEX_FILE=$idx git write-tree; rm -f $idx
```

La commande affiche un sha d'arbre. Le diff d'une tâche est `git diff <arbre avant> <arbre après>`.

## 3. Boucle des tâches

Chaque tâche du plan porte un champ `Status`. Toi seul le changes, toujours dans le plan, au moment indiqué :

| Status | Sens | Passage |
|---|---|---|
| `todo` | Pas commencée | État initial |
| `in-progress` | Un implémenteur travaille dessus | Juste avant de lancer l'implémenteur (étape 2) |
| `blocked` | Elle attend une décision hors de la boucle | Trou dans la spec (étape 3), ou deux échecs de vérification ou de relecture (étape 6) |
| `done` | Implémentée, relue, vérifiée par toi | Étape 7 |

Pas de parallélisme : les tâches partagent l'arbre de travail.

### 3.1 Reprise

Prends les tâches dans l'ordre et regarde la première qui n'est pas `done` :
- **`todo`** : traite-la (3.2).
- **`in-progress`** : une session précédente s'est interrompue pendant cette tâche. L'arbre de travail peut contenir un travail partiel. Montre à l'utilisateur `git diff --stat <Started from> <photo actuelle>`, puis propose de relancer un implémenteur sur l'état actuel, en gardant `Started from` comme photo avant. Ne jette jamais le travail partiel de toi-même : si l'utilisateur veut repartir de zéro, il le fait.
- **`blocked`** : lis sa ligne `Blocked by`. Dis à l'utilisateur ce qui bloque et ce qui doit se passer avant (spec, plan, décision). Arrête-toi : les tâches suivantes peuvent dépendre d'elle.

### 3.2 Traiter une tâche `Tnn`

1. **Photo avant.** Prends une photo. Passe la tâche à `- Status: in-progress` et ajoute sous elle `- Started from: <sha d'arbre>`.
2. **Implémenteur.** Lance l'agent `spec-flow:implementer` (P2) :
   - standard : aucun ;
   - cible : `<chemin absolu du plan>`, task `Tnn` only ;
   - fichiers lisibles : la spec et tout le repo.
3. **Bloqué.** Si l'implémenteur répond `BLOCKED`, sa question montre un trou :
   - **dans le plan** : corrige la tâche, avec l'utilisateur si le choix lui revient, puis relance un nouvel implémenteur depuis la même photo avant. La tâche reste `in-progress`.
   - **dans la spec** : applique P4. Passe la tâche à `- Status: blocked` et ajoute `- Blocked by: <la question, ou le Q-nn ajouté à la spec>`. Avec l'accord de l'utilisateur, corrige la spec et repasse-la en `status: draft`, ainsi que le plan. Arrête la boucle et donne `/spec-flow:flow <feature>`.
4. **Photo après, puis vérifier toi-même.** Prends une photo. Lance toute la suite de tests et les checks de « Commands », avant la relecture : le relecteur ne lance rien, et il ne doit pas deviner ce qu'un check dirait. Ne passe rien à `done` sur la foi d'un rapport. Un test en échec qui n'est pas un échec connu (étape 1.4), ou un check en échec, compte comme un verdict FAIL : écris la sortie de la commande dans `docs/specs/<feature>/reviews/build-Tnn-round-<k>.md` et passe à l'étape 6.
5. **Relecteur.** Écris le diff `git diff <arbre avant> <arbre après>` dans le fichier `<feature>-Tnn.diff` (P2, « Fichier de diff »). Lance l'agent `spec-flow:task-reviewer` :
   - standard : `../review/references/standards/plan-standard.md` ;
   - cible : `<chemin absolu du plan>`, task `Tnn` only ;
   - fichiers lisibles : la spec et tout le repo ;
   - fichier de diff : `<chemin absolu du fichier de diff>`.

   Écris son message final tel quel dans `docs/specs/<feature>/reviews/build-Tnn-round-<k>.md`, que le verdict soit PASS ou FAIL : les Minor d'un PASS restent ainsi sur disque (P1). Vérifie toi-même chaque preuve `path:line` de chaque constat, Minor compris, avant de l'appliquer ou de le relayer à l'utilisateur. Une preuve fausse écarte le constat : écris-le dans la section « Decision » du fichier (étape 6). Si elle écarte le dernier Blocker ou Major, le verdict devient PASS.
6. **Verdict FAIL.** Si tu retiens une autre correction que celle que propose un constat, si tu en écartes un, ou si tu as corrigé la tâche dans le plan, écris-le en tête de `build-Tnn-round-<k>.md`, sous un titre `## Decision` : une ligne par constat concerné, avec ce qu'il faut faire à la place. L'implémenteur suit cette section et la tâche avant les propositions du relecteur. Relance un nouvel implémenteur, en ajoutant ce fichier à son prompt comme fichier à relire. Refais l'étape 4. Après deux échecs, de vérification ou de relecture, passe la tâche à `- Status: blocked`, ajoute `- Blocked by: review failed twice, see <chemin du dernier rapport>`, montre les constats à l'utilisateur et arrête-toi.
7. **Terminer.** Passe la tâche à `- Status: done` et retire sa ligne `Started from`. Commite les changements de la tâche et le plan, sauf si l'utilisateur a refusé à l'étape 1.5. Le message suit la convention du repo et cite `Tnn`. Si un hook du repo refuse le commit, ne le contourne jamais (`--no-verify`) : sa sortie compte comme un verdict FAIL, comme à l'étape 4.
8. **Une ligne pour l'utilisateur** : la tâche, son nouveau statut, les fichiers touchés, les Minor laissés ouverts.

Une tâche `blocked` pour deux échecs de relecture redevient `todo` quand l'utilisateur a décidé quoi faire : corriger la tâche, la découper, ou remonter à la spec.

## 4. Fin

Quand toutes les tâches sont `done`, vérifie chaque ligne de la section « Definition of Done » du plan, toi-même, par sa commande ou par un diff :
- les tests et les checks : lance les commandes de « Commands » et montre leur résultat réel ;
- les tests de scénario : pour chaque `SC-nn` de la spec, vérifie que le test nommé par sa tâche existe, dans le fichier qu'elle donne ;
- les identifiants : cherche les identifiants de la spec (`INV-nn`, `SC-nn`, `CON-nn`, `DEC-nn`, `Q-nn`) dans les lignes ajoutées de `git diff <base> <photo> -- . ':!docs/specs/<feature>'`. Il ne doit y en avoir aucun. Ne cherche pas `Tnn` par motif : il se confond avec des données de test. Un identifiant de tâche dans le code se voit à la relecture de chaque tâche ;
- les fichiers : prends une photo et compare `git diff --name-only <base> <photo> -- . ':!docs/specs/<feature>'` à « Files to touch » ;
- les dépendances : compare les manifestes de dépendances du repo entre `<base>` et la photo à la section 4.2 de la spec ;
- le lancement en local : démarre l'app avec la commande « Run locally », joue le scénario nominal comme la ligne l'indique, montre le résultat réel, puis arrête l'app ;
- les règles de contribution : vérifie chacune dans le diff.

Coche une ligne seulement quand sa vérification passe. Si une ligne échoue, ne passe pas à la suite : trouve la tâche en cause, repasse-la à `todo`, et reprends l'étape 3 pour elle. Un fichier modifié hors de « Files to touch » sans raison se retire ; s'il est nécessaire, le plan doit l'ajouter, avec l'accord de l'utilisateur.

Termine par la commande suivante, à lancer dans une nouvelle session sous Opus (protocole, « Une session par étape ») : `/spec-flow:drift <feature>`.
