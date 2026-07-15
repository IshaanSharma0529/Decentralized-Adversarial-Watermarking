"""WAVES-style robustness sweep: run a codec against distortions + platform
simulators, report decode rate per attack.

Usage:
    python -m eval.attack_sweep --images samples/ --out eval/results_baseline.csv
"""

import argparse
import csv
import io
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

from attacks.social_sim import PLATFORMS


def _jpeg(q):
    def f(img):
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=q)
        buf.seek(0)
        out = Image.open(buf)
        out.load()
        return out
    return f


def _resize(scale):
    def f(img):
        return img.resize((max(1, round(img.width * scale)), max(1, round(img.height * scale))), Image.BILINEAR)
    return f


def _center_crop(frac):
    def f(img):
        w, h = img.size
        cx, cy = round(w * frac / 2), round(h * frac / 2)
        return img.crop((cx, cy, w - cx, h - cy))
    return f


def _blur(radius):
    return lambda img: img.filter(ImageFilter.GaussianBlur(radius))


def _brightness(factor):
    return lambda img: ImageEnhance.Brightness(img).enhance(factor)


def _contrast(factor):
    return lambda img: ImageEnhance.Contrast(img).enhance(factor)


def build_attacks():
    attacks = {"clean": lambda img: img}
    for q in (90, 70, 50, 30):
        attacks[f"jpeg_q{q}"] = _jpeg(q)
    for s in (0.75, 0.5, 0.25):
        attacks[f"resize_{s}"] = _resize(s)
    for c in (0.1, 0.2, 0.4):
        attacks[f"crop_{int(c*100)}pct"] = _center_crop(c)
    attacks["blur_r1"] = _blur(1)
    attacks["blur_r2"] = _blur(2)
    attacks["brightness_1.3"] = _brightness(1.3)
    attacks["contrast_0.7"] = _contrast(0.7)
    # combined chain: the realistic bad case
    attacks["resize0.5+jpeg50"] = lambda img: _jpeg(50)(_resize(0.5)(img))
    # platform simulators
    for name, fn in PLATFORMS.items():
        attacks[f"platform_{name}"] = fn
    return attacks


def run_sweep(codec, image_paths, out_csv):
    attacks = build_attacks()
    rows = []
    for path in image_paths:
        cover = Image.open(path).convert("RGB")
        wm_id = codec.new_id()
        marked = codec.embed(cover, wm_id)
        for attack_name, attack in attacks.items():
            attacked = attack(marked)
            result = codec.decode(attacked)
            rows.append({
                "image": Path(path).name,
                "attack": attack_name,
                "present": result.present,
                "id_match": result.wm_id == wm_id,
                "confidence": round(result.confidence, 4),
            })
            print(f"{Path(path).name:30s} {attack_name:22s} "
                  f"present={result.present} match={result.wm_id == wm_id}")

    out = Path(out_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    # per-attack summary
    print("\n=== decode rate per attack ===")
    by_attack = {}
    for r in rows:
        by_attack.setdefault(r["attack"], []).append(r["id_match"])
    for attack_name, matches in by_attack.items():
        rate = sum(matches) / len(matches)
        print(f"{attack_name:22s} {rate:6.1%}  ({sum(matches)}/{len(matches)})")
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", default="samples")
    ap.add_argument("--out", default="eval/results_baseline.csv")
    ap.add_argument("--encoding", default="BCH_SUPER")
    args = ap.parse_args()

    from watermark import TrustMarkCodec

    codec = TrustMarkCodec(encoding=args.encoding)
    paths = sorted(
        p for p in Path(args.images).iterdir()
        if p.suffix.lower() in (".jpg", ".jpeg", ".png")
    )
    if not paths:
        raise SystemExit(f"no images found in {args.images}")
    run_sweep(codec, paths, args.out)
