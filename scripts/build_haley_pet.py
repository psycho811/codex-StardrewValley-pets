"""Package the user's approved original Haley frames as a native Codex v1 pet.

No art generation, palette changes, filtering, or mirrored replacement frames.
Official compose_atlas.py handles only already-sized transparent cells.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from PIL import Image, ImageDraw, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/haley/haley-original-sheet.png"
PHOTO_REFERENCE = ROOT / "assets/haley/previews/haley-photo-front.gif"
BUILD = ROOT / "build/haley"
PACKAGE = ROOT / "dist/haley"
PREVIEWS = ROOT / "dist/haley-previews"
CELL = (192, 208)
PREVIEW_WHITE = (255, 255, 255, 255)
SCALE = 6
POSITION = (48, 8)
# Native app row names are animation slots, with user-chosen meanings below.
STATES = [
    ("idle", "Idle / stand", [0] * 6, [1680, 660, 660, 840, 840, 1920]),
    ("running-right", "Move right / walk", [4, 5, 6, 7] * 2, [120] * 7 + [220]),
    ("running-left", "Move left / walk", [12, 13, 14, 15] * 2, [120] * 7 + [220]),
    ("waving", "Greeting / smile", [16, 17, 18, 19], [140] * 3 + [280]),
    ("jumping", "Hover / smile", [16, 17, 18, 19, 18], [140] * 4 + [280]),
    ("failed", "Failure / head down", [22] * 8, [140] * 7 + [240]),
    ("waiting", "Waiting / stand", [0] * 6, [150] * 5 + [260]),
    # User's revised sequence: stand -> hold camera -> raise camera.
    # Two slots per pose hold the final raised camera for 340 ms.
    # Native timing stays fixed at 820 ms and native repeat count is unchanged.
    ("running", "Work / stand, hold camera, raise camera", [0, 0, 30, 30, 31, 31], [120] * 5 + [220]),
    ("review", "Task complete / flower dance", [40, 41, 43, 44, 45, 47], [150] * 5 + [280]),
]


def save_exact_gif(frames, durations, path):
    colors = sorted({p[:3] for f in frames for p in f.get_flattened_data() if p[3]})
    assert len(colors) <= 255
    lookup = {rgb: i + 1 for i, rgb in enumerate(colors)}
    palette = [0, 0, 0] + [c for rgb in colors for c in rgb]
    palette += [0] * (768 - len(palette))
    indexed = []
    for frame in frames:
        f = Image.new("P", frame.size)
        f.putpalette(palette)
        f.putdata([lookup[p[:3]] if p[3] else 0 for p in frame.get_flattened_data()])
        f.info["transparency"] = 0
        indexed.append(f)
    indexed[0].save(path, save_all=True, append_images=indexed[1:],
                    duration=durations, loop=0, disposal=2, optimize=False, transparency=0)
    # GIF merges identical frames; compare complete time spans, including repeats.
    expected = []
    for f, duration in zip(frames, durations):
        expected.extend([f.tobytes()] * (duration // 10))
    actual = []
    with Image.open(path) as gif:
        assert gif.info["loop"] == 0
        for f in ImageSequence.Iterator(gif):
            actual.extend([f.convert("RGBA").tobytes()] * (f.info["duration"] // 10))
    assert actual == expected, f"GIF pixel or timing mismatch: {path}"


def save_preview_gif(frames, durations, path):
    """Composite transparent sprite cells onto white for a standalone preview."""
    opaque_frames = [
        Image.alpha_composite(Image.new("RGBA", frame.size, PREVIEW_WHITE), frame)
        for frame in frames
    ]
    save_exact_gif(opaque_frames, durations, path)


def main():
    sheet = Image.open(SOURCE).convert("RGBA")
    assert sheet.size == (64, 384)
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == "4385468a80c0a1b9b76a860fab1afbd2a0f7a6300ff9101d66c435a846cb258d"
    # Match the actual user-selected GIF to the original atlas before packing.
    with Image.open(PHOTO_REFERENCE) as reference:
        reference_frames = [f.convert("RGBA") for f in ImageSequence.Iterator(reference)]
    assert len(reference_frames) == 4
    for actual, index in zip(reference_frames, [30, 31, 30, 0]):
        left, top = (index % 4) * 16, (index // 4) * 32
        expected = sheet.crop((left, top, left + 16, top + 32)).resize(actual.size, Image.Resampling.NEAREST)
        assert all(a[3] == e[3] and (not e[3] or a[:3] == e[:3])
                   for a, e in zip(actual.get_flattened_data(), expected.get_flattened_data()))
    for path in (BUILD, PACKAGE, PREVIEWS):
        path.mkdir(parents=True, exist_ok=True)
    rows = []
    contact = Image.new("RGB", (8 * CELL[0], 9 * (CELL[1] + 28)), (238, 238, 238))
    draw = ImageDraw.Draw(contact)
    for row, (state, label, indices, durations) in enumerate(STATES):
        directory = BUILD / "frames" / state
        directory.mkdir(parents=True, exist_ok=True)
        frames = []
        draw.text((8, row * 236 + 6), f"{row}: {label} | source {indices}", fill=(20, 20, 20))
        for column, index in enumerate(indices):
            left, top = (index % 4) * 16, (index // 4) * 32
            original = sheet.crop((left, top, left + 16, top + 32))
            enlarged = original.resize((96, 192), Image.Resampling.NEAREST)
            cell = Image.new("RGBA", CELL, (0, 0, 0, 0))
            cell.alpha_composite(enlarged, POSITION)
            cell.save(directory / f"{column:02}.png")
            frames.append(cell)
            contact.paste(cell, (column * CELL[0], row * 236 + 28), cell)
        save_preview_gif(frames, durations, PREVIEWS / f"{state}.gif")
        rows.append({"row": row, "native_state": state, "meaning": label,
                     "original_frame_indices": indices, "duration_ms": durations})
    contact.save(PREVIEWS / "contact-sheet.png")
    # Prepared separately: the native app has no vertical drag animation slot.
    front_walk = []
    for index in [0, 1, 2, 3]:
        left, top = (index % 4) * 16, (index // 4) * 32
        original = sheet.crop((left, top, left + 16, top + 32))
        cell = Image.new("RGBA", CELL, (0, 0, 0, 0))
        cell.alpha_composite(original.resize((96, 192), Image.Resampling.NEAREST), POSITION)
        front_walk.append(cell)
    save_preview_gif(front_walk, [180] * 4, PREVIEWS / "walking-front.gif")
    subprocess.run([sys.executable, str(ROOT / "vendor/hatch-pet/compose_atlas.py"),
                    "--frames-root", str(BUILD / "frames"),
                    "--output", str(BUILD / "spritesheet.png"),
                    "--webp-output", str(PACKAGE / "spritesheet.webp")], check=True)
    subprocess.run([sys.executable, str(ROOT / "vendor/hatch-pet/validate_atlas.py"),
                    str(PACKAGE / "spritesheet.webp"),
                    "--json-out", str(BUILD / "atlas-validation.json")], check=True)
    # Verify the actual lossless WebP, not just intermediate PNG cells.
    atlas = Image.open(PACKAGE / "spritesheet.webp").convert("RGBA")
    assert atlas.size == (1536, 1872)
    for row, (state, _, indices, _) in enumerate(STATES):
        for column in range(8):
            actual = atlas.crop((column * 192, row * 208, (column + 1) * 192, (row + 1) * 208))
            if column < len(indices):
                expected = Image.open(BUILD / "frames" / state / f"{column:02}.png").convert("RGBA")
                assert actual.tobytes() == expected.tobytes(), (state, column)
            else:
                assert actual.getchannel("A").getbbox() is None
    metadata = {"id": "haley", "displayName": "海莉",
                "description": "原版像素海莉：站立、悬停笑脸、行走、拍照、低头与花舞。",
                "spriteVersionNumber": 1, "spritesheetPath": "spritesheet.webp"}
    (PACKAGE / "pet.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest = {"source": str(SOURCE), "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                "sprite_version": 1, "atlas_size": [1536, 1872], "cell_size": list(CELL),
                "scale": SCALE, "resampling": "NEAREST", "position": list(POSITION),
                "encoded_pixels_verified": True, "rows": rows,
                "work_reference": {"file": str(PHOTO_REFERENCE),
                                   "sha256": hashlib.sha256(PHOTO_REFERENCE.read_bytes()).hexdigest(),
                                   "original_frame_indices": [30, 31, 30, 0],
                                   "duration_ms": [800, 450, 500, 700],
                                   "user_selected_sequence": [0, 30, 31],
                                   "pixels_verified": True},
                "limitations": ["Native non-idle states play three cycles, then idle until retriggered.",
                                "Native work cycle is fixed at 820 ms; stand, hold camera, and raise camera last 240, 240, and 340 ms. Native repeats restart at standing.",
                                "Native drag logic only selects left/right animations; front walk is prepared separately, not connected to vertical movement.",
                                "Native completion slot has six frames; full eight-frame source dance preview is preserved.",
                                "Native reduced-motion settings may show only the first frame."]}
    (BUILD / "mapping.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "package": str(PACKAGE), "previews": str(PREVIEWS),
                      "webp_bytes": (PACKAGE / "spritesheet.webp").stat().st_size,
                      "pixel_preservation_verified": True}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
