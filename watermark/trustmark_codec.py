"""TrustMark backend (Adobe, ICCV 2025) — the Phase 1 baseline codec.

Encoding choice: TrustMark's total payload is 100 bits; BCH error
correction trades data bits for robustness. Because surviving social-media
re-encoding is the product's headline claim, we default to the strongest
ECC (BCH_SUPER), accepting the smaller ID space — still far more than
enough for registry lookup keys, and uniqueness is enforced on-chain.
"""

from PIL import Image

from trustmark import TrustMark

from .interface import DecodeResult, WatermarkCodec, bits_to_hex, hex_to_bits

# encoding name -> usable data bits (of TrustMark's 100-bit total)
ENCODING_CAPACITY = {
    "BCH_SUPER": 40,
    "BCH_5": 61,
    "BCH_4": 68,
    "BCH_3": 75,
}


class TrustMarkCodec(WatermarkCodec):
    def __init__(self, model_type: str = "Q", encoding: str = "BCH_SUPER", verbose: bool = False):
        if encoding not in ENCODING_CAPACITY:
            raise ValueError(f"unknown encoding {encoding}, pick from {list(ENCODING_CAPACITY)}")
        self.encoding = encoding
        self._tm = TrustMark(
            verbose=verbose,
            model_type=model_type,
            encoding_type=getattr(TrustMark.Encoding, encoding),
        )
        # Prefer the library's own capacity report when available; fall back
        # to the documented table.
        try:
            self._capacity = int(self._tm.schemaCapacity())
        except Exception:
            self._capacity = ENCODING_CAPACITY[encoding]

    @property
    def capacity_bits(self) -> int:
        return self._capacity

    def embed(self, image: Image.Image, wm_id: str) -> Image.Image:
        bits = hex_to_bits(wm_id, self._capacity)
        return self._tm.encode(image.convert("RGB"), bits, MODE="binary")

    def decode(self, image: Image.Image) -> DecodeResult:
        secret, present, _schema = self._tm.decode(image.convert("RGB"), MODE="binary")
        if not present:
            return DecodeResult(wm_id=None, present=False, confidence=0.0)
        bits = secret[: self._capacity]
        # BCH decode success already implies high confidence; report 1.0 and
        # let callers treat presence as the gate.
        return DecodeResult(wm_id=bits_to_hex(bits), present=True, confidence=1.0)
