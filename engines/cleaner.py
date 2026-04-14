"""
Phase 3 (Clean): Atomic patch application with backup/rollback support.

Only HIGH-confidence fixable issues are applied automatically (currently: unused imports).

Smart import handling:
  - `import X`             → whole line removed
  - `from X import A`      → whole line removed
  - `from X import A, B`   → only the unused name(s) are stripped;
                             line kept if any names remain
"""

import re
import shutil
from pathlib import Path


class PatchError(Exception):
    pass


class Cleaner:
    def __init__(self):
        # Maps filepath str -> backup Path so we can rollback or commit
        self._backups: dict[str, Path] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def clean(self, audit_result: dict, dry_run: bool = False) -> dict:
        """
        Apply HIGH-confidence patches to all files in *audit_result*.

        Returns a result dict with 'patches' list and 'modified_files' list.
        Stores backups internally so callers can call .rollback() or .commit().
        """
        patches: list[dict] = []
        self._backups.clear()

        for fr in audit_result.get("files", []):
            filepath = Path(fr["file"])
            high_conf = [
                issue for issue in fr.get("issues", [])
                if issue.get("confidence") == "HIGH" and issue.get("fixable")
            ]
            if not high_conf:
                continue

            if dry_run:
                for issue in high_conf:
                    patches.append({"file": str(filepath), "issue": issue, "dry_run": True})
                continue

            try:
                applied = self._patch_file(filepath, high_conf)
                patches.extend(applied)
            except PatchError as exc:
                raise PatchError(f"Patch failed on {filepath}: {exc}") from exc

        return {
            "patches": patches,
            "modified_files": list(self._backups.keys()),
            "dry_run": dry_run,
        }

    def rollback(self):
        """Restore all modified files from their backups."""
        for fpath_str, backup in list(self._backups.items()):
            _restore(Path(fpath_str), backup)
        self._backups.clear()

    def commit(self):
        """Delete all backup files, keeping the applied changes."""
        for backup in self._backups.values():
            if backup.exists():
                backup.unlink()
        self._backups.clear()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _patch_file(self, filepath: Path, issues: list[dict]) -> list[dict]:
        """Apply all issues to *filepath* atomically. Returns list of patch records."""
        if str(filepath) not in self._backups:
            self._backups[str(filepath)] = _backup(filepath)

        try:
            source = filepath.read_text(encoding="utf-8", errors="replace")
            lines = source.splitlines(keepends=True)

            # Group unused-import issues by line number so we know ALL names
            # being removed from each line before touching it.
            by_line: dict[int, list[dict]] = {}
            for issue in issues:
                if issue["type"] == "unused_import":
                    by_line.setdefault(issue["line"], []).append(issue)

            applied: list[dict] = []

            # Process lines highest-first so removal doesn't shift lower indices
            for line_no in sorted(by_line, reverse=True):
                if line_no < 0 or line_no >= len(lines):
                    continue

                names_to_remove = {iss["name"] for iss in by_line[line_no]}
                original = lines[line_no]
                rewritten = _rewrite_import_line(original, names_to_remove)

                if rewritten is None:
                    # Remove the line entirely
                    lines.pop(line_no)
                    action = "removed_import_line"
                else:
                    # Partial rewrite — some names kept
                    lines[line_no] = rewritten
                    action = "rewrote_import_line"

                for iss in by_line[line_no]:
                    applied.append({
                        "file": str(filepath),
                        "issue": iss,
                        "action": action,
                    })

            content = "".join(lines)

            # Remove empty multi-line import blocks left when every name was
            # stripped from a `from X import (\n    A,\n    B,\n)` statement.
            # After individual name-lines are deleted we can be left with:
            #   from X import (\n)\n  — invalid Python, must be removed.
            content = re.sub(r'from [^\n]+ import \(\n\)', '', content)

            # Collapse 3+ consecutive blank lines to 2 (PEP 8 max).
            # 1 blank line  = \n\n  (2 consecutive newlines)
            # 2 blank lines = \n\n\n (3 consecutive newlines) — PEP 8 max
            # 3+ blank lines = \n{4,} → reduce to \n\n\n
            content = re.sub(r'\n{4,}', '\n\n\n', content)
            # Strip any blank lines left at the very top of the file
            content = content.lstrip('\n')
            filepath.write_text(content, encoding="utf-8")
            return applied

        except Exception as exc:
            backup = self._backups.pop(str(filepath), None)
            if backup:
                _restore(filepath, backup)
            raise PatchError(str(exc)) from exc


# ------------------------------------------------------------------
# Import-line rewriter
# ------------------------------------------------------------------

def _rewrite_import_line(line: str, names_to_remove: set) -> str | None:
    """
    Given an import line and a set of names to remove, return:
      - None          → caller should delete the line entirely
      - str           → rewritten line with only the named names removed

    Handles:
      import os                              → None
      import os as operating_system          → None
      from typing import List                → None
      from typing import List, Optional      → 'from typing import List\\n' (if Optional removed)
      from typing import List, Optional, Any → 'from typing import List, Any\\n'
    """
    stripped = line.rstrip("\n\r")
    indent = len(stripped) - len(stripped.lstrip())
    prefix = " " * indent

    # Simple `import X` or `import X as Y`
    if re.match(r"\s*import\s+", stripped):
        return None  # always remove whole line

    # `from X import ...`
    m = re.match(r"(\s*from\s+\S+\s+import\s+)(.*)", stripped)
    if not m:
        return None  # unrecognised format → remove

    import_prefix = m.group(1)   # e.g. "from typing import "
    names_part = m.group(2)      # e.g. "List, Optional, Dict, Any"

    # Strip surrounding parens if present (multi-line imports collapsed)
    names_part = names_part.strip().strip("()")

    # Parse each item: "Name" or "Name as alias"
    raw_items = [item.strip() for item in names_part.split(",") if item.strip()]
    kept = []
    for item in raw_items:
        # The identifier used in code is the alias if present, else the name
        parts = re.split(r"\s+as\s+", item, maxsplit=1)
        identifier = parts[-1].strip()
        if identifier not in names_to_remove:
            kept.append(item)

    if not kept:
        return None  # remove whole line

    eol = "\n" if line.endswith("\n") else ""
    return import_prefix + ", ".join(kept) + eol


# ------------------------------------------------------------------
# File-level helpers (no state)
# ------------------------------------------------------------------

def _backup(filepath: Path) -> Path:
    backup = filepath.with_suffix(filepath.suffix + ".slop_backup")
    shutil.copy2(filepath, backup)
    return backup


def _restore(filepath: Path, backup: Path):
    shutil.copy2(backup, filepath)
    if backup.exists():
        backup.unlink()
