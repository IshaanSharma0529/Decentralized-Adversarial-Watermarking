"""Streamlit demo: embed -> register -> verify, plus a social-media
survival playground.

Run:  streamlit run app/demo.py
"""

import io
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv

load_dotenv()

import streamlit as st
from PIL import Image

from watermark import TrustMarkCodec
from fingerprint import compute_fingerprint
from attacks.social_sim import PLATFORMS

st.set_page_config(page_title="Decentralized Adversarial Watermarking", page_icon="🔏", layout="wide")
st.title("🔏 Decentralized Adversarial Watermarking")
st.caption("Invisible watermark + Polygon registry — built to survive social-media re-encoding")


@st.cache_resource
def get_codec():
    return TrustMarkCodec()


def get_registry():
    from chain.client import RegistryClient

    return RegistryClient()


tab_embed, tab_verify, tab_survival = st.tabs(["Embed & Register", "Verify", "Survival Playground"])

with tab_embed:
    up = st.file_uploader("Original image", type=["png", "jpg", "jpeg"], key="embed")
    if up:
        img = Image.open(up).convert("RGB")
        col1, col2 = st.columns(2)
        col1.image(img, caption="Original", use_container_width=True)
        if st.button("Embed watermark"):
            codec = get_codec()
            wm_id = codec.new_id()
            marked = codec.embed(img, wm_id)
            st.session_state["marked"] = marked
            st.session_state["wm_id"] = wm_id
        if "marked" in st.session_state:
            col2.image(st.session_state["marked"], caption=f"Watermarked (ID {st.session_state['wm_id']})",
                       use_container_width=True)
            buf = io.BytesIO()
            st.session_state["marked"].save(buf, format="PNG")
            st.download_button("Download watermarked PNG", buf.getvalue(),
                               file_name="watermarked.png", mime="image/png")
            if st.button("Register on Polygon Amoy"):
                try:
                    from ipfs_store.pinata import build_manifest, pin_manifest

                    reg = get_registry()
                    fp = compute_fingerprint(st.session_state["marked"], image_bytes=buf.getvalue())
                    cid = pin_manifest(build_manifest(
                        reg.account.address, st.session_state["wm_id"], fp,
                        datetime.now(timezone.utc).isoformat()))
                    tx = reg.register(st.session_state["wm_id"], fp.sha256, fp.phash, cid)
                    st.success(f"Registered — tx 0x{tx.removeprefix('0x')}")
                    st.markdown(f"[View on Polygonscan](https://amoy.polygonscan.com/tx/0x{tx.removeprefix('0x')}) · IPFS CID `{cid}`")
                except Exception as e:
                    st.error(f"Registration failed: {e}")

with tab_verify:
    up2 = st.file_uploader("Suspect image (e.g. downloaded from social media)",
                           type=["png", "jpg", "jpeg", "webp"], key="verify")
    if up2 and st.button("Verify ownership"):
        img2 = Image.open(up2).convert("RGB")
        st.image(img2, width=360)
        codec = get_codec()
        result = codec.decode(img2)
        if result.present:
            st.success(f"Tier 1 — watermark recovered: ID `{result.wm_id}` (strong ownership evidence)")
            try:
                rec = get_registry().lookup(result.wm_id)
                if rec:
                    st.markdown(
                        f"**Owner:** `{rec.owner}`  \n"
                        f"**Registered:** {datetime.fromtimestamp(rec.timestamp, timezone.utc)}  \n"
                        f"**Manifest:** [ipfs://{rec.ipfs_cid}](https://gateway.pinata.cloud/ipfs/{rec.ipfs_cid})")
                else:
                    st.warning("Watermark present but no on-chain record found.")
            except Exception as e:
                st.warning(f"Registry lookup unavailable: {e}")
        else:
            st.warning("No watermark recovered. Tier-2 similarity fallback requires registry "
                       "access and proves visual similarity ONLY, never authorship.")

with tab_survival:
    st.markdown("Embed a watermark, then run it through simulated platform pipelines "
                "and see if it survives.")
    up3 = st.file_uploader("Image", type=["png", "jpg", "jpeg"], key="survival")
    if up3 and st.button("Run survival test"):
        codec = get_codec()
        img3 = Image.open(up3).convert("RGB")
        wm_id = codec.new_id()
        marked = codec.embed(img3, wm_id)
        rows = []
        cols = st.columns(len(PLATFORMS))
        for col, (name, attack) in zip(cols, PLATFORMS.items()):
            attacked = attack(marked)
            res = codec.decode(attacked)
            ok = res.wm_id == wm_id
            col.image(attacked, caption=name, use_container_width=True)
            col.markdown("✅ survived" if ok else "❌ destroyed")
            rows.append((name, ok))
        st.markdown(f"**Survived {sum(ok for _, ok in rows)}/{len(rows)} simulated pipelines** (ID `{wm_id}`)")
