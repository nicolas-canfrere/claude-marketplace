---
name: review
description: "Use when a spec-flow document (brief, spec or plan) must be reviewed by fresh goldfish subagents that never saw the conversation: « relis la spec à froid », « revue goldfish du plan », /spec-flow:review. Launches the reviewers of the document kind in parallel, merges their findings, lets the user decide on each one, applies the accepted changes and loops until no Blocker or Major remains. Called by the frame, spec and plan skills of spec-flow. Not for a code diff outside spec-flow: use /code-review."
argument-hint: <brief|spec|plan> <feature>
---

# Revue par les poissons rouges

Tu es l'éléphant. Tu lances des relecteurs sans mémoire, tu fusionnes leurs constats, l'utilisateur tranche, tu appliques. Tu ne relis pas toi-même à leur place.

Avant tout, lis `references/goldfish-protocol.md` (dossier de ce skill). Ses règles P1 à P5 s'appliquent à chaque étape.

## 1. Cible et relecteurs

Arguments : le type de document et le nom de la feature. Le document est `docs/specs/<feature>/<type>.md`. S'il n'existe pas, dis-le et arrête-toi.

| Type    | Agents (`spec-flow:<nom>`)                                       | Standard (`references/standards/`) | Fichiers lisibles                                          |
|---------|------------------------------------------------------------------|------------------------------------|------------------------------------------------------------|
| `brief` | `brief-challenger`                                               | aucun                              | tout le repo                                               |
| `spec`  | `naive-reader`, `design-critic`, `codebase-auditor`, `readiness` | `spec-standard.md`                 | `naive-reader` : la cible seule. Les autres : tout le repo |
| `plan`  | `plan-spec-auditor`                                              | `plan-standard.md`                 | `spec.md` de la feature et tout le repo                    |

Le numéro de round `<n>` vaut le nombre de fichiers `reviews/<type>-round-*.md` déjà présents, plus un.

## 2. Lancer les relecteurs

Lance un agent par relecteur, `subagent_type: spec-flow:<nom>`, tous dans un seul message, avec le gabarit de prompt de P2 et des chemins absolus. Le rapport revient comme message final de l'agent.

Au round 1 de la spec seulement, lance trois agents `design-critic` et trois agents `naive-reader`, avec le même prompt, au lieu d'un seul. Garde un seul `codebase-auditor` et un seul `readiness`. Ces copies servent à la couverture : chaque relecteur ne voit qu'une partie des défauts, et trois copies en trouvent plus qu'une. Les rounds suivants lancent un agent par relecteur.

Chaque round lance de nouveaux agents. Ne réutilise jamais un agent d'un round précédent avec `SendMessage` : il n'est plus un poisson rouge.

## 3. Fusionner les constats

1. Écarte un constat de `codebase-auditor` sans preuve `path:line`. Vérifie toi-même chaque preuve citée : un `path:line` faux écarte le constat.
2. Fusionne les constats qui visent le même passage pour le même problème, y compris ceux des copies d'un même relecteur. Garde la gravité la plus haute et note quels relecteurs l'ont soulevé. Le nombre de copies qui soulèvent un constat ne change jamais sa gravité : un défaut subtil n'est souvent vu que par une seule copie, et un défaut très visible par toutes.
3. Reclasse en Minor un Blocker ou un Major qui ne change pas ce qu'on construit : une contradiction de texte que le reste du document tranche, une précision qu'un lecteur attentif comble seul, un mot à changer. Note la gravité d'origine dans la colonne `Severity` du compte rendu (`Minor (was Major)`). Sans ce reclassement, chaque round trouve de nouvelles formulations à reprendre, et la revue ne converge jamais.
4. Numérote les constats dans l'ordre Blocker, Major, Minor, avec un code qui porte le document et le round : `<lettre><n>-F<k>`, où la lettre vaut `B` pour le brief, `S` pour la spec et `P` pour le plan. Par exemple `S2-F1`, `S2-F2`… pour le round 2 de la spec. Ainsi, une réponse ne peut pas viser par erreur un constat d'un autre round.
5. Pour chaque constat, donne ta recommandation en une ligne :
   - **appliquer** : la proposition, ou ta variante si elle est meilleure ;
   - **décision à écrire** : le constat conteste un choix délibéré, il faut l'écrire dans « Decisions » (P3) ;
   - **remonter à la spec** : le constat d'une revue de plan montre que la spec est fausse ou incomplète (P4) ;
   - **écarter** : le constat est faux. Dis pourquoi, preuve à l'appui.

## 4. Faire trancher l'utilisateur

Présente les Blocker et les Major un par un : code, gravité, relecteurs, citation, problème, ta recommandation. Groupe les Minor en une liste courte, chacun avec ta décision : appliquer ou écarter.

L'utilisateur répond par codes (« applique S2-F1 à S2-F4, écarte S2-F5 »). Une réponse sans préfixe (« F1 à F4 ») vise le round en cours. Une réponse qui cite le code d'un autre round, ou qui reprend mot pour mot la réponse d'un round précédent, se vérifie auprès de l'utilisateur avant d'être appliquée. Un Blocker ou un Major sans réponse n'est pas appliqué. Un Minor suit ta décision, sauf si l'utilisateur la change : quand un round ne contient que des Minor, applique-les, puis montre-lui la liste avec ta décision pour chacun.

## 5. Écrire le compte rendu du round

Écris `docs/specs/<feature>/reviews/<type>-round-<n>.md` :

```
# Review <type> — round <n>

Reviewers: <liste>
Verdicts: <relecteur>: PASS | FAIL, …

| Id | Severity | Reviewers | Location | Problem | Decision |
|---|---|---|---|---|---|
| S1-F1 | Blocker | readiness, naive-reader | CON-02 | … | applied |
```

`Decision` vaut `applied`, `decision written (DEC-nn)`, `moved to spec`, ou `rejected: <raison>`.

## 6. Appliquer

- **appliquer** : modifie le document. Garde les identifiants `INV`, `SC`, `CON`, `DEC`, `Q` existants. Un nouvel élément prend le numéro libre suivant. Ne réutilise jamais un numéro supprimé.
- **décision à écrire** : ajoute ou complète l'entrée `DEC-nn` de la spec : choix, alternatives écartées, raison.
- **remonter à la spec** : avec l'accord de l'utilisateur, modifie la spec et repasse-la en `status: draft`. Arrête la revue du plan. Dis à l'utilisateur que la spec doit repasser `/spec-flow:review spec <feature>` et sa gate avant de revenir au plan.

## 7. Boucler

Relance un round (étape 2) si ce round a appliqué au moins un Blocker ou un Major. Sinon la revue a convergé.

Après le troisième round sans convergence, arrête-toi. Montre ce qui revient d'un round à l'autre et demande à l'utilisateur s'il continue, s'il accepte les écarts ouverts ou s'il retravaille le document.

## 8. Rendre la main

Termine par : le nombre de rounds, les constats encore ouverts et leur gravité, et l'état de la revue (convergée, ou écarts acceptés par l'utilisateur). Tu ne changes pas le `status` du document : la gate appartient au skill qui t'a appelé.
