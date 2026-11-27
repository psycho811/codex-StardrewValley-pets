"""Prepare original Abigail pixels and inspection previews, without pet mapping."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json

from PIL import Image, ImageDraw
from build_haley_pet import save_exact_gif
from font_utils import load_font

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/abigail"
BACKGROUND = (239, 237, 231, 255)
PLACEHOLDERS = {39, 50, 51}
# These are inspection sequences, not a claim about exact in-game timing.
JOBS = [
    ("stand", "正面站立", [0], [1000], 0),
    ("walk-front", "正面行走", [0, 1, 2, 3], [180] * 4, 1),
    ("walk-right", "向右行走", [4, 5, 6, 7], [180] * 4, 5),
    ("walk-back", "背面行走", [8, 9, 10, 11], [180] * 4, 9),
    ("walk-left", "向左行走", [12, 13, 14, 15], [180] * 4, 13),
    ("flute-front", "正面吹笛", [16, 17, 18, 19], [300] * 4, 16),
    ("back-poses", "背面姿势变化", [20, 21, 22], [450] * 3, 21),
    ("raised-pose", "身体抬起姿势", [0, 23, 0], [500, 700, 500], 23),
    ("crouch", "蹲下姿势变化", [24, 25, 26, 27], [300] * 4, 24),
    ("blush", "害羞捂脸", [0, 28, 29, 0], [500, 500, 500, 500], 28),
    ("reach-right", "朝右伸手", [4, 30, 31, 4], [500] * 4, 30),
    ("surprised", "举手惊讶姿势", [0, 32, 0], [600, 900, 600], 32),
    ("kiss-left", "朝左亲吻姿势", [12, 33, 12], [600, 900, 600], 33),
    ("flute-side", "侧面吹笛", [34, 35], [400, 400], 34),
    ("wedding", "婚纱姿势", [36, 37, 38], [700, 500, 900], 36),
    ("flower-dance", "花舞节跳舞", list(range(40, 48)), [250] * 8, 46),
    ("flute-side-alt", "侧面吹笛另一组", [48, 49], [400, 400], 48),
]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def crop(sheet, index, size=(16, 32)):
    columns = sheet.width // size[0]
    x, y = index % columns * size[0], index // columns * size[1]
    return sheet.crop((x, y, x + size[0], y + size[1]))


def flatten(image):
    canvas = Image.new("RGBA", image.size, BACKGROUND)
    canvas.alpha_composite(image)
    return canvas


def main():
    metadata = json.loads((ASSETS / "abigail-original-source.json").read_text(encoding="utf-8"))
    sheets = {}
    for slug in ("sheet", "portraits"):
        path = ASSETS / f"abigail-original-{slug}.png"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == metadata[slug]["sha256"]
        sheets[slug] = Image.open(path).convert("RGBA")
    sheet = sheets["sheet"]
    assert sheet.size == (64, 416)
    assert sheets["portraits"].size == (128, 320)
    for folder in ("frames", "portraits", "previews"):
        (ASSETS / folder).mkdir(exist_ok=True)
    font = load_font(17)

    index = Image.new("RGBA", (896, 1540), BACKGROUND)
    draw = ImageDraw.Draw(index)
    records = []
    for number in range(52):
        frame = crop(sheet, number)
        x, y = number % 8 * 112, number // 8 * 220
        unused = number in PLACEHOLDERS
        assert (len(set(frame.get_flattened_data())) == 1) == unused
        draw.text((x + 8, y + 3), f"{number}" + (" 占位" if unused else ""), font=font, fill="#35323b")
        index.alpha_composite(frame.resize((96, 192), Image.Resampling.NEAREST), (x + 8, y + 23))
        if unused:
            records.append({"index": number, "placeholder": True, "exported": False})
            continue
        path = ASSETS / "frames" / f"{number:02}.png"
        frame.save(path)
        assert Image.open(path).convert("RGBA").tobytes() == frame.tobytes()
        sx, sy = number % 4 * 16, number // 4 * 32
        records.append({"index": number, "box": [sx, sy, sx + 16, sy + 32],
                        "file": f"frames/{number:02}.png", "rgba_pixels_verified": True})
    index.convert("RGB").save(ASSETS / "abigail-frame-index.png")

    portraits = Image.new("RGBA", (800, 360), BACKGROUND)
    portrait_draw = ImageDraw.Draw(portraits)
    portrait_records = []
    for number in range(10):
        frame = crop(sheets["portraits"], number, (64, 64))
        path = ASSETS / "portraits" / f"{number:02}.png"
        frame.save(path)
        assert Image.open(path).convert("RGBA").tobytes() == frame.tobytes()
        x, y = number % 5 * 160, number // 5 * 180
        portrait_draw.text((x + 8, y + 4), f"{number}", font=font, fill="#35323b")
        portraits.alpha_composite(frame.resize((128, 128), Image.Resampling.NEAREST), (x + 16, y + 32))
        portrait_records.append({"index": number, "file": f"portraits/{number:02}.png", "rgba_pixels_verified": True})
    portraits.convert("RGB").save(ASSETS / "abigail-portrait-index.png")

    overview = Image.new("RGBA", (900, 920), BACKGROUND)
    overview_draw = ImageDraw.Draw(overview)
    previews = []
    for tile, (slug, name, indices, durations, sample) in enumerate(JOBS):
        assert not PLACEHOLDERS.intersection(indices)
        frames = [flatten(crop(sheet, number).resize((128, 256), Image.Resampling.NEAREST)) for number in indices]
        path = ASSETS / "previews" / f"abigail-{slug}.gif"
        save_exact_gif(frames, durations, path)
        x, y = tile % 5 * 180, tile // 5 * 230
        overview_draw.text((x + 8, y + 5), name, font=font, fill="#35323b")
        overview.alpha_composite(crop(sheet, sample).resize((80, 160), Image.Resampling.NEAREST), (x + 50, y + 31))
        frame_label = (f"{indices[0]}–{indices[-1]}" if len(indices) > 4
                       and indices == list(range(indices[0], indices[-1] + 1))
                       else ",".join(map(str, indices)))
        overview_draw.text((x + 8, y + 199), "帧 " + frame_label, font=font, fill="#625d68")
        previews.append({"name": name, "file": f"previews/{path.name}", "original_frame_indices": indices,
                         "duration_ms": durations, "loop": True, "encoded_pixels_and_timing_verified": True})
    overview.convert("RGB").save(ASSETS / "abigail-actions-overview.png")
    manifest = {"source": "abigail-original-sheet.png", "source_sha256": metadata["sheet"]["sha256"],
                "frame_size": [16, 32], "exported_frames": 49, "placeholder_indices": sorted(PLACEHOLDERS),
                "frames": records, "portraits": portrait_records, "previews": previews,
                "notes": "PNG crops preserve original RGBA. GIFs flatten onto a light background, then preserve the resulting pixels and inspection timing exactly. Sequences and timings are for inspection; action names describe visible poses. Native pet mapping, when available, is documented separately in PET.md and build/abigail/mapping.json."}
    write_json(ASSETS / "manifest.json", manifest)
    archive = ROOT / "dist/abigail-materials.zip"
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
        for path in sorted(ASSETS.rglob("*")):
            if path.is_file():
                bundle.write(path, Path("abigail") / path.relative_to(ASSETS))
    with ZipFile(archive) as bundle:
        assert bundle.testzip() is None
    print(json.dumps({"frames": 49, "portraits": 10, "previews": len(previews),
                      "pixel_and_timing_checks": "passed", "archive": str(archive)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
