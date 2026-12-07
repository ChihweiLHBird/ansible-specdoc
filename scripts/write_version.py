"""Writes ansible_specdoc/version.py from the SPECDOC_VERSION environment variable.

The release workflow sets SPECDOC_VERSION to the release's tag name. The value is
treated as data: it must be a valid PEP 440 version (a leading "v" is allowed and
dropped), and it is written as a quoted Python string, so a tag can never run as a
command or break the generated file. When SPECDOC_VERSION is unset (a local build),
the version is 0.0.0. When it is set but empty, as on a manual workflow run with no
release, the build stops.

Usage: python scripts/write_version.py [output_path]
"""

import json
import os
import sys
from pathlib import Path

from packaging.version import InvalidVersion, Version

DEFAULT_OUTPUT = (
    Path(__file__).resolve().parent.parent / "ansible_specdoc" / "version.py"
)
CONTENT = (
    '"""The version of this ansible-specdoc package."""\n\n__version__ = {}\n'
)


def resolve_version(raw):
    """Returns the normalized version for a SPECDOC_VERSION value"""
    if raw is None:
        return "0.0.0"

    if raw == "":
        raise ValueError(
            "SPECDOC_VERSION is set but empty; set it to the release tag "
            "(for example v1.2.3) or unset it for a local 0.0.0 build"
        )

    try:
        return str(Version(raw))
    except InvalidVersion as exc:
        raise ValueError(
            f"SPECDOC_VERSION is not a valid PEP 440 version: {raw!r}"
        ) from exc


def main(argv):
    """Writes the version file and returns the process exit code"""
    output = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUTPUT

    try:
        version = resolve_version(os.environ.get("SPECDOC_VERSION"))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    output.write_text(CONTENT.format(json.dumps(version)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
