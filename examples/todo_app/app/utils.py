"""
Utility functions.

Slop in this file:
  - unused imports: os, logging, time, itertools, functools, collections
  - string-annotated import: Todo (forward ref as "Todo" — must not be flagged)
  - high complexity: classify_todo (lots of nested conditions)
  - high complexity: compute_stats (deeply nested loops + conditions)
  - dead function: _old_sort_todos (replaced, never called)
"""

import os
import logging
import time
import itertools
import functools
from collections import OrderedDict
from typing import List, Dict, Any
from app.models import Todo


def classify_todo(todo: "Todo") -> str:
    """
    Classify a todo into a category string.
    Intentionally over-engineered with too many branches.
    """
    if todo.done:
        if todo.priority == "critical":
            return "done-critical"
        elif todo.priority == "high":
            return "done-high"
        elif todo.priority == "medium":
            return "done-medium"
        else:
            return "done-low"
    else:
        if todo.priority == "critical":
            if len(todo.tags) > 3:
                return "urgent-tagged"
            elif len(todo.tags) > 0:
                return "urgent-partial"
            else:
                return "urgent"
        elif todo.priority == "high":
            if len(todo.tags) > 3:
                return "important-tagged"
            elif len(todo.tags) > 0:
                return "important-partial"
            else:
                return "important"
        elif todo.priority == "medium":
            if len(todo.tags) > 0:
                return "normal-tagged"
            else:
                return "normal"
        else:
            if len(todo.tags) > 0:
                return "low-tagged"
            else:
                return "low"


def compute_stats(todos: List["Todo"]) -> Dict[str, Any]:
    """
    Compute detailed statistics. Over-nested, hard to follow.
    """
    stats: Dict[str, Any] = {
        "total": 0,
        "done": 0,
        "pending": 0,
        "by_priority": {},
        "by_owner": {},
    }

    for todo in todos:
        stats["total"] += 1

        if todo.done:
            stats["done"] += 1
        else:
            stats["pending"] += 1

        priority = todo.priority
        if priority not in stats["by_priority"]:
            stats["by_priority"][priority] = {"count": 0, "done": 0, "pending": 0}

        stats["by_priority"][priority]["count"] += 1
        if todo.done:
            stats["by_priority"][priority]["done"] += 1
        else:
            stats["by_priority"][priority]["pending"] += 1

        owner_id = todo.owner.user_id
        if owner_id not in stats["by_owner"]:
            stats["by_owner"][owner_id] = {
                "name": todo.owner.name,
                "count": 0,
                "done": 0,
                "pending": 0,
            }

        stats["by_owner"][owner_id]["count"] += 1
        if todo.done:
            stats["by_owner"][owner_id]["done"] += 1
        else:
            stats["by_owner"][owner_id]["pending"] += 1

    return stats


def format_todo(todo: "Todo") -> str:
    """Format a todo for display. Used in services."""
    status = "✓" if todo.done else "○"
    tags_str = f" [{', '.join(todo.tags)}]" if todo.tags else ""
    return f"{status} [{todo.priority.upper()}] {todo.title}{tags_str}"


# ── Dead code ──────────────────────────────────────────────────────────

def _old_sort_todos(todos: List["Todo"]) -> List["Todo"]:
    """
    Bubble-sort todos by priority. Replaced by sorted() in services.
    Never called anywhere.
    """
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    items = list(todos)
    n = len(items)
    for i in range(n):
        for j in range(0, n - i - 1):
            if order.get(items[j].priority, 99) > order.get(items[j + 1].priority, 99):
                items[j], items[j + 1] = items[j + 1], items[j]
    return items
