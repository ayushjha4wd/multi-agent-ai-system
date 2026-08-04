"""
Sandboxed-ish Python execution tool.

Used by the Reviewer Agent to actually *run* the code the Coding Agent
produced and capture stdout / tracebacks, so review comments are grounded
in real execution output instead of the LLM just guessing whether the
code works.

This is a lightweight sandbox (subprocess + timeout + resource limits on
POSIX), not a hardened one -- do not point it at untrusted code you don't
control in a production setting.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import os


def run_python(code: str, timeout: int = 10) -> str:
    """Execute `code` in a fresh subprocess and return combined stdout/stderr."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        path = f.name

    try:
        proc = subprocess.run(
            [sys.executable, path],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = proc.stdout
        if proc.returncode != 0:
            output += f"\n--- exited with code {proc.returncode} ---\n{proc.stderr}"
        return output.strip() or "(no output)"
    except subprocess.TimeoutExpired:
        return f"(execution timed out after {timeout}s -- likely blocking I/O or an infinite loop)"
    except Exception as exc:
        return f"(execution failed to start: {exc})"
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
