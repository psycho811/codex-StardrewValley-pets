"""Build the user's nine original-pixel Leah animations for the native v1 pet."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageDraw
from build_haley_pet import save_preview_gif
from font_utils import load_font

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/leah/leah-original-sheet.png"
BUILD = ROOT / "build/leah"
PACKAGE = ROOT / "dist/leah"
PREVIEWS = ROOT / "dist/leah-pet-previews"
CELL = (192, 208)
POSITION = (48, 8)
STATES = [
    ("idle", "Idle / stand", "正面站立", [0] * 6, [1680, 660, 660, 840, 840, 1920], 0),
    ("running-right", "Move right / walk", "向右行走", [4, 5, 6, 7] * 2, [120] * 7 + [220], 5),
    ("running-left", "Move left / walk", "向左行走", [12, 13, 14, 15] * 2, [120] * 7 + [220], 13),
    ("waving", "Greeting / raised hand", "抬手", [22, 23] * 2, [140] * 3 + [280], 22),
    ("jumping", "Jump / leaning pose", "倾斜坐姿", [24] * 5, [140] * 4 + [280], 24),
    ("failed", "Failure / partial alpha", "半透明姿势", [28, 29] * 4, [140] * 7 + [240], 28),
    ("waiting", "Waiting / stand", "正面站立", [0] * 6, [150] * 5 + [260], 0),
    # Preserve all four original tool poses within the native six-slot animation.
    ("running", "Work / tool swing", "挥动工具", [16, 16, 17, 18, 18, 19], [120] * 5 + [220], 17),
    ("review", "Review / folded arms", "侧身抱臂", [30, 31] * 3, [150] * 5 + [280], 30),
]


def original_frame(sheet, index):
    x, y = (index % 4) * 16, (index // 4) * 32
    return sheet.crop((x, y, x + 16, y + 32))


def cell_for(sheet, index):
    cell = Image.new("RGBA", CELL)
    cell.alpha_composite(original_frame(sheet, index).resize((96, 192), Image.Resampling.NEAREST), POSITION)
    return cell


def main():
    source_metadata = json.loads((ROOT / "assets/leah/leah-original-source.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert digest == source_metadata["sheet_sha256"]
    sheet = Image.open(SOURCE).convert("RGBA")
    assert sheet.size == (64, 384)
    for directory in (BUILD, PACKAGE, PREVIEWS):
        directory.mkdir(parents=True, exist_ok=True)
    contact = Image.new("RGB", (1536, 9 * 236), (239, 237, 231))
    contact_draw = ImageDraw.Draw(contact)
    overview = Image.new("RGB", (3 * 208, 3 * 240), (239, 237, 231))
    overview_draw = ImageDraw.Draw(overview)
    font = load_font(15, preferred=("/System/Library/Fonts/Supplemental/Arial Unicode.ttf",))
    rows = []
    for row, (state, label, effect, indices, durations, sample) in enumerate(STATES):
        directory = BUILD / "frames" / state
        directory.mkdir(parents=True, exist_ok=True)
        cells = []
        contact_draw.text((8, row * 236 + 6), f"{state}: {label} | source {indices}", fill=(30, 30, 30))
        for column, index in enumerate(indices):
            cell = cell_for(sheet, index)
            cell.save(directory / f"{column:02}.png")
            cells.append(cell)
            contact.paste(cell, (column * 192, row * 236 + 28), cell)
        save_preview_gif(cells, durations, PREVIEWS / f"{state}.gif")
        if state == "jumping":
            cells[0].save(PREVIEWS / "leaning.png")
        x, y = (row % 3) * 208, (row // 3) * 240
        overview_draw.text((x + 8, y + 5), state, fill=(30, 30, 30))
        overview_draw.text((x + 8, y + 18), effect, font=font, fill=(70, 70, 70))
        cell = cell_for(sheet, sample)
        overview.paste(cell, (x + 8, y + 32), cell)
        rows.append({"row": row, "native_state": state, "effect": effect,
                     "original_frame_indices": indices, "duration_ms": durations,
                     "preview": f"{state}.gif", "static": len(set(indices)) == 1})
    contact.save(PREVIEWS / "contact-sheet.png")
    overview.save(PREVIEWS / "overview.png")
    subprocess.run([sys.executable, str(ROOT / "vendor/hatch-pet/compose_atlas.py"),
                    "--frames-root", str(BUILD / "frames"),
                    "--output", str(BUILD / "spritesheet.png"),
                    "--webp-output", str(PACKAGE / "spritesheet.webp")], check=True)
    subprocess.run([sys.executable, str(ROOT / "vendor/hatch-pet/validate_atlas.py"),
                    str(PACKAGE / "spritesheet.webp"), "--json-out", str(BUILD / "atlas-validation.json")], check=True)
    atlas = Image.open(PACKAGE / "spritesheet.webp").convert("RGBA")
    assert atlas.size == (1536, 1872)
    for row, (_, _, _, indices, _, _) in enumerate(STATES):
        for column in range(8):
            actual = atlas.crop((column * 192, row * 208, (column + 1) * 192, (row + 1) * 208))
            if column < len(indices):
                expected = cell_for(sheet, indices[column])
                assert actual.tobytes() == expected.tobytes(), (row, column)
            else:
                assert actual.getchannel("A").getbbox() is None, (row, column)
    metadata = {"id": "leah", "displayName": "莉亚",
                "description": "原版像素莉亚：站立、左右行走、抬手、倾斜坐姿、半透明姿势、挥动工具与侧身抱臂。",
                "spriteVersionNumber": 1, "spritesheetPath": "spritesheet.webp"}
    (PACKAGE / "pet.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mapping = {"source": str(SOURCE), "source_sha256": digest, "sprite_version": 1,
               "atlas_size": [1536, 1872], "cell_size": list(CELL),
               "scale": 6, "resampling": "NEAREST", "position": list(POSITION),
               "encoded_rgba_pixels_verified": True, "gif_composited_pixels_and_timing_verified": True,
               "rows": rows, "timing_source": "Native v1 timing, matching this project's Haley build.",
               "notes": ["User-selected mapping: idle and waiting use static source frame 0.",
                         "waving alternates raised-hand poses 22 and 23; jumping holds leaning pose 24 without added jump movement.",
                         "failed alternates original partial-alpha poses 28 and 29, preserving their alpha in lossless WebP.",
                         "running uses all four tool poses 16, 17, 18, 19 in order, repeating poses 16 and 18 to fill six slots.",
                         "review alternates folded-arm poses 30 and 31.",
                         "GIF previews loop on a white background; the package is transparent.",
                         "Trigger behavior and repeat counts are controlled by the native application; in-app playback is unverified."]}
    (BUILD / "mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with ZipFile(ROOT / "dist/leah-pet.zip", "w", ZIP_DEFLATED) as archive:
        for name in ("pet.json", "spritesheet.webp"):
            archive.write(PACKAGE / name, f"leah/{name}")
    with ZipFile(ROOT / "dist/leah-pet.zip") as archive:
        assert archive.testzip() is None
    print(json.dumps({"ok": True, "package": str(PACKAGE), "previews": str(PREVIEWS),
                      "encoded_rgba_pixels_verified": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
