"""Build all Codex pets or a selection of pets."""

import argparse
from pathlib import Path
import subprocess
import sys


SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
PETS = ("haley", "penny", "leah", "abigail", "robin")
HALEY_PHOTO = ROOT / "assets/haley/previews/haley-photo-front.gif"


def run_script(name):
    subprocess.run([sys.executable, str(SCRIPTS / name)], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "pets", nargs="*", metavar="PET",
        help=f"One or more pet IDs ({', '.join(PETS)}). Builds all five by default.",
    )
    args = parser.parse_args()
    selected = tuple(dict.fromkeys(args.pets)) or PETS

    unknown = [pet for pet in selected if pet not in PETS]
    if unknown:
        parser.error(f"unknown pet ID(s): {', '.join(unknown)}. Choose from: {', '.join(PETS)}.")

    source_images = [Path("assets") / pet / f"{pet}-original-sheet.png" for pet in selected]
    missing = [path.as_posix() for path in source_images if not (ROOT / path).is_file()]
    if missing:
        parser.error(f"missing source image(s): {', '.join(missing)}. See the build instructions in README.md.")

    for pet in selected:
        print(f"Building {pet} ...", flush=True)
        script = f"build_{pet}_pet.py"
        try:
            if pet == "haley" and not HALEY_PHOTO.is_file():
                run_script("preview_haley_original.py")
            run_script(script)
        except subprocess.CalledProcessError as error:
            print(f"Build failed for {pet} while running {Path(error.cmd[1]).name}.", file=sys.stderr)
            return error.returncode

    print(f"Built {', '.join(selected)}. Pet files and previews are in {ROOT / 'dist'}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
