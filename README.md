# claude-marketplace

Personal Claude Code plugins.

## Installation

Add the marketplace, from GitHub or a local clone:

```bash
claude plugin marketplace add nicolas-canfrere/claude-marketplace
# or
claude plugin marketplace add /path/to/claude-marketplace
```

Then install a plugin:

```bash
claude plugin install <plugin-name>@nicolas-canfrere
```

## Plugins

| Plugin | Description |
|---|---|
| [`new-tab`](plugins/new-tab) | Open a new herdr tab running a fresh Claude session seeded with a prompt |
| [`architecture-improvements`](plugins/architecture-improvements) | Find where a codebase would gain from deeper modules, then dig into one lead |
| [`retro`](plugins/retro) | Review the Claude Code sessions of a period and improve the agent's environment |
| [`risk-review`](plugins/risk-review) | Rate how risky a PHP/Symfony change is to merge or deploy, and what to check first |
| [`asyncapi-doc`](plugins/asyncapi-doc) | Reverse-document the RabbitMQ flows of a legacy PHP service into a validated AsyncAPI file |
| [`daily`](plugins/daily) | Write the daily note of the Obsidian vault from the Claude Code sessions of the day |
| [`spec-flow`](plugins/spec-flow) | Take a feature from idea to code through a written spec, reviewed by fresh subagents |
| [`purge-comments`](plugins/purge-comments) | Delete the code comments left by coding agents, prove that the code did not change, and report the constraints they carried |

### new-tab

```
/new-tab:new-tab <prompt>
```

Opens a new [herdr](https://herdr.dev) tab in the current directory and starts an interactive `claude` session there, with `<prompt>` as its first message. Fire-and-forget: the calling session does not wait for or read the new one, and the new session does not inherit the caller's context.

Requirements: running inside herdr, `jq` on the `PATH`.

### architecture-improvements

```
/architecture-improvements:architecture-improvements [scope]
```

Reviews a codebase, or the given scope, through module depth (John Ousterhout, *A Philosophy of Software Design*): shallow modules, information leakage, rules duplicated across sibling modules. It reads the repo's own rules first (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, ADRs), targets the git hot spots when no scope is given, and reports each lead with its `file:line` evidence, in the conversation and as a standalone HTML page. It then digs into the lead you pick, through `superpowers:brainstorming` when installed. It never changes application code.

### retro

```
/retro:retro [days | YYYY-MM-DD]
```

Reads every Claude Code session of a period (7 days by default), across repos, and improves the agent's environment. A bundled script (`scripts/condense.py`, Python 3 standard library) reduces each transcript to its signals: tool errors, calls repeated after a failure, interruptions, refused permissions, probable corrections. A finding is kept only when it recurs in at least two sessions or cost a lot once. Each action goes to the strongest destination: an automatic check of the repo (described, not built), the repo's docs, the global instructions, then memory. It also proposes removing instructions that change nothing. It applies the actions you choose, never in a repo with uncommitted changes, and never commits.

Optional: set `GOTCHAS_DIR` per machine, in `~/.claude/settings.json` (`"env": { "GOTCHAS_DIR": "/path/to/gotchas" }`). The retro then reads the gotchas in `status: inbox`, and records outcomes as `status: compiled` or `status: rejected`, so that a refused proposal does not come back.

### risk-review

```
/risk-review:risk-review <PR number or URL | branch>
```

Rates how likely a PHP/Symfony change is to break something in production, in a microservices context: Faible, Modéré, Élevé or Critique. It reads the PR or branch at its own commits, compares the description with the diff and the commit history, sorts the files by zone (API and async contracts, data, security, config, dependencies), applies the checks of each zone (`references/checks.md`), and scores five axes: impact, blast radius, irreversibility, non-detection, complexity. Floors raise the level for changes such as a removed contract field, a destructive migration or a security rule change. It looks for consumers in other services with the `rchiv` CLI when a contract breaks, and only counts facts it can prove. Output is in French: the risks with `file:line`, what to check before merging, and the deployment plan. For a merged PR it switches to a post-mortem: what to check in production, whether the risk materialised, and how to roll back.

Requirements: `gh` authenticated on the repo. Optional: the `rchiv` CLI (see the `engineering:context-acquisition` skill) for cross-service consumers.

### asyncapi-doc

```
/asyncapi-doc:asyncapi-doc
```

Creates or updates `asyncapi.yaml` (AsyncAPI 3.1.0) at the project root, describing what a PHP service publishes to and consumes from RabbitMQ: php-amqplib, ext-amqp, Symfony Messenger, known libraries or a custom AMQP wrapper. It traces every flow from the low-level AMQP call or the Messenger config up to the business code, rebuilds payloads from message classes, serializers and what consumers read, and writes only what the code proves. Anything else carries `x-unverified` with its reason, every element carries `x-source`, and credentials from AMQP URLs are never copied. An existing file is updated in place: hand-written text is kept, structure follows the code, and flows that disappeared get `x-deprecated-candidate` instead of being removed. The output is validated, and the final report (in French) lists the open questions for the team and the contract risks such as `serialize()` payloads.

Requirements: Node.js, for `npx @asyncapi/cli validate`; without it, the skill falls back to a structural check and says so.

### daily

```
/daily:daily [YYYY-MM-DD]
```

Writes `6_DAILY/YYYY-MM-DD.md` in the Obsidian vault from the Claude Code sessions of the day (today by default). A bundled script (`scripts/extract.py`, Python 3 standard library) reduces each session active that day to its prompts and last answers, without the subagent transcripts. The note groups the work by subject, not by session. Each subject gets what was done, the decisions, the PRs, the traps, what is left, and the sessions to resume. The note links each subject to its vault project. If the note exists, the skill replaces only the `## Avec Claude` and `## À reprendre demain` sections.

Requirements: the vault path is fixed in `SKILL.md` (`/home/nicolas/Documents/VAULT`).

### spec-flow

```
/spec-flow:flow [feature]
```

Takes a feature from idea to code through a written spec, with the elephant and goldfish model. The main session (the elephant) keeps the context and writes. Plugin agents with no memory of the conversation (the goldfish) review each document cold: a question from a goldfish shows a gap in the document. The user approves each gate. `flow` finds the stage of the feature from its files in `docs/specs/<feature>/` and runs the next skill:

- `frame`: creates the feature branch and writes the brief;
- `spec`: writes the spec with invariants (`INV`), scenarios (`SC`), contracts (`CON`) and decisions (`DEC`);
- `review`: runs the goldfish reviewers in parallel and loops until no Blocker or Major remains;
- `plan`: writes test-first tasks that cite the spec ids, then the traceability matrix;
- `build`: runs one goldfish implementer and one goldfish reviewer per task, and tracks each task as `todo`, `in-progress`, `blocked` or `done`;
- `drift`: compares the delivered code with the approved spec.

The spec is the only source of truth: a gap found in the plan or the code goes back to the spec first. The plugin calls no Superpowers or EGM skill. Reviewers run on Haiku with read-only tools, the implementer runs on Sonnet. The full documentation is in [`plugins/spec-flow/README.md`](plugins/spec-flow/README.md), in French.

Requirements: git, and a session on Fable for the elephant in `frame`, `spec` and `plan`, then on Opus in `build` and `drift` (`/model fable`, `/model opus`). Start a new session for each stage.

### purge-comments

```
/purge-comments:purge-comments [paths]
```

Deletes the comments that coding agents leave in the code: they go stale, and the next sessions read them as rules. Without argument, it judges the comments added or changed since the main branch, uncommitted work included; with paths, every comment in these paths. A fresh subagent deletes by default and keeps only five kinds: licenses, external constraints, public API contracts, issue or RFC links that explain a constraint, and annotations read by a tool. A bundled script (`scripts/verify_comments.py`) then compares each file before and after, comments excluded, and a file whose code changed is restored. What the script cannot prove (JSX, unknown languages, possible annotations of other tools) is reported as such, and the session reads the diff instead. The report lists the constraints that were only written in a comment, with the type, test or lint rule that would enforce them. It never touches external packages (`vendor`, `node_modules` and similar), never changes code and never commits.

To stop agents from writing these comments, add this block to the `AGENTS.md` or `CLAUDE.md` of a project:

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

Requirements: `uv`, and network access on the first run to fetch Pygments.

## Structure

```
.claude-plugin/
└── marketplace.json        # Marketplace manifest, lists every plugin
plugins/
└── <plugin-name>/
    ├── .claude-plugin/
    │   └── plugin.json     # Plugin metadata
    └── skills/
        └── <skill-name>/
            └── SKILL.md
```

## Adding a plugin

1. Create `plugins/<plugin-name>/` following the structure above.
2. Add an entry to `plugins` in `.claude-plugin/marketplace.json` with `"source": "./plugins/<plugin-name>"`.
3. Validate:

   ```bash
   claude plugin validate .
   claude plugin validate plugins/<plugin-name>
   ```

Plugin `name`s are install slugs: do not rename a published plugin.
