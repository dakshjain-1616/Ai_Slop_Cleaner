"""
Event bus system.

Slop:
  - unused imports: copy, weakref, pprint, struct
  - dead class: EventArchive (never used outside this dead section)
"""

import copy
import weakref
import pprint
import struct
from collections import defaultdict
from typing import Any, Callable, Dict, List


class Event:
    def __init__(self, name: str, data: Any = None):
        self.name = name
        self.data = data

    def __repr__(self) -> str:
        return f"Event({self.name!r}, data={self.data!r})"


class EventBus:
    def __init__(self):
        self._handlers: Dict[str, List[Callable]] = defaultdict(list)

    def subscribe(self, event_name: str, handler: Callable):
        self._handlers[event_name].append(handler)

    def unsubscribe(self, event_name: str, handler: Callable):
        handlers = self._handlers.get(event_name, [])
        if handler in handlers:
            handlers.remove(handler)

    def publish(self, event: Event):
        for handler in self._handlers.get(event.name, []):
            handler(event)

    def clear(self, event_name: str):
        self._handlers.pop(event_name, None)


# ── Dead code ──────────────────────────────────────────────────────────

class EventArchive:
    """Was going to persist events. Never used outside this module."""

    def __init__(self):
        self._log: List[Event] = []

    def record(self, event: Event):
        self._log.append(event)

    def summarise(self):
        print(f"[ARCHIVE] {len(self._log)} events recorded")
