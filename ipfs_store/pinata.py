"""Pin/fetch provenance manifests on IPFS via Pinata (free tier).

The manifest is the off-chain half of the hash-on-chain / data-off-chain
design: full fingerprint (sha256, pHash, CLIP vector), owner address,
creation time, and tool version. Only its CID goes on-chain.
"""

import json
import os
from typing import Any, Dict

import requests

PINATA_PIN_URL = "https://api.pinata.cloud/pinning/pinJSONToIPFS"
GATEWAYS = [
    "https://gateway.pinata.cloud/ipfs/{cid}",
    "https://ipfs.io/ipfs/{cid}",
]


def _jwt() -> str:
    jwt = os.environ.get("PINATA_JWT", "")
    if not jwt:
        raise RuntimeError("PINATA_JWT not set — get a free key at https://pinata.cloud")
    return jwt


def pin_manifest(manifest: Dict[str, Any], name: str = "provenance-manifest") -> str:
    """Pin a manifest dict to IPFS; returns the CID."""
    resp = requests.post(
        PINATA_PIN_URL,
        headers={"Authorization": f"Bearer {_jwt()}"},
        json={"pinataContent": manifest, "pinataMetadata": {"name": name}},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["IpfsHash"]


def fetch_manifest(cid: str) -> Dict[str, Any]:
    """Fetch a manifest by CID, trying public gateways in order."""
    last_err = None
    for gw in GATEWAYS:
        try:
            resp = requests.get(gw.format(cid=cid), timeout=60)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:  # try next gateway
            last_err = e
    raise RuntimeError(f"could not fetch {cid} from any gateway: {last_err}")


def build_manifest(owner: str, wm_id: str, fingerprint, created_at: str,
                   tool_version: str = "0.1.0") -> Dict[str, Any]:
    return {
        "schema": "provenance-manifest/0.1",
        "owner": owner,
        "wm_id": wm_id,
        "sha256": fingerprint.sha256,
        "phash": fingerprint.phash,
        "clip": fingerprint.clip,
        "created_at": created_at,
        "tool_version": tool_version,
    }
