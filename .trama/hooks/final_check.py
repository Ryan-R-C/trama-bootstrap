#!/usr/bin/env python3
"""Hook: final_check - Stop hook.

This hook runs 'make check' at the end of each turn.
If there are failures, it blocks the turn end (exit 2) up to 3 attempts.
On the 4th consecutive failure, it allows exit with a warning.

Input: JSON via stdin with session_id, cwd, etc.
Output: exit code 0 (ok), 2 (block turn end with message in stderr).
"""

import json
import os
import subprocess
import sys
from pathlib import Path


def get_attempts_file(session_id: str) -> Path:
    """Return path to the attempts counter file."""
    tmp_dir = Path(os.getcwd()) / ".trama" / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    # Sanitize session_id for safe filename
    safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in session_id)
    return tmp_dir / f"final_check_{safe_id}.txt"


def read_attempts(session_id: str) -> int:
    """Read the number of consecutive failed attempts."""
    file = get_attempts_file(session_id)
    if not file.exists():
        return 0
    try:
        return int(file.read_text().strip())
    except Exception:  # nosec BLE001
        return 0


def write_attempts(session_id: str, count: int) -> None:
    """Write the attempt count."""
    file = get_attempts_file(session_id)
    file.write_text(str(count))


def has_changes(cwd: str) -> bool:
    """Check if there are changes since the last commit."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return bool(result.stdout.strip())
    except Exception:  # nosec BLE001
        return True  # If cannot check, assume there are changes


def run_make_check(cwd: str) -> tuple[int, str]:
    """Run make check and return (exit_code, output)."""
    try:
        result = subprocess.run(
            ["make", "check"],
            check=False,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=300,
        )
        output = result.stdout
        if result.stderr:
            output += "\n" + result.stderr
        return result.returncode, output
    except subprocess.TimeoutExpired:
        return -1, "Timeout: make check exceeded 5 minutes"
    except Exception as e:  # nosec BLE001
        return -1, f"Error running make check: {e}"


def main():
    # Read JSON from stdin
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        # Invalid JSON, don't block
        sys.exit(0)

    session_id = input_data.get("session_id", "")
    cwd = input_data.get("cwd", os.getcwd())

    if not session_id:
        sys.exit(0)

    # 1. If nothing changed since last commit, exit with 0
    if not has_changes(cwd):
        # Reset attempts counter
        write_attempts(session_id, 0)
        sys.exit(0)

    # 2. Run make check
    exit_code, output = run_make_check(cwd)

    if exit_code == 0:
        # Green - reset counter and exit
        write_attempts(session_id, 0)
        sys.exit(0)

    # 3. Red - increment counter
    attempts = read_attempts(session_id) + 1
    write_attempts(session_id, attempts)

    # Show last 40 lines of failure
    lines = output.strip().split("\n")
    last_lines = lines[-40:] if len(lines) > 40 else lines

    print("❌ Final check: 'make check' failed.", file=sys.stderr)
    print(f"   Attempt {attempts}/3", file=sys.stderr)
    print("   --- Last 40 lines of error ---", file=sys.stderr)
    for line in last_lines:
        print(f"   {line}", file=sys.stderr)
    print("   ------------------------------", file=sys.stderr)

    if attempts >= 3:
        # 4th failure - allow exit but warn
        print("⚠️  Checks still failing after 3 attempts; you need to address this.", file=sys.stderr)
        # Reset so as not to accumulate
        write_attempts(session_id, 0)
        sys.exit(0)

    # Block turn end
    sys.exit(2)


if __name__ == "__main__":
    main()