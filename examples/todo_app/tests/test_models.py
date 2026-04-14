import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.models import User, Todo, validate_email, hash_password


def test_user_creation():
    u = User(1, "Alice", "alice@example.com")
    assert u.user_id == 1
    assert u.name == "Alice"
    assert u.active is True


def test_user_deactivate():
    u = User(2, "Bob", "bob@example.com")
    u.deactivate()
    assert u.active is False


def test_user_to_dict():
    u = User(3, "Carol", "carol@example.com")
    d = u.to_dict()
    assert d["name"] == "Carol"
    assert d["email"] == "carol@example.com"


def test_todo_creation():
    u = User(1, "Alice", "alice@example.com")
    t = Todo(1, "Buy milk", u)
    assert t.title == "Buy milk"
    assert t.done is False
    assert t.priority == "medium"


def test_todo_complete():
    u = User(1, "Alice", "alice@example.com")
    t = Todo(1, "Buy milk", u)
    t.complete()
    assert t.done is True


def test_todo_set_priority():
    u = User(1, "Alice", "alice@example.com")
    t = Todo(1, "Task", u)
    t.set_priority("high")
    assert t.priority == "high"
    t.set_priority("invalid")
    assert t.priority == "high"  # unchanged


def test_validate_email_valid():
    assert validate_email("user@example.com") is True
    assert validate_email("a@b.co") is True


def test_validate_email_invalid():
    assert validate_email("notanemail") is False
    assert validate_email("@nodomain") is False


def test_hash_password():
    h = hash_password("secret123")
    assert isinstance(h, str)
    assert len(h) == 64
    assert h == hash_password("secret123")  # deterministic
    assert h != hash_password("other")
