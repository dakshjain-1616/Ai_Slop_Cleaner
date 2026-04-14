"""
Phase 1 (Audit): Scan codebase and collect issues.
"""

from pathlib import Path

from parsers import PythonParser, TypeScriptParser

_SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", ".env", "dist", "build"}
_SUPPORTED = {".py", ".ts", ".tsx"}

# tree-sitter node types that introduce an import scope — identifiers inside
# these subtrees are import declarations, not usages.
_IMPORT_NODE_TYPES = {"import_statement", "import_from_statement"}

# tree-sitter Python uses a "type" node to wrap each type annotation expression,
# whether it is a bare identifier, a generic like List[...], or a forward
# reference string like "Todo".  We scan string children of "type" nodes so
# that PEP 484 forward refs count as identifier usages.
_TYPE_ANNOTATION_NODE = "type"


def _used_name(imp: dict) -> str:
    """Return the identifier that represents the import in source code."""
    return imp.get("alias") or imp.get("name") or imp.get("module", "").split(".")[-1]


def _code_identifiers(tree) -> set:
    """
    Walk the AST and return every identifier that appears in *real code*.

    Import-statement subtrees are skipped entirely so that the name on the
    import line itself is never counted as a usage.  String / comment content
    is automatically excluded because tree-sitter does not create identifier
    nodes inside string literals, and comments are not part of the AST at all.

    String type annotations (PEP 484 forward references) ARE handled: tree-sitter
    wraps every type annotation in a ``type`` node.  When that node's child is a
    ``string`` (e.g. ``"Todo"``), we strip the quotes and add the bare identifier
    to the usage set.  This works for simple annotations (``x: "Todo"``) and
    nested ones (``List["Todo"]`` → inner ``type`` node holds ``"Todo"``).
    """
    ids: set[str] = set()

    def walk(node):
        if node.type in _IMPORT_NODE_TYPES:
            return  # skip import lines — their identifiers are declarations, not usages
        if node.type == "identifier":
            ids.add(node.text.decode("utf-8"))
        # "type" nodes wrap annotation expressions; a string child is a forward ref
        if node.type == _TYPE_ANNOTATION_NODE:
            for child in node.children:
                if child.type == "string":
                    raw = child.text.decode("utf-8").strip("'\"")
                    if raw.isidentifier():
                        ids.add(raw)
        for child in node.children:
            walk(child)

    walk(tree.root_node)
    return ids


class Auditor:
    COMPLEXITY_THRESHOLD = 10

    def __init__(self, complexity_threshold: int = 10):
        self.complexity_threshold = complexity_threshold
        self._py_parser = PythonParser()
        self._ts_parser = TypeScriptParser()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scan(self, target: Path) -> dict:
        """Scan *target* (file or directory) and return a full audit result dict."""
        files = []
        summary = {
            "total_files": 0,
            "total_issues": 0,
            "unused_imports": 0,
            "high_complexity": 0,
            "total_symbols": 0,
        }

        if target.is_file():
            candidates = [target]
        else:
            candidates = sorted(target.rglob("*"))

        for path in candidates:
            if any(part in _SKIP_DIRS for part in path.parts):
                continue
            if path.suffix.lower() not in _SUPPORTED or not path.is_file():
                continue

            result = self._audit_file(path)
            if result is None:
                continue

            files.append(result)
            summary["total_files"] += 1
            summary["total_symbols"] += len(result.get("symbols", []))
            for issue in result.get("issues", []):
                summary["total_issues"] += 1
                if issue["type"] == "unused_import":
                    summary["unused_imports"] += 1
                elif issue["type"] == "high_complexity":
                    summary["high_complexity"] += 1

        return {"target": str(target), "files": files, "summary": summary}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _audit_file(self, filepath: Path) -> dict | None:
        suffix = filepath.suffix.lower()
        try:
            source = filepath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

        try:
            if suffix == ".py":
                parser = self._py_parser
            elif suffix in (".ts", ".tsx"):
                parser = self._ts_parser
            else:
                return None

            tree = parser.parse(source)
            symbols = parser.get_symbols(tree)
            imports = parser.get_imports(tree)
            complexity = parser.get_complexity(tree)
        except Exception as exc:
            return {
                "file": str(filepath),
                "error": str(exc),
                "issues": [],
                "symbols": [],
                "imports": [],
                "complexity": {},
            }

        # AST-based usage detection: collect all identifiers outside import nodes.
        used_ids = _code_identifiers(tree)

        issues = []

        for imp in imports:
            name = _used_name(imp)
            if name and name not in used_ids:
                issues.append({
                    "type": "unused_import",
                    "name": name,
                    "line": imp["line"],
                    "message": f"Import '{name}' appears unused",
                    "confidence": "HIGH",
                    "fixable": True,
                    "import_record": imp,
                })

        for fn_name, score in complexity.items():
            if score > self.complexity_threshold:
                issues.append({
                    "type": "high_complexity",
                    "name": fn_name,
                    "score": score,
                    "message": (
                        f"'{fn_name}' has cyclomatic complexity {score} "
                        f"(threshold: {self.complexity_threshold})"
                    ),
                    "confidence": "MEDIUM",
                    "fixable": False,
                })

        return {
            "file": str(filepath),
            "symbols": symbols,
            "imports": imports,
            "complexity": complexity,
            "issues": issues,
        }
