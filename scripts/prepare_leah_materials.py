"""Extract and preview the original Leah assets without altering source pixels."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json
from PIL import Image, ImageDraw
from build_haley_pet import save_exact_gif
from font_utils import load_font

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets/leah'
PREVIEWS = ROOT / 'dist/leah-previews'
BACKGROUND = (239, 237, 231, 255)
JOBS = [
    ('walking-front', '正面行走', [0, 1, 2, 3], 1, 180),
    ('walking-right', '向右行走', [4, 5, 6, 7], 5, 180),
    ('walking-back', '背面行走', [8, 9, 10, 11], 9, 180),
    ('walking-left', '向左行走', [12, 13, 14, 15], 13, 180),
    ('tool', '挥动工具', [16, 17, 18, 19], 17, 250),
    ('side-hand', '侧身抬手', [20], 20, 1000),
    ('head-down', '低头闭眼', [21], 21, 1000),
    ('raised-hand', '抬手姿势', [22, 23], 22, 450),
    ('leaning', '倾斜坐姿', [24], 24, 1000),
    ('kiss', '侧身亲吻姿势', [25], 25, 1000),
    ('standing-variants', '站立姿势备选', [26, 27], 26, 700),
    ('partial-alpha-poses', '半透明姿势', [28, 29], 28, 500),
    ('folded-arms', '侧身抱臂', [30, 31], 30, 500),
    ('held-board', '手持浅色板状物', [32, 33, 34, 35], 32, 300),
    ('wedding', '婚纱姿势', [36, 37, 38], 36, 700),
    ('flower-dance', '花舞裙舞蹈', list(range(40, 48)), 46, 250),
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    metadata = json.loads((ASSETS / 'leah-original-source.json').read_text(encoding="utf-8"))
    source = ASSETS / 'leah-original-sheet.png'
    portraits_path = ASSETS / 'leah-original-portraits.png'
    assert sha256(source) == metadata['sheet_sha256']
    assert sha256(portraits_path) == metadata['portraits']['sha256']
    sheet = Image.open(source).convert('RGBA')
    portraits = Image.open(portraits_path).convert('RGBA')
    assert sheet.size == (64, 384) and portraits.size == (128, 320)
    for folder in (ASSETS / 'frames', ASSETS / 'portraits', PREVIEWS):
        folder.mkdir(parents=True, exist_ok=True)
    preferred = ('/System/Library/Fonts/Supplemental/Arial Unicode.ttf',)
    font = load_font(18, preferred=preferred)
    small = load_font(14, preferred=preferred)

    def original(index):
        x, y = index % 4 * 16, index // 4 * 32
        return sheet.crop((x, y, x + 16, y + 32))

    def visible(frame, scale=6):
        enlarged = frame.resize((frame.width * scale, frame.height * scale), Image.Resampling.NEAREST)
        background = Image.new('RGBA', enlarged.size, BACKGROUND)
        background.alpha_composite(enlarged)
        return background

    records, empty = [], []
    index_image = Image.new('RGB', (8 * 112, 6 * 222), BACKGROUND[:3])
    draw = ImageDraw.Draw(index_image)
    for index in range(48):
        frame = original(index)
        x, y = index % 8 * 112, index // 8 * 222
        draw.text((x + 8, y + 4), f'{index:02}', font=small, fill=(40, 40, 40))
        index_image.paste(visible(frame).convert('RGB'), (x + 8, y + 24))
        if frame.getchannel('A').getbbox() is None:
            empty.append(index)
            continue
        path = ASSETS / 'frames' / f'{index:02}.png'
        frame.save(path)
        assert Image.open(path).convert('RGBA').tobytes() == frame.tobytes()
        sx, sy = index % 4 * 16, index // 4 * 32
        records.append({'index': index, 'box': [sx, sy, sx + 16, sy + 32],
                        'file': f'frames/{index:02}.png', 'rgba_pixels_verified': True})
    index_image.save(ASSETS / 'leah-frame-index.png')
    assert {i for _, _, indices, _, _ in JOBS for i in indices} == {r['index'] for r in records}

    overview = Image.new('RGB', (4 * 208, 4 * 266), BACKGROUND[:3])
    overview_draw = ImageDraw.Draw(overview)
    previews = []
    for tile, (slug, title, indices, sample, duration) in enumerate(JOBS):
        frames = [visible(original(i)) for i in indices]
        gif_path = PREVIEWS / f'{slug}.gif'
        save_exact_gif(frames, [duration] * len(frames), gif_path)
        strip = Image.new('RGBA', (len(indices) * 96, 192))
        for column, i in enumerate(indices):
            strip.alpha_composite(original(i).resize((96, 192), Image.Resampling.NEAREST), (column * 96, 0))
        strip.save(PREVIEWS / f'{slug}-frames.png')
        x, y = tile % 4 * 208, tile // 4 * 266
        overview_draw.text((x + 10, y + 6), title, font=font, fill=(35, 35, 35))
        frame_label = (f'{indices[0]}–{indices[-1]}'
                       if len(indices) > 4 and indices == list(range(indices[0], indices[-1] + 1))
                       else ', '.join(map(str, indices)))
        overview_draw.text((x + 10, y + 32), '帧 ' + frame_label, font=small, fill=(80, 80, 80))
        overview.paste(visible(original(sample)).convert('RGB'), (x + 56, y + 62))
        previews.append({'name': title, 'file': f'{slug}.gif', 'strip': f'{slug}-frames.png',
                         'original_frame_indices': indices, 'duration_ms': [duration] * len(indices),
                         'composited_pixels_and_timing_verified': True, 'static': len(indices) == 1})
    overview.save(PREVIEWS / 'overview.png')

    portrait_records = []
    portrait_index = Image.new('RGB', (3 * 216, 3 * 228), BACKGROUND[:3])
    portrait_draw = ImageDraw.Draw(portrait_index)
    for index in range(10):
        x, y = index % 2 * 64, index // 2 * 64
        frame = portraits.crop((x, y, x + 64, y + 64))
        if frame.getchannel('A').getbbox() is None:
            continue
        target = ASSETS / 'portraits' / f'{index:02}.png'
        frame.save(target)
        assert Image.open(target).convert('RGBA').tobytes() == frame.tobytes()
        tile = len(portrait_records)
        ox, oy = tile % 3 * 216, tile // 3 * 228
        portrait_draw.text((ox + 12, oy + 5), f'头像 {index:02}', font=font, fill=(35, 35, 35))
        portrait_index.paste(visible(frame, 3).convert('RGB'), (ox + 12, oy + 32))
        portrait_records.append({'index': index, 'box': [x, y, x + 64, y + 64],
                                 'file': f'portraits/{index:02}.png', 'rgba_pixels_verified': True})
    portrait_index.save(PREVIEWS / 'portrait-overview.png')
    manifest = {'source': source.name, 'source_sha256': sha256(source), 'frame_size': [16, 32],
                'empty_frame_indices': empty, 'frames': records, 'portraits': portrait_records,
                'previews_directory': '../../dist/leah-previews', 'previews': previews,
                'notes': 'Preview groups describe visible poses. Order and timings are for inspection, not verified in-game animation timing. PNG extracts preserve source RGBA; GIFs composite against a light background to show partial alpha accurately.'}
    (ASSETS / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding="utf-8")
    archive = ROOT / 'dist/leah-materials.zip'
    with ZipFile(archive, 'w', ZIP_DEFLATED) as package:
        for directory, prefix in [(ASSETS, 'leah-materials/assets/leah'),
                                  (PREVIEWS, 'leah-materials/dist/leah-previews')]:
            for file in sorted(directory.rglob('*')):
                if file.is_file():
                    package.write(file, str(Path(prefix) / file.relative_to(directory)))
        package.write(Path(__file__), 'leah-materials/scripts/prepare_leah_materials.py')
        package.write(ROOT / 'scripts/build_haley_pet.py', 'leah-materials/scripts/build_haley_pet.py')
    print(json.dumps({'ok': True, 'source_frames': len(records), 'portraits': len(portrait_records),
                      'preview_groups': len(previews), 'empty_frames': empty,
                      'pixels_and_gif_timing_verified': True, 'archive': str(archive)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
