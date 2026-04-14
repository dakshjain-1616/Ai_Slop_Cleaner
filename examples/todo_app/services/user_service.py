"""
User management service.

Slop:
  - unused imports: os, sys, copy, threading, weakref, gc
  - high complexity: register_user (too many validation branches)
  - dead functions: _send_welcome_email, _log_registration (stubs never wired up)
"""

import os
import sys
import copy
import threading
import weakref
import gc
from typing import List, Optional, Dict

from app.models import User, validate_email, hash_password


class UserService:
    def __init__(self):
        self._users: Dict[int, User] = {}
        self._next_id = 1
        self._password_store: Dict[int, str] = {}

    def register_user(self, name: str, email: str, password: str) -> Optional[User]:
        """
        Register a new user with full validation.
        Over-branched — every validation step is a separate if/elif chain.
        """
        # Name validation
        if not name:
            return None
        elif len(name) < 2:
            return None
        elif len(name) > 100:
            return None
        elif not name.replace(" ", "").isalpha():
            return None

        # Email validation
        if not email:
            return None
        elif not validate_email(email):
            return None
        elif any(u.email == email for u in self._users.values()):
            return None  # duplicate

        # Password validation
        if not password:
            return None
        elif len(password) < 6:
            return None
        elif len(password) > 128:
            return None
        elif password.isdigit():
            return None  # all numbers not allowed
        elif password.isalpha():
            return None  # all letters not allowed

        user = User(self._next_id, name.strip(), email.lower())
        self._users[self._next_id] = user
        self._password_store[self._next_id] = hash_password(password)
        self._next_id += 1
        return user

    def get_user(self, user_id: int) -> Optional[User]:
        return self._users.get(user_id)

    def get_all_users(self) -> List[User]:
        return [u for u in self._users.values() if u.active]

    def deactivate_user(self, user_id: int) -> bool:
        user = self._users.get(user_id)
        if user:
            user.deactivate()
            return True
        return False

    def authenticate(self, email: str, password: str) -> Optional[User]:
        hashed = hash_password(password)
        for user in self._users.values():
            if user.email == email and self._password_store.get(user.user_id) == hashed:
                return user
        return None

    # ── Dead stubs — never called ──────────────────────────────────────

    def _send_welcome_email(self, user: User):
        """Planned email integration. Never connected to an email provider."""
        subject = f"Welcome, {user.name}!"
        body = f"Hi {user.name}, your account is ready."
        print(f"[EMAIL STUB] To: {user.email} | Subject: {subject}")

    def _log_registration(self, user: User):
        """Was going to log to a file. Logging was moved to middleware, this remains."""
        log_line = f"REGISTERED user_id={user.user_id} email={user.email}"
        print(f"[LOG STUB] {log_line}")
