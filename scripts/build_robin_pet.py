"""Build Robin's nine user-selected native v1 animations from original pixels."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
import subprocess
import sys

from PIL import Image, ImageDraw
from build_haley_pet import PREVIEW_WHITE, save_preview_gif
from prepare_robin_materials import label, save_gif
from font_utils import load_font
from itertools import accumulate

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/robin"
SOURCE = ASSETS / "robin-original-sheet.png"
BUILD = ROOT / "build/robin"
PACKAGE = ROOT / "dist/robin"
PREVIEWS = ROOT / "dist/robin-previews"
CELL = (192, 208)
POSITION = (48, 8)
BACKGROUND = (239, 237, 231, 255)
STATES = [
    ("idle", "正面站立", [0] * 6, [1680, 660, 660, 840, 840, 1920], 0),
    ("running-right", "向右行走", [4, 5, 6, 7] * 2, [120] * 7 + [220], 5),
    ("running-left", "向左行走", [12, 13, 14, 15] * 2, [120] * 7 + [220], 13),
    ("waving", "正面抬手姿势", [32, 33] * 2, [140] * 3 + [280], 32),
    ("jumping", "正面抱臂姿势", [34, 35, 34, 35, 34], [140] * 4 + [280], 34),
    ("failed", "正面叉腿站姿", [19] * 8, [140] * 7 + [240], 19),
    ("waiting", "正面站立", [0] * 6, [150] * 5 + [260], 0),
    ("running", "侧身挥动工具", [24, 24, 25, 26, 26, 25], [120] * 5 + [220], 25),
    ("review", "正面喝饮料", [16, 16, 17, 18, 18, 17], [150] * 5 + [280], 17),
]


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cell_for(sheet, index):
    x, y = index % 4 * 16, index // 4 * 32
    original = sheet.crop((x, y, x + 16, y + 32))
    cell = Image.new("RGBA", CELL)
    cell.alpha_composite(original.resize((96, 192), Image.Resampling.NEAREST), POSITION)
    return cell


def make_animated_overview(sheet):
    base = Image.new('RGBA', (648, 780), PREVIEW_WHITE)
    for tile, (state, effect, _, _, _) in enumerate(STATES):
        x, y = tile % 3 * 216, tile // 3 * 260
        label(base, (x + 12, y + 5), state, 17)
        label(base, (x + 12, y + 29), effect, 17)
    end = 6600
    times = {0, end}
    for _, _, _, durations, _ in STATES:
        for start in range(0, end, sum(durations)):
            times.update(start + t for t in accumulate(durations) if start + t < end)
    times = sorted(times)
    frames = []
    for now in times[:-1]:
        canvas = base.copy()
        for tile, (_, _, indices, durations, _) in enumerate(STATES):
            phase = now % sum(durations)
            selected = next(i for i, boundary in enumerate(accumulate(durations)) if phase < boundary)
            canvas.alpha_composite(cell_for(sheet, indices[selected]),
                                   (tile % 3 * 216 + 12, tile // 3 * 260 + 52))
        frames.append(canvas)
    save_gif(frames, [b - a for a, b in zip(times, times[1:])], PREVIEWS / 'all-states.gif')


def write_gallery():
    cards = []
    for state, effect, indices, _, _ in STATES:
        cards.append(f'<figure><img src="{state}.gif" alt="{effect}"><figcaption>{state}<br>{effect}<br>帧 {",".join(map(str, indices))}</figcaption></figure>')
    (PREVIEWS / 'gallery.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>罗宾九态 GIF 预览</title><style>body{background:#efede7;color:#35323b;font-family:system-ui;max-width:1000px;margin:32px auto;padding:0 20px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:20px}figure{margin:0;padding:16px;background:#fff8;border-radius:12px;text-align:center}img{image-rendering:pixelated;max-width:100%}figcaption{line-height:1.8}</style><h1>罗宾 · 九类宠物动画</h1><p>按所选映射组装。空闲、等待和失败保持静止；各 GIF 循环展示单轮内容。总览每 6.6 秒重启。</p><img src="all-states.gif" alt="九态动态总览"><div class="grid">''' + '\n'.join(cards) + '</div></html>', encoding="utf-8")


def main():
    metadata = json.loads((ASSETS / "robin-original-source.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert digest == next(f["sha256"] for f in metadata["files"] if f["file"] == SOURCE.name)
    sheet = Image.open(SOURCE).convert("RGBA")
    assert sheet.size == (64, 288)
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
        assert all(0 <= index < 36 for index in indices)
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
    make_animated_overview(sheet)
    write_gallery()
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
    pet = {"id": "robin", "displayName": "罗宾",
           "description": "原版像素罗宾：站立、左右行走、抬手、抱臂、叉腿站姿、挥动工具和喝饮料。",
           "spriteVersionNumber": 1, "spritesheetPath": "spritesheet.webp"}
    write_json(PACKAGE / "pet.json", pet)
    write_json(BUILD / "mapping.json", {
        "source": str(SOURCE), "source_sha256": digest, "sprite_version": 1,
        "atlas_size": [1536, 1872], "cell_size": list(CELL), "scale": 6,
        "resampling": "NEAREST", "position": list(POSITION),
        "encoded_rgba_pixels_verified": True, "gif_composited_pixels_and_timing_verified": True,
        "rows": rows, "timing_source": "Native v1 timing, matching this project's Haley and Penny builds.",
        "notes": ["All nine effects follow the user's selected mapping.",
                  "idle and waiting hold original frame 0 without added breathing or blinking.",
                  "waving alternates original hand-to-face poses 32 and 33.",
                  "jumping alternates folded-arm poses 34 and 35 with no added displacement.",
                  "failed holds original wide-stance frame 19 throughout all eight slots.",
                  "running uses tool poses 24,25,26,25, repeating 24 and 26 to fill six slots.",
                  "review uses drink poses 16,17,18,17, repeating 16 and 18 to fill six slots.",
                  "GIF previews loop on a white background; the native package retains transparency.",
                  "Actual triggers and repeat counts are controlled by the application and have not been verified in-app."]})
    archive_path = ROOT / "dist/robin-pet.zip"
    with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
        for name in ("pet.json", "spritesheet.webp"):
            archive.write(PACKAGE / name, f"robin/{name}")
    with ZipFile(archive_path) as archive:
        assert archive.testzip() is None
        for name in ("pet.json", "spritesheet.webp"):
            assert archive.read(f"robin/{name}") == (PACKAGE / name).read_bytes()
    print(json.dumps({"ok": True, "package": str(PACKAGE), "previews": str(PREVIEWS),
                      "encoded_rgba_pixels_verified": True, "gif_pixels_and_timing_verified": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
