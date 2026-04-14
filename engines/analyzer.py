"""
Phase 2 (Analyze): Build call graph and identify dead-code candidates.
"""

import re
from pathlib import Path

# Symbols that are entry points and should never be flagged as dead code
_ENTRY_PREFIXES = ("test_", "setup", "teardown")
_ENTRY_EXACT = {"main", "setUp", "tearDown", "run", "app", "handler", "lambda_handler"}
_DUNDER_RE = re.compile(r"^__\w+__$")


class Analyzer:
    def analyze(self, audit_result: dict) -> dict:
        """
        Build a call graph from *audit_result* and identify dead-code candidates.

        Mutates *audit_result* in-place by adding 'call_graph' and 'dead_code' keys,
        and returns it.
        """
        files = audit_result.get("files", [])

        # Collect every defined symbol across all files
        all_symbols: dict[str, dict] = {}
        for fr in files:
            for sym in fr.get("symbols", []):
                all_symbols[sym["name"]] = {**sym, "file": fr["file"]}

        known_names = set(all_symbols)

        # Build call graph: for each file, find which known symbols are referenced
        # as calls (name followed by `(`) anywhere in the source.
        call_graph: dict[str, list[str]] = {}
        called_anywhere: set[str] = set()

        for fr in files:
            filepath = Path(fr["file"])
            try:
                source = filepath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

            lines = source.splitlines()

            for sym in fr.get("symbols", []):
                caller = sym["name"]
                # Scan lines of this function's body for calls to other known symbols
                start = sym.get("start_line", 0)
                end = sym.get("end_line", len(lines))
                body_lines = lines[start : end + 1]

                callees = set()
                for line in body_lines:
                    for name in known_names:
                        if name == caller:
                            continue
                        # Match name( — simple heuristic, good enough for v0.1
                        if re.search(r"\b" + re.escape(name) + r"\s*\(", line):
                            callees.add(name)

                call_graph[caller] = sorted(callees)
                called_anywhere.update(callees)

        # Dead-code candidates: defined but never called anywhere
        dead_code = []
        for name, info in all_symbols.items():
            if name in called_anywhere:
                continue
            if _is_entry_point(name):
                continue
            dead_code.append({
                "name": name,
                "type": info.get("type", "unknown"),
                "file": info.get("file", ""),
                "start_line": info.get("start_line", 0),
                "confidence": "LOW",
                "message": f"'{name}' is defined but never called within the scanned codebase",
            })

        audit_result["call_graph"] = call_graph
        audit_result["dead_code"] = dead_code
        audit_result["analysis_summary"] = {
            "total_symbols": len(all_symbols),
            "called_symbols": len(called_anywhere),
            "dead_code_candidates": len(dead_code),
        }
        return audit_result


def _is_entry_point(name: str) -> bool:
    if _DUNDER_RE.match(name):
        return True
    if name in _ENTRY_EXACT:
        return True
    if any(name.startswith(p) for p in _ENTRY_PREFIXES):
        return True
    return False
