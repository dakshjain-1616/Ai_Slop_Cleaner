import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.models import User, Todo
from app.utils import classify_todo, format_todo, compute_stats
from services.user_service import UserService
from services.todo_service import TodoService


# ── UserService ────────────────────────────────────────────────────────

def test_register_user_success():
    svc = UserService()
    u = svc.register_user("Alice Smith", "alice@example.com", "pass1A!")
    assert u is not None
    assert u.name == "Alice Smith"
    assert u.email == "alice@example.com"


def test_register_user_bad_email():
    svc = UserService()
    assert svc.register_user("Alice", "not-an-email", "pass1A!") is None


def test_register_user_short_password():
    svc = UserService()
    assert svc.register_user("Alice", "alice@example.com", "abc") is None


def test_register_user_duplicate_email():
    svc = UserService()
    svc.register_user("Alice", "alice@example.com", "pass1A!")
    assert svc.register_user("Alice2", "alice@example.com", "pass2B!") is None


def test_authenticate():
    svc = UserService()
    svc.register_user("Alice", "alice@example.com", "mypassword1")
    u = svc.authenticate("alice@example.com", "mypassword1")
    assert u is not None
    assert u.name == "Alice"


def test_authenticate_wrong_password():
    svc = UserService()
    svc.register_user("Alice", "alice@example.com", "mypassword1")
    assert svc.authenticate("alice@example.com", "wrongpass") is None


def test_deactivate_user():
    svc = UserService()
    u = svc.register_user("Alice", "alice@example.com", "pass1A!")
    assert svc.deactivate_user(u.user_id) is True
    assert svc.get_user(u.user_id).active is False


# ── TodoService ────────────────────────────────────────────────────────

def test_create_todo():
    u = User(1, "Alice", "alice@example.com")
    svc = TodoService()
    t = svc.create_todo("Write tests", u)
    assert t is not None
    assert t.title == "Write tests"


def test_create_todo_empty_title():
    u = User(1, "Alice", "alice@example.com")
    svc = TodoService()
    assert svc.create_todo("", u) is None
    assert svc.create_todo("   ", u) is None


def test_create_todo_inactive_user():
    u = User(1, "Alice", "alice@example.com")
    u.deactivate()
    svc = TodoService()
    assert svc.create_todo("Task", u) is None


def test_complete_todo():
    u = User(1, "Alice", "alice@example.com")
    svc = TodoService()
    t = svc.create_todo("Task", u)
    assert svc.complete_todo(t.todo_id) is True
    assert t.done is True


def test_filter_by_owner():
    u1 = User(1, "Alice", "a@x.com")
    u2 = User(2, "Bob", "b@x.com")
    svc = TodoService()
    svc.create_todo("Alice task", u1)
    svc.create_todo("Bob task", u2)
    results = svc.filter_todos(owner_id=1)
    assert len(results) == 1
    assert results[0].owner.user_id == 1


def test_filter_by_done():
    u = User(1, "Alice", "a@x.com")
    svc = TodoService()
    t1 = svc.create_todo("Task 1", u)
    svc.create_todo("Task 2", u)
    svc.complete_todo(t1.todo_id)
    done = svc.filter_todos(done=True)
    pending = svc.filter_todos(done=False)
    assert len(done) == 1
    assert len(pending) == 1


# ── Utils ──────────────────────────────────────────────────────────────

def test_classify_todo_done():
    u = User(1, "Alice", "a@x.com")
    t = Todo(1, "Task", u)
    t.complete()
    t.set_priority("high")
    assert classify_todo(t) == "done-high"


def test_classify_todo_urgent():
    u = User(1, "Alice", "a@x.com")
    t = Todo(1, "Task", u)
    t.set_priority("critical")
    assert classify_todo(t) == "urgent"


def test_format_todo():
    u = User(1, "Alice", "a@x.com")
    t = Todo(1, "Buy milk", u)
    result = format_todo(t)
    assert "Buy milk" in result
    assert "MEDIUM" in result
    assert "○" in result


def test_compute_stats():
    u = User(1, "Alice", "a@x.com")
    todos = [Todo(i, f"Task {i}", u) for i in range(5)]
    todos[0].complete()
    todos[1].complete()
    stats = compute_stats(todos)
    assert stats["total"] == 5
    assert stats["done"] == 2
    assert stats["pending"] == 3
