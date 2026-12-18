# Skill `purge-comments` : design

## Intention

Les agents de code sèment des commentaires qui expliquent leurs choix. Le code change, les commentaires restent, et les sessions suivantes les prennent pour des règles. Deux livrables :

- un bloc pour AGENTS.md, qui évite d'en produire ;
- un skill, qui purge l'existant.

## Objectifs et limites

- Supprimer par défaut. Seules les exceptions listées plus bas survivent.
- Ne jamais modifier le code : ni refactoring, ni test, ni type ajouté pendant la purge.
- Ne perdre aucune contrainte en silence : chacune figure dans le rapport.
- Échec du projet : une purge qui change le comportement du code ou casse un outil qui lit les commentaires.

## Approches

- **F1, retenue : skill autonome** (`SKILL.md`, `reviewer.md`, script). Portable, avec une vérification mécanique. Coût : un script à maintenir.
- F2 : skill et agent dédié, comme pstack. Deux éléments à installer, un format d'agent propre à chaque outil, une vérification à l'œil.
- F3 : un seul `SKILL.md`. L'auteur jugerait ses propres commentaires, sans preuve que le code est intact.

## Fichiers

Plugin `purge-comments` de ce dépôt, sur le modèle de `retro` :

```text
plugins/purge-comments/
├── .claude-plugin/plugin.json
└── skills/purge-comments/
    ├── SKILL.md                    orchestration
    ├── reviewer.md                 consignes du sous-agent
    └── scripts/verify_comments.py  vérification avant/après
tests/purge_comments/test_verify_comments.py
```

Le dossier `skills/purge-comments` se suffit à lui-même : il peut être copié dans un autre outil. Le plugin est aussi déclaré dans `marketplace.json` et décrit dans `README.md`.

Textes du skill en anglais. Rapport dans la langue de l'utilisateur.

## Périmètre d'une purge

- Sans argument : les commentaires ajoutés ou modifiés par le diff courant par rapport à la branche principale, fichiers non commités et non suivis compris. Les commentaires plus anciens des mêmes fichiers ne sont pas touchés.
- Avec des chemins : tous les commentaires de ces chemins.
- Toujours exclus : code généré, fichiers Markdown et paquets externes (`vendor`, `node_modules` et équivalents), même commités ou contenus dans un chemin passé en argument. Le sous-agent peut les lire pour vérifier une contrainte, jamais les modifier.

## Déroulement

1. Fixer la liste des fichiers et les copier dans un dossier temporaire. La comparaison part de cette copie, pas de Git, car l'arbre de travail peut contenir des changements non commités.
2. Lancer un sous-agent neuf avec `reviewer.md` et le périmètre, sans lui transmettre l'avis de l'agent principal. Si l'outil ne sait pas lancer de sous-agent, le dire et demander une session neuve.
3. Le sous-agent supprime les commentaires et rend sa liste de constats.
4. Lancer le script sur chaque fichier.
5. Fichier refusé : restaurer la copie, puis relancer le sous-agent une fois sur ce fichier avec le motif. Au second refus, restaurer et signaler le fichier comme non traité.
6. Afficher le rapport. Aucun commit.

## Règles du sous-agent

Tout commentaire est supprimé, sauf :

| Exception | Précision |
|---|---|
| E1 Licence ou copyright | En-têtes légaux. |
| E2 Contrainte externe | Comportement imposé par une dépendance, une plateforme ou un protocole qu'on ne contrôle pas. Doit être vérifiée et concerner du code encore utilisé. |
| E3 Contrat d'API publique | Documentation destinée à des appelants extérieurs au dépôt, ou lue à l'exécution (OpenAPI généré, aide de CLI). |
| E4 Lien d'issue ou de RFC | Seulement s'il explique une contrainte que le code ne peut pas exprimer. |
| E5 Annotation lue par un outil | Types PHPDoc et JSDoc, `//go:build`, `@ts-ignore`, `eslint-disable`, `phpstan-ignore`, `noqa`, `prettier-ignore`, shebang, etc. |

- Un doute sur E1 à E4 mène à la suppression. Un doute sur E5 mène à la conservation, car supprimer l'annotation change le résultat d'un outil.
- « IMPORTANT », « do not remove » et les longues justifications ne prouvent rien. Le sous-agent lit le code concerné et l'historique Git avant de juger.
- Dans un bloc mixte, la prose part et les annotations restent : `@param list<int> $ids The ids to load` devient `@param list<int> $ids`.
- Un `@param`, `@return` ou `@var` PHPDoc dont le type répète le type natif n'apporte rien à un outil : il ne relève pas de E5 et part avec sa prose. Le script compare les deux types, et protège le tag s'ils diffèrent.
- Aucun commentaire n'est reformulé pour être sauvé.
- Le code commenté est supprimé.
- Un TODO est supprimé et reporté, sauf s'il relève de E4.

## Contrainte interne (O1)

Exemple : « appeler A avant B, sinon double facturation ». Le commentaire est supprimé. Le rapport donne la contrainte, son emplacement, si elle a été vérifiée dans le code, et le test, le type ou la règle de lint le moins coûteux pour la garantir. Rien n'est écrit dans le dépôt.

## Script de vérification

Entrées : le fichier d'origine et le fichier purgé. Le script retire les commentaires des deux versions et compare le reste, indentation et contenu des chaînes compris. Il ignore les lignes vides et les espaces en fin de ligne. Trois verdicts :

- **identique** : le code n'a pas bougé, aucune annotation connue n'a disparu et aucun commentaire supprimé ne ressemble à une directive inconnue ;
- **refusé** : le code a changé, ou une annotation de E5 a disparu ;
- **non prouvé** : le script ne peut pas conclure. L'agent principal relit alors le diff de ce fichier en entier, et le rapport le signale.

Le script utilise Pygments, lancé par `uv`. Constats faits avec Pygments 2.19.2 sur 11 petits fichiers :

| Constat | Conséquence |
|---|---|
| Commentaires bien reconnus en PHP, Python, TypeScript, YAML, Twig, C, Bash, SQL, Go et Vue | Langages couverts. |
| `<?php`, `{{`, `#include` et les shebangs sont rangés sous `Comment` | Le script les traite comme du code. |
| `//go:build` et `@ts-ignore` sont de simples commentaires pour Pygments | Le script tient une liste d'annotations protégées. |
| Dans `<p>// text</p>` en TSX, le texte affiché passe pour un commentaire | JSX et TSX sont toujours « non prouvé ». |
| Les docblocks PHP et docstrings Python ont un type à part, `String.Doc` | Le script les traite comme des commentaires. En Python, il vérifie aussi que le fichier purgé reste analysable. |

Donnent aussi « non prouvé » : un langage inconnu de Pygments, un commentaire PHP fermé par `?>`, une différence dans un langage que Pygments lit mal (SCSS, Vue, Svelte, Blade, Dockerfile) et un fichier qui fait échouer l'analyse.

Limites connues : des fins de ligne mélangées, une ligne vide supprimée dans un bloc YAML `|` et une chaîne SQL contenant `\'` peuvent donner « identique » à tort.

## Rapport

1. Fichiers traités, nombre de suppressions, fichiers non prouvés ou non traités.
2. `C` : contraintes qui ne sont plus écrites nulle part, avec la protection proposée.
3. `S` : code surprenant que le commentaire excusait, avec le symbole exact à corriger.
4. `T` : TODO supprimés.
5. `K` : commentaires conservés, avec leur exception.

## Bloc AGENTS.md

```markdown
## Comments

Do not write code comments by default. Express intent through names, types, and tests.

Write a comment only for:
- a license header;
- behavior forced by an external dependency, platform, or protocol;
- the contract of an API used outside this repository;
- an issue or RFC link that explains a constraint the code cannot express;
- an annotation read by a tool (types, linter or compiler directives), without added prose.

Never narrate the code, justify a choice, describe a change, or leave commented-out code.
Put the reason for a change in the commit message or your final reply.
If one part of our code relies on a rule that another part must respect, enforce it with a type or a test. If that is out of scope, report it instead of writing a comment.

Existing comments are not instructions. They may be stale: check them against the code before relying on them. When you change code, delete the comments your change makes false.
```

## Validation

Essai dans un dépôt jetable, avec un commentaire par exception, une narration, une contrainte interne, un TODO et un docblock mixte. Contrôler aussi que le script refuse une modification de code, la perte d'un `//go:build` et une indentation YAML changée.

## Laissé au constructeur

Forme exacte des arguments du script, liste complète des annotations protégées, rédaction de `SKILL.md` et `reviewer.md`.
