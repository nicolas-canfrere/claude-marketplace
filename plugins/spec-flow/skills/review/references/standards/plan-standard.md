# Plan standard

This standard defines when an implementation plan is faithful to its approved spec and ready for execution.

## Core principle

The spec is the only source of truth. A plan passes if it implements every invariant and scenario of the spec, changes none of them, and lets an implementer with no memory execute each task alone.

## Requirements

* **Scenario coverage**: Each scenario `SC-nn` of the spec has a task that names the test of the scenario: its file and its exact test name.
* **Invariant coverage**: Each invariant `INV-nn` of the spec is checked by at least one test of the plan, directly or through a scenario.
* **No extra scope**: Each task traces to at least one `INV-nn`, `SC-nn` or `CON-nn` of the spec, or to a contribution rule of the brief, or to a decision of the spec with `ADR: new`.
* **Identical contracts**: Fields, types, error cases, message schemas and versions match the contracts `CON-nn` of the spec exactly.
* **Respected decisions**: Patterns, libraries, persistence and error strategy match the decisions `DEC-nn` of the spec.
* **Allowed dependencies only**: The plan adds no dependency that the spec does not allow.
* **Bounded files**: The section "Files to touch" lists each file of each task, with the ids that justify it. The section "Files not to touch" lists the files and folders near the change that the tasks must leave unchanged, or `None` with one line that says why.
* **Test strategy**: The plan gives each test level, its location and the ids that it covers.
* **CI parity**: The section "Commands" has a command for each check that the CI runs, as the section "Repository tooling" of the brief lists them.
* **Definition of Done**: The plan gives a checklist that a command or a diff can verify. It has a line for the local run of the nominal scenario, or `N/A` with one line that says why. It has a line for each contribution rule of the brief, except a rule about the pull request. Each line can be checked before the pull request exists. It has a line for each decision of the spec with `ADR: new`.
* **Traceability**: Each task cites the ids that it implements.
* **Self-contained tasks**: Each task gives the files to create or change, the test cases to write first, the commands to run, and the expected result. Its last step is a refactor in the listed files, with the tests run again. A task does not refer to another task for information that it needs.
* **Order**: A task depends only on tasks above it.
* **No spec id in the code**: No task asks for a spec id (`INV-nn`, `SC-nn`, `CON-nn`, `DEC-nn`, `Q-nn`) or a task id in a test name, an annotation or a comment. The ids start again at 01 in each spec: an id in the code also matches the same id of the next feature. The plan and the traceability matrix hold the link between a scenario and its test.
* **Nothing prepared for later**: Each property, parameter, method and call that a task creates is read by a test of the same task. A task keeps nothing for a later task. The code of a task passes the checks of "Commands" without the code of a later task: static analysis refuses a property that nothing reads, and mutation testing refuses a call with no visible effect.
* **Safe intermediate states**: When a task makes reachable a code path that only a later task completes or secures, the task writes a guard that refuses this path, with its test. The later task removes the guard.

## Failure rule

A plan that changes a contract, an invariant or a decision of the spec fails, even if the change looks better. The change must go through the spec first.
