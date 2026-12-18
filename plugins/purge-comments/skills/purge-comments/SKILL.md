---
name: purge-comments
description: Use when the user asks to remove, purge or clean up code comments, in the current diff or in given paths. Deletes comments by default, proves the code did not change, and reports the constraints it removed.
argument-hint: "[paths]"
---

# Purge comments

Delete the comments that coding agents leave in the code. A fresh subagent judges them, because an author defends its own comments. A script then proves that the code did not change. You never change code and never commit.

## 1. List the files

Go to the root of the repository first, and stay there: `git ls-files` lists only the current directory. Convert the paths that the user gave to paths relative to the root. Write the list of files to a file outside the repository, with paths separated by null characters (`-z`), because Git quotes accents and spaces otherwise.

**Without argument, diff mode.** Judge only the comments that the current work added or changed.

- Base: `git merge-base HEAD origin/HEAD`, or else the same with `main`, then `master`.
- Changed files: `git diff -z --name-only --diff-filter=d <base>`. The line ranges of the new version come from `git diff -U0 <base>`.
- Untracked files: `git ls-files -z --others --exclude-standard`. Judge them whole.
- If there is no Git repository or no base, ask the user for paths.

**With paths, path mode.** Judge every comment in these paths. List the files with `git ls-files -z --cached --others --exclude-standard -- <paths>`, or with `find -print0` outside a Git repository.

**Never purge external packages**, even when they are committed or when the user passes a path that contains them: `vendor`, `node_modules`, `bower_components`, `.yarn`, `.venv`, `venv`, `site-packages`, `Pods`, and the equivalent of the language, at any depth. Add these exclusions to every `git diff` and `git ls-files` command above, after `--`, and give `find` the same ones:

```bash
':(exclude,glob)**/vendor/**' ':(exclude,glob)**/node_modules/**' ':(exclude,glob)**/bower_components/**' \
':(exclude,glob)**/.yarn/**' ':(exclude,glob)**/.venv/**' ':(exclude,glob)**/venv/**' \
':(exclude,glob)**/site-packages/**' ':(exclude,glob)**/Pods/**'
```

Also leave out deleted files, binary files, Markdown and generated files. If no file remains, say so and stop.

## 2. Take a snapshot

Copy the files to a new temporary directory, with their relative paths. Compare with this copy, not with Git: the working tree can hold uncommitted work.

```bash
mktemp -d
tar --null -T <list> -cf - | tar -xf - -C <snapshot>
```

`<list>` is the file of step 1 and `<snapshot>` is the path that `mktemp` printed. Write both paths in full in every command: a shell variable can be lost between two commands.

## 3. Delegate the purge

Start one new general-purpose subagent. Give it the full content of `reviewer.md`, which is in the folder of this skill, the list of files and, in diff mode, the line ranges. Do not give your opinion about any comment, even if you wrote it.

For a long list, split the files between several subagents, never one file between two.

If you cannot start a subagent, say so, and ask the user to run this skill in a new session.

## 4. Verify

```bash
uv run --script <folder of this skill>/scripts/verify_comments.py <snapshot> . --files-from <list>
```

One line per file: verdict, path, reason. Without these lines, nothing is verified: fix the command and run it again. To check one file again, give its path instead of `--files-from <list>`.

| Verdict | What to do |
|---|---|
| `identical` | Nothing. The code did not change, and no annotation that the script knows was lost. |
| `rejected` | Copy the file back from the snapshot. Send it once more to the subagent, with the reason. If it is rejected again, copy it back and report it as not processed. |
| `unproven` | Read the whole diff between the snapshot and the file. If anything but a comment changed, treat the file as `rejected`. Otherwise report it as unproven. |

In diff mode, also check with `git diff --no-index -U0 "<snapshot>/<file>" "<file>"` that each deletion is inside the given ranges. If not, treat the file as `rejected`.

If `uv` is missing, treat every file as `unproven` and say so in the report.

## 5. Report

Answer in the language of the user. Leave out the entries of a file that you copied back. Number the entries, for example `C1`, `C2`.

1. Files processed, number of comments deleted, files unproven or not processed, with the reason.
2. `C`, constraints: the rule, its place, verified or not, and the proposed type, test or lint rule.
3. `S`, surprises: the code that a comment excused, with the exact symbol to fix.
4. `T`, deleted TODOs.
5. `K`, comments kept, with their exception.

End by saying that the constraints under `C` are no longer written in the code, and offer to implement the protections. Do not start without an answer. Then delete the snapshot.
