"""
Parser unit tests — pytest suite.

Covers PythonParser and TypeScriptParser: symbol extraction,
import detection (including aliased and multi-line), and
cyclomatic-complexity scoring.
"""

import pytest
from parsers import PythonParser, TypeScriptParser


# ── Fixtures ───────────────────────────────────────────────────────────

@pytest.fixture
def py():
    return PythonParser()


@pytest.fixture
def ts():
    return TypeScriptParser()


# ══════════════════════════════════════════════════════════════════════
#  PythonParser
# ══════════════════════════════════════════════════════════════════════

class TestPythonSymbols:
    def test_extracts_function(self, py):
        tree = py.parse("def hello(name: str) -> str:\n    return name\n")
        syms = py.get_symbols(tree)
        names = [s["name"] for s in syms]
        assert "hello" in names

    def test_extracts_class(self, py):
        tree = py.parse("class Greeter:\n    pass\n")
        syms = py.get_symbols(tree)
        assert any(s["type"] == "class" and s["name"] == "Greeter" for s in syms)

    def test_symbol_has_line_numbers(self, py):
        tree = py.parse("def foo():\n    pass\n")
        sym = py.get_symbols(tree)[0]
        assert "start_line" in sym
        assert "end_line" in sym
        assert sym["start_line"] >= 0

    def test_method_inside_class(self, py):
        src = "class A:\n    def method(self):\n        pass\n"
        tree = py.parse(src)
        names = [s["name"] for s in py.get_symbols(tree)]
        assert "method" in names


class TestPythonImports:
    def test_simple_import(self, py):
        tree = py.parse("import os\n")
        imps = py.get_imports(tree)
        assert any(i["module"] == "os" for i in imps)

    def test_from_import(self, py):
        tree = py.parse("from typing import List\n")
        imps = py.get_imports(tree)
        assert any(i["name"] == "List" and i["module"] == "typing" for i in imps)

    def test_aliased_import_tracks_alias(self, py):
        tree = py.parse("import json as j\n")
        imps = py.get_imports(tree)
        assert any(i.get("alias") == "j" for i in imps)

    def test_multi_name_from_import(self, py):
        tree = py.parse("from typing import List, Optional, Dict\n")
        imps = py.get_imports(tree)
        names = [i["name"] for i in imps]
        assert "List" in names
        assert "Optional" in names
        assert "Dict" in names

    def test_multiline_import_per_name_line(self, py):
        src = "from typing import (\n    Any,\n    Callable,\n    List,\n)\n"
        tree = py.parse(src)
        imps = py.get_imports(tree)
        # Each name must have a distinct line number (not all on line 0)
        lines = [i["line"] for i in imps]
        assert len(set(lines)) == len(imps), "multi-line import names share a line number"

    def test_dotted_module_import(self, py):
        tree = py.parse("import os.path\n")
        imps = py.get_imports(tree)
        assert len(imps) >= 1


class TestPythonComplexity:
    def test_simple_function_complexity(self, py):
        src = "def add(a, b):\n    return a + b\n"
        tree = py.parse(src)
        scores = py.get_complexity(tree)
        assert scores["add"] == 1

    def test_branchy_function_complexity(self, py):
        src = (
            "def classify(x):\n"
            "    if x > 0:\n"
            "        return 'pos'\n"
            "    elif x < 0:\n"
            "        return 'neg'\n"
            "    else:\n"
            "        return 'zero'\n"
        )
        tree = py.parse(src)
        scores = py.get_complexity(tree)
        assert scores["classify"] >= 3

    def test_loop_adds_complexity(self, py):
        src = "def total(items):\n    s = 0\n    for x in items:\n        s += x\n    return s\n"
        tree = py.parse(src)
        scores = py.get_complexity(tree)
        assert scores["total"] >= 2

    def test_boolean_operators_add_complexity(self, py):
        src = "def check(a, b, c):\n    return a and b or c\n"
        tree = py.parse(src)
        scores = py.get_complexity(tree)
        assert scores["check"] >= 3


# ══════════════════════════════════════════════════════════════════════
#  TypeScriptParser
# ══════════════════════════════════════════════════════════════════════

class TestTypeScriptSymbols:
    def test_extracts_function(self, ts):
        src = "function greet(name: string): string { return name; }\n"
        tree = ts.parse(src)
        names = [s["name"] for s in ts.get_symbols(tree)]
        assert "greet" in names

    def test_extracts_arrow_function(self, ts):
        src = "const double = (x: number): number => x * 2;\n"
        tree = ts.parse(src)
        names = [s["name"] for s in ts.get_symbols(tree)]
        assert "double" in names

    def test_extracts_class(self, ts):
        src = "class Greeter { greet(): string { return 'hi'; } }\n"
        tree = ts.parse(src)
        assert any(s["type"] == "class" and s["name"] == "Greeter"
                   for s in ts.get_symbols(tree))


class TestTypeScriptImports:
    def test_named_import(self, ts):
        src = "import { useState } from 'react';\n"
        tree = ts.parse(src)
        imps = ts.get_imports(tree)
        assert any(i["name"] == "useState" for i in imps)

    def test_default_import(self, ts):
        src = "import axios from 'axios';\n"
        tree = ts.parse(src)
        imps = ts.get_imports(tree)
        assert any(i["name"] == "axios" for i in imps)

    def test_multi_named_import(self, ts):
        src = "import { a, b, c } from './mod';\n"
        tree = ts.parse(src)
        names = [i["name"] for i in ts.get_imports(tree)]
        assert "a" in names and "b" in names and "c" in names


class TestTypeScriptComplexity:
    def test_simple_function(self, ts):
        src = "function id(x: number): number { return x; }\n"
        tree = ts.parse(src)
        scores = ts.get_complexity(tree)
        assert scores.get("id", 0) >= 1

    def test_branchy_function(self, ts):
        src = (
            "function classify(x: number): string {\n"
            "  if (x > 0) { return 'pos'; }\n"
            "  else if (x < 0) { return 'neg'; }\n"
            "  return 'zero';\n"
            "}\n"
        )
        tree = ts.parse(src)
        scores = ts.get_complexity(tree)
        assert scores.get("classify", 0) >= 3
