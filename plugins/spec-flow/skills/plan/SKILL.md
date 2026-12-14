---
name: plan
description: "Use when a spec-flow spec is approved and the implementation plan must be written: « écris le plan », « passe au plan », /spec-flow:plan. Writes docs/specs/<feature>/plan.md — commands, test strategy, files to touch and not to touch, Definition of Done, then self-contained test-first tasks that cite the spec ids — has it audited against the spec by a goldfish subagent, builds the traceability matrix, and holds gate G3."
argument-hint: <feature>
---

# Plan d'implémentation

Tu es l'éléphant. Tu découpes la spec en tâches qu'un poisson rouge pourra exécuter une par une, sans rien savoir d'autre que la tâche, les sections de spec qu'elle cite et les fichiers qu'elle liste.

Avant tout, lis `../review/references/goldfish-protocol.md` et `../review/references/standards/plan-standard.md` (chemins relatifs au dossier de ce skill). Le plan doit passer ce standard.

## 1. Entrée

Lis `docs/specs/<feature>/spec.md`. S'il manque ou n'est pas en `status: approved`, dis-le, donne `/spec-flow:spec <feature>` et arrête-toi.

Si `plan.md` existe déjà, c'est une révision après un changement de la spec (P4). Ne réécris pas le plan :
- compare la spec au plan et corrige les tâches que le changement touche ;
- une tâche `done` que le changement invalide repasse à `todo`, et dis-le à l'utilisateur ;
- une tâche `blocked` dont la cause est levée repasse à `todo`. Retire sa ligne `Blocked by` ;
- repasse le plan en `status: draft`, puis reprends à l'étape 3.

Lis la section « Repository tooling » du brief. Reprends ses commandes dans « Commands », après avoir vérifié chacune dans le repo. Corrige une commande fausse dans le brief, et complète une ligne `none found` si le repo fournit la commande. « Commands » a une commande pour chaque check que lance la CI. Relève les niveaux de test qui existent et leur emplacement. Lis un test existant de la même zone pour reprendre sa structure et la façon dont ses tests sont nommés.

## 2. Écrire le plan

La spec fait foi (P4). Ne change aucun invariant, contrat, nom de champ, cas d'erreur, schéma de message ni décision. N'ajoute aucune dépendance que la section 4.2 de la spec n'autorise pas. Si un point de la spec bloque, arrête-toi et signale-le : la correction passe par la spec.

Écris `docs/specs/<feature>/plan.md` à partir du gabarit `../review/references/templates/plan.md` (chemin relatif au dossier de ce skill). Lis-le avant de commencer. Garde les titres de ses sections : `build`, `drift` et les agents les citent par leur nom.

Règles :
- Une tâche est petite : un comportement, quelques fichiers.
- Chaque tâche cite les identifiants qu'elle implémente. Chaque `SC-nn` a un test dans une tâche. Chaque `INV-nn` est vérifié par au moins un test.
- « Files to touch » est l'union des fichiers de toutes les tâches. Un fichier qui n'y est pas ne sera pas modifié.
- « Files not to touch » nomme ce qu'un implémenteur serait tenté de modifier : un module voisin, un fichier généré, du code partagé avec d'autres équipes.
- Une tâche se suffit à elle-même. Elle ne dit jamais « comme dans T03 » : elle répète ce qu'il faut.
- Les signatures, noms de classes, de champs et de fichiers sont donnés exactement. Le code de production n'est écrit en entier que lorsqu'il est la seule façon de lever une ambiguïté.
- Une tâche ne dépend que des tâches au-dessus d'elle.
- Chaque tâche nomme le test de chaque `SC-nn` qu'elle implémente : son fichier et son nom exact. Aucun identifiant de la spec ni de tâche n'entre dans le code : ni nom de test, ni annotation, ni commentaire. Les identifiants repartent de 01 à chaque spec : un `SC-01` laissé dans un test répondrait aussi au `SC-01` de la feature suivante.
- Une tâche ne prépare rien pour une tâche suivante. Chaque propriété, paramètre, méthode ou appel qu'elle crée est lu par un test de cette même tâche. Son code passe les checks de « Commands » sans le code d'une tâche suivante : une propriété jamais lue échoue à l'analyse statique, et un appel sans effet visible laisse un mutant.
- Aucun état intermédiaire dangereux. Si une tâche rend atteignable un chemin de code qu'une tâche suivante termine ou sécurise, elle écrit une garde qui refuse ce chemin, avec son test. La tâche suivante retire la garde.
- Un fichier de données lu par un test vit dans les dossiers de tests du repo, même si la spec en décrit le contenu.
- Un comportement que tu as constaté par un essai (une bibliothèque, le runtime, un outil) vaut pour le code que tu as exécuté. Écris dans la tâche le code exact de l'essai, la version et son étendue : un cas, ou un balayage de n cas. Un essai fait sur un autre code que celui que la tâche fait écrire ne prouve rien pour elle.
- Chaque ligne de la Definition of Done se vérifie par une commande ou par un diff.
- La Definition of Done a une ligne pour le lancement en local : l'app démarre avec « Run locally », et le scénario nominal marche à la main. Donne la requête, la commande ou la page, et le résultat attendu. Si l'app ne se lance pas en local, écris `N/A` et pourquoi.
- La Definition of Done a une ligne par règle de contribution du brief : changelog, documentation, migration à déclarer… Une règle qui porte sur la PR (titre, description, relecteurs) n'y va pas : elle ne se vérifie qu'une fois la PR ouverte, après `drift`, qui l'applique. Une règle qui demande de modifier un fichier se fait dans une tâche, et ce fichier entre dans « Files to touch ».
- Chaque décision de la spec qui porte `ADR: new` a une tâche qui écrit l'ADR, dans le dossier et au format des ADR du repo, à partir du `DEC-nn`. Si la décision remplace une ADR, la tâche marque aussi l'ancienne comme remplacée, selon la convention du repo. La Definition of Done a une ligne par ADR à écrire.

## 3. Revue plan contre spec

Invoque le skill `spec-flow:review` avec les arguments `plan <feature>`.

Si la revue s'arrête parce qu'un constat remonte à la spec, arrête aussi ce skill. Le plan sera repris après la nouvelle approbation de la spec.

## 4. Matrice de traçabilité

Quand la revue a convergé, lance l'agent `spec-flow:traceability` (P2) :
- standard : aucun ;
- cible : le plan ;
- fichiers lisibles : la spec.

Écris son message final tel quel dans `docs/specs/<feature>/plan-traceability.md`. Présente les lignes `partial` et `missing`. Une ligne `missing` ou `partial` se corrige dans le plan, puis relance la revue du plan (étape 3) et la matrice.

## 5. Gate G3

Montre le nombre de tâches, la matrice, les fichiers à ne pas toucher et les écarts acceptés. Demande si le plan est approuvé. Sur accord explicite, passe `status: approved`.

Termine par la commande suivante, à lancer dans une nouvelle session sous Opus (protocole, « Une session par étape ») : `/spec-flow:build <feature>`.
