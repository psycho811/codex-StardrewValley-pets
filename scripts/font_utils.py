"""Load preview fonts across platforms without changing pet sprite pixels."""

from functools import lru_cache
import os
from pathlib import Path
import warnings

from PIL import ImageFont


def _font_candidates(preferred):
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    return (
        *preferred,
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        str(windows / "msyh.ttc"),
        str(windows / "simhei.ttf"),
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        str(Path.home() / ".local/share/fonts/NotoSansCJK-Regular.ttc"),
    )


@lru_cache(maxsize=32)
def _load_font(size, preferred, override):
    if override:
        path = Path(override).expanduser()
        try:
            if not path.is_file():
                raise OSError("font file does not exist")
            return ImageFont.truetype(str(path), size)
        except OSError as exc:
            raise ValueError(
                f"Cannot load PETS_FONT_PATH={override!r}. "
                "Choose a readable TTF/OTF/TTC font or unset PETS_FONT_PATH."
            ) from exc

    for candidate in dict.fromkeys(_font_candidates(preferred)):
        path = Path(candidate).expanduser()
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                continue

    warnings.warn(
        "No system CJK font found; using Pillow's default font. "
        "Chinese preview labels may show missing glyphs. "
        "Set PETS_FONT_PATH to a CJK TTF/OTF/TTC font for readable labels. "
        "Pet sprites are unaffected.",
        RuntimeWarning,
    )
    return ImageFont.load_default(size=size)


def load_font(size, *, preferred=()):
    """Prefer an explicit override, then available system fonts, then Pillow.

    Existing preview scripts can retain their former font when it is present.
    The environment value is part of the cache key, so overrides can change
    within a long-running process.
    """
    return _load_font(size, tuple(preferred), os.environ.get("PETS_FONT_PATH", ""))
