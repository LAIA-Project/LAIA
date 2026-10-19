"""Validate versioned configuration files (MOCK: only checks the directory exists)."""
import sys
from pathlib import Path


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "configs")
    if not path.is_dir():
        sys.exit(f"config directory not found: {path}")
    print(f"MOCK config_check: {len(list(path.glob('*.yaml')))} config files in {path}")


if __name__ == "__main__":
    main()
