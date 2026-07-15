"""Social-media platform re-encoding simulator.

Reproduces what each platform's ingestion pipeline does to an uploaded
image, based on measured behavior (July 2026):

- Instagram: resize to <=1080px wide, JPEG re-encode ~Q70-85, 4:2:0 chroma
  subsampling, metadata stripped.
- WhatsApp:  downscale to ~1600px longest edge, iterative JPEG re-encode
  targeting ~100-200KB, metadata stripped.
- X:         JPEG re-encode targeting ~1MB, metadata stripped.

These simulators are calibrated against reality by the eval/realworld
harness (images actually posted to and downloaded from each platform).
All functions take and return PIL Images; every output has passed through
a real JPEG encode/decode cycle, so metadata is gone by construction.
"""

import io

from PIL import Image


def _jpeg_roundtrip(img: Image.Image, quality: int) -> Image.Image:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, subsampling=2)  # 4:2:0
    buf.seek(0)
    out = Image.open(buf)
    out.load()
    return out


def _resize_longest(img: Image.Image, target: int) -> Image.Image:
    w, h = img.size
    longest = max(w, h)
    if longest <= target:
        return img.copy()
    scale = target / longest
    return img.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)


def _jpeg_to_size(img: Image.Image, max_bytes: int, q_start: int = 80, q_floor: int = 30) -> Image.Image:
    """Re-encode at decreasing quality until under max_bytes (platform-style)."""
    q = q_start
    while True:
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=q, subsampling=2)
        if buf.tell() <= max_bytes or q <= q_floor:
            buf.seek(0)
            out = Image.open(buf)
            out.load()
            return out
        q -= 5


def instagram(img: Image.Image, quality: int = 75) -> Image.Image:
    """Resize width to <=1080, JPEG ~Q75, 4:2:0."""
    w, h = img.size
    if w > 1080:
        scale = 1080 / w
        img = img.resize((1080, max(1, round(h * scale))), Image.LANCZOS)
    return _jpeg_roundtrip(img, quality)


def whatsapp(img: Image.Image, max_kb: int = 200) -> Image.Image:
    """Downscale to 1600px longest edge, re-encode to <=~200KB."""
    img = _resize_longest(img, 1600)
    return _jpeg_to_size(img, max_kb * 1024)


def x_twitter(img: Image.Image, max_mb: float = 1.0) -> Image.Image:
    """JPEG re-encode targeting ~1MB (X keeps dimensions up to 4096)."""
    img = _resize_longest(img, 4096)
    return _jpeg_to_size(img, int(max_mb * 1024 * 1024), q_start=85)


def screenshot(img: Image.Image, scale: float = 0.9, crop_frac: float = 0.02) -> Image.Image:
    """Screenshot-style: slight crop + rescale + PNG->JPEG."""
    w, h = img.size
    cx, cy = round(w * crop_frac), round(h * crop_frac)
    img = img.crop((cx, cy, w - cx, h - cy))
    img = img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.BILINEAR)
    return _jpeg_roundtrip(img, 85)


def double_hop(img: Image.Image) -> Image.Image:
    """Forwarded on WhatsApp, then posted to Instagram — the worst common case."""
    return instagram(whatsapp(img))


PLATFORMS = {
    "instagram": instagram,
    "whatsapp": whatsapp,
    "x": x_twitter,
    "screenshot": screenshot,
    "double_hop": double_hop,
}
