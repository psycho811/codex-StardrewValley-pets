"""Build Abigail's nine user-selected native v1 animations from original pixels."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import subprocess
import sys

from PIL import Image, ImageDraw
from build_haley_pet import save_preview_gif
from font_utils import load_font

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/abigail"
SOURCE = ASSETS / "abigail-original-sheet.png"
BUILD = ROOT / "build/abigail"
PACKAGE = ROOT / "dist/abigail"
PREVIEWS = ROOT / "dist/abigail-previews"
CELL = (192, 208)
POSITION = (48, 8)
BACKGROUND = (239, 237, 231, 255)
STATES = [
    ("idle", "正面站立", [0] * 6, [1680, 660, 660, 840, 840, 1920], 0),
    ("running-right", "向右行走", [4, 5, 6, 7] * 2, [120] * 7 + [220], 5),
    ("running-left", "向左行走", [12, 13, 14, 15] * 2, [120] * 7 + [220], 13),
    ("waving", "害羞捂脸", [0, 28, 29, 0], [140] * 3 + [280], 28),
    ("jumping", "悬停：静态惊讶", [32] * 5, [140] * 4 + [280], 32),
    ("failed", "蹲下姿势变化", [24, 25, 26, 27] * 2, [140] * 7 + [240], 24),
    ("waiting", "正面站立", [0] * 6, [150] * 5 + [260], 0),
    ("running", "正面吹笛子", [16, 17, 18, 19, 18, 17], [120] * 5 + [220], 16),
    ("review", "侧面吹笛子", [34, 35] * 3, [150] * 5 + [280], 34),
]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cell_for(sheet, index):
    x, y = index % 4 * 16, index // 4 * 32
    original = sheet.crop((x, y, x + 16, y + 32))
    cell = Image.new("RGBA", CELL)
    cell.alpha_composite(original.resize((96, 192), Image.Resampling.NEAREST), POSITION)
    return cell


def main():
    metadata = json.loads((ASSETS / "abigail-original-source.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert digest == metadata["sheet"]["sha256"]
    sheet = Image.open(SOURCE).convert("RGBA")
    assert sheet.size == (64, 416)
    assert [len(state[2]) for state in STATES] == [6, 8, 8, 4, 5, 8, 6, 6, 6]
    for directory in (BUILD, PACKAGE, PREVIEWS):
        directory.mkdir(parents=True, exist_ok=True)
    font = load_font(17)
    overview = Image.new("RGBA", (648, 780), BACKGROUND)
    overview_draw = ImageDraw.Draw(overview)
    contact = Image.new("RGBA", (1536, 9 * 244), BACKGROUND)
    contact_draw = ImageDraw.Draw(contact)
    rows = []
    for row, (state, effect, indices, durations, sample) in enumerate(STATES):
        assert len(indices) == len(durations)
        assert not {39, 50, 51}.intersection(indices)
        directory = BUILD / "frames" / state
        directory.mkdir(parents=True, exist_ok=True)
        cells = []
        contact_draw.text((8, row * 244 + 5), f"{state} · {effect} · 帧 {indices}", font=font, fill="#35323b")
        for column, index in enumerate(indices):
            cell = cell_for(sheet, index)
            path = directory / f"{column:02}.png"
            cell.save(path)
            assert Image.open(path).convert("RGBA").tobytes() == cell.tobytes()
            cells.append(cell)
            contact.alpha_composite(cell, (column * 192, row * 244 + 32))
        save_preview_gif(cells, durations, PREVIEWS / f"{state}.gif")
        x, y = row % 3 * 216, row // 3 * 260
        overview_draw.text((x + 12, y + 5), state, font=font, fill="#35323b")
        overview_draw.text((x + 12, y + 29), effect, font=font, fill="#625d68")
        overview.alpha_composite(cell_for(sheet, sample), (x + 12, y + 52))
        rows.append({"row": row, "native_state": state, "effect": effect,
                     "original_frame_indices": indices, "duration_ms": durations,
                     "cycle_duration_ms": sum(durations), "preview": f"{state}.gif",
                     "static": len(set(indices)) == 1})
    overview.convert("RGB").save(PREVIEWS / "overview.png")
    contact.convert("RGB").save(PREVIEWS / "contact-sheet.png")
    subprocess.run([sys.executable, str(ROOT / "vendor/hatch-pet/compose_atlas.py"),
                    "--frames-root", str(BUILD / "frames"), "--output", str(BUILD / "spritesheet.png"),
                    "--webp-output", str(PACKAGE / "spritesheet.webp")], check=True)
    subprocess.run([sys.executable, str(ROOT / "vendor/hatch-pet/validate_atlas.py"),
                    str(PACKAGE / "spritesheet.webp"), "--json-out", str(BUILD / "atlas-validation.json")], check=True)
    atlas = Image.open(PACKAGE / "spritesheet.webp").convert("RGBA")
    assert atlas.size == (1536, 1872)
    for row, (_, _, indices, _, _) in enumerate(STATES):
        for column in range(8):
            actual = atlas.crop((column * 192, row * 208, (column + 1) * 192, (row + 1) * 208))
            if column < len(indices):
                assert actual.tobytes() == cell_for(sheet, indices[column]).tobytes(), (row, column)
            else:
                assert actual.getchannel("A").getbbox() is None, (row, column)
    pet = {"id": "abigail", "displayName": "阿比盖尔",
           "description": "原版像素阿比盖尔：站立、行走、害羞捂脸、悬停静态惊讶、蹲下、正面和侧面吹笛。",
           "spriteVersionNumber": 1, "spritesheetPath": "spritesheet.webp"}
    write_json(PACKAGE / "pet.json", pet)
    write_json(BUILD / "mapping.json", {
        "source": str(SOURCE), "source_sha256": digest, "sprite_version": 1,
        "atlas_size": [1536, 1872], "cell_size": list(CELL), "scale": 6,
        "resampling": "NEAREST", "position": list(POSITION),
        "encoded_rgba_pixels_verified": True, "gif_composited_pixels_and_timing_verified": True,
        "rows": rows, "timing_source": "Native v1 timing, matching this project's Haley and Penny builds.",
        "notes": ["All nine effects follow the user's selected mapping.",
                  "idle and waiting hold original frame 0 without added motion.",
                  "jumping holds original surprise frame 32 in all five slots without pose changes or added motion.",
                  "The installed application's default three-cycle fallback still returns to idle after 2520ms; holding until pointer leave is not configurable in the pet package.",
                  "running cycles front flute poses 16,17,18,19,18,17 within six slots.",
                  "review uses the first side flute group 34,35, not the alternate group 48,49.",
                  "GIF previews loop on a white background; the native package retains transparency.",
                  "Actual triggers and repeat counts are controlled by the application and have not been verified in-app."]})
    archive_path = ROOT / "dist/abigail-pet.zip"
    with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
        for name in ("pet.json", "spritesheet.webp"):
            archive.write(PACKAGE / name, f"abigail/{name}")
    with ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        for name in ("pet.json", "spritesheet.webp"):
            assert archive.read(f"abigail/{name}") == (PACKAGE / name).read_bytes()
    print(json.dumps({"ok": True, "package": str(PACKAGE), "previews": str(PREVIEWS),
                      "encoded_rgba_pixels_verified": True, "gif_pixels_and_timing_verified": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
