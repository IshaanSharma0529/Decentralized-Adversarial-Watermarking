"""Round-trip and robustness smoke tests for the watermark codec.

These need the trustmark models (downloaded on first use) and a GPU/CPU —
they are integration tests, not pure unit tests.
"""

import pytest
from PIL import Image

from watermark import TrustMarkCodec
from watermark.interface import bits_to_hex, hex_to_bits, random_bits
from attacks.social_sim import instagram


@pytest.fixture(scope="module")
def codec():
    return TrustMarkCodec()


@pytest.fixture()
def cover():
    # deterministic non-trivial test image
    import numpy as np

    rng = np.random.default_rng(42)
    arr = rng.integers(0, 255, size=(512, 768, 3), dtype="uint8")
    return Image.fromarray(arr, "RGB")


def test_bits_hex_roundtrip():
    bits = random_bits(40)
    assert hex_to_bits(bits_to_hex(bits), 40) == bits


def test_embed_decode_clean(codec, cover):
    wm_id = codec.new_id()
    marked = codec.embed(cover, wm_id)
    result = codec.decode(marked)
    assert result.present
    assert result.wm_id == wm_id


def test_embed_decode_instagram_sim(codec, cover):
    wm_id = codec.new_id()
    marked = codec.embed(cover, wm_id)
    result = codec.decode(instagram(marked))
    assert result.present
    assert result.wm_id == wm_id


def test_unmarked_image_not_detected(codec, cover):
    result = codec.decode(cover)
    assert not result.present
