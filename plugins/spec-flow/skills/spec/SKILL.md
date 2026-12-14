---
name: spec
description: "Use when a spec-flow brief is approved and the feature spec must be written: « rédige la spec », « passe à la spec », /spec-flow:spec. Drafts docs/specs/<feature>/spec.md section by section with the user — invariants, scenarios, contracts, decisions, each with a stable id — has it reviewed by four goldfish subagents, and holds gate G2."
argument-hint: <feature>
---

# Rédaction de la spec

Tu es l'éléphant. Tu transformes le brief et ce que tu sais du repo en une spec qu'un développeur sans accès à toi peut implémenter. La spec dit pourquoi et quoi. Le comment appartient au plan.

Avant tout, lis `../review/references/goldfish-protocol.md` et `../review/references/standards/spec-standard.md` (chemins relatifs au dossier de ce skill). La spec doit passer ce standard.

## 1. Entrée

Lis `docs/specs/<feature>/brief.md`. S'il manque ou n'est pas en `status: approved`, dis-le, donne `/spec-flow:frame <feature>` et arrête-toi.

Si `spec.md` existe déjà, reprends à la première section incomplète. Sinon, crée-la avec `state: pending`, `created: <date du jour>` et `completed: none` dans le front matter.

## 2. Rédiger

Écris `docs/specs/<feature>/spec.md` à partir du gabarit `../review/references/templates/spec.md` (chemin relatif au dossier de ce skill). Lis-le avant de commencer. Garde l'ordre, la numérotation et les titres de ses sections : les standards et les agents citent la spec par numéro de section, par exemple « section 4.2 ».

Avant de rédiger, demande à l'utilisateur comment il veut relire :
- **d'un bloc** (recommandé quand le brief approuvé tranche déjà l'approche) : tu rédiges toute la spec, puis tu lui donnes le chemin et la liste des choix qui ne viennent pas du brief, avant la revue à froid ;
- **section par section** : après chaque section de 1 à 8, tu la montres et tu attends son retour avant la suivante.

Ne change pas de mode sans le lui demander. Rédige dans l'ordre du gabarit : pourquoi, quoi, contraintes, comment, vérification. Écris le fichier au fil de l'eau : une session interrompue ne perd rien.

Règles de rédaction :
- Un identifiant `INV-nn`, `SC-nn`, `CON-nn`, `DEC-nn`, `Q-nn` ne change jamais. Un élément supprimé laisse son numéro libre à jamais.
- Un invariant est une seule règle, testable. Un scénario est un exemple qui vérifie au moins un invariant. Si un scénario ne vérifie aucun invariant, il manque un invariant : écris-le.
- Les scénarios couvrent le cas nominal, les erreurs, les cas limites, et le rejeu et la concurrence pour un traitement asynchrone.
- Une section sans objet contient `N/A` et une ligne qui dit pourquoi. Ne supprime aucune section.
- Chaque affirmation sur le code existant est vérifiée dans le code avant d'être écrite.
- Un comportement constaté par un essai (une bibliothèque, le runtime, un outil) cite le code exact exécuté, la version et l'étendue de l'essai : un cas, ou un balayage de n cas. Un constat fait sur un cas ne vaut pas pour les autres.
- Chaque choix fait avec l'utilisateur pendant la rédaction devient une entrée `DEC-nn` (P1).
- Une décision ne contredit aucune ADR du repo. Si elle en remplace une, son champ « Supersedes » la nomme. Quand le repo tient des ADR, une décision qui vaut au-delà de la feature, ou qui remplace une ADR, porte `ADR: new`.
- Un terme du glossaire garde un seul sens. Pas de synonyme.
- Une question qui empêche de rédiger un invariant, un scénario ou un contrat est `blocking`. Une question `non-blocking` porte dans « Answer » l'hypothèse retenue. Une question `resolved` porte la réponse, et la spec l'intègre.
- Pas de liste de fichiers, d'ordre d'étapes ni de commande de test : c'est le rôle du plan. Cela vaut pour les données de test : la spec donne leur contenu ou leur source, le plan choisit leur emplacement, dans les dossiers de tests du repo.
- La section 6.1 donne des schémas Mermaid : les composants, le flux nominal, et les états quand la feature crée ou change un cycle de vie. Un schéma remplace un paragraphe qui décrirait la même chose, il ne s'y ajoute pas. Il n'utilise que les noms du glossaire et des contrats.
- Écris ce qu'un implémenteur doit savoir, rien de plus. Un scénario par branche de comportement, pas par combinaison d'entrées. Un cas que le code existant règle déjà, et que la feature ne change pas, tient en une ligne avec son `path:line`. Une correction de revue précise le texte existant au lieu d'en ajouter : chaque phrase ajoutée sera relue au round suivant.

## 3. Revue à froid

Quand aucune question n'est `blocking`, invoque le skill `spec-flow:review` avec les arguments `spec <feature>`.

Si un constat révèle une question que seul l'utilisateur peut trancher, pose-la, une à la fois, et écris la réponse dans la spec.

## 4. Gate G2

Montre ce qui a changé depuis la première version, les questions `non-blocking` avec leur hypothèse, et les constats acceptés comme ouverts. Demande si la spec est approuvée. Sur accord explicite, passe `status: approved`.

Propose d'ouvrir une PR avec le brief et la spec seuls, pour une relecture humaine avant le plan. Ne la crée pas sans accord.

Termine par la commande suivante, à lancer dans une nouvelle session sous Fable (protocole, « Une session par étape ») : `/spec-flow:plan <feature>`.
