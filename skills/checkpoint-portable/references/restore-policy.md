# Restore policy

## Goal

Recover functional continuity with the fewest reads and no broad repository rediscovery.

## Status handling

### clean

Read only `read_paths` and execute `state.next_action`.

### changed

Read changed checkpoint paths first, then the remaining `read_paths`. Reconcile current code with saved intent. Continue when changes are compatible.

### blocked

Do not edit. Resolve only the reported cause:

- branch changed;
- Git history diverged;
- active/read path disappeared;
- checkpoint is invalid or unsafe.

Ask the user only outside this Skill if a destructive or irreversible choice remains. This Skill disables interview-style questions; record unresolved facts instead.

## Source hierarchy

1. Current filesystem and Git: code and repository state.
2. Current user message: newest instruction.
3. Checkpoint: project intent, decisions, discoveries, next action.
4. `CLAUDE.md` and `.claude/rules/`: permanent project rules.

Do not let stale checkpoint text override current code. Do not reopen a locked decision merely because an alternative exists.

## Read discipline

- Maximum initial read set: five paths.
- Do not run a full tree listing.
- Do not search for paths already present in `hot_paths`.
- Add one targeted read only when an import, symbol, or conflict cannot otherwise be resolved.
- Prefer a direct read over Glob/Grep when the path is known.
- Prefer a symbol-targeted Grep over reading unrelated files.

## Response discipline

Do not provide a long restoration summary. Use one line such as:

`Checkpoint restored; continuing with <next action>.`

Then work. Do not ask “What should I do?” or repeat questions present in `open_issues` unless the next action cannot proceed safely.

## Completion

Use `state.done_when` as the acceptance condition. Run only relevant commands from `commands`; do not run every recorded command automatically.
