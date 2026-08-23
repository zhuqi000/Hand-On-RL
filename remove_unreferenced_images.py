#!/usr/bin/env python3
"""Delete image files in *.assets folders that no Markdown note references.

Usage:
    python remove_unreferenced_images.py Hand-On-RL          # preview only
    python remove_unreferenced_images.py Hand-On-RL --apply  # actually delete

No backups are made. Review the preview (or ``git status``) before --apply.
Remote URLs and data URLs are ignored; only existing local image files are
considered references.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import unquote


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}
LINK_RE = re.compile(
    r"!\[[^\]]*\]\((?P<markdown>[^)\n]+)\)|"
    r"<img\b[^>]*?\bsrc=[\"'](?P<html>[^\"']+)[\"'][^>]*?/?>",
    re.IGNORECASE,
)


def resolve_local_image(root: Path, note: Path, reference: str) -> Path | None:
    """Return an existing, in-repository image referenced by one image tag."""
    reference = unquote(reference.strip())
    if reference.startswith(("http://", "https://", "data:", "file:", "#")):
        return None
    reference = reference.split("#", 1)[0].split("?", 1)[0]
    candidate = (note.parent / reference).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None
    if candidate.is_file() and candidate.suffix.lower() in IMAGE_SUFFIXES:
        return candidate
    return None


def referenced_images(root: Path) -> set[Path]:
    referenced: set[Path] = set()
    for note in root.rglob("*.md"):
        text = note.read_text(encoding="utf-8")
        for match in LINK_RE.finditer(text):
            image = resolve_local_image(root, note, match.group("markdown") or match.group("html"))
            if image is not None:
                referenced.add(image)
    return referenced


def is_asset_image(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES and any(part.endswith(".assets") for part in path.parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path("."), help="repository root (default: current directory)")
    parser.add_argument("--apply", action="store_true", help="actually delete unreferenced images")
    parser.add_argument("--all-images", action="store_true", help="also consider images outside *.assets directories")
    args = parser.parse_args()

    root = args.root.resolve()
    if not list(root.rglob("*.md")):
        parser.error(f"no Markdown files found below {root}")

    referenced = referenced_images(root)
    candidates = [
        path.resolve()
        for path in root.rglob("*")
        if path.is_file()
        and path.suffix.lower() in IMAGE_SUFFIXES
        and (args.all_images or is_asset_image(path))
    ]
    orphaned = sorted((path for path in candidates if path not in referenced), key=lambda path: path.relative_to(root).as_posix())

    action = "delete" if args.apply else "would delete"
    for image in orphaned:
        print(f"{action}: {image.relative_to(root)}")

    if args.apply:
        for image in orphaned:
            image.unlink()
    print(f"{action} {len(orphaned)} unreferenced image file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
