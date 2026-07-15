# Decentralized Adversarial Watermarking for Model Provenance

Invisible, robust image watermarking + a decentralized ownership registry
(Polygon + IPFS) — designed so ownership evidence **survives social-media
re-encoding** (Instagram, WhatsApp, X).

## How it works

1. **Embed** — a random watermark ID is embedded invisibly into the image
   ([TrustMark](https://github.com/adobe/trustmark) baseline, strongest BCH
   error correction; a custom social-media-hardened model is planned in
   `training/`).
2. **Register** — the image's fingerprints (SHA-256, perceptual hash, CLIP
   embedding) go into a manifest pinned on IPFS; the watermark ID + hashes +
   manifest CID are anchored on Polygon (`chain/contracts/ProvenanceRegistry.sol`).
   Hash-on-chain / data-off-chain: cheap, tamper-evident.
3. **Verify** — anyone with the (possibly re-encoded) image decodes the
   watermark, looks up the ID on-chain, and recovers owner + timestamp +
   evidence. If the watermark was destroyed, a **similarity-only** fallback
   (pHash) can flag possible matches.

## Two-tier verification — evidentiary weight

| Tier | Signal | Proves |
|------|--------|--------|
| 1 | Watermark decode + registry match | An intentionally embedded ID → strong ownership evidence |
| 2 | pHash/CLIP similarity | Visual similarity **only** — never authorship (known collision behavior) |

Tier-2 results are always labeled "possible match — similarity only."

## Quickstart

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
pip install trustmark imagehash open-clip-torch web3 fastapi "uvicorn[standard]" streamlit pillow opencv-python python-dotenv pytest requests

cd chain; npm install; npx hardhat test; cd ..

copy .env.example .env   # fill in: Amoy key (faucet.polygon.technology), Pinata JWT
cd chain; npm run deploy:amoy; cd ..   # writes chain/deployments/amoy.json

streamlit run app/demo.py       # demo UI
uvicorn api.main:app --reload   # or the API
```

## Robustness evaluation

```powershell
python -m eval.attack_sweep --images samples   # WAVES-style attack sweep
python -m eval.realworld_check prepare         # then actually post the images
python -m eval.realworld_check verify          # ...and measure real survival
```

The simulators in `attacks/social_sim.py` model measured platform behavior
(Instagram ≤1080px/JPEG~Q75, WhatsApp ≤1600px/~200KB, X ~1MB) and are
calibrated against real posted-and-downloaded images — the real-world decode
rate is this project's headline acceptance test.

## Known limitations (read before relying on this)

- **Identity binding**: the chain proves *an address* submitted *a hash* at
  time T. It cannot prove that address is the rightful creator.
  First-registrant-wins establishes priority among registrants, not truth —
  register **before** publishing. Conflicting claims on the same perceptual
  hash are recorded as on-chain disputes (`claimsFor`). Future work: bind
  registration to verified identity (ENS/DID, C2PA-signed manifests).
- **pHash fallback** is similarity evidence only (see table above).
- **Diffusion regeneration attacks** can remove most post-hoc watermarks;
  this is an open research problem. We track it as an evaluation axis, and
  the fingerprint fallback degrades gracefully rather than solving it.

## Related work

TrustMark (baseline codec) · MBRS (real+simulated JPEG training — used in
Phase 3) · VINE (generative-editing robustness) · Tree-Ring/ZoDiac
(generator-native watermarks — different setting) · WAVES / W-Bench
(evaluation protocols) · Ascribe/Stampery + zero-watermarking literature
(prior blockchain provenance — this project differs by embedding a payload
watermark and validating against real measured platform pipelines).
