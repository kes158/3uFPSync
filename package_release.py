#!/usr/bin/env python3
"""Build the two downloadable release archives from one repository checkout."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
COMMON_FILES = (
    "LICENSE",
    "README.md",
    "requirements.txt",
    "run.py",
    "apps/LocalDevVPN_1.3.0.c1f2.ipa",
)
PACKAGES = {
    "3uFPSync-Windows.zip": "install-windows.cmd",
    "3uFPSync-macOS.zip": "install-macos.command",
}


def main() -> None:
    DIST.mkdir(exist_ok=True)
    for archive_name, launcher in PACKAGES.items():
        paths = (*COMMON_FILES, launcher)
        for relative_path in paths:
            if not (ROOT / relative_path).is_file():
                raise FileNotFoundError(relative_path)
        archive_path = DIST / archive_name
        with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
            for relative_path in paths:
                archive.write(ROOT / relative_path, f"3uFPSync/{relative_path}")
        print(f"Built {archive_path}")


if __name__ == "__main__":
    main()
