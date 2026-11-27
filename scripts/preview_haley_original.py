"""Preview original Haley frames without redrawing or recoloring them."""
from pathlib import Path
from PIL import Image, ImageSequence
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets' / 'haley'
SHEET = ASSETS / 'haley-original-sheet.png'
OUT = ASSETS / 'previews'
OUT.mkdir(exist_ok=True)
sheet = Image.open(SHEET).convert('RGBA')
SCALE = 8
JOBS = [
    ('photo-front', '正面拍照', [30, 31, 30, 0], [800, 450, 500, 700]),
    ('smile', '笑脸变化', [16, 17, 18, 19, 18, 17], [450, 250, 350, 250, 350, 450]),
    ('flower-dance', '花舞节跳舞', [40, 41, 42, 43, 44, 45, 46, 47], [250] * 8),
    ('kiss', '朝右站姿→亲吻', [4, 28], [300, 700]),
    ('head-down', '低头表情', [0, 22, 0], [900, 1100, 700]),
    ('white-dress', '婚纱：正面→转身→亲吻', [36, 37, 38], [700, 300, 1000]),
]

def original_frame(index):
    x, y = (index % 4) * 16, (index // 4) * 32
    return sheet.crop((x, y, x + 16, y + 32))

records = []
for slug, name, indices, durations in JOBS:
    frames = [original_frame(index).resize((128, 256), Image.Resampling.NEAREST)
              for index in indices]
    if slug == 'kiss':
        kiss_strip = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
        for column, index in enumerate(indices):
            kiss_strip.paste(original_frame(index), (column * 16, 0))
        kiss_strip.save(OUT / 'haley-kiss-two-frames-32x32.png')
        kiss_strip.resize((256, 256), Image.Resampling.NEAREST).save(
            OUT / 'haley-kiss-two-frames.png')
    target = OUT / ('haley-kiss-right-v2.gif' if slug == 'kiss' else f'haley-{slug}.gif')
    colors = sorted({pixel[:3] for frame in frames
                     for pixel in frame.get_flattened_data() if pixel[3]})
    assert len(colors) <= 255
    color_indices = {rgb: i + 1 for i, rgb in enumerate(colors)}
    palette = [0, 0, 0] + [channel for rgb in colors for channel in rgb]
    palette += [0] * (768 - len(palette))
    indexed_frames = []
    for frame in frames:
        indexed = Image.new('P', frame.size)
        indexed.putpalette(palette)
        indexed.putdata([color_indices[pixel[:3]] if pixel[3] else 0
                         for pixel in frame.get_flattened_data()])
        indexed.info['transparency'] = 0
        indexed_frames.append(indexed)
    indexed_frames[0].save(target, save_all=True, append_images=indexed_frames[1:],
                          duration=durations[0] if len(frames) == 1 else durations,
                          loop=0,
                          disposal=2, optimize=False,
                          transparency=0)
    # Check encoded GIF playback frames keep every visible source pixel exactly.
    with Image.open(target) as encoded:
        playback = [frame.convert('RGBA') for frame in ImageSequence.Iterator(encoded)]
    assert len(playback) == len(frames), (slug, len(playback), len(frames))
    for actual, expected in zip(playback, frames):
        for a, e in zip(actual.get_flattened_data(), expected.get_flattened_data()):
            assert a[3] == e[3] and (e[3] == 0 or a[:3] == e[:3]), (slug, a, e)
    records.append({'name': name, 'file': str(target), 'original_frame_indices': indices,
                    'duration_ms': durations, 'pixel_preservation_verified': True,
                    'play_once': False})

# The current native package contact sheet is built by build_haley_pet.py.
manifest = {'source': str(SHEET), 'source_sha256': hashlib.sha256(SHEET.read_bytes()).hexdigest(),
            'source_url': 'https://github.com/Huu-Yuu/StardewValley-Assets',
            'frame_size': [16, 32], 'scale': SCALE,
            'notes': 'Only original frames are cropped and enlarged with nearest-neighbor. Sequencing and timing are arranged for these previews, not a claim of exact in-game playback.',
            'previews': records}
(OUT / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({'ok': True, 'previews': records}, ensure_ascii=False, indent=2))
