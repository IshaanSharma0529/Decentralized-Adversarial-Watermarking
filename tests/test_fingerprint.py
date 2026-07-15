import io

from PIL import Image

from fingerprint import compute_fingerprint, phash_distance


def _img(seed=0):
    import numpy as np

    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(0, 255, size=(256, 256, 3), dtype="uint8"), "RGB")


def test_fingerprint_deterministic():
    img = _img()
    a = compute_fingerprint(img, with_clip=False)
    b = compute_fingerprint(img, with_clip=False)
    assert a.sha256 == b.sha256
    assert a.phash == b.phash


def test_phash_survives_jpeg():
    img = _img()
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=70)
    buf.seek(0)
    jpeg = Image.open(buf)
    a = compute_fingerprint(img, with_clip=False)
    b = compute_fingerprint(jpeg, with_clip=False)
    assert a.sha256 != b.sha256          # exact hash breaks on re-encode
    assert phash_distance(a.phash, b.phash) <= 10  # perceptual hash survives


def test_different_images_differ():
    a = compute_fingerprint(_img(0), with_clip=False)
    b = compute_fingerprint(_img(1), with_clip=False)
    assert phash_distance(a.phash, b.phash) > 10
