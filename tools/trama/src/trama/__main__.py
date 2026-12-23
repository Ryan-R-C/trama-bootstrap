"""Entry point for the Trama CLI."""

import sys


def main() -> None:
    """Main entry point for the Trama CLI."""
    if len(sys.argv) < 2:
        print("Trama Bootstrap CLI")
        print("Usage: trama <command> [args]")
        print("\nCommands:")
        print("  init       - Initialize a new Trama project")
        print("  interview  - Conduct initial project interview")
        print("  rules      - Write project rules")
        print("  architecture - Document architecture decisions")
        print("  plan       - Split work into tasks")
        print("  board      - Manage Kanban board")
        print("  approve    - Record human approval")
        sys.exit(0)

    command = sys.argv[1]
    print(f"Executing command: {command}")
    print("Note: Full CLI implementation available in the main Trama project.")
    sys.exit(0)


if __name__ == "__main__":
    main()
