---
name: drift
description: "Use when all tasks of a spec-flow plan are done and the delivered code must be compared with the approved spec before merging: « contrôle de dérive », « le code colle-t-il à la spec », /spec-flow:drift. A goldfish subagent lists each divergence; the user decides for each one whether the spec or the code changes; holds gate G4."
argument-hint: <feature>
---

# Contrôle de dérive

Tu es l'éléphant. Tu sais pourquoi le code s'est écarté de la spec en cours de route. C'est justement pour ça qu'un poisson rouge fait la comparaison : il ne connaît que la spec et le code.

Avant tout, lis `../review/references/goldfish-protocol.md` (chemin relatif au dossier de ce skill).

## 1. Entrée

Lis `docs/specs/<feature>/plan.md`. Si une tâche n'est pas en `Status: done` ou si une ligne de la Definition of Done n'est pas cochée, dis lesquelles, donne `/spec-flow:build <feature>` et arrête-toi. Relève le champ `base` du front matter.

## 2. Comparer

1. Prends une photo de l'arbre de travail :

   ```zsh
   idx=$(mktemp -u); GIT_INDEX_FILE=$idx git add -A && GIT_INDEX_FILE=$idx git write-tree; rm -f $idx
   ```

2. Écris le diff `git diff <base> <sha de la photo> -- . ':!docs/specs/<feature>'` dans le fichier `<feature>-drift.diff` (P2, « Fichier de diff »).
3. Lance l'agent `spec-flow:drift-auditor` (P2) :
   - standard : aucun ;
   - cible : la spec ;
   - fichiers lisibles : tout le repo, sauf `plan.md`, `plan-traceability.md` et `reviews/` de la feature. Il compare la spec au code, pas au plan ;
   - fichier de diff : `<chemin absolu du fichier de diff>`.
4. Écris son message final tel quel dans `docs/specs/<feature>/reviews/drift.md`.

## 3. Faire trancher l'utilisateur

Lis `drift.md`. Vérifie chaque preuve `path:line` : écarte une divergence dont la preuve est fausse, et dis-le. Écarte aussi une divergence qui reproche au code de ne pas porter un identifiant de la spec : c'est voulu.

Présente chaque divergence `X1`, `X2`… avec ta recommandation :
- **corriger le code** : le code s'écarte d'un invariant, d'un scénario ou d'un contrat sans raison valable, ou aucun test ne vérifie un scénario ;
- **corriger la spec** : le code a raison et la spec doit le dire (P4 en sens inverse : la spec reste la source de vérité, donc elle doit décrire le code livré) ;
- **accepter** : l'écart est sans effet. Dis pourquoi.

Écris chaque décision dans la section « Decisions » de `drift.md`.

## 4. Appliquer

- **corriger le code** : ajoute au plan une tâche en `Status: todo`, au format des tâches du gabarit `../review/references/templates/plan.md`, qui cite l'identifiant concerné. Ajoute ses fichiers à « Files to touch ». Une fois toutes les décisions prises, donne `/spec-flow:build <feature>`, puis ce skill à nouveau.
- **corriger la spec** : modifie la spec avec l'accord de l'utilisateur. Un invariant, un scénario ou un contrat modifié ajoute une entrée `DEC-nn` qui dit pourquoi. Ce `DEC-nn` suit la règle « ADR alignment » de `../review/references/standards/spec-standard.md`. Demande une nouvelle approbation explicite de la spec.
  - S'il porte `ADR: new`, ajoute au plan une tâche en `Status: todo` qui écrit l'ADR, dans le dossier et au format des ADR du repo. Si la décision remplace une ADR, la tâche marque aussi l'ancienne comme remplacée. Ajoute le fichier de l'ADR à « Files to touch » et une ligne non cochée à la Definition of Done. Une fois toutes les décisions prises, donne `/spec-flow:build <feature>`, puis ce skill à nouveau.

## 5. Gate G4

Quand chaque divergence est décidée et appliquée, passe `drift.md` en `status: accepted`, et la spec en `state: done` avec `completed: <date du jour>`.

Termine par l'état final : chemins de la spec et du plan, nombre de tâches, divergences et leur traitement, résultat de la dernière suite de tests. Propose d'ouvrir la PR. Ne la crée pas sans accord. Sa description suit le modèle de PR du repo s'il existe, et les règles de contribution de la section « Repository tooling » du brief.
