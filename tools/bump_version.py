# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Bump the MAD-NG release and the pymadng version everywhere.

uv run tools/bump_version.py MADNG_VERSION PACKAGE_VERSION [CHANGELOG_ENTRY]
"""

import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
EXAMPLE_LOG = ROOT / "tests" / "inputs" / "example.log"
INIT = ROOT / "src" / "pymadng" / "__init__.py"
CHANGELOG = ROOT / "CHANGELOG.md"
CITATION = ROOT / "CITATION.cff"
SEMVER = re.compile(r"\d+\.\d+\.\d+")
URL = re.compile(r"releases/madng/\d+\.\d+/mad-(linux|macos)-\d+\.\d+\.\d+")


def sub(path: Path, pattern: str, repl, count: int = 0) -> int:
    text = path.read_text()
    new, n = re.subn(pattern, repl, text, count=count)
    if n == 0:
        raise SystemExit(f"No match for {pattern!r} in {path}")
    path.write_text(new)
    return n


def current_madng_version() -> str:
    match = re.search(
        r"mad-linux-(\d+\.\d+\.\d+)", (ROOT / ".github/workflows/test-pymadng.yml").read_text()
    )
    if not match:
        raise SystemExit("Cannot find the current MAD-NG version in test-pymadng.yml")
    return match.group(1)


def main(madng: str, package: str, entry: str) -> None:
    for version in (madng, package):
        if not SEMVER.fullmatch(version):
            raise SystemExit(f"{version!r} is not x.y.z")
    major_minor = madng.rsplit(".", 1)[0]
    old = current_madng_version()

    for workflow in WORKFLOWS:
        if URL.search(workflow.read_text()):
            sub(workflow, URL.pattern, lambda m: f"releases/madng/{major_minor}/mad-{m[1]}-{madng}")

    # Log lines carry the payload length in bytes.
    sub(
        EXAMPLE_LOG,
        r"\[\d+\.\d+\.\d+\] \d+ bytes",
        f"[{madng}] {len(madng)} bytes",
    )
    sub(INIT, r'__version__ = "\d+\.\d+\.\d+"', f'__version__ = "{package}"')
    sub(CITATION, r"(?m)^version: .*$", f"version: {package}", count=1)
    sub(CITATION, r"(?m)^date-released: .*$", f"date-released: {date.today().isoformat()}", count=1)

    entry = entry or f"Update to MAD-NG {madng}"
    header = f"{package} ({date.today():%Y/%m/%d}) \\\n{entry}\n\n"
    CHANGELOG.write_text(header + CHANGELOG.read_text())
    print(f"MAD-NG {old} -> {madng}, pymadng -> {package}")


if __name__ == "__main__":
    if not 3 <= len(sys.argv) <= 4:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) == 4 else "")
