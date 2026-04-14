"""
Todo and User models.

NOTE: This file has intentional slop:
  - unused imports: os, sys, re, datetime, json, uuid
  - dead function: validate_email_old (replaced but never removed)
  - dead function: _legacy_serialize (never called anywhere)
"""

import os
import sys
import re
import json
import datetime
import uuid
import hashlib
from typing import List, Any


class User:
    def __init__(self, user_id: int, name: str, email: str):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.active = True

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "active": self.active,
        }

    def deactivate(self):
        self.active = False

    def validate(self) -> bool:
        return validate_email(self.email) and bool(self.name.strip())


class Todo:
    PRIORITIES = ["low", "medium", "high", "critical"]

    def __init__(self, todo_id: int, title: str, owner: User):
        self.todo_id = todo_id
        self.title = title
        self.owner = owner
        self.done = False
        self.priority = "medium"
        self.tags: List[str] = []

    def complete(self):
        self.done = True

    def set_priority(self, level: str):
        if level in self.PRIORITIES:
            self.priority = level

    def to_dict(self) -> dict:
        return {
            "todo_id": self.todo_id,
            "title": self.title,
            "owner": self.owner.to_dict(),
            "done": self.done,
            "priority": self.priority,
            "tags": self.tags,
        }


# ── Active helpers ─────────────────────────────────────────────────────

def validate_email(email: str) -> bool:
    """Basic email validation — currently in use."""
    return "@" in email and "." in email.split("@")[-1]


def hash_password(password: str) -> str:
    """Hash a password with sha256. Used by UserService."""
    return hashlib.sha256(password.encode()).hexdigest()


# ── Dead code below — never called, never imported elsewhere ──────────

def validate_email_old(email: str) -> bool:
    """Old regex-based validator. Replaced by validate_email but never deleted."""
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return bool(re.match(pattern, email))


def _legacy_serialize(obj: Any) -> str:
    """Leftover from v0 serialisation. Nothing calls this anymore."""
    if isinstance(obj, User):
        return json.dumps(obj.to_dict())
    if isinstance(obj, Todo):
        return json.dumps(obj.to_dict())
    return str(obj)


def _debug_dump_all(users: List[User], todos: List[Todo]):
    """Dev helper — was used in a debug script, now orphaned."""
    for u in users:
        print(f"[DEBUG] user={u.to_dict()}")
    for t in todos:
        print(f"[DEBUG] todo={t.to_dict()}")
