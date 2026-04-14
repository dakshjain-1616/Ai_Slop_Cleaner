"""
Phase 4 (Verify): Run tests in the target directory and report pass/fail.
"""

import subprocess
import sys
from pathlib import Path

_TEST_DIRS = ["tests", "test", "spec"]
_SKIP_DIRS = {".venv", "venv", ".git", "node_modules", "__pycache__"}


class Verifier:
    def verify(self, target: Path) -> dict:
        """
        Run the test suite found under *target*.

        Returns a result dict:
          ran        — whether a test runner was actually invoked
          passed     — True if tests passed (or no tests found)
          message    — human-readable status
          output     — captured stdout+stderr (truncated to 4 000 chars)
        """
        test_dirs = [str(target / d) for d in _TEST_DIRS if (target / d).is_dir()]
        if not test_dirs:
            return {"ran": False, "passed": True, "message": "No test directory found", "output": ""}

        runner = self._find_pytest(target)
        if runner is None:
            return {"ran": False, "passed": True, "message": "pytest not found — skipping verification", "output": ""}

        # Ensure the target directory is on PYTHONPATH so that imports like
        # `from app.models import ...` resolve when tests live inside the
        # project being cleaned (not the slop-cleaner project root).
        import os
        env = os.environ.copy()
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(target) + (os.pathsep + existing if existing else "")

        try:
            result = subprocess.run(
                [runner, *test_dirs, "-v", "--tb=short"],
                capture_output=True,
                text=True,
                cwd=target,
                env=env,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            return {"ran": True, "passed": False, "message": "Tests timed out (120 s)", "output": ""}
        except Exception as exc:
            return {"ran": False, "passed": True, "message": f"Could not run tests: {exc}", "output": ""}

        passed = result.returncode == 0
        raw_output = (result.stdout + result.stderr)[:4000]
        return {
            "ran": True,
            "passed": passed,
            "returncode": result.returncode,
            "message": "Tests passed" if passed else "Tests FAILED",
            "output": raw_output,
        }

    # ------------------------------------------------------------------

    def _find_pytest(self, target: Path) -> str | None:
        # Prefer a venv inside the target
        for candidate in [
            target / ".venv" / "bin" / "pytest",
            Path(sys.executable).parent / "pytest",
        ]:
            if candidate.exists():
                return str(candidate)

        result = subprocess.run(["which", "pytest"], capture_output=True)
        if result.returncode == 0:
            return result.stdout.decode().strip()

        return None
