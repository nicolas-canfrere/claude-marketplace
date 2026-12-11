# Spec standard

This standard defines when a feature spec is ready for approval.

## Core principle

A developer with no access to the author must be able to build the feature from the spec and the repository only.

## Requirements

* **Problem first**: The spec states the problem and the users it affects before it states a solution.
* **Explicit scope**: The spec lists its goal and its non-goals. The goal is observable from outside the system.
* **Stable ids**: Each invariant has an id `INV-nn`, each scenario `SC-nn`, each contract `CON-nn`, each decision `DEC-nn`, each open question `Q-nn`. An id never changes. A removed id is never reused.
* **Testable invariants**: Each invariant is one rule with MUST or MUST NEVER. A test can check it.
* **Verified invariants**: Each invariant names, in "Verified by", at least one scenario or one precise test that checks it.
* **Linked scenarios**: Each scenario uses Given / When / Then and names, in "Verifies", at least one invariant. A scenario that verifies no invariant shows a missing invariant.
* **Scenario coverage**: The scenarios cover the nominal case, the error cases and the edge cases. For asynchronous processing, they also cover replay and concurrency.
* **Grounded glossary**: Each term of the glossary gives its name in the code, or says that the feature creates it.
* **Exact contracts**: Each synchronous API, message, event, persisted structure or file format gives its fields, types, constraints, error cases and version. A message gives its producer and its consumers.
* **Impact on other services**: The spec lists each other service that consumes or produces a changed contract, and says if the deployment must be coordinated.
* **Explicit dependencies**: The spec lists the dependencies that the feature may add, and the forbidden ones.
* **Diagrams**: Section 6.1 gives a Mermaid diagram of the components and one of the nominal flow. It gives a state diagram when the feature creates or changes a lifecycle. A diagram that does not apply contains `N/A` and one line that says why. Each diagram agrees with the text: names, calls, order and contracts.
* **Grounded design**: Each statement about existing code cites a `path:line` that exists. The design reuses an existing component when one fits.
* **Written decisions**: Each decision gives the choice, the rejected alternatives and the reason.
* **ADR alignment**: No decision contradicts an ADR of the repository, unless its field "Supersedes" names that ADR. When the repository keeps ADRs, each decision that applies beyond this feature, or that supersedes an ADR, has `ADR: new`.
* **Operability**: The spec states the risks and their mitigation, the logs, the metrics, the correlation of requests and messages, the deployment order and the rollback.
* **No silent gap**: A section that does not apply contains `N/A` and one line that says why. No section is removed.
* **No blocking question**: No open question has the status `blocking`. Each `non-blocking` question gives the assumption that the spec uses.
* **Proportion**: The spec says what an implementer needs to build the feature and nothing more. Each scenario checks a branch of behaviour that no other scenario checks. The spec does not decide what the plan or the code decides: private methods, variable names, order of statements. A case that the existing code already handles, and that the feature does not change, gets one line with its `path:line`.
* **One term, one meaning**: A term keeps one meaning in the whole spec. The spec uses no synonym for a defined term.

## Failure rule

A spec fails if one invariant cannot be tested or is verified by nothing, if one contract is incomplete, or if one open question is `blocking`.
