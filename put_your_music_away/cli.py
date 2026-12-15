"""Terminal version: analyse, write a preview file, then copy."""
import sys
from pathlib import Path

from . import operations, planner
from .i18n import Translator


def main():
    tr = Translator()

    def ask_folder(key):
        return Path(input(tr(key)).strip().strip('"')).expanduser().resolve()

    def progress(done, total):
        print(f"\r{done}/{total}", end="", flush=True)

    source = ask_folder("ask_source")
    if not source.is_dir():
        sys.exit(tr("no_source"))
    destination = ask_folder("ask_destination")
    if destination == source:
        sys.exit(tr("same_folder"))

    plan, review = planner.make_plan(
        source, destination, tr.language, progress,
        lambda key, **details: print("\n" + tr(key, **details)))
    if not plan:
        sys.exit(tr("nothing_found"))

    preview = Path("preview.txt")
    preview.write_text("\n".join(f"{a}\n   -> {b}" for a, b in plan), encoding="utf-8")
    print("\n" + tr("analysis_done", count=len(plan), review=review))
    print(tr("preview_file", path=preview.resolve()))
    if input(tr("ask_copy")).strip().lower() != tr("yes"):
        sys.exit(tr("cancelled"))
    errors = operations.apply_plan(plan, progress=progress)
    for error in errors:
        print("\n" + error)
    print("\n" + tr("done", errors=len(errors)))
