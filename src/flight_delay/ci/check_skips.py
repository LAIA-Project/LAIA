"""Fail if any JUnit report contains skipped tests."""
import sys
import xml.etree.ElementTree as ET


def main() -> None:
    skipped = 0
    for report in sys.argv[1:]:
        skipped += len(list(ET.parse(report).getroot().iter("skipped")))
    if skipped:
        sys.exit(f"{skipped} mandatory test(s) were skipped")
    print(f"no skipped tests in {len(sys.argv) - 1} report(s)")


if __name__ == "__main__":
    main()
