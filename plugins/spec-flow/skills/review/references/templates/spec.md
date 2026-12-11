---
feature: <feature>
status: draft
state: pending
created: YYYY-MM-DD
completed: none
brief: docs/specs/<feature>/brief.md
ticket: <lien, ou none>
services: <services concernés>
depends-on: <chemin d'une autre spec, ou none>
---

# Spec — <feature>

## 1. Intent
### 1.1 Problem
<quel problème, pour qui, constaté comment. Cinq lignes au plus>
### 1.2 Goal
<le résultat attendu, observable de l'extérieur. Deux ou trois phrases>
### 1.3 Non-goals
- <ce que cette spec ne fait pas>

## 2. Glossary
| Term | Definition | Name in the code |
|---|---|---|
| | | <classe, table, module… ou "new"> |

## 3. Invariants
### 3.1 Business invariants
| Id | Rule | Verified by |
|---|---|---|
| INV-01 | <une règle, avec MUST ou MUST NEVER> | SC-01, SC-03 |
### 3.2 Technical invariants
| Id | Rule | Verified by |
|---|---|---|
| INV-10 | <ex. replaying a message MUST NEVER create a duplicate> | SC-04 |

## 4. Constraints
### 4.1 Stack and conventions
<ce que le repo impose à cette feature : patterns, découpage en couches, nommage. Avec path:line ou lien vers la doc du repo>
### 4.2 Dependencies
- Allowed or to add: <nom + version, ou none>
- Forbidden: <nom, ou none>
### 4.3 Decisions
#### DEC-01 — <titre court>
- Choice:
- Rejected alternatives:
- Reason:
- ADR: <lien vers l'ADR que la décision applique, `new` si elle doit devenir une ADR, ou none>
- Supersedes: <lien vers l'ADR que la décision remplace, ou none>

## 5. Contracts
### 5.1 Synchronous APIs
#### CON-01 — <route, méthode, commande…>
<entrée, sortie, champs, types, contraintes, cas d'erreur et leur code, version>
### 5.2 Messages and events
#### CON-02 — <nom>
<command ou event, transport, producteur, consommateurs, schéma, version>
### 5.3 Persistence
#### CON-03 — <table, collection, fichier>
<structures créées ou modifiées, migration et sa réversibilité, index, contraintes>
### 5.4 Impact on other services
<chaque service qui consomme ou produit un contrat modifié, et s'il faut coordonner le déploiement>

## 6. Design
<les composants, ce que chacun possède, comment ils s'appellent. Chaque référence au code existant cite son path:line>

### 6.1 Diagrams
<des schémas Mermaid, pour voir d'un coup d'œil ce qui va être construit. Un schéma illustre le texte et ne le contredit jamais. Un schéma sans objet : N/A et pourquoi>

#### Components
<flowchart : les composants nouveaux et modifiés, ceux qu'ils appellent, les services externes. Marque ce qui est nouveau>

```mermaid
flowchart LR
    A[<composant existant>] --> B[<composant nouveau>]
```

#### Nominal flow
<sequenceDiagram du scénario nominal : qui appelle qui, dans quel ordre, avec les contrats CON-nn échangés>

```mermaid
sequenceDiagram
    participant C as <client>
    participant S as <service>
    C->>S: <appel, CON-nn>
    S-->>C: <réponse>
```

#### States
<stateDiagram si la feature crée ou change un cycle de vie (statut, état d'une entité). Sinon : N/A et pourquoi>

## 7. Scenarios
### SC-01 — <titre>
Verifies: INV-01
```gherkin
Scenario: <titre>
  Given …
  When …
  Then …
```

## 8. Risks, observability and rollout
### 8.1 Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
### 8.2 Observability
- Logs: <niveau, contexte, sans donnée personnelle>
- Metrics:
- Correlation: <identifiant propagé dans les requêtes et les messages>
### 8.3 Rollout
- Feature flag: <nom, ou none>
- Deployment order:
- Rollback:

## 9. Open questions and assumptions
| Id | Question or assumption | Status | Answer |
|---|---|---|---|
| Q-01 | | blocking \| non-blocking \| resolved | |
