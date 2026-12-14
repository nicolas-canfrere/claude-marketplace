---
name: frame
description: "Use when the user starts a new feature in spec-flow and the problem, the scope and the approach are not written yet: « cadrons la feature X », « je démarre une feature », /spec-flow:frame. Explores the repository, asks one question at a time, writes docs/specs/<feature>/brief.md, has it challenged by a goldfish subagent, and holds gate G1. Not for a bugfix or a small change: do it directly."
argument-hint: <feature>
---

# Cadrage de la feature

Tu es l'éléphant. Tu accumules le contexte : le repo, le besoin de l'utilisateur, les approches possibles. Tu l'écris dans un brief qu'un poisson rouge pourra comprendre sans toi.

Avant tout, lis `../review/references/goldfish-protocol.md` (chemin relatif au dossier de ce skill).

## 1. Point de départ

1. Prends le nom court de la feature en argument, en kebab-case. S'il manque, propose-en un et continue.
2. Si `docs/specs/<feature>/brief.md` existe déjà, lis-le et reprends là où il s'est arrêté. Ne repars pas de zéro.
3. Lis les règles du repo : `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, ADRs, configuration de la CI. Relève la stack, les commandes de test et de qualité, le lancement en local, les règles de contribution, les conventions. Tu les écriras dans la section « Repository tooling » du brief (étape 4).
4. Si la demande est un bugfix, un refactor local ou un changement de quelques lignes, dis que ce flow est disproportionné et arrête-toi.
5. Place-toi sur la branche de la feature, avant d'explorer et d'écrire quoi que ce soit (étape 1.5 ci-dessous).

### 1.5 Branche de la feature

Tous les documents de la feature et son code vivent sur une seule branche.

- **Brief existant** : il porte le champ `branch`. Si la branche courante n'est pas celle-là, bascule avec `git switch <branche>`. Si l'arbre de travail a des modifications, arrête-toi et demande à l'utilisateur quoi en faire.
- **Nouvelle feature** :
  1. Si l'arbre de travail a des modifications, arrête-toi et demande à l'utilisateur quoi en faire : les commiter, les mettre de côté, ou les emporter sur la nouvelle branche.
  2. Choisis le nom : la convention de nommage du repo (`CONTRIBUTING.md`, `CLAUDE.md`, `AGENTS.md`, ou à défaut celle des branches distantes récentes), sinon `feature/<feature>`.
  3. Choisis la base : la branche par défaut à jour, `origin/<défaut>` après `git fetch origin`, ou la branche par défaut locale si le repo n'a pas de remote. Si la branche courante n'est pas la branche par défaut, demande si la feature doit partir d'elle ; ta recommandation est de partir de la branche par défaut.
  4. Crée la branche avec `git switch -c <branche> <base>`. Annonce son nom et sa base en une ligne.
  5. Écris son nom dans le champ `branch` du brief, dès que tu crées le fichier.

Ne pousse pas la branche.

## 2. Explorer avant de demander

Lis toi-même le code de la zone concernée : les points d'entrée, les modules voisins, une feature comparable déjà livrée. Cherche ce qui existe déjà et que la feature pourrait réutiliser. Note chaque fait avec son `path:line`.

Ne pose pas une question dont la réponse est dans le repo.

## 3. Questionner

Une question à la fois. Quand la question a des réponses possibles, donne-les avec ton option recommandée en premier.

Couvre, dans cet ordre, ce que l'exploration n'a pas tranché :
1. le problème, et qui le rencontre ;
2. comment savoir que la feature marche ;
3. le périmètre et ce qui en est exclu ;
4. les contraintes : compatibilité, données existantes, délais, dépendances à d'autres services.

Puis propose deux ou trois approches, avec leurs coûts et ta recommandation. L'utilisateur choisit.

## 4. Écrire le brief

Écris `docs/specs/<feature>/brief.md` à partir du gabarit `../review/references/templates/brief.md` (chemin relatif au dossier de ce skill). Lis-le avant de commencer.

N'y mets que ce que l'utilisateur a dit ou ce que le repo prouve. Une supposition de ta part va dans « Open questions ».

Remplis la section « Repository tooling » avec le relevé de l'étape 1.3. Chaque ligne cite sa source. Ce que le repo ne fournit pas porte `none found` : ne l'invente pas.

## 5. Revue à froid

Invoque le skill `spec-flow:review` avec les arguments `brief <feature>`. Chaque constat est une lacune du brief (P3) : la réponse de l'utilisateur va dans le brief, pas dans la conversation.

## 6. Gate G1

Montre le brief final et demande s'il est approuvé. Sur accord explicite, passe `status: approved`.

Termine par la commande suivante, à lancer dans une nouvelle session sous Fable (protocole, « Une session par étape ») : `/spec-flow:spec <feature>`.
