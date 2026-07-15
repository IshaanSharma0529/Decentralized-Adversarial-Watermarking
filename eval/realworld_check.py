"""Real-world validation: decode images that were actually posted to and
downloaded from social platforms.

Workflow:
1. python -m eval.realworld_check prepare --images samples/ --out eval/realworld/upload/
   -> embeds watermarks, writes upload/*.png + manifest.json (image -> wm_id)
2. Post the upload/ images to real Instagram / WhatsApp / X accounts,
   download them back, and save into eval/realworld/downloaded/<platform>/
   keeping the original filename in the downloaded name.
3. python -m eval.realworld_check verify
   -> reports decode rate + ID match per platform. This is the product's
   headline acceptance test; the simulator in attacks/social_sim.py is
   calibrated against these results.
"""

import argparse
import json
from pathlib import Path

from PIL import Image

BASE = Path(__file__).parent / "realworld"


def prepare(codec, images_dir: str, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for p in sorted(Path(images_dir).iterdir()):
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            continue
        cover = Image.open(p).convert("RGB")
        wm_id = codec.new_id()
        marked = codec.embed(cover, wm_id)
        out_path = out_dir / f"{p.stem}_wm.png"
        marked.save(out_path)
        manifest[p.stem] = wm_id
        print(f"embedded {wm_id} -> {out_path}")
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"\nNow post the images in {out_dir} to each platform, download them "
          f"back, and drop them into {BASE / 'downloaded'}/<platform>/ "
          f"(keep the original stem in the filename). Then run: verify")


def verify(codec):
    manifest = json.loads((BASE / "upload" / "manifest.json").read_text())
    downloaded = BASE / "downloaded"
    if not downloaded.exists():
        raise SystemExit(f"no downloaded images at {downloaded}")

    print(f"{'platform':12s} {'image':25s} present  id_match")
    stats = {}
    for platform_dir in sorted(d for d in downloaded.iterdir() if d.is_dir()):
        for img_path in sorted(platform_dir.iterdir()):
            if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            stem_match = next((s for s in manifest if s in img_path.stem), None)
            if stem_match is None:
                print(f"{platform_dir.name:12s} {img_path.name:25s} SKIP (no manifest stem match)")
                continue
            result = codec.decode(Image.open(img_path).convert("RGB"))
            match = result.wm_id == manifest[stem_match]
            stats.setdefault(platform_dir.name, []).append(match)
            print(f"{platform_dir.name:12s} {img_path.name:25s} {str(result.present):7s} {match}")

    print("\n=== real-world decode rate per platform ===")
    for platform, matches in stats.items():
        print(f"{platform:12s} {sum(matches)/len(matches):6.1%}  ({sum(matches)}/{len(matches)})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["prepare", "verify"])
    ap.add_argument("--images", default="samples")
    ap.add_argument("--encoding", default="BCH_SUPER")
    args = ap.parse_args()

    from watermark import TrustMarkCodec

    codec = TrustMarkCodec(encoding=args.encoding)
    if args.mode == "prepare":
        prepare(codec, args.images, BASE / "upload")
    else:
        verify(codec)
