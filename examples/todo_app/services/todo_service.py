"""
Todo management service.

Slop:
  - unused imports: os, random, time, decimal, fractions, statistics
  - high complexity: filter_todos (handles every combination manually)
  - dead function: _archive_todo, _export_csv (never wired up)
"""

import os
import random
import time
import decimal
import fractions
import statistics
from typing import List, Optional, Dict

from app.models import Todo, User
from app.utils import format_todo
from app.config import config


class TodoService:
    def __init__(self):
        self._todos: Dict[int, Todo] = {}
        self._next_id = 1

    def create_todo(self, title: str, owner: User, priority: str = "medium") -> Optional[Todo]:
        if not title or not title.strip():
            return None
        if not owner.active:
            return None
        if priority not in Todo.PRIORITIES:
            priority = "medium"

        user_todos = [t for t in self._todos.values() if t.owner.user_id == owner.user_id]
        if len(user_todos) >= config.get("max_todos", 100):
            return None

        todo = Todo(self._next_id, title.strip(), owner)
        todo.set_priority(priority)
        self._todos[self._next_id] = todo
        self._next_id += 1
        return todo

    def complete_todo(self, todo_id: int) -> bool:
        todo = self._todos.get(todo_id)
        if todo and not todo.done:
            todo.complete()
            return True
        return False

    def get_todo(self, todo_id: int) -> Optional[Todo]:
        return self._todos.get(todo_id)

    def filter_todos(
        self,
        owner_id: Optional[int] = None,
        priority: Optional[str] = None,
        done: Optional[bool] = None,
        tag: Optional[str] = None,
    ) -> List[Todo]:
        """
        Filter todos by multiple criteria.
        Every combination handled with separate if/elif — extremely branchy.
        """
        results = []
        for todo in self._todos.values():
            if owner_id is not None and priority is not None and done is not None and tag is not None:
                if (todo.owner.user_id == owner_id and todo.priority == priority
                        and todo.done == done and tag in todo.tags):
                    results.append(todo)
            elif owner_id is not None and priority is not None and done is not None:
                if todo.owner.user_id == owner_id and todo.priority == priority and todo.done == done:
                    results.append(todo)
            elif owner_id is not None and priority is not None and tag is not None:
                if todo.owner.user_id == owner_id and todo.priority == priority and tag in todo.tags:
                    results.append(todo)
            elif owner_id is not None and done is not None and tag is not None:
                if todo.owner.user_id == owner_id and todo.done == done and tag in todo.tags:
                    results.append(todo)
            elif priority is not None and done is not None and tag is not None:
                if todo.priority == priority and todo.done == done and tag in todo.tags:
                    results.append(todo)
            elif owner_id is not None and priority is not None:
                if todo.owner.user_id == owner_id and todo.priority == priority:
                    results.append(todo)
            elif owner_id is not None and done is not None:
                if todo.owner.user_id == owner_id and todo.done == done:
                    results.append(todo)
            elif owner_id is not None and tag is not None:
                if todo.owner.user_id == owner_id and tag in todo.tags:
                    results.append(todo)
            elif priority is not None and done is not None:
                if todo.priority == priority and todo.done == done:
                    results.append(todo)
            elif owner_id is not None:
                if todo.owner.user_id == owner_id:
                    results.append(todo)
            elif priority is not None:
                if todo.priority == priority:
                    results.append(todo)
            elif done is not None:
                if todo.done == done:
                    results.append(todo)
            elif tag is not None:
                if tag in todo.tags:
                    results.append(todo)
            else:
                results.append(todo)
        return results

    def get_formatted(self, todo_id: int) -> Optional[str]:
        todo = self._todos.get(todo_id)
        return format_todo(todo) if todo else None

    # ── Dead code ──────────────────────────────────────────────────────

    def _archive_todo(self, todo_id: int):
        """Planned archive feature. Folder/DB never set up. Dead."""
        todo = self._todos.pop(todo_id, None)
        if todo:
            print(f"[ARCHIVE STUB] Archived: {todo.title}")

    def _export_csv(self, todos: List[Todo]) -> str:
        """Was going to export to CSV. Replaced by JSON. Never called."""
        lines = ["id,title,priority,done,owner"]
        for t in todos:
            lines.append(f"{t.todo_id},{t.title},{t.priority},{t.done},{t.owner.name}")
        return "\n".join(lines)
