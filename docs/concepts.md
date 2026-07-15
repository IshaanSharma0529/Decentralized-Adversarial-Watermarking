# Concepts to learn (in the order they arise in this project)

## Watermarking & signal processing
1. **Classical watermarking** — LSB, DCT-domain, DWT-domain (background; read a survey, don't implement)
2. **Encoder–noise-layer–decoder architecture** — read the HiDDeN paper first (Zhu et al., ECCV 2018); everything modern builds on it
3. **Differentiable JPEG** — why real JPEG isn't differentiable (quantization rounding); DiffJPEG approximation; **MBRS trick**: alternate real and simulated JPEG per mini-batch (Jia et al., ACM MM 2021)
4. **Error-correcting codes** — BCH codes; payload vs redundancy trade-off (TrustMark: 100 total bits, BCH_SUPER leaves 40 data bits)
5. **JPEG internals** — chroma subsampling (4:2:0), quantization tables; why platforms re-encode at all (bandwidth/CDN cost)
6. **Perceptual quality metrics** — PSNR, SSIM, LPIPS; what "invisible" means numerically (target PSNR ≥ 38dB here)
7. **JND masking** — just-noticeable-difference: hiding bits where humans can't see them (textures, edges vs flat sky)

## Deep learning
8. **Adversarial examples & adversarial training** — you know the attack side from DRDO; here it's flipped: train the decoder to *resist* perturbation
9. **GAN-style critic loss** — an adversary that detects watermarks forces the encoder toward imperceptibility
10. **CLIP embeddings** — semantic space, cosine-similarity losses; used in our fingerprint fallback and (Phase 3) the semantic-drift loss
11. **Straight-through estimators** — passing gradients through non-differentiable ops (rounding, quantization)
12. **Diffusion-based removal attacks** — regeneration/DiffPure: denoise the image until the watermark washes out; the strongest known threat
13. **Perceptual hashing** — pHash/aHash/dHash (DCT low-frequency signatures) vs cryptographic hashing; collision behavior

## Blockchain
14. **Solidity basics** — storage vs events, mappings, `msg.sender`, custom errors, gas costs
15. **Hardhat workflow** — compile, test, deploy, verify on Polygonscan
16. **Polygon PoS / Amoy testnet** — faucets, EIP-1559 fees, chain IDs
17. **IPFS** — content addressing, CIDs, pinning services (Pinata), gateways
18. **Hash-on-chain / data-off-chain** — why you never store images on-chain (cost, immutability of mistakes, privacy)
19. **web3.py** — signing transactions locally, nonce management, reading events, ABIs

## Evaluation & research method
20. **WAVES / W-Bench protocols** — standardized attack suites; TPR@x%FPR, ROC curves for detection
21. **Threat modeling** — distortion (accidental, e.g. re-encoding) vs removal (intentional) vs forgery/ambiguity attacks (claiming someone else's image); each needs different defenses

## Reading order suggestion
HiDDeN → MBRS → TrustMark paper → WAVES → VINE → (for Phase 3) DiffJPEG code + Tree-Ring/ZoDiac for contrast.
