# Checkpoint schema: `checkpoint/v1`

The persisted file is `.claude/checkpoints/latest.json`. It is UTF-8 JSON and must remain inside the project root.

## Required top-level fields

```json
{
  "schema_version": "checkpoint/v1",
  "project": {
    "name": "project-name",
    "working_directory": "."
  },
  "source": {
    "session_id": "claude-session-id",
    "created_at": "ISO-8601 timestamp"
  },
  "goal": "Current project goal",
  "state": {
    "current": "What is true now",
    "last_completed": "Last verified result",
    "next_action": "One executable next action",
    "done_when": "Objective acceptance condition"
  },
  "active_files": [
    {
      "path": "src/example.ts",
      "symbols": ["Example"],
      "purpose": "Why this file matters",
      "state": "Current file-specific state"
    }
  ],
  "hot_paths": {
    "entry": "src/main.ts",
    "config": "package.json"
  },
  "decisions": ["Decisions still in force"],
  "discoveries": ["Non-obvious findings worth remembering"],
  "avoid": ["Short warnings against repeating costly mistakes"],
  "commands": {
    "test": "npm run test"
  },
  "open_issues": ["Known unresolved issue"],
  "uncertainties": ["Unknown fact; do not guess"],
  "restore": {
    "read_paths": ["src/example.ts"],
    "continuation_mode": "continue"
  }
}
```

## Script-owned fields

`finalize` removes draft-only `repository_probe`, then adds:

- `repository.project_root` — always `.`.
- `repository.git` — availability, branch, HEAD, status digest, changed and untracked paths.
- `repository.file_hashes` — hashes for active and restore-read paths.
- `repository.fingerprint` — semantic and repository fingerprint.
- `metrics` — budget, estimated tokens, counts, and generator.

Do not manually preserve or edit script-owned fields in a draft.

## Limits

- Active files: 12.
- Hot paths: 25.
- Restore read paths: 5.
- String-list items per section: 24.
- Estimated token hard limit: 6000.
- JSON input size: 2 MiB.
- Paths: project-relative, no `..`, no absolute paths, no symlink escape.

## Security behavior

Finalization rejects likely private keys, provider tokens, JWTs, credential-bearing URLs, and high-confidence assigned secrets. Use placeholders such as `YOUR_API_KEY`; never save real secret values.

The script reads repository metadata and hashes only declared active/read files. It does not upload data, call a network service, execute checkpoint commands, or modify source files.
