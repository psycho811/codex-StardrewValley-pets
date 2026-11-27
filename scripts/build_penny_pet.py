"""Build the user's nine original-pixel Penny animations for the native v1 pet."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED
from PIL import Image, ImageDraw
from build_haley_pet import save_preview_gif

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/penny/penny-original-sheet.png"
BUILD = ROOT / "build/penny"
PACKAGE = ROOT / "dist/penny"
PREVIEWS = ROOT / "dist/penny-previews"
CELL = (192, 208)
POSITION = (48, 8)
STATES = [
    ("idle", "Idle / stand", "正面站立", [0] * 6, [1680, 660, 660, 840, 840, 1920], 0),
    ("running-right", "Move right / walk", "向右行走", [4, 5, 6, 7] * 2, [120] * 7 + [220], 5),
    ("running-left", "Move left / walk", "向左行走", [12, 13, 14, 15] * 2, [120] * 7 + [220], 13),
    ("waving", "Greeting / head tilt", "歪头表情", [0, 26, 26, 0], [140] * 3 + [280], 26),
    ("jumping", "Hover / static surprise", "悬停：静态惊讶", [27] * 5, [140] * 4 + [280], 27),
    ("failed", "Failure / head down", "低头", [23] * 8, [140] * 7 + [240], 23),
    ("waiting", "Waiting / stand", "正面站立", [0] * 6, [150] * 5 + [260], 0),
    # Hold each seated pose for three slots to slow the page turn within v1 timing.
    ("running", "Work / seated reading", "坐地慢速翻书", [18, 18, 18, 19, 19, 19], [120] * 5 + [220], 18),
    ("review", "Review / washing dishes", "洗碗", [24, 25] * 3, [150] * 5 + [280], 24),
]


def original_frame(sheet, index):
    x, y = (index % 4) * 16, (index // 4) * 32
    return sheet.crop((x, y, x + 16, y + 32))


def cell_for(sheet, index):
    cell = Image.new("RGBA", CELL)
    cell.alpha_composite(original_frame(sheet, index).resize((96, 192), Image.Resampling.NEAREST), POSITION)
    return cell


def main():
    source_metadata = json.loads((ROOT / "assets/penny/penny-original-source.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert digest == source_metadata["sheet_sha256"]
    sheet = Image.open(SOURCE).convert("RGBA")
    assert sheet.size == (64, 384)
    for directory in (BUILD, PACKAGE, PREVIEWS):
        directory.mkdir(parents=True, exist_ok=True)
    # Keep source extracts and the asset index limited to the current pet mapping.
    assets = SOURCE.parent
    source_frames = assets / "frames"
    source_frames.mkdir(exist_ok=True)
    used_indices = sorted({index for _, _, _, indices, _, _ in STATES for index in indices})
    index_image = Image.new("RGB", (4 * 144, ((len(used_indices) + 3) // 4) * 282), (239, 237, 231))
    index_draw = ImageDraw.Draw(index_image)
    source_records = []
    for tile, index in enumerate(used_indices):
        original = original_frame(sheet, index)
        target = source_frames / f"{index:02}.png"
        original.save(target)
        assert Image.open(target).convert("RGBA").tobytes() == original.tobytes()
        x, y = (tile % 4) * 144, (tile // 4) * 282
        index_draw.text((x + 8, y + 5), f"Frame {index}", fill=(40, 40, 40))
        enlarged = original.resize((128, 256), Image.Resampling.NEAREST)
        index_image.paste(enlarged, (x + 8, y + 22), enlarged)
        sx, sy = (index % 4) * 16, (index // 4) * 32
        source_records.append({"index": index, "box": [sx, sy, sx + 16, sy + 32],
                               "file": f"frames/{index:02}.png", "rgba_pixels_verified": True})
    index_image.save(assets / "penny-used-frame-index.png")
    asset_manifest = {"source": SOURCE.name, "source_sha256": digest,
                      "frame_size": [16, 32], "used_frame_indices": used_indices,
                      "frames": source_records,
                      "previews_directory": "../../dist/penny-previews",
                      "mapping_file": "../../build/penny/mapping.json",
                      "notes": "Only source frames used by the current pet are exported. The complete original sheet is retained unchanged for reproducible builds."}
    (assets / "manifest.json").write_text(json.dumps(asset_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    contact = Image.new("RGB", (1536, 9 * 236), (239, 237, 231))
    contact_draw = ImageDraw.Draw(contact)
    overview = Image.new("RGB", (3 * 208, 3 * 240), (239, 237, 231))
    overview_draw = ImageDraw.Draw(overview)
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
            cells[0].save(PREVIEWS / "hover-surprised.png")
        x, y = (row % 3) * 208, (row // 3) * 240
        overview_draw.text((x + 8, y + 5), state, fill=(30, 30, 30))
        overview_draw.text((x + 8, y + 18), label.split(" / ")[-1], fill=(70, 70, 70))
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
    metadata = {"id": "penny", "displayName": "潘妮",
                "description": "原版像素潘妮：站立、行走、歪头、悬停静态惊讶、低头、慢速翻书与洗碗。",
                "spriteVersionNumber": 1, "spritesheetPath": "spritesheet.webp"}
    (PACKAGE / "pet.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    mapping = {"source": str(SOURCE), "source_sha256": digest, "sprite_version": 1,
               "atlas_size": [1536, 1872], "cell_size": list(CELL),
               "scale": 6, "resampling": "NEAREST", "position": list(POSITION),
               "encoded_rgba_pixels_verified": True, "gif_composited_pixels_and_timing_verified": True,
               "rows": rows, "timing_source": "Native v1 timing, matching this project's Haley build.",
               "notes": ["idle and waiting are static. failed holds source frame 23.",
                         "jumping uses source frame 27 in all five slots for a static hover surprise; the application's default three-cycle fallback still returns to idle after 2520ms.",
                         "running holds seated reading frame 18 for 360ms and frame 19 for 460ms; transition frames 16 and 17 are excluded.",
                         "GIF previews loop on a white background; the package is transparent.",
                         "Trigger behavior and repeat counts are controlled by the native application."]}
    (BUILD / "mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with ZipFile(ROOT / "dist/penny-pet.zip", "w", ZIP_DEFLATED) as archive:
        for name in ("pet.json", "spritesheet.webp"):
            archive.write(PACKAGE / name, f"penny/{name}")
    with ZipFile(ROOT / "dist/penny-pet.zip") as archive:
        assert archive.testzip() is None
    print(json.dumps({"ok": True, "package": str(PACKAGE), "previews": str(PREVIEWS),
                      "encoded_rgba_pixels_verified": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
