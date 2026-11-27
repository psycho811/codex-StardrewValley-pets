"""Prepare original Robin character, carpentry scene and portrait GIF materials."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from itertools import accumulate
import hashlib
import json
import math
from PIL import Image, ImageDraw, ImageSequence
from font_utils import load_font

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets/robin'
PREVIEWS = ASSETS / 'previews'
BG = (239, 237, 231, 255)
COMMIT = '59d08a87cf3cc2930b4bc4b7d93cbe60696c5437'
ARCHIVE_SHA256 = '45ab2a796878fe9407223d98444cc2b631bf91213d705091059e67a53b040b09'
ARCHIVE_BLOB = '9c25b7587f061e18afc772ce439f732cb25cc1da'
SOURCES = {
    'robin-original-sheet.png': ('387c8226c35bbd018ce4e4e5d4e54db862fa9b0e4f157c1621a968ac133943f7', 'Characters/Robin..png', (64, 288)),
    'robin-original-portraits.png': ('f2a7645f515a39df7752cbed9dcac2bc92226f2081e63c32fd55f228d40c8be3', 'Portraits/Robin..png', (128, 192)),
    'robin-work-original-sheet.png': ('098f0d2c15c0fbd876eec5bdf17e1a75cc0480825b4a43ba444e5c585cd23c83', 'LooseSprites/robinAtWork..png', (320, 96)),
}
# Inspection groups and timings describe visible poses, not verified game playback.
DAILY = [
    ('stand', '正面站立', [0], [1000]),
    ('walk-front', '正面行走', [0, 1, 2, 3], [180] * 4),
    ('walk-right', '向右行走', [4, 5, 6, 7], [180] * 4),
    ('walk-back', '背面行走', [8, 9, 10, 11], [180] * 4),
    ('walk-left', '向左行走', [12, 13, 14, 15], [180] * 4),
    ('drink', '正面喝饮料', [16, 17, 18, 17], [600, 300, 600, 300]),
    ('wide-stance', '正面叉腿站姿', [19], [1000]),
    ('side-hands', '侧身手部动作', [20, 21, 22, 21], [350] * 4),
    ('side-pose', '侧身站姿变化', [23, 27], [600] * 2),
    ('tool', '侧身挥动工具', [24, 25, 26, 25], [300] * 4),
    ('exercise', '健身垫动作', [28, 29, 30, 31], [300] * 4),
    ('hand-to-face', '正面抬手姿势', [32, 33], [600] * 2),
    ('folded-arms', '正面抱臂姿势', [34, 35], [600] * 2),
]
WORK = [
    ('tool', '木工场景挥动工具', [0, 1], [400] * 2),
    ('side-hands', '木工场景手部动作', [2, 3], [500] * 2),
    ('side-pose', '木工场景侧身姿势', [4], [1000]),
]

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding="utf-8")


def crop(sheet, index, size=(16, 32)):
    cols = sheet.width // size[0]
    x, y = index % cols * size[0], index // cols * size[1]
    box = (x, y, x + size[0], y + size[1])
    return sheet.crop(box), list(box)


def visible(frame, scale):
    enlarged = frame.resize((frame.width * scale, frame.height * scale), Image.Resampling.NEAREST)
    canvas = Image.new('RGBA', enlarged.size, BG)
    canvas.alpha_composite(enlarged)
    return canvas


def spans(frames, durations):
    result = []
    for frame, duration in zip(frames, durations):
        digest = hashlib.sha256(frame.convert('RGBA').tobytes()).hexdigest()
        if result and result[-1][0] == digest:
            result[-1][1] += duration
        else:
            result.append([digest, duration])
    return result


def save_gif(frames, durations, path):
    """Use one exact palette; verify decoded pixels and the complete timeline."""
    assert len(frames) == len(durations) and all(d > 0 and d % 10 == 0 for d in durations)
    colors = sorted({p[:3] for f in frames for p in f.get_flattened_data()})
    assert len(colors) <= 256, (path, len(colors))
    lookup = {rgb: i for i, rgb in enumerate(colors)}
    palette = [c for rgb in colors for c in rgb]
    palette += [0] * (768 - len(palette))
    indexed = []
    for frame in frames:
        target = Image.new('P', frame.size)
        target.putpalette(palette)
        target.putdata([lookup[p[:3]] for p in frame.get_flattened_data()])
        indexed.append(target)
    expected = spans(frames, durations)
    indexed[0].save(path, save_all=True, append_images=indexed[1:], duration=durations,
                    loop=0, disposal=2, optimize=False)
    with Image.open(path) as gif:
        assert gif.info['loop'] == 0
        decoded = [f.convert('RGBA') for f in ImageSequence.Iterator(gif)]
    with Image.open(path) as gif:
        actual_durations = [f.info['duration'] for f in ImageSequence.Iterator(gif)]
    assert spans(decoded, actual_durations) == expected, f'GIF mismatch: {path}'


def label(canvas, xy, text, size=15):
    # Binary glyph masks keep GIF palettes exact, including the overview labels.
    mask = Image.new('1', canvas.size)
    ImageDraw.Draw(mask).text(xy, text, font=load_font(size), fill=1)
    canvas.paste((53, 50, 59, 255), (0, 0), mask)


def make_overview(sheet, jobs, prefix, frame_size, scale, columns):
    width = max(184, frame_size[0] * scale + 32)
    height = frame_size[1] * scale + 60
    base = Image.new('RGBA', (columns * width, math.ceil(len(jobs) / columns) * height), BG)
    for tile, (_, title, indices, _) in enumerate(jobs):
        x, y = tile % columns * width, tile // columns * height
        label(base, (x + 7, y + 4), title)
        label(base, (x + 7, y + 25), '帧 ' + ','.join(map(str, indices)), 12)
    # Each tile follows its own timing; the montage restarts after six seconds.
    end = 6000
    times = {0, end}
    for _, _, _, durations in jobs:
        for start in range(0, end, sum(durations)):
            times.update(start + t for t in accumulate(durations) if start + t < end)
    times = sorted(times)
    frames = []
    for now in times[:-1]:
        canvas = base.copy()
        for tile, (_, _, indices, durations) in enumerate(jobs):
            phase = now % sum(durations)
            selected = next(i for i, boundary in enumerate(accumulate(durations)) if phase < boundary)
            image = crop(sheet, indices[selected], frame_size)[0]
            image = image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
            canvas.alpha_composite(image, (tile % columns * width + (width - image.width) // 2,
                                          tile // columns * height + 50))
        frames.append(canvas)
    path = PREVIEWS / f'{prefix}-all-actions.gif'
    save_gif(frames, [b - a for a, b in zip(times, times[1:])], path)
    frames[0].convert('RGB').save(ASSETS / f'{prefix}-actions-overview.png')
    return {'file': str(path.relative_to(ASSETS)), 'duration_ms': end,
            'encoded_pixels_and_timing_verified': True}


def prepare_variant(prefix, title, jobs, frame_size, preview_scale, overview_scale, columns):
    sheet = Image.open(ASSETS / f'{prefix}-original-sheet.png').convert('RGBA')
    folder = ASSETS / ('work' if prefix == 'robin-work' else 'daily') / 'frames'
    folder.mkdir(parents=True, exist_ok=True)
    count = sheet.width // frame_size[0] * (sheet.height // frame_size[1])
    tile_w, tile_h = frame_size[0] * overview_scale + 32, frame_size[1] * overview_scale + 36
    index_columns = 8 if prefix == 'robin' else 5
    index_image = Image.new('RGBA', (index_columns * tile_w, math.ceil(count / index_columns) * tile_h), BG)
    records = []
    for i in range(count):
        frame, box = crop(sheet, i, frame_size)
        assert frame.getchannel('A').getbbox(), f'Empty frame: {prefix} {i}'
        path = folder / f'{i:02}.png'
        frame.save(path)
        assert Image.open(path).convert('RGBA').tobytes() == frame.tobytes()
        records.append({'index': i, 'box': box, 'file': str(path.relative_to(ASSETS)), 'rgba_pixels_verified': True})
        x, y = i % index_columns * tile_w, i // index_columns * tile_h
        label(index_image, (x + 8, y + 4), f'帧 {i:02}', 14)
        index_image.alpha_composite(frame.resize((frame_size[0] * overview_scale, frame_size[1] * overview_scale),
                                                Image.Resampling.NEAREST), (x + 16, y + 28))
    assert {i for _, _, indices, _ in jobs for i in indices} == set(range(count)), 'Uncovered frames'
    index_image.convert('RGB').save(ASSETS / f'{prefix}-frame-index.png')
    previews = []
    for slug, name, indices, durations in jobs:
        path = PREVIEWS / f'{prefix}-{slug}.gif'
        save_gif([visible(crop(sheet, i, frame_size)[0], preview_scale) for i in indices], durations, path)
        previews.append({'name': name, 'file': str(path.relative_to(ASSETS)), 'original_frame_indices': indices,
                         'duration_ms': durations, 'static': len(set(indices)) == 1,
                         'encoded_pixels_and_timing_verified': True})
    return {'name': title, 'source': f'{prefix}-original-sheet.png', 'frame_size': list(frame_size),
            'exported_frames': count, 'frames': records, 'previews': previews,
            'animated_overview': make_overview(sheet, jobs, prefix, frame_size, overview_scale, columns)}


def prepare_portraits():
    sheet = Image.open(ASSETS / 'robin-original-portraits.png').convert('RGBA')
    folder = ASSETS / 'portraits'
    folder.mkdir(exist_ok=True)
    frames, records = [], []
    count = sheet.width // 64 * (sheet.height // 64)
    index = Image.new('RGBA', (3 * 160, math.ceil(count / 3) * 170), BG)
    for i in range(count):
        frame, box = crop(sheet, i, (64, 64))
        path = folder / f'{i:02}.png'
        frame.save(path)
        assert Image.open(path).convert('RGBA').tobytes() == frame.tobytes()
        canvas = Image.new('RGBA', (192, 220), BG)
        canvas.alpha_composite(frame.resize((192, 192), Image.Resampling.NEAREST))
        label(canvas, (8, 198), f'头像 {i:02}', 16)
        # Every portrait also has its own static GIF for a fully GIF-based gallery.
        gif_path = PREVIEWS / f'robin-portrait-{i:02}.gif'
        save_gif([canvas], [900], gif_path)
        records.append({'index': i, 'box': box, 'file': str(path.relative_to(ASSETS)),
                        'preview': str(gif_path.relative_to(ASSETS)), 'rgba_pixels_verified': True,
                        'encoded_pixels_and_timing_verified': True})
        frames.append(canvas)
        x, y = i % 3 * 160, i // 3 * 170
        label(index, (x + 8, y + 4), f'头像 {i:02}', 15)
        index.alpha_composite(frame.resize((128, 128), Image.Resampling.NEAREST), (x + 16, y + 28))
    save_gif(frames, [900] * count, PREVIEWS / 'robin-portraits.gif')
    index.convert('RGB').save(ASSETS / 'robin-portrait-index.png')
    return records


def main():
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    source_records = []
    for name, (digest, member, size) in SOURCES.items():
        path = ASSETS / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        assert Image.open(path).size == size
        source_records.append({'file': name, 'sha256': digest,
                               'source_member': '星露谷物语素材/Stardew valley/' + member, 'size': list(size)})
    write_json(ASSETS / 'robin-original-source.json', {
        'source': 'https://github.com/Huu-Yuu/StardewValley-Assets', 'source_commit': COMMIT,
        'archive_sha256': ARCHIVE_SHA256, 'archive_git_blob_sha1': ARCHIVE_BLOB,
        'archive_git_blob_sha1_verified_on_extraction': True, 'files': source_records})
    variants = [prepare_variant('robin', '日常角色动作', DAILY, (16, 32), 6, 4, 4),
                prepare_variant('robin-work', '木工场景大图', WORK, (64, 96), 3, 2, 3)]
    portraits = prepare_portraits()
    write_json(ASSETS / 'manifest.json', {'variants': variants, 'portraits': portraits,
        'portrait_preview': {'file': 'previews/robin-portraits.gif', 'duration_ms': [900] * len(portraits),
                             'encoded_pixels_and_timing_verified': True},
        'notes': 'PNG crops preserve original RGBA pixels. GIFs composite onto a light background with integer nearest-neighbor scaling. All decoded GIF pixels and full timelines are verified. Group names and timings describe inspection previews, not verified game behavior. Single-pose GIFs are static. Exercise mats remain as in the source. Native pet mappings, when available, are documented separately in PET.md and build/robin/mapping.json.'})
    rows = []
    for variant in variants:
        rows.append(f'<h2>{variant["name"]}</h2><img class="montage" src="{variant["animated_overview"]["file"]}" alt="全部动作动态总览"><div class="grid">')
        for preview in variant['previews']:
            rows.append(f'<figure><img src="{preview["file"]}" alt="{preview["name"]}"><figcaption>{preview["name"]}<br>帧 {",".join(map(str, preview["original_frame_indices"]))}</figcaption></figure>')
        rows.append('</div>')
    rows.append('<h2>全部头像</h2><img class="portrait" src="previews/robin-portraits.gif" alt="头像轮播"><div class="grid">')
    rows.extend(f'<figure><img src="{p["preview"]}" alt="头像 {p["index"]}"><figcaption>头像 {p["index"]:02}</figcaption></figure>' for p in portraits)
    rows.append('</div>')
    (ASSETS / 'gallery.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>罗宾原版素材 GIF 预览</title><style>body{background:#efede7;color:#35323b;font-family:system-ui;max-width:1000px;margin:32px auto;padding:0 20px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:20px}figure{margin:0;padding:16px;background:#fff8;border-radius:12px;text-align:center}figure img{image-rendering:pixelated;max-width:100%;height:288px;object-fit:contain}figcaption{line-height:1.8}.montage{max-width:100%;image-rendering:pixelated}.portrait{image-rendering:pixelated}</style><h1>罗宾 · 全部角色素材</h1><p>36 个角色帧、5 个木工场景大帧、6 个头像，全部用 GIF 展示。单姿势保持静止；动作分组和时长仅用于素材检查。健身垫保留原图像素。</p>''' + '\n'.join(rows) + '</html>', encoding="utf-8")
    readme = ['# 罗宾原版角色素材\n',
              '包含 36 个有效 16×32 角色帧、5 个 64×96 木工场景帧和 6 个 64×64 头像。16 组动作 GIF、2 个动作动态总览、1 个头像轮播和 6 个单头像 GIF，共 25 个 GIF。\n',
              '打开 `gallery.html` 可查看全部 GIF。透明 PNG 裁切、原始图集、编号图、坐标和校验记录完整保留。\n']
    for variant in variants:
        readme += [f'## {variant["name"]}\n', '| 动作 | 原图帧号 | 预览 |', '| --- | --- | --- |']
        readme += [f'| {p["name"]} | {"、".join(map(str, p["original_frame_indices"]))} | [GIF]({p["file"]}) |' for p in variant['previews']]
        readme.append(f'\n[全部动作动态总览]({variant["animated_overview"]["file"]})\n')
    readme += ['## 头像\n', '[6 个头像轮播](previews/robin-portraits.gif)；每个头像的独立静态 GIF 见 `previews/robin-portrait-00.gif` 至 `05.gif`。\n',
               '## 来源与验证\n',
               f'沿用项目已有的 [StardewValley-Assets 素材仓库](https://github.com/Huu-Yuu/StardewValley-Assets)，固定版本 `{COMMIT}`。提取时核对资源包 SHA-256 和 Git blob SHA-1，详见 `robin-original-source.json`。\n',
               '源文件为 `Characters/Robin..png`、`LooseSprites/robinAtWork..png` 和 `Portraits/Robin..png`。此包保留资源包中的原版素材，不代表覆盖游戏所有版本新增的素材。\n',
               '角色帧从 0 开始，按从左到右、从上到下排列；木工场景大图采用独立的 0–4 帧编号。全部有效帧被 GIF 覆盖，无空格。\n',
               'PNG 逐格核对原始 RGBA 像素，仅裁切和整数最近邻放大。GIF 在浅色背景合成，并逐段核对编码后解码像素及完整时长。健身垫上的紫色底座是原图的一部分，原样保留。\n',
               '动作名称描述可见姿势，分组顺序和时长仅用于选素材，不代表游戏实际动画逻辑。单姿势 GIF 保持静止；动态总览每 6 秒整体重启。\n',
               '完整包：项目根目录 `dist/robin-materials.zip`。原版游戏素材的权利归原权利方所有。\n',
               '重新生成（需要 Pillow 12.3 或兼容版本及 macOS 中文字体）：\n\n```sh\npython3 scripts/prepare_robin_materials.py\n```\n']
    if (ASSETS / 'PET.md').exists():
        readme.append('已按用户指定的九类动画完成组装，映射见 [宠物动作定义](PET.md)，成品位于项目根目录 `dist/robin/`，九态 GIF 和动态总览位于 `dist/robin-previews/`。\n')
    (ASSETS / 'README.md').write_text('\n'.join(readme), encoding="utf-8")
    archive = ROOT / 'dist/robin-materials.zip'
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, 'w', ZIP_DEFLATED) as package:
        for path in sorted(ASSETS.rglob('*')):
            if path.is_file() and path.name != '.DS_Store':
                package.write(path, Path('robin-materials/assets/robin') / path.relative_to(ASSETS))
        package.write(Path(__file__), 'robin-materials/scripts/prepare_robin_materials.py')
    with ZipFile(archive) as package:
        assert package.testzip() is None
    print(json.dumps({'character_frames': 36, 'work_scene_frames': 5, 'portraits': 6,
                      'action_gifs': 16, 'overview_gifs': 2, 'portrait_gifs': 7,
                      'pixels_and_timing': 'verified', 'archive': str(archive)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
