"""FastAPI service: /embed, /register, /verify.

Run:  uvicorn api.main:app --reload
Env:  .env with REGISTRY_ADDRESS, DEPLOYER_PRIVATE_KEY, PINATA_JWT (see .env.example)
"""

import io
from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel
from PIL import Image

from watermark import TrustMarkCodec
from fingerprint import compute_fingerprint, phash_distance
from ipfs_store.pinata import build_manifest, pin_manifest

app = FastAPI(title="Decentralized Adversarial Watermarking", version="0.1.0")

_codec: Optional[TrustMarkCodec] = None
_registry = None


def codec() -> TrustMarkCodec:
    global _codec
    if _codec is None:
        _codec = TrustMarkCodec()
    return _codec


def registry():
    global _registry
    if _registry is None:
        from chain.client import RegistryClient

        _registry = RegistryClient()
    return _registry


class VerifyResponse(BaseModel):
    tier: str                 # "watermark" | "similarity" | "none"
    verdict: str
    wm_id: Optional[str] = None
    owner: Optional[str] = None
    registered_at: Optional[str] = None
    ipfs_cid: Optional[str] = None
    note: Optional[str] = None


@app.post("/embed")
async def embed(file: UploadFile = File(...)):
    """Embed a fresh watermark ID; returns the watermarked PNG.
    The ID is in the X-Watermark-Id response header."""
    img = Image.open(io.BytesIO(await file.read())).convert("RGB")
    wm_id = codec().new_id()
    marked = codec().embed(img, wm_id)
    buf = io.BytesIO()
    marked.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png",
                    headers={"X-Watermark-Id": wm_id})


@app.post("/register")
async def register(file: UploadFile = File(...), wm_id: str = ""):
    """Register an already-watermarked image on-chain + IPFS."""
    raw = await file.read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    if not wm_id:
        decoded = codec().decode(img)
        if not decoded.present:
            return {"error": "no watermark found; embed first or pass wm_id"}
        wm_id = decoded.wm_id

    fp = compute_fingerprint(img, image_bytes=raw)
    owner = registry().account.address
    created = datetime.now(timezone.utc).isoformat()
    cid = pin_manifest(build_manifest(owner, wm_id, fp, created))
    tx_hash = registry().register(wm_id, fp.sha256, fp.phash, cid)
    return {
        "wm_id": wm_id, "owner": owner, "ipfs_cid": cid, "tx_hash": tx_hash,
        "polygonscan": f"https://amoy.polygonscan.com/tx/0x{tx_hash.removeprefix('0x')}",
    }


@app.post("/verify", response_model=VerifyResponse)
async def verify(file: UploadFile = File(...)):
    """Two-tier verification. Tier 1 (watermark decode) is strong ownership
    evidence; tier 2 (pHash similarity) proves visual similarity ONLY."""
    raw = await file.read()
    img = Image.open(io.BytesIO(raw)).convert("RGB")

    decoded = codec().decode(img)
    if decoded.present:
        rec = registry().lookup(decoded.wm_id)
        if rec:
            return VerifyResponse(
                tier="watermark",
                verdict="registered watermark recovered",
                wm_id=decoded.wm_id,
                owner=rec.owner,
                registered_at=datetime.fromtimestamp(rec.timestamp, timezone.utc).isoformat(),
                ipfs_cid=rec.ipfs_cid,
            )
        return VerifyResponse(
            tier="watermark",
            verdict="watermark present but not registered",
            wm_id=decoded.wm_id,
            note="the embedded ID has no on-chain record",
        )

    # Tier 2 fallback: pHash similarity against claimed hashes.
    fp = compute_fingerprint(img, image_bytes=raw, with_clip=False)
    claims = registry().claims_for_phash(fp.phash)
    if claims:
        rec = registry().lookup(claims[0])
        return VerifyResponse(
            tier="similarity",
            verdict="possible match — similarity only",
            wm_id=claims[0],
            owner=rec.owner if rec else None,
            note="pHash match proves visual similarity, NOT authorship; "
                 "watermark could not be recovered",
        )
    return VerifyResponse(tier="none", verdict="no watermark, no similarity match")
