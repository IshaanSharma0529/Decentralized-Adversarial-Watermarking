"""Common interface every watermark backend must implement.

The payload is a watermark ID: a random bit string sized to the backend's
data capacity (total capacity minus error-correction overhead), expressed
as a hex string. The ID is only a lookup key into the on-chain registry —
it never carries ownership data itself (hash-on-chain / data-off-chain).
"""

import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from PIL import Image


@dataclass
class DecodeResult:
    wm_id: Optional[str]  # hex string, None if no watermark found
    present: bool         # decoder's judgement that a watermark exists
    confidence: float     # 0..1, backend-specific (bit-agreement based)


def random_bits(n_bits: int) -> str:
    """Random bit string of length n_bits, e.g. '0110...'."""
    return "".join("1" if secrets.randbits(1) else "0" for _ in range(n_bits))


def bits_to_hex(bits: str) -> str:
    """Bit string -> zero-padded hex string (length prefix-free per codec)."""
    n_hex = -(-len(bits) // 4)  # ceil
    return hex(int(bits, 2))[2:].zfill(n_hex)


def hex_to_bits(hex_id: str, n_bits: int) -> str:
    """Hex string -> bit string of exactly n_bits."""
    bits = bin(int(hex_id, 16))[2:].zfill(n_bits)
    if len(bits) != n_bits:
        raise ValueError(f"hex id does not fit in {n_bits} bits: {hex_id}")
    return bits


class WatermarkCodec(ABC):
    """Embed/decode a watermark ID into/from an image."""

    @property
    @abstractmethod
    def capacity_bits(self) -> int:
        """Usable payload bits (after error-correction overhead)."""

    def new_id(self) -> str:
        """Generate a random watermark ID sized to this codec's capacity."""
        return bits_to_hex(random_bits(self.capacity_bits))

    @abstractmethod
    def embed(self, image: Image.Image, wm_id: str) -> Image.Image:
        """Return a watermarked copy of `image` carrying `wm_id`."""

    @abstractmethod
    def decode(self, image: Image.Image) -> DecodeResult:
        """Attempt to recover a watermark ID from `image`."""
