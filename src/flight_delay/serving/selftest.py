"""MOCK serving self-test: loads the sample batch and exits 0."""
import json
import sys


def main() -> None:
    with open(sys.argv[1]) as handle:
        records = json.load(handle)["records"]
    print(f"MOCK selftest: {len(records)} records ok")


if __name__ == "__main__":
    main()
