"""
Validation decorators and helpers.

Tricky patterns to test the tool:
  - `wraps` used as a @decorator — must NOT be flagged
  - `isinstance(x, (int, float))` — int/float are builtins, not imports
  - `re` used only inside a dead function — cascading dead-import (kept but
    ideally should be flagged in a future enhancement)
  - multi-line parenthesised import — tests the cleaner's line-rewriter

Slop:
  - unused imports: abc, inspect, textwrap (genuinely unused)
  - re: used only in dead code (not flagged yet — known limitation)
"""

import re
import abc
import inspect
import textwrap
from functools import wraps
from typing import (
    Any,
    Callable,
    List,
    Optional,
    Tuple,
)


def validate(*rules: Callable) -> Callable:
    """Decorator factory: wraps a function and runs validation rules first."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)            # wraps used as decorator — must stay
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for rule in rules:
                rule(*args, **kwargs)
            return func(*args, **kwargs)
        return wrapper
    return decorator


def is_positive(value: Any):
    """Rule: value must be a positive number."""
    if not isinstance(value, (int, float)):
        raise TypeError(f"Expected number, got {type(value).__name__}")
    if value <= 0:
        raise ValueError(f"Must be positive, got {value!r}")


def clamp(value: float, lo: float, hi: float) -> float:
    """Clamp value to [lo, hi]."""
    return max(lo, min(hi, value))


def parse_tags(raw: str) -> List[str]:
    """Split a comma-separated tag string, strip whitespace."""
    return [t.strip() for t in raw.split(",") if t.strip()]


def format_errors(errors: List[Tuple[str, str]]) -> str:
    """Format a list of (field, message) pairs into a human-readable string."""
    lines = [f"  {field}: {msg}" for field, msg in errors]
    return "Validation errors:\n" + "\n".join(lines)


# ── Dead code ──────────────────────────────────────────────────────────

def _validate_slug(slug: str) -> Optional[str]:
    """Old slug validator. Replaced by a library call. Never called."""
    if not re.match(r'^[a-z0-9-]+$', slug):
        return f"Invalid slug: {slug!r}"
    return None
