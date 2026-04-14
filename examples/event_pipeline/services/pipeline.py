"""
Data transformation pipeline.

Slop:
  - unused imports: socket, ssl, platform, hashlib (genuinely unused)
  - aliased import: `import json as _json` — alias `_json` unused (json.dumps
    is never called here); tests alias-tracking edge case
  - high complexity: run_pipeline (too many branch combinations)
  - dead function: _dry_run_report (never called)
"""

import socket
import ssl
import platform
import hashlib
import json as _json
from typing import Any, Dict, Generator, List, Optional

from core.events import Event, EventBus


class PipelineStage:
    def __init__(self, name: str, fn: Any):
        self.name = name
        self.fn = fn

    def apply(self, data: Any) -> Any:
        return self.fn(data)


class Pipeline:
    def __init__(self, name: str, bus: Optional[EventBus] = None):
        self.name = name
        self._stages: List[PipelineStage] = []
        self._bus = bus

    def add_stage(self, name: str, fn: Any) -> "Pipeline":
        self._stages.append(PipelineStage(name, fn))
        return self

    def run_pipeline(
        self,
        data: Any,
        skip_errors: bool = False,
        emit_events: bool = False,
        tag: Optional[str] = None,
        dry_run: bool = False,
        max_stages: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Execute all stages. Every combination handled with its own branch.
        Intentionally over-branched to hit the complexity threshold.
        """
        stages = self._stages
        if max_stages is not None:
            stages = stages[:max_stages]

        result = data
        applied: List[str] = []

        for stage in stages:
            if dry_run and emit_events and tag is not None:
                if self._bus:
                    self._bus.publish(Event(f"dry:{stage.name}", {"tag": tag}))
                applied.append(f"[dry] {stage.name}")
            elif dry_run and emit_events:
                if self._bus:
                    self._bus.publish(Event(f"dry:{stage.name}"))
                applied.append(f"[dry] {stage.name}")
            elif dry_run and tag is not None:
                applied.append(f"[dry:{tag}] {stage.name}")
            elif dry_run:
                applied.append(f"[dry] {stage.name}")
            elif emit_events and tag is not None and skip_errors:
                try:
                    result = stage.apply(result)
                    if self._bus:
                        self._bus.publish(Event(stage.name, {"tag": tag, "ok": True}))
                    applied.append(stage.name)
                except Exception as exc:
                    if self._bus:
                        self._bus.publish(Event(f"error:{stage.name}", str(exc)))
            elif emit_events and tag is not None:
                result = stage.apply(result)
                if self._bus:
                    self._bus.publish(Event(stage.name, {"tag": tag}))
                applied.append(stage.name)
            elif emit_events and skip_errors:
                try:
                    result = stage.apply(result)
                    applied.append(stage.name)
                except Exception:
                    pass
            elif emit_events:
                result = stage.apply(result)
                if self._bus:
                    self._bus.publish(Event(stage.name))
                applied.append(stage.name)
            elif skip_errors:
                try:
                    result = stage.apply(result)
                    applied.append(stage.name)
                except Exception:
                    pass
            else:
                result = stage.apply(result)
                applied.append(stage.name)

        return {"result": result, "applied": applied}

    def stream(self, items: List[Any]) -> Generator[Any, None, None]:
        for item in items:
            yield self.run_pipeline(item)["result"]


# ── Dead code ──────────────────────────────────────────────────────────

def _dry_run_report(pipeline: Pipeline) -> str:
    """Debug helper. Was used in a test script. Now orphaned."""
    lines = [f"Pipeline: {pipeline.name}"]
    for i, stage in enumerate(pipeline._stages):
        lines.append(f"  [{i}] {stage.name}")
    return "\n".join(lines)
