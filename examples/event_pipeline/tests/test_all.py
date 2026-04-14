"""Tests for test_target2."""

import pytest

from core.events import Event, EventBus
from core.validators import (
    validate,
    is_positive,
    clamp,
    parse_tags,
    format_errors,
)
from services.pipeline import Pipeline


# ── Event tests ────────────────────────────────────────────────────────

def test_event_creation():
    e = Event("click", data={"x": 10})
    assert e.name == "click"
    assert e.data == {"x": 10}


def test_eventbus_subscribe_publish():
    bus = EventBus()
    received = []
    bus.subscribe("test", lambda e: received.append(e.data))
    bus.publish(Event("test", data=42))
    assert received == [42]


def test_eventbus_unsubscribe():
    bus = EventBus()
    received = []
    handler = lambda e: received.append(e)
    bus.subscribe("x", handler)
    bus.unsubscribe("x", handler)
    bus.publish(Event("x"))
    assert received == []


def test_eventbus_clear():
    bus = EventBus()
    bus.subscribe("y", lambda e: None)
    bus.clear("y")
    # no error when publishing to cleared channel
    bus.publish(Event("y"))


# ── Validator tests ────────────────────────────────────────────────────

def test_is_positive_ok():
    is_positive(1)
    is_positive(0.001)


def test_is_positive_zero():
    with pytest.raises(ValueError):
        is_positive(0)


def test_is_positive_wrong_type():
    with pytest.raises(TypeError):
        is_positive("x")


def test_clamp():
    assert clamp(5, 1, 10) == 5
    assert clamp(-3, 0, 10) == 0
    assert clamp(99, 0, 10) == 10


def test_parse_tags():
    assert parse_tags("a, b, c") == ["a", "b", "c"]
    assert parse_tags("  foo  ") == ["foo"]
    assert parse_tags("") == []


def test_format_errors():
    result = format_errors([("email", "invalid"), ("age", "must be positive")])
    assert "email" in result
    assert "age" in result


def test_validate_decorator():
    @validate(is_positive)
    def add_one(x):
        return x + 1

    assert add_one(5) == 6
    with pytest.raises(ValueError):
        add_one(-1)


# ── Pipeline tests ─────────────────────────────────────────────────────

def test_pipeline_basic():
    p = Pipeline("test")
    p.add_stage("double", lambda x: x * 2)
    p.add_stage("inc", lambda x: x + 1)
    result = p.run_pipeline(3)
    assert result["result"] == 7
    assert result["applied"] == ["double", "inc"]


def test_pipeline_dry_run():
    p = Pipeline("dry")
    p.add_stage("noop", lambda x: x)
    result = p.run_pipeline(0, dry_run=True)
    assert result["applied"] == ["[dry] noop"]
    assert result["result"] == 0  # unchanged in dry run


def test_pipeline_skip_errors():
    p = Pipeline("safe")
    p.add_stage("boom", lambda x: 1 / 0)
    p.add_stage("ok", lambda x: x + 1)
    result = p.run_pipeline(10, skip_errors=True)
    assert result["result"] == 11


def test_pipeline_stream():
    p = Pipeline("stream")
    p.add_stage("sq", lambda x: x ** 2)
    assert list(p.stream([1, 2, 3])) == [1, 4, 9]


def test_pipeline_max_stages():
    p = Pipeline("capped")
    p.add_stage("a", lambda x: x + 1)
    p.add_stage("b", lambda x: x + 10)
    result = p.run_pipeline(0, max_stages=1)
    assert result["result"] == 1
    assert len(result["applied"]) == 1


def test_pipeline_with_events():
    bus = EventBus()
    fired = []
    bus.subscribe("step", lambda e: fired.append(e.name))
    p = Pipeline("evented", bus=bus)
    p.add_stage("step", lambda x: x)
    p.run_pipeline(1, emit_events=True)
    assert fired == ["step"]
