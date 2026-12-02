#!/usr/bin/env python3
"""Create, validate, and restore compact Claude Code checkpoints.

The script deliberately handles only deterministic work: repository inspection,
path safety, secret scanning, size estimation, hashing, atomic writes, and drift
comparison. Claude supplies the semantic state in a draft JSON file.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

SCHEMA_VERSION = "checkpoint/v1"
DEFAULT_TOKEN_BUDGET = 2500
HARD_TOKEN_LIMIT = 6000
MAX_HOT_PATHS = 25
MAX_ACTIVE_FILES = 12
MAX_READ_PATHS = 5
MAX_LIST_ITEMS = 24
MAX_ITEM_CHARS = 420
MAX_STATE_CHARS = 1200
MAX_GOAL_CHARS = 700
MAX_FILE_BYTES_TO_HASH = 20 * 1024 * 1024
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_GIT_PATHS = 30

IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".idea",
    ".vscode",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "coverage",
    ".next",
    ".nuxt",
    ".output",
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "__pycache__",
    ".venv",
    "venv",
    "target",
}

COMMON_FILES = {
    "CLAUDE.md": 120,
    ".claude/CLAUDE.md": 119,
    "CLAUDE.local.md": 118,
    "package.json": 110,
    "pnpm-lock.yaml": 105,
    "yarn.lock": 105,
    "package-lock.json": 105,
    "bun.lock": 105,
    "bun.lockb": 105,
    "pyproject.toml": 110,
    "requirements.txt": 95,
    "uv.lock": 100,
    "Cargo.toml": 110,
    "go.mod": 110,
    "Makefile": 90,
    "Dockerfile": 80,
    "docker-compose.yml": 85,
    "compose.yml": 85,
    "README.md": 60,
    "next.config.js": 90,
    "next.config.mjs": 90,
    "next.config.ts": 90,
    "vite.config.js": 90,
    "vite.config.ts": 90,
    "astro.config.mjs": 90,
    "svelte.config.js": 90,
    "tsconfig.json": 85,
}

ENTRYPOINT_NAMES = {
    "page.tsx",
    "page.jsx",
    "page.js",
    "layout.tsx",
    "layout.jsx",
    "main.ts",
    "main.tsx",
    "main.js",
    "main.jsx",
    "app.py",
    "main.py",
    "index.ts",
    "index.tsx",
    "index.js",
    "index.jsx",
    "routes.py",
    "urls.py",
}

PLACEHOLDER_VALUES = {
    "YOUR_API_KEY",
    "YOUR_TOKEN",
    "YOUR_SECRET",
    "YOUR_PASSWORD",
    "REDACTED",
    "<REDACTED>",
    "***",
}

SECRET_PATTERNS: Sequence[Tuple[str, re.Pattern[str]]] = (
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("credential-url", re.compile(r"https?://[^\s/:@]+:[^\s/@]+@[^\s]+")),
    (
        "assigned-secret",
        re.compile(
            r"(?i)\b(?:api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|password|passwd)\b"
            r"\s*[:=]\s*[\"']?([A-Za-z0-9_./+=-]{16,})"
        ),
    ),
)


class CheckpointError(Exception):
    """Expected validation or operational error."""


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def eprint(*args: object) -> None:
    print(*args, file=sys.stderr)


def json_dump(data: Any, *, compact: bool = False) -> str:
    if compact:
        return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def print_json(data: Any) -> None:
    print(json_dump(data, compact=True))


def sanitize_filename(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip())
    return cleaned.strip("-.")[:80] or "session"


def run_command(
    args: Sequence[str],
    cwd: Path,
    *,
    check: bool = False,
    timeout: int = 20,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            list(args),
            cwd=str(cwd),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=check,
            timeout=timeout,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        if check:
            raise CheckpointError(f"Command failed: {' '.join(args)}: {exc}") from exc
        return subprocess.CompletedProcess(list(args), 127, "", str(exc))


def find_project_root(start: Path) -> Path:
    current = start.expanduser().resolve()
    if current.is_file():
        current = current.parent
    markers = (".git", "CLAUDE.md", "package.json", "pyproject.toml", "Cargo.toml", "go.mod")
    for candidate in (current, *current.parents):
        if any((candidate / marker).exists() for marker in markers):
            return candidate
    return current


def relative_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError as exc:
        raise CheckpointError(f"Path is outside project root: {path}") from exc


def resolve_safe_path(root: Path, value: str, *, must_exist: bool = True) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise CheckpointError("Path must be a non-empty string")
    if "\x00" in value:
        raise CheckpointError("Path contains a null byte")
    normalized = value.replace("\\", "/").strip()
    candidate_path = Path(normalized)
    if candidate_path.is_absolute() or re.match(r"^[A-Za-z]:/", normalized):
        raise CheckpointError(f"Absolute paths are not allowed: {value}")
    if any(part == ".." for part in candidate_path.parts):
        raise CheckpointError(f"Parent traversal is not allowed: {value}")
    candidate = (root / candidate_path).resolve()
    root_resolved = root.resolve()
    if candidate != root_resolved and root_resolved not in candidate.parents:
        raise CheckpointError(f"Path escapes project root: {value}")
    if must_exist and not candidate.exists():
        raise CheckpointError(f"Path does not exist: {value}")
    return candidate


def read_json(path: Path) -> Dict[str, Any]:
    try:
        size = path.stat().st_size
        if size > MAX_JSON_BYTES:
            raise CheckpointError(f"JSON file is too large ({size} bytes; maximum {MAX_JSON_BYTES})")
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise CheckpointError(f"File not found: {path}") from exc
    except OSError as exc:
        raise CheckpointError(f"Cannot read {path}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise CheckpointError(f"Invalid JSON in {path}: line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise CheckpointError("Checkpoint root must be a JSON object")
    return data


def atomic_write(path: Path, text: str, *, force: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        raise CheckpointError(f"Refusing to overwrite existing file without --force: {path}")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(str(tmp_path), str(path))
        try:
            path.chmod(stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def git_info(root: Path) -> Dict[str, Any]:
    inside = run_command(["git", "rev-parse", "--is-inside-work-tree"], root)
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return {
            "available": False,
            "branch": None,
            "head": None,
            "status_digest": None,
            "changed_count": 0,
            "untracked_count": 0,
            "changed_files": [],
            "untracked_files": [],
            "paths_truncated": False,
        }

    branch_result = run_command(["git", "branch", "--show-current"], root)
    head_result = run_command(["git", "rev-parse", "HEAD"], root)
    status_result = run_command(["git", "status", "--porcelain=v1", "--untracked-files=all", "-z"], root)

    changed: List[str] = []
    untracked: List[str] = []
    status_records: List[str] = []
    if status_result.returncode == 0:
        records = [record for record in status_result.stdout.split("\x00") if record]
        for record in records:
            status_records.append(record)
            if len(record) < 4:
                continue
            code = record[:2]
            path_text = record[3:]
            if " -> " in path_text:
                path_text = path_text.split(" -> ", 1)[1]
            path_text = path_text.replace("\\", "/")
            if path_text == ".claude/checkpoints" or path_text.startswith(".claude/checkpoints/"):
                status_records.pop()
                continue
            if code == "??":
                untracked.append(path_text)
            else:
                changed.append(path_text)

    digest = hashlib.sha256("\n".join(sorted(status_records)).encode("utf-8")).hexdigest()
    unique_changed = sorted(dict.fromkeys(changed))
    unique_untracked = sorted(dict.fromkeys(untracked))
    return {
        "available": True,
        "branch": branch_result.stdout.strip() or None,
        "head": head_result.stdout.strip() or None,
        "status_digest": digest,
        "changed_count": len(unique_changed),
        "untracked_count": len(unique_untracked),
        "changed_files": unique_changed[:MAX_GIT_PATHS],
        "untracked_files": unique_untracked[:MAX_GIT_PATHS],
        "paths_truncated": len(unique_changed) > MAX_GIT_PATHS or len(unique_untracked) > MAX_GIT_PATHS,
    }


def parse_package_commands(root: Path) -> Dict[str, str]:
    package_json = root / "package.json"
    if not package_json.is_file():
        return {}
    try:
        data = json.loads(package_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    scripts = data.get("scripts")
    if not isinstance(scripts, dict):
        return {}
    if (root / "pnpm-lock.yaml").exists():
        runner = "pnpm"
    elif (root / "yarn.lock").exists():
        runner = "yarn"
    elif (root / "bun.lock").exists() or (root / "bun.lockb").exists():
        runner = "bun run"
    else:
        runner = "npm run"
    preferred = ("dev", "start", "test", "lint", "build", "check", "typecheck", "format")
    result: Dict[str, str] = {}
    for name in preferred:
        if name in scripts and isinstance(scripts[name], str):
            result[name] = f"{runner} {name}"
    return result


def parse_make_commands(root: Path) -> Dict[str, str]:
    makefile = root / "Makefile"
    if not makefile.is_file():
        return {}
    try:
        text = makefile.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    preferred = {"dev", "start", "test", "lint", "build", "check", "format", "install"}
    result: Dict[str, str] = {}
    for match in re.finditer(r"(?m)^([A-Za-z0-9_.-]+):(?:\s|$)", text):
        target = match.group(1)
        if target in preferred:
            result.setdefault(target, f"make {target}")
    return result


def detect_commands(root: Path) -> Dict[str, str]:
    commands = parse_package_commands(root)
    for key, value in parse_make_commands(root).items():
        commands.setdefault(key, value)
    if (root / "pyproject.toml").is_file() or (root / "pytest.ini").is_file():
        commands.setdefault("test", "python -m pytest")
    if (root / "Cargo.toml").is_file():
        commands.setdefault("test", "cargo test")
        commands.setdefault("build", "cargo build")
    if (root / "go.mod").is_file():
        commands.setdefault("test", "go test ./...")
        commands.setdefault("build", "go build ./...")
    return dict(list(commands.items())[:12])


def iter_project_files(root: Path, *, max_files: int = 5000, max_depth: int = 5) -> Iterable[Path]:
    count = 0
    root_depth = len(root.parts)
    for current_dir, dirnames, filenames in os.walk(root):
        current = Path(current_dir)
        depth = len(current.parts) - root_depth
        dirnames[:] = [
            name
            for name in dirnames
            if name not in IGNORED_DIRS and not (name.startswith(".") and name != ".claude")
        ]
        if depth >= max_depth:
            dirnames[:] = []
        for filename in filenames:
            yield current / filename
            count += 1
            if count >= max_files:
                return


def candidate_hot_paths(root: Path, git: Mapping[str, Any]) -> List[str]:
    scores: Dict[str, int] = {}
    for path_text in list(git.get("changed_files", [])) + list(git.get("untracked_files", [])):
        try:
            path = resolve_safe_path(root, path_text, must_exist=True)
        except CheckpointError:
            continue
        scores[relative_posix(path, root)] = 200

    for relative, score in COMMON_FILES.items():
        path = root / relative
        if path.exists():
            scores[relative] = max(scores.get(relative, 0), score)

    for path in iter_project_files(root):
        try:
            relative = relative_posix(path, root)
        except CheckpointError:
            continue
        name = path.name
        score = 0
        if name in ENTRYPOINT_NAMES:
            score = 75
        elif name.startswith(("next.config.", "vite.config.", "astro.config.", "svelte.config.")):
            score = 72
        elif name in {"schema.prisma", "tailwind.config.js", "tailwind.config.ts"}:
            score = 65
        elif "/routes/" in f"/{relative}/" or "/components/" in f"/{relative}/":
            score = 35
        if score:
            scores[relative] = max(scores.get(relative, 0), score)

    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [path for path, _score in ordered[:40]]


def inspect_repository(root: Path) -> Dict[str, Any]:
    git = git_info(root)
    return {
        "project_root": ".",
        "project_name": root.name,
        "git": git,
        "commands": detect_commands(root),
        "candidate_hot_paths": candidate_hot_paths(root, git),
    }


def file_sha256(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise CheckpointError(f"Cannot stat {path}: {exc}") from exc
    if size > MAX_FILE_BYTES_TO_HASH:
        return f"size:{size}"
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError as exc:
        raise CheckpointError(f"Cannot hash {path}: {exc}") from exc
    return digest.hexdigest()


def walk_strings(value: Any, path: str = "$") -> Iterable[Tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk_strings(item, f"{path}[{index}]")
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from walk_strings(item, f"{path}.{key}")


def scan_secrets(data: Mapping[str, Any]) -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    for location, text in walk_strings(data):
        for kind, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                matched = match.group(1) if kind == "assigned-secret" and match.lastindex else match.group(0)
                if matched in PLACEHOLDER_VALUES or matched.upper() in PLACEHOLDER_VALUES:
                    continue
                findings.append({"type": kind, "location": location})
                break
    return findings


def estimate_tokens(data: Mapping[str, Any]) -> int:
    compact = json_dump(data, compact=True)
    # Conservative dependency-free estimate for mixed code and natural language.
    return max(1, (len(compact.encode("utf-8")) + 3) // 4)


def require_type(value: Any, expected: type, location: str) -> None:
    if not isinstance(value, expected):
        raise CheckpointError(f"{location} must be {expected.__name__}")


def require_nonempty_string(value: Any, location: str, max_chars: int) -> str:
    require_type(value, str, location)
    clean = value.strip()
    if not clean:
        raise CheckpointError(f"{location} must not be empty")
    if len(clean) > max_chars:
        raise CheckpointError(f"{location} exceeds {max_chars} characters")
    return clean


def validate_string_list(value: Any, location: str, *, max_items: int = MAX_LIST_ITEMS) -> List[str]:
    require_type(value, list, location)
    if len(value) > max_items:
        raise CheckpointError(f"{location} has {len(value)} items; maximum is {max_items}")
    cleaned: List[str] = []
    for index, item in enumerate(value):
        cleaned.append(require_nonempty_string(item, f"{location}[{index}]", MAX_ITEM_CHARS))
    if len(cleaned) != len(set(cleaned)):
        raise CheckpointError(f"{location} contains duplicate items")
    return cleaned


def semantic_fingerprint(data: Mapping[str, Any]) -> str:
    selected = {
        "schema_version": data.get("schema_version"),
        "project": data.get("project"),
        "project": data.get("project"),
        "goal": data.get("goal"),
        "state": data.get("state"),
        "active_files": data.get("active_files"),
        "hot_paths": data.get("hot_paths"),
        "decisions": data.get("decisions"),
        "discoveries": data.get("discoveries"),
        "avoid": data.get("avoid"),
        "commands": data.get("commands"),
        "open_issues": data.get("open_issues"),
        "uncertainties": data.get("uncertainties"),
        "restore": data.get("restore"),
    }
    return hashlib.sha256(json_dump(selected, compact=True).encode("utf-8")).hexdigest()


def validate_checkpoint(
    data: Dict[str, Any],
    root: Path,
    *,
    check_paths: bool,
    token_budget_override: Optional[int] = None,
) -> Dict[str, Any]:
    required_top = {
        "schema_version",
        "project",
        "source",
        "goal",
        "state",
        "active_files",
        "hot_paths",
        "decisions",
        "discoveries",
        "avoid",
        "commands",
        "open_issues",
        "uncertainties",
        "restore",
    }
    missing = sorted(required_top - set(data))
    if missing:
        raise CheckpointError(f"Missing required fields: {', '.join(missing)}")
    unknown = sorted(set(data) - (required_top | {"repository", "metrics"}))
    if unknown:
        raise CheckpointError(f"Unknown top-level fields: {', '.join(unknown)}")

    if data.get("schema_version") != SCHEMA_VERSION:
        raise CheckpointError(f"schema_version must be {SCHEMA_VERSION}")

    project = data["project"]
    require_type(project, dict, "project")
    require_nonempty_string(project.get("name"), "project.name", 120)
    working_directory = project.get("working_directory", ".")
    if not isinstance(working_directory, str):
        raise CheckpointError("project.working_directory must be a string")
    resolve_safe_path(root, working_directory, must_exist=check_paths)
    project["working_directory"] = working_directory.replace("\\", "/")

    source = data["source"]
    require_type(source, dict, "source")
    require_nonempty_string(source.get("session_id"), "source.session_id", 160)
    require_nonempty_string(source.get("created_at"), "source.created_at", 80)

    data["goal"] = require_nonempty_string(data["goal"], "goal", MAX_GOAL_CHARS)

    state_data = data["state"]
    require_type(state_data, dict, "state")
    state_required = {"current", "last_completed", "next_action", "done_when"}
    state_missing = sorted(state_required - set(state_data))
    if state_missing:
        raise CheckpointError(f"Missing state fields: {', '.join(state_missing)}")
    for key in state_required:
        state_data[key] = require_nonempty_string(state_data[key], f"state.{key}", MAX_STATE_CHARS)

    active_files = data["active_files"]
    require_type(active_files, list, "active_files")
    if len(active_files) > MAX_ACTIVE_FILES:
        raise CheckpointError(f"active_files has {len(active_files)} items; maximum is {MAX_ACTIVE_FILES}")
    seen_active: set[str] = set()
    for index, item in enumerate(active_files):
        require_type(item, dict, f"active_files[{index}]")
        for key in ("path", "purpose", "state"):
            if key not in item:
                raise CheckpointError(f"active_files[{index}] is missing {key}")
        normalized_path = item["path"].replace("\\", "/") if isinstance(item["path"], str) else item["path"]
        resolved = resolve_safe_path(root, normalized_path, must_exist=check_paths)
        if check_paths and not resolved.is_file():
            raise CheckpointError(f"active_files[{index}].path must reference a file: {normalized_path}")
        normalized_path = relative_posix(resolved, root) if check_paths else normalized_path
        if normalized_path in seen_active:
            raise CheckpointError(f"Duplicate active file: {normalized_path}")
        seen_active.add(normalized_path)
        item["path"] = normalized_path
        item["purpose"] = require_nonempty_string(item["purpose"], f"active_files[{index}].purpose", MAX_ITEM_CHARS)
        item["state"] = require_nonempty_string(item["state"], f"active_files[{index}].state", MAX_ITEM_CHARS)
        symbols = item.get("symbols", [])
        item["symbols"] = validate_string_list(symbols, f"active_files[{index}].symbols", max_items=12)

    hot_paths = data["hot_paths"]
    require_type(hot_paths, dict, "hot_paths")
    if len(hot_paths) > MAX_HOT_PATHS:
        raise CheckpointError(f"hot_paths has {len(hot_paths)} entries; maximum is {MAX_HOT_PATHS}")
    seen_hot: set[str] = set()
    normalized_hot: Dict[str, str] = {}
    for role, path_text in hot_paths.items():
        role_clean = require_nonempty_string(role, "hot_paths key", 80)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", role_clean):
            raise CheckpointError(f"Invalid hot_paths role: {role_clean}")
        normalized = path_text.replace("\\", "/") if isinstance(path_text, str) else path_text
        resolved = resolve_safe_path(root, normalized, must_exist=check_paths)
        normalized = relative_posix(resolved, root) if check_paths else normalized
        if normalized in seen_hot:
            raise CheckpointError(f"hot_paths contains the same path more than once: {normalized}")
        seen_hot.add(normalized)
        normalized_hot[role_clean] = normalized
    data["hot_paths"] = normalized_hot

    for field in ("decisions", "discoveries", "avoid", "open_issues", "uncertainties"):
        data[field] = validate_string_list(data[field], field)

    commands = data["commands"]
    require_type(commands, dict, "commands")
    if len(commands) > 12:
        raise CheckpointError("commands has more than 12 entries")
    normalized_commands: Dict[str, str] = {}
    for role, command in commands.items():
        role_clean = require_nonempty_string(role, "commands key", 60)
        command_clean = require_nonempty_string(command, f"commands.{role_clean}", 300)
        if any(token in command_clean for token in ("\n", "\r", "\x00")):
            raise CheckpointError(f"commands.{role_clean} contains control characters")
        normalized_commands[role_clean] = command_clean
    data["commands"] = normalized_commands

    restore = data["restore"]
    require_type(restore, dict, "restore")
    read_paths = restore.get("read_paths")
    require_type(read_paths, list, "restore.read_paths")
    if len(read_paths) > MAX_READ_PATHS:
        raise CheckpointError(f"restore.read_paths has {len(read_paths)} entries; maximum is {MAX_READ_PATHS}")
    normalized_reads: List[str] = []
    for index, path_text in enumerate(read_paths):
        normalized = path_text.replace("\\", "/") if isinstance(path_text, str) else path_text
        resolved = resolve_safe_path(root, normalized, must_exist=check_paths)
        if check_paths and not resolved.is_file():
            raise CheckpointError(f"restore.read_paths[{index}] must reference a file: {normalized}")
        normalized = relative_posix(resolved, root) if check_paths else normalized
        if normalized not in normalized_reads:
            normalized_reads.append(normalized)
    restore["read_paths"] = normalized_reads
    mode = restore.get("continuation_mode", "continue")
    if mode not in {"continue", "review-first"}:
        raise CheckpointError("restore.continuation_mode must be 'continue' or 'review-first'")
    restore["continuation_mode"] = mode

    findings = scan_secrets(data)
    if findings:
        summary = ", ".join(f"{item['type']} at {item['location']}" for item in findings[:5])
        raise CheckpointError(f"Potential secret detected: {summary}")

    budget = token_budget_override
    if budget is None:
        metrics = data.get("metrics", {})
        budget = metrics.get("token_budget", DEFAULT_TOKEN_BUDGET) if isinstance(metrics, dict) else DEFAULT_TOKEN_BUDGET
    if not isinstance(budget, int) or budget < 400 or budget > HARD_TOKEN_LIMIT:
        raise CheckpointError(f"Token budget must be an integer from 400 to {HARD_TOKEN_LIMIT}")

    estimate = estimate_tokens(data)
    if estimate > HARD_TOKEN_LIMIT:
        raise CheckpointError(f"Checkpoint estimate {estimate} exceeds hard limit {HARD_TOKEN_LIMIT}")
    if estimate > budget:
        raise CheckpointError(f"Checkpoint estimate {estimate} exceeds budget {budget}; remove rediscoverable details")

    return {
        "estimated_tokens": estimate,
        "token_budget": budget,
        "active_files": len(active_files),
        "hot_paths": len(hot_paths),
        "read_paths": len(normalized_reads),
        "secret_findings": 0,
    }


def collect_hash_paths(data: Mapping[str, Any]) -> List[str]:
    paths: List[str] = []
    for item in data.get("active_files", []):
        path_text = item.get("path") if isinstance(item, dict) else None
        if isinstance(path_text, str) and path_text not in paths:
            paths.append(path_text)
    restore = data.get("restore", {})
    if isinstance(restore, dict):
        for path_text in restore.get("read_paths", []):
            if isinstance(path_text, str) and path_text not in paths:
                paths.append(path_text)
    return paths


def hydrate_repository(data: Dict[str, Any], root: Path) -> None:
    git = git_info(root)
    file_hashes: Dict[str, Optional[str]] = {}
    for path_text in collect_hash_paths(data):
        resolved = resolve_safe_path(root, path_text, must_exist=True)
        file_hashes[path_text] = file_sha256(resolved)
    repository = {
        "project_root": ".",
        "git": git,
        "file_hashes": file_hashes,
    }
    fingerprint_source = {
        "git": {
            "branch": git.get("branch"),
            "head": git.get("head"),
            "status_digest": git.get("status_digest"),
        },
        "file_hashes": file_hashes,
        "semantic": semantic_fingerprint(data),
    }
    repository["fingerprint"] = hashlib.sha256(
        json_dump(fingerprint_source, compact=True).encode("utf-8")
    ).hexdigest()
    data["repository"] = repository


def draft_payload(root: Path, session_id: str) -> Dict[str, Any]:
    inspection = inspect_repository(root)
    changed = list(inspection["git"].get("changed_files", [])) + list(
        inspection["git"].get("untracked_files", [])
    )
    active = []
    for path_text in changed[:MAX_ACTIVE_FILES]:
        if (root / path_text).is_file():
            active.append({"path": path_text, "symbols": [], "purpose": "TODO", "state": "TODO"})
    commands = inspection["commands"]
    return {
        "schema_version": SCHEMA_VERSION,
        "project": {"name": inspection["project_name"], "working_directory": "."},
        "source": {"session_id": session_id, "created_at": utc_now()},
        "goal": "TODO",
        "state": {
            "current": "TODO",
            "last_completed": "TODO",
            "next_action": "TODO",
            "done_when": "TODO",
        },
        "active_files": active,
        "hot_paths": {},
        "decisions": [],
        "discoveries": [],
        "avoid": [],
        "commands": commands,
        "open_issues": [],
        "uncertainties": [],
        "restore": {"read_paths": [item["path"] for item in active[:MAX_READ_PATHS]], "continuation_mode": "continue"},
        "repository_probe": inspection,
    }


def clean_draft_for_validation(data: Dict[str, Any]) -> Dict[str, Any]:
    data = json.loads(json.dumps(data))
    data.pop("repository_probe", None)
    data.pop("repository", None)
    data.pop("metrics", None)
    return data


def archive_existing(latest: Path, archive_dir: Path) -> Optional[Path]:
    if not latest.exists():
        return None
    try:
        prior = read_json(latest)
        timestamp = str(prior.get("source", {}).get("created_at", utc_now()))
        fingerprint = str(prior.get("repository", {}).get("fingerprint", "unknown"))[:10]
    except CheckpointError:
        timestamp = utc_now()
        fingerprint = "unreadable"
    safe_timestamp = re.sub(r"[^0-9A-Za-z]+", "-", timestamp).strip("-")
    archive_dir.mkdir(parents=True, exist_ok=True)
    destination = archive_dir / f"{safe_timestamp}-{fingerprint}.json"
    counter = 2
    while destination.exists():
        destination = archive_dir / f"{safe_timestamp}-{fingerprint}-{counter}.json"
        counter += 1
    shutil.copy2(latest, destination)
    return destination


def git_relationship(root: Path, old_head: Optional[str], new_head: Optional[str]) -> str:
    if not old_head or not new_head:
        return "unknown"
    if old_head == new_head:
        return "same"
    result = run_command(["git", "merge-base", "--is-ancestor", old_head, new_head], root)
    if result.returncode == 0:
        return "advanced"
    return "diverged"


def compare_repository(data: Mapping[str, Any], root: Path) -> Dict[str, Any]:
    saved_repo = data.get("repository", {})
    saved_git = saved_repo.get("git", {}) if isinstance(saved_repo, dict) else {}
    current_git = git_info(root)
    issues: List[str] = []
    changed_paths: List[str] = []
    missing_paths: List[str] = []

    relationship = "not-applicable"
    if saved_git.get("available") and current_git.get("available"):
        relationship = git_relationship(root, saved_git.get("head"), current_git.get("head"))
        if saved_git.get("branch") != current_git.get("branch"):
            issues.append(
                f"Git branch changed: {saved_git.get('branch')!r} -> {current_git.get('branch')!r}"
            )
        if relationship == "diverged":
            issues.append("Current Git HEAD diverged from the checkpoint HEAD")
    elif bool(saved_git.get("available")) != bool(current_git.get("available")):
        issues.append("Git availability differs from the checkpoint")

    saved_hashes = saved_repo.get("file_hashes", {}) if isinstance(saved_repo, dict) else {}
    if isinstance(saved_hashes, dict):
        for path_text, old_hash in saved_hashes.items():
            try:
                resolved = resolve_safe_path(root, path_text, must_exist=True)
            except CheckpointError:
                missing_paths.append(path_text)
                continue
            new_hash = file_sha256(resolved)
            if old_hash != new_hash:
                changed_paths.append(path_text)

    if missing_paths:
        issues.append(f"Missing checkpoint paths: {', '.join(missing_paths)}")
    if changed_paths:
        issues.append(f"Checkpoint paths changed: {', '.join(changed_paths)}")

    status_digest_changed = saved_git.get("status_digest") != current_git.get("status_digest")
    if status_digest_changed:
        issues.append("Working tree status differs from the checkpoint")

    blocked = bool(missing_paths) or relationship == "diverged" or (
        saved_git.get("branch") != current_git.get("branch")
        and saved_git.get("branch") is not None
        and current_git.get("branch") is not None
    )
    status = "blocked" if blocked else ("changed" if issues else "clean")
    return {
        "status": status,
        "issues": issues,
        "changed_paths": changed_paths,
        "missing_paths": missing_paths,
        "git_relationship": relationship,
        "current_git": current_git,
    }


def default_checkpoint_path(root: Path) -> Path:
    return root / ".claude" / "checkpoints" / "latest.json"


def resolve_cli_path(root: Path, value: Optional[str], *, default: Path, must_exist: bool) -> Path:
    if value is None:
        path = default
    else:
        raw = Path(value).expanduser()
        path = raw if raw.is_absolute() else root / raw
    path = path.resolve()
    root_resolved = root.resolve()
    if path != root_resolved and root_resolved not in path.parents:
        raise CheckpointError(f"Checkpoint paths must stay inside the project root: {path}")
    if must_exist and not path.exists():
        raise CheckpointError(f"File not found: {path}")
    return path


def cmd_inspect(args: argparse.Namespace) -> int:
    root = find_project_root(Path(args.root or os.getcwd()))
    print_json(inspect_repository(root))
    return 0


def cmd_draft(args: argparse.Namespace) -> int:
    root = find_project_root(Path(args.root or os.getcwd()))
    session_id = sanitize_filename(args.session_id or os.environ.get("CLAUDE_SESSION_ID", "manual"))
    if args.output:
        output = resolve_cli_path(root, args.output, default=root / "unused", must_exist=False)
    else:
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        output = root / ".claude" / "checkpoints" / "drafts" / f"{session_id}-{stamp}.json"
    payload = draft_payload(root, session_id)
    atomic_write(output, json_dump(payload), force=args.force)
    print_json(
        {
            "status": "draft-created",
            "draft": relative_posix(output, root),
            "project_root": str(root),
            "repository_probe": payload["repository_probe"],
            "next": "Replace every TODO, remove repository_probe only if desired, then run finalize.",
        }
    )
    return 0


def cmd_finalize(args: argparse.Namespace) -> int:
    root = find_project_root(Path(args.root or os.getcwd()))
    draft_path = resolve_cli_path(root, args.draft, default=root / "unused", must_exist=True)
    latest = resolve_cli_path(root, args.output, default=default_checkpoint_path(root), must_exist=False)
    if latest.exists() and not args.force:
        raise CheckpointError("latest checkpoint exists; finalize requires --force to archive and replace it")

    draft = read_json(draft_path)
    data = clean_draft_for_validation(draft)
    if "TODO" in json_dump(data, compact=True):
        raise CheckpointError("Draft still contains TODO placeholders")
    validate_checkpoint(data, root, check_paths=True, token_budget_override=args.budget)
    hydrate_repository(data, root)
    data["metrics"] = {
        "token_budget": args.budget,
        "estimated_tokens": 0,
        "created_by": "checkpoint.py",
    }
    metrics = validate_checkpoint(data, root, check_paths=True, token_budget_override=args.budget)
    data["metrics"].update(metrics)
    # Recalculate after metrics are populated.
    data["metrics"]["estimated_tokens"] = estimate_tokens(data)
    metrics = validate_checkpoint(data, root, check_paths=True, token_budget_override=args.budget)
    data["metrics"].update(metrics)

    archived = archive_existing(latest, latest.parent / "archive") if latest.exists() else None
    atomic_write(latest, json_dump(data), force=True)
    print_json(
        {
            "status": "saved",
            "checkpoint": relative_posix(latest, root),
            "archive": relative_posix(archived, root) if archived else None,
            "estimated_tokens": data["metrics"]["estimated_tokens"],
            "token_budget": args.budget,
            "fingerprint": data["repository"]["fingerprint"],
            "next_action": data["state"]["next_action"],
        }
    )
    return 0


def load_and_validate_checkpoint(args: argparse.Namespace) -> Tuple[Path, Path, Dict[str, Any], Dict[str, Any]]:
    root = find_project_root(Path(args.root or os.getcwd()))
    checkpoint_path = resolve_cli_path(
        root,
        getattr(args, "checkpoint", None),
        default=default_checkpoint_path(root),
        must_exist=True,
    )
    data = read_json(checkpoint_path)
    metrics = validate_checkpoint(data, root, check_paths=False)
    return root, checkpoint_path, data, metrics


def cmd_validate(args: argparse.Namespace) -> int:
    root, checkpoint_path, data, metrics = load_and_validate_checkpoint(args)
    if args.check_paths:
        metrics = validate_checkpoint(data, root, check_paths=True)
    comparison = compare_repository(data, root) if args.compare else None
    print_json(
        {
            "status": "valid",
            "checkpoint": relative_posix(checkpoint_path, root),
            "metrics": metrics,
            "comparison": comparison,
        }
    )
    return 0


def compact_git_for_packet(git: Mapping[str, Any]) -> Dict[str, Any]:
    worktree_paths = list(git.get("changed_files", [])) + list(git.get("untracked_files", []))
    return {
        "available": git.get("available"),
        "branch": git.get("branch"),
        "head": git.get("head"),
        "changed_count": git.get("changed_count", len(git.get("changed_files", []))),
        "untracked_count": git.get("untracked_count", len(git.get("untracked_files", []))),
        "worktree_paths": worktree_paths[:12],
        "paths_truncated": git.get("paths_truncated", False) or len(worktree_paths) > 12,
    }


def restore_packet(data: Mapping[str, Any], comparison: Mapping[str, Any], checkpoint_path: Path, root: Path) -> Dict[str, Any]:
    read_paths = list(data.get("restore", {}).get("read_paths", []))
    changed_paths = list(comparison.get("changed_paths", []))
    targeted_reads: List[str] = []
    for path_text in changed_paths + read_paths:
        if path_text not in targeted_reads and len(targeted_reads) < MAX_READ_PATHS:
            targeted_reads.append(path_text)
    return {
        "checkpoint": relative_posix(checkpoint_path, root),
        "status": comparison.get("status"),
        "issues": comparison.get("issues", []),
        "project": data.get("project"),
        "goal": data.get("goal"),
        "state": data.get("state"),
        "active_files": data.get("active_files", []),
        "hot_paths": data.get("hot_paths", {}),
        "decisions": data.get("decisions", []),
        "discoveries": data.get("discoveries", []),
        "avoid": data.get("avoid", []),
        "commands": data.get("commands", {}),
        "open_issues": data.get("open_issues", []),
        "uncertainties": data.get("uncertainties", []),
        "read_paths": targeted_reads,
        "repository": {
            "git_relationship": comparison.get("git_relationship"),
            "current_git": compact_git_for_packet(comparison.get("current_git", {})),
        },
        "directive": (
            "Stop before editing; reconcile the listed repository conflicts."
            if comparison.get("status") == "blocked"
            else "Read only read_paths, reconcile changed files if any, then execute state.next_action immediately."
        ),
    }


def cmd_restore(args: argparse.Namespace) -> int:
    root, checkpoint_path, data, _metrics = load_and_validate_checkpoint(args)
    comparison = compare_repository(data, root)
    print_json(restore_packet(data, comparison, checkpoint_path, root))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    root, checkpoint_path, data, metrics = load_and_validate_checkpoint(args)
    comparison = compare_repository(data, root)
    print_json(
        {
            "status": comparison["status"],
            "checkpoint": relative_posix(checkpoint_path, root),
            "schema": data["schema_version"],
            "metrics": metrics,
            "comparison": comparison,
            "next_action": data["state"]["next_action"],
        }
    )
    return 0


def cmd_estimate(args: argparse.Namespace) -> int:
    path = Path(args.file).expanduser().resolve()
    data = read_json(path)
    print_json({"file": str(path), "estimated_tokens": estimate_tokens(data)})
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create, validate, and restore compact Claude Code checkpoints."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="Inspect repository facts without modifying files")
    inspect_parser.add_argument("--root", help="Project root or a path inside the project")
    inspect_parser.set_defaults(func=cmd_inspect)

    draft_parser = subparsers.add_parser("draft", help="Create a unique semantic draft template")
    draft_parser.add_argument("--root", help="Project root or a path inside the project")
    draft_parser.add_argument("--session-id", help="Claude session ID")
    draft_parser.add_argument("--output", help="Draft output path; defaults under .claude/checkpoints/drafts")
    draft_parser.add_argument("--force", action="store_true", help="Explicitly overwrite the requested draft path")
    draft_parser.set_defaults(func=cmd_draft)

    finalize_parser = subparsers.add_parser("finalize", help="Validate a draft and atomically publish latest.json")
    finalize_parser.add_argument("--draft", required=True, help="Draft JSON path")
    finalize_parser.add_argument("--root", help="Project root or a path inside the project")
    finalize_parser.add_argument("--output", help="Final checkpoint path; defaults to .claude/checkpoints/latest.json")
    finalize_parser.add_argument("--budget", type=int, default=DEFAULT_TOKEN_BUDGET, help="Estimated token budget")
    finalize_parser.add_argument(
        "--force",
        action="store_true",
        help="Archive and replace an existing latest checkpoint",
    )
    finalize_parser.set_defaults(func=cmd_finalize)

    validate_parser = subparsers.add_parser("validate", help="Validate checkpoint schema and optionally repository state")
    validate_parser.add_argument("--checkpoint", help="Checkpoint path; defaults to .claude/checkpoints/latest.json")
    validate_parser.add_argument("--root", help="Project root or a path inside the project")
    validate_parser.add_argument("--check-paths", action="store_true", help="Require every declared path to exist")
    validate_parser.add_argument("--compare", action="store_true", help="Compare checkpoint with current repository")
    validate_parser.set_defaults(func=cmd_validate)

    restore_parser = subparsers.add_parser("restore", help="Emit a compact restore packet and drift status")
    restore_parser.add_argument("--checkpoint", help="Checkpoint path; defaults to .claude/checkpoints/latest.json")
    restore_parser.add_argument("--root", help="Project root or a path inside the project")
    restore_parser.set_defaults(func=cmd_restore)

    verify_parser = subparsers.add_parser("verify", help="Validate and compare a checkpoint without resuming work")
    verify_parser.add_argument("--checkpoint", help="Checkpoint path; defaults to .claude/checkpoints/latest.json")
    verify_parser.add_argument("--root", help="Project root or a path inside the project")
    verify_parser.set_defaults(func=cmd_verify)

    estimate_parser = subparsers.add_parser("estimate", help="Estimate checkpoint tokens without external dependencies")
    estimate_parser.add_argument("file", help="Checkpoint or draft JSON file")
    estimate_parser.set_defaults(func=cmd_estimate)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except CheckpointError as exc:
        print_json({"status": "error", "error": str(exc)})
        return 2
    except KeyboardInterrupt:
        print_json({"status": "error", "error": "Interrupted"})
        return 130
    except Exception as exc:  # Defensive boundary: never emit an opaque traceback by default.
        print_json({"status": "error", "error": f"Unexpected failure: {exc.__class__.__name__}: {exc}"})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
