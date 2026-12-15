#!/usr/bin/env python3
"""Hook: formatter - PostToolUse for Edit|Write.

This hook automatically formats files after editing:
- Python: ruff format + ruff check --fix
- TypeScript/JavaScript: prettier --write

It does NOT block - only formats and warns if there's an error.
Input: JSON via stdin with tool_name, tool_input, cwd, session_id.
Output: exit code 0 (always).
"""

import json
import os
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list, cwd: str, file_path: str) -> tuple[int, str, str]:
    """Execute command and return (exit_code, stdout, stderr)."""
    try:
        result = subprocess.run(cmd, check=False,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Timeout executing {' '.join(cmd)}"
    except Exception as e:
        return -1, "", str(e)


def format_python(file_path: str, cwd: str) -> bool:
    """Format Python file with ruff."""
    full_path = Path(cwd) / file_path
    if not full_path.exists():
        return True

    # ruff format
    code, _, err = run_command(["uv", "run", "ruff", "format", str(full_path)], cwd, file_path)
    if code != 0:
        print(f"⚠️  Formatter: ruff format failed in {file_path}: {err}", file=sys.stderr)
        return False

    # ruff check --fix
    code, _, err = run_command(["uv", "run", "ruff", "check", "--fix", str(full_path)], cwd, file_path)
    if code != 0:
        print(f"⚠️  Formatter: ruff check --fix failed in {file_path}: {err}", file=sys.stderr)
        return False

    return True


def format_typescript(file_path: str, cwd: str) -> bool:
    """Format TypeScript/JavaScript file with prettier."""
    full_path = Path(cwd) / file_path
    if not full_path.exists():
        return True

    # Check if prettier is available
    code, _, _ = run_command(["npx", "--version"], cwd, file_path)
    if code != 0:
        # npx not available, try prettier directly
        code, _, _ = run_command(["prettier", "--version"], cwd, file_path)
        if code != 0:
            return True  # prettier not installed, skip

    cmd = ["npx", "prettier", "--write", str(full_path)]
    code, _, err = run_command(cmd, cwd, file_path)
    if code != 0:
        print(f"⚠️  Formatter: prettier failed in {file_path}: {err}", file=sys.stderr)
        return False

    return True


def main():
    # Read JSON from stdin
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError:
        # Invalid JSON, don't block
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})
    cwd = input_data.get("cwd", os.getcwd())

    # Only process Edit and Write
    if tool_name not in ("Edit", "Write"):
        sys.exit(0)

    file_path = tool_input.get("file_path", "")
    if not file_path:
        sys.exit(0)

    # Convert to relative path
    try:
        file_path = str(Path(file_path).relative_to(Path(cwd)))
    except ValueError:
        sys.exit(0)

    # Determine formatter by extension
    ext = Path(file_path).suffix.lower()

    if ext == ".py":
        format_python(file_path, cwd)
    elif ext in (".ts", ".tsx", ".js", ".jsx", ".json", ".css", ".scss", ".html", ".md", ".yaml", ".yml"):
        format_typescript(file_path, cwd)

    # Always exit with 0 (don't block)
    sys.exit(0)


if __name__ == "__main__":
    main()