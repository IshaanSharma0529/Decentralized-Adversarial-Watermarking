"""Image fingerprints for registration and fallback matching.

Three signals with different evidentiary weight (keep this distinction in
any UI/README):
- sha256: exact-bytes identity. Breaks on any re-encode — registration
  evidence only.
- pHash (64-bit perceptual hash): survives re-encoding; proves visual
  similarity ONLY, never authorship. Known collision behavior.
- CLIP embedding: semantic similarity for the fallback tier when the
  watermark itself is destroyed.
"""

import hashlib
import io
from dataclasses import dataclass
from typing import List, Optional

import imagehash
from PIL import Image

_clip_model = None
_clip_preprocess = None


@dataclass
class Fingerprint:
    sha256: str        # hex, 64 chars — hash of the exact encoded bytes
    phash: str         # hex, 16 chars — 64-bit perceptual hash
    clip: Optional[List[float]] = None  # 512-dim, L2-normalized


def _load_clip():
    global _clip_model, _clip_preprocess
    if _clip_model is None:
        import open_clip
        import torch

        _clip_model, _, _clip_preprocess = open_clip.create_model_and_transforms(
            "ViT-B-32", pretrained="openai"
        )
        _clip_model.eval()
        if torch.cuda.is_available():
            _clip_model = _clip_model.cuda()
    return _clip_model, _clip_preprocess


def clip_embed(image: Image.Image) -> List[float]:
    import torch

    model, preprocess = _load_clip()
    x = preprocess(image.convert("RGB")).unsqueeze(0)
    if torch.cuda.is_available():
        x = x.cuda()
    with torch.no_grad():
        v = model.encode_image(x).squeeze(0)
        v = v / v.norm()
    return v.cpu().tolist()


def compute_fingerprint(image: Image.Image, image_bytes: Optional[bytes] = None,
                        with_clip: bool = True) -> Fingerprint:
    if image_bytes is None:
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        image_bytes = buf.getvalue()
    return Fingerprint(
        sha256=hashlib.sha256(image_bytes).hexdigest(),
        phash=str(imagehash.phash(image.convert("RGB"))),
        clip=clip_embed(image) if with_clip else None,
    )


def phash_distance(phash_a: str, phash_b: str) -> int:
    """Hamming distance between two hex pHashes (0 = identical, 64 = max)."""
    return imagehash.hex_to_hash(phash_a) - imagehash.hex_to_hash(phash_b)


def clip_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Cosine similarity of two L2-normalized CLIP vectors."""
    return float(sum(a * b for a, b in zip(vec_a, vec_b)))
