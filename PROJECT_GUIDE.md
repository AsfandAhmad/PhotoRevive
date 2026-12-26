# PhotoRevive / ReviveAl: Complete Project Guide (Evaluation Prep)

> **Old photo restoration with latent-space triplet domain translation**, a from-scratch PyTorch re-implementation of
> Wan et al., *"Bringing Old Photos Back to Life"*, CVPR 2020 ([arXiv:2004.09484](https://arxiv.org/abs/2004.09484)).
>
> **Team:** Ali Mobin (23K-0622), Usman Ahmed (23K-0820), Asfand Ahmed (23K-0698)
> **Code:** [`ReviveAl/`](ReviveAl/) (GitHub: `alimobin28/ReviveAl`) · **Report drafts and figures:** [`Report/`](Report/)

This file explains the whole project in one place: the problem, the architecture, every network, every loss, the data, training, evaluation, the web app, the results, and the **limitations we will discuss in the presentation**. The last sections are a likely-questions list and a glossary.

---

## Table of contents

1. [The project in 60 seconds](#1-the-project-in-60-seconds)
2. [The problem and why it is hard](#2-the-problem-and-why-it-is-hard)
3. [Why this is a Generative AI project](#3-why-this-is-a-generative-ai-project)
4. [Architecture overview](#4-architecture-overview)
5. [Component deep-dive (with shapes and code locations)](#5-component-deep-dive)
6. [Loss functions (all the equations)](#6-loss-functions)
7. [Data and the synthetic degradation pipeline](#7-data-and-the-synthetic-degradation-pipeline)
8. [Training procedure](#8-training-procedure)
9. [Inference: how a photo is restored](#9-inference-how-a-photo-is-restored)
10. [Baselines and ablation variants](#10-baselines-and-ablation-variants)
11. [Evaluation metrics explained](#11-evaluation-metrics-explained)
12. [Results](#12-results)
13. [Analysis: why the latent model loses to Pix2Pix](#13-analysis-why-the-latent-model-loses-to-pix2pix)
14. [Limitations (presentation section)](#14-limitations-presentation-section)
15. [Web application](#15-web-application)
16. [Engineering: logging, tests, reproducibility](#16-engineering-logging-tests-reproducibility)
17. [How to run everything](#17-how-to-run-everything)
18. [Repository map](#18-repository-map)
19. [Likely evaluation questions and answers](#19-likely-evaluation-questions-and-answers)
20. [Glossary](#20-glossary)
21. [References](#21-references)

---

## 1. The project in 60 seconds

- **Goal:** take a scratched, noisy, blurry, faded old photograph and generate a clean version.
- **Core idea (from the paper):** don't translate damaged pixels to clean pixels directly. Instead:
  1. Train **VAE1** to encode both *real old photos* and *synthetically damaged photos* into one **shared latent space** (a latent discriminator makes the two indistinguishable).
  2. Train **VAE2** to encode and decode *clean photos*.
  3. Train a **mapping network T** that converts a "damaged" latent into a "clean" latent, using synthetic pairs only.
  4. Restore: `restored = G_Y( T( E_X(photo) ) )`.
- **Scratches and holes** get special treatment: a **scratch detector** (U-Net) predicts a defect mask, and T has a **global branch** with a **partial nonlocal block**, a mask-aware attention layer that fills damaged areas using information from undamaged areas anywhere in the image.
- **What we built:** everything from scratch. That covers the degradation generator, Pix2Pix baseline, both VAEs, latent discriminator, mapping network, partial nonlocal block, scratch detector, DIP and BM3D baselines, the full metric suite, user-study tooling, a web app (React + FastAPI), central logging and **387 automated tests**.
- **Honest headline result:** the pipeline works end to end, and the **global branch measurably helps** (+0.5 to +1.15 dB). However, **our latent model does not beat the simpler Pix2Pix baseline**, mainly because our VAE2 was undertrained (10 epochs vs. the paper's 100+). We also had **no real old-photo dataset**, so real-photo generalization is unmeasured.

---

## 2. The problem and why it is hard

### 2.1 Two kinds of damage

| Type | Examples | What restoring it needs | Our component |
|---|---|---|---|
| **Unstructured** | film grain/noise, blur, fading, colour shift | local context (nearby pixels) | **local branch** of T (residual blocks) |
| **Structured** | scratches, cracks, holes, dust, blotches | **global** context: copy plausible content from elsewhere | **global branch** of T (partial nonlocal attention) + scratch detector mask |

Old photos usually have **both at once** (mixed degradation), so a single filter can't handle them.

### 2.2 The domain gap (the central problem)

Supervised learning needs pairs: *(damaged, clean)*. For a real old photo, **the clean version does not exist**.
The workaround is to make synthetic damage on clean photos and train on those pairs. But:

> Synthetic damage ≠ real damage. A model trained on synthetic pairs can do well on the training data and fail on real photos.

This gap between the synthetic domain **X** and the real domain **R** is called the **domain gap**.

### 2.3 The paper's answer: triplet domain translation

There are three domains:

- **R**: real old photos (unpaired, no ground truth)
- **X**: synthetic damaged photos (paired with Y)
- **Y**: clean photos

The paper's insight is that **R and X can be made to look the same in latent space** even though they differ in pixel space. If `Z_R ≈ Z_X`, a mapping learned on synthetic pairs `Z_X → Z_Y` should also apply to real photos.

```
 Pixel space:     R  ≠  X        (domain gap)
 Latent space:   Z_R ≈ Z_X       (closed by shared VAE1 + latent discriminator)
                       │ T  (learned on synthetic pairs only)
                       ▼
                      Z_Y  ──G_Y──►  clean image
```

---

## 3. Why this is a Generative AI project

The project uses several of the core generative-model families:

| GenAI concept | Where it appears |
|---|---|
| **Variational Autoencoder (VAE)** | VAE1 and VAE2: encoder outputs `μ, log σ²`, reparameterization trick, KL to N(0, I), decoder *generates* images from latents |
| **Generative Adversarial Network (GAN)** | Image PatchGAN discriminators on VAE outputs, on Pix2Pix and on the mapping network output; LSGAN objective |
| **Adversarial domain alignment** | Latent discriminator `D_R,X` forces real and synthetic latents to share one distribution (like domain-adversarial training) |
| **Conditional image-to-image translation** | Pix2Pix baseline (conditional GAN + L1) |
| **Attention** | Partial nonlocal block = masked self-attention over latent positions |
| **Perceptual / feature-matching losses** | VGG19 features + discriminator features |
| **Generative inpainting** | Filling holes and scratches with plausible content |
| **Generative evaluation metrics** | FID (Fréchet Inception Distance), LPIPS, BRISQUE |
| **Image prior (untrained generator)** | Deep Image Prior baseline |

---

## 4. Architecture overview

### 4.1 Full architecture figure

![Triplet domain translation architecture](Report/figures/architecture.jpg)

*Left (Stage I): the two VAEs learn latent spaces. Right (Stage II): both VAEs are frozen and only the mapping network is trained. The blue path is inference.*

### 4.2 Two-stage training, one inference path

```mermaid
flowchart LR
    subgraph S1["Stage I: learn latent spaces"]
        R[Real photo r] --> E1[VAE1 encoder E_R,X]
        X[Synthetic damaged x] --> E1
        E1 --> Z[Z_X ≈ Z_R]
        Z --> DL{Latent discriminator D_R,X}
        Yc[Clean y] --> E2[VAE2 encoder E_Y] --> ZY[Z_Y] --> G2[VAE2 generator G_Y]
    end
    subgraph S2["Stage II: latent mapping (VAEs frozen)"]
        Zx[z_x] --> T[Mapping T: local + global branch]
        M[Scratch mask m] --> T
        T --> Zh[ẑ_y] --> G[G_Y frozen] --> Out[Restored image]
    end
```

### 4.3 Inference in one line

```
photo ─► (scratch detector ─► mask m)
      ─► E_X (VAE1 encoder, μ only) ─► z_x [64×64×64]
      ─► T(z_x, m) ─► ẑ_y
      ─► G_Y (VAE2 decoder) ─► restored photo
```

---

## 5. Component deep-dive

All tensors follow `ReviveAl/CONTRACT.md`:

| Item | Shape | Range |
|---|---|---|
| image | `[B, 3, 256, 256]` | `[-1, 1]` |
| mask | `[B, 1, 256, 256]` | `{0,1}`, 1 = defect |
| latent | `[B, 64, 64, 64]` (4× downsample, 64 channels) | unbounded |

> The paper does **not** specify the latent shape. `64×64×64` is our design choice: spatial latents keep location information, which the mask-guided fusion needs.

### 5.1 VAE (used for both VAE1 and VAE2): `src/models/vae.py`

Same architecture, different training data.

**Encoder `E`**
```
ReflectPad(3) → Conv 7×7 (3→64)   → InstanceNorm → ReLU        256×256
Conv 4×4 s2 (64→128)              → InstanceNorm → ReLU        128×128
Conv 4×4 s2 (128→256)             → InstanceNorm → ReLU         64×64
4 × ResBlock(256)                                                64×64
├─ Conv 3×3 (256→64) → μ
└─ Conv 3×3 (256→64) → log σ²  (clamped to [-20, 10] for stability)
```

**Reparameterization:** `z = μ + ε · exp(½ log σ²)`, with `ε ~ N(0, I)`. This keeps sampling differentiable.
At inference we use **μ only** (deterministic).

**Generator `G`** mirrors the encoder: Conv 3×3 (64→256) → 4 ResBlocks → 2 × ConvTranspose (upsample ×4) → Conv 7×7 → **Tanh** (output in [-1, 1]).

**ResBlock:** `x + [ReflectPad → Conv3×3 → IN → ReLU → ReflectPad → Conv3×3 → IN](x)`.

- **VAE1 (`E_R,X`, `G_R,X`)** is trained on synthetic damaged images `x` **and** real photos `r` (shared weights).
- **VAE2 (`E_Y`, `G_Y`)** is trained on clean images `y` only.

### 5.2 Latent discriminator `D_R,X`: `src/models/vae.py::LatentDiscriminator`

A small patch discriminator over the latent map `[B,64,64,64]`:
`Conv 4×4 s2 (64→128) → LReLU → Conv 4×4 s2 (128→256) → IN → LReLU → Conv 3×3 → IN → LReLU → Conv 3×3 → 1 logit map`.

It tries to tell whether a latent came from a **real** photo or a **synthetic** one. VAE1's encoder is trained to **fool it** (flipped labels), which pulls `Z_R` and `Z_X` together.

### 5.3 Image discriminators (PatchGAN): `src/models/pix2pix.py::PatchDiscriminator`

A 70×70 PatchGAN: it classifies overlapping patches as real or fake, so it judges **local texture realism**. It is used in three places:
1. VAE training (in_ch = 3): pushes reconstructions to look realistic, not blurry.
2. Pix2Pix (in_ch = 6): a conditional discriminator that sees `[input, output]` concatenated.
3. Mapping training (in_ch = 3): judges `G_Y(T(z_x))`. With `return_feats=True` it also returns intermediate features for feature matching.

### 5.4 Mapping network T: `src/models/mapping.py`

```
z_x [64ch] ─► Conv3×3 (64→128) + ReLU ─► F
                                        │
              ┌─────────────────────────┴──────────────────────────┐
              ▼                                                     ▼
     LOCAL branch                                          GLOBAL branch (C, D only)
     3 × ResBlock(128)                                     PartialNonLocal(F, m) → 3 × ResBlock(128)
              │                                                     │
              └──────────────── FUSION ─────────────────────────────┘
          C ("mask"):  F_fuse = (1 − m) · local + m · global      (paper eq. 10)
          D ("sum"):   F_fuse = 0.5 · (local + global)            (ablation: no mask guidance)
          B (local):   F_fuse = local
                                        │
                     Conv3×3 (128→64) ──┴─► + z_x  (residual)  ─► ẑ_y
```

- The **latent-size mask** is `max_pool2d(pixel_mask, 4)`: a latent cell counts as defective if *any* of its 4×4 pixels is.
- **Residual output** (`z + out(...)`): T learns the *correction* to the latent, not the latent itself. This makes optimization easier.
- At defect positions (m = 1) the output comes from the **global** branch. At clean positions (m = 0) it comes from the **local** branch.

### 5.5 Partial nonlocal block: `src/models/pnl.py` (paper eq. 7–9)

This is a self-attention layer in which **damaged positions are never used as keys or values**, so holes cannot "copy" garbage from other holes.

$$f_{ij} = \exp\left(\theta(F_i)^\top \phi(F_j)\right)$$
$$s_{ij} = \frac{(1-m_j)\, f_{ij}}{\sum_k (1-m_k)\, f_{ik}} \qquad \text{(softmax over non-defect positions only)}$$
$$O_i = \sum_j s_{ij}\, \mu(F_j)$$

- `θ, φ` are 1×1 convs (128 → 64 embedding); `μ` is a 1×1 conv (128 → 128).
- Implemented with `F.scaled_dot_product_attention(..., attn_mask=valid, scale=1.0)`. The `scale=1.0` follows the paper, which has no `1/√d` factor.
- If a sample is 100% masked, there is no valid context, so the NaNs are replaced with 0.
- A unit test checks the vectorized implementation against an **explicit loop** of the equations.
- **Cost:** attention is `HW × HW`. For a 256×256 image the latent is 64×64, so 4096² ≈ 16.8 M affinities. At 512×512 it is 16384² ≈ 268 M. This quadratic memory growth is **why the web app caps AI engines at 512 px**.

### 5.6 Scratch detector: `src/models/unet_scratch.py`

- A U-Net (base 32 channels, depth 4) with double-conv blocks, BatchNorm, max-pool down and transposed-conv up, plus skip connections.
- Output: a per-pixel defect **logit**; `sigmoid > threshold` gives the mask.
- **Focal loss** (α = 0.25, γ = 2): scratches are a tiny fraction of pixels (heavy class imbalance). Focal loss down-weights the easy background pixels so the model focuses on hard, thin scratches.
- Default threshold **0.3**, not 0.5, because 0.5 missed too many thin scratches (recall 0.49).

### 5.7 Pix2Pix baseline (variant A): `src/models/pix2pix.py`

- **Generator:** a U-Net with 8 downsampling blocks (256 → 1×1 bottleneck), skip connections, and dropout in the first 3 up blocks; Tanh output.
- **Discriminator:** a conditional 70×70 PatchGAN on `[x, y]` (6 channels).
- **Loss:** `LSGAN + 100 · L1` (the standard Pix2Pix weighting).
- It works directly in **pixel space** with no latent space and no domain alignment.

---

## 6. Loss functions

All GAN terms use **LSGAN** (least squares), which is more stable than the original log-loss GAN:

```
D loss:  ½ [ (D(real) − 1)² + D(fake)² ]
G loss:  ½ (D(fake) − 1)²
```

### 6.1 VAE loss (paper eq. 2), for each domain

$$\mathcal{L}_{VAE} = w_{KL}\cdot KL\big(\mathcal{N}(\mu,\sigma^2)\,\|\,\mathcal{N}(0,I)\big) + \alpha \cdot \lVert G(z) - \text{img} \rVert_1 + \mathcal{L}_{GAN}^{img}$$

- `α = 10` (from the paper)
- `w_KL = 0.01` is **our choice**, since the paper gives no value. **This turned out to matter a lot** (see §13).
- KL: `0.5 · mean(μ² + σ² − 1 − log σ²)`

### 6.2 Latent adversarial loss (paper eq. 3–4), VAE1 only

- **Discriminator:** `D(z_r) → 1`, `D(z_x) → 0`: `L_D = mean(D(z_x)²) + mean((1 − D(z_r))²)`
- **Encoder (flipped labels):** `L_enc = ½ mean((D(z_x) − 1)²) + ½ mean(D(z_r)²)`
  → the encoder makes synthetic latents look "real" and real latents look "synthetic", until the two are indistinguishable.

### 6.3 Mapping loss (paper eq. 5–6), with both VAEs frozen

$$\mathcal{L}_T = \lambda_1 \lVert T(z_x) - z_y \rVert_1 + \mathcal{L}_{GAN}\big(G_Y(T(z_x))\big) + \lambda_2 \,\mathcal{L}_{FM}$$

- `λ1 = 60`: latent L1 between the predicted latent and the clean image's latent `z_y = E_Y(y)`
- `λ2 = 10`: **feature matching** between `G_Y(T(z_x))` and `G_Y(z_y)`, as mean L1 over:
  - PatchGAN intermediate features, and
  - frozen **VGG19** features (relu1_1, relu2_1, relu3_1, relu4_1, relu5_1)
- The gradient flows **through the frozen decoder `G_Y`** into T. The VAE weights don't change.
- Training uses the **ground-truth** defect mask from the degradation pipeline. Inference uses the **detector's** mask.

### 6.4 Detector loss

Binary **focal loss**: `α_t · (1 − p_t)^γ · BCE`, with α = 0.25 and γ = 2.

### 6.5 Hyper-parameters (`ReviveAl/configs/base.yaml`)

| Parameter | Value |
|---|---|
| Optimizer | Adam, lr 2e-4, betas (0.5, 0.999) |
| Batch size | 8 |
| LR schedule | constant, then **linear decay to 0** (`linear_decay`) |
| α / λ1 / λ2 | 10 / 60 / 10 (paper) |
| KL weight | 0.01 (ours); 0.001 in `vae2_v2` |
| Seed | 1234 (global) |
| Image / crop size | 256 |

---

## 7. Data and the synthetic degradation pipeline

### 7.1 Datasets

| Purpose | Data | Notes |
|---|---|---|
| Training pairs (x, y) | **5,000 PASCAL VOC 2012** images → 4,500 train / 500 val | damaged **on the fly** (new random damage each epoch = augmentation) |
| Test set | **100 DIV2K** validation images | damaged **once** with fixed seeds; resized short side → 256, centre crop 256×256 |
| Heavy-damage test | the same 100 DIV2K images with **all four defects** on every image | `datasets/div2k_test_full` |
| "Real" photos `r` | **synthetic stand-in**: 700 train + 50 test from DIV2K train, with extra sepia, colour fading, vignette and different grain | `scripts/make_standin_real.py`. **Not real old photos** (see Limitations) |

### 7.2 Degradation generator: `src/degrade/degrade.py`

`degrade(y, rng) → (x, mask)`. It is fully deterministic given the numpy RNG, so it is reproducible.

| Defect | Probability | How it's generated |
|---|---|---|
| **Scratches** | 0.9 | Procedural: 3–25 random-walk polylines (curving paths), 1–2 px wide, plus dust specks, slightly blurred, then **elastic warp**. Blended with **add / lighten / screen** at opacity 0.4–1.0. Mask where `tex·opacity > 0.2` |
| **Holes** | 0.5 | 1–4 random polygon blobs, feathered with Gaussian blur, revealing a **procedural aged-paper texture** (multi-scale noise + fibres). Mask where `alpha > 0.5` |
| **Film grain** | 0.9 | Gaussian noise σ ∈ [4, 25], same across channels (monochrome grain) |
| **Blur** | 0.7 | Gaussian blur σ ∈ [0.5, 2.5] |

- No scratch or paper texture files were provided, so **both textures are generated procedurally**. This is a deviation from the paper, which used real scanned textures.
- Order: scratch → hole → grain → blur, so grain and blur also affect scratches, as in a real photo.
- **Train vs. val:** train uses fresh randomness every call. Val and test seed the RNG with `(seed, index)`, so they are fixed and reproducible (identical md5 on re-run).

---

## 8. Training procedure

### 8.1 Order of training

```
1. Pix2Pix (baseline A)          ── independent
2. VAE2 on clean y               ── learns the clean latent space Z_Y
3. VAE1 on x + r, with D_R,X     ── learns the shared latent space, aligned
4. Scratch detector              ── independent (synthetic masks)
5. Mapping T (B, C, D)           ── VAE1 + VAE2 FROZEN, trains only T (+ its image D)
```

### 8.2 One VAE1 training step (`src/train/train_vae.py`)

1. Encode and reconstruct a synthetic batch `x` and a real batch `r` with the same VAE.
2. Update the **image PatchGAN** (real images vs. reconstructions).
3. Update the **latent discriminator** (`z_r` → 1, `z_x` → 0).
4. Update the **VAE**: `Σ_domains [w_KL·KL + α·L1 + GAN_G] + L_enc(latent, flipped)`.
5. After each epoch: save a sample grid, compute **W(Z_R, Z_X)** on held-out data, and save a checkpoint.

### 8.3 One mapping step (`src/train/train_mapping.py`)

1. With `no_grad`: `z_x = E_X(x).μ`, `z_y = E_Y(y).μ`, `y_yy = G_Y(z_y)`.
2. `ẑ = T(z_x, m)`; `x_xy = G_Y(ẑ)` (with gradients).
3. Update D: real `y` vs. fake `x_xy`.
4. Update T: `60·L1(ẑ, z_y) + GAN + 10·FM(D feats + VGG feats of x_xy vs. y_yy)`.

### 8.4 Our training budget vs. the paper (GPU: one RTX 4000 Ada, shared between jobs)

| Model | Our epochs | Paper | Wall time (ours) |
|---|---|---|---|
| Pix2Pix | 20 (10 + 10 decay) | 100 + decay | |
| VAE2 | 10 (5 + 5 decay) | 100 + decay | ~77 min |
| VAE1 | 10 (5 + 5 decay) | 100 + decay | ~137 min |
| Mapping B / C / D | 5 each (3 + 2 decay) | 100 + decay | 36 / 17 / 17 min |
| Scratch detector | 6 (3 + 3 decay) | not stated | |
| VAE2 v2 (KL 0.001, continued) | +10 | n/a | ~22 min |

Mapping epochs were cut from 8 to 5 because running three jobs in parallel filled GPU memory. After that they ran **sequentially with identical budgets** to keep the comparison fair.

---

## 9. Inference: how a photo is restored

**CLI** (`src/infer.py`):

1. Pad the image to a multiple of 4 (reflect padding), because the latent is downsampled 4×.
2. Mask: from the detector (`src/detect.py`, threshold 0.3) or a ground-truth mask directory. It is max-pooled to latent size.
3. `restored = G_Y.decode( T( E_X.encode(x).μ , m ) )`
4. Crop the padding away and save the PNG.

Images are restored at **full size** (the network is fully convolutional plus attention), but memory grows quadratically because of the attention.

---

## 10. Baselines and ablation variants

| ID | Method | What it tests |
|---|---|---|
| **A** | **Pix2Pix** (pixel-space cGAN) | Is latent translation better than direct pixel translation? |
| **B** | Latent pipeline, **local branch only** | Base latent model, no structured-defect handling |
| **C** | Latent, **local + global**, **mask-guided fusion** (our full model) | Does global context help with scratches? |
| **D** | Latent, local + global, **average fusion** (no mask guidance) | Does the mask-guided fusion itself matter? |
| Seq. | **BM3D denoise → OpenCV Telea inpainting** (ground-truth masks) | Classical non-learned two-step pipeline |
| DIP | **Deep Image Prior**, blind, 400 iterations | Untrained-network prior, no training data |

- **EdgeConnect** was planned for the sequential baseline, but there were no pretrained weights and no budget to train it, so we used **Telea inpainting**.
- C and D are evaluated with both **detector masks** (realistic) and **ground-truth masks** (an upper bound on what a perfect detector would give).

---

## 11. Evaluation metrics explained

| Metric | Type | Better | What it measures | Caveat |
|---|---|---|---|---|
| **PSNR** (dB) | full-reference | ↑ | pixel-wise error (log of MSE) | rewards blurry "average" answers |
| **SSIM** | full-reference | ↑ | local structure, luminance, contrast | still low-level |
| **LPIPS** | full-reference, learned | ↓ | **perceptual** distance via deep features | closer to human judgement |
| **FID** | distribution | ↓ | Fréchet distance between Inception-feature Gaussians of outputs vs. real clean images | **noisy with only 100 images**; our own Fréchet implementation (pytorch-fid broke with the current scipy) |
| **BRISQUE** | no-reference | ↓ | natural-image statistics ("does it look natural") | **rewards smoothness**, not correctness. Used for "real" photos, which have no ground truth |
| **W(Z_R, Z_X)** | latent | ↓ | closed-form 2-Wasserstein distance between Gaussians fitted to per-image latent features (channel mean + std, 128-D) | our definition, **not numerically comparable to the paper** |
| **P / R / F1 / IoU** | segmentation | ↑ | scratch-detector mask quality, pooled over pixels | threshold picked on the test set |

**Why several metrics?** PSNR and SSIM favour smooth, conservative outputs, while GANs produce sharper but "invented" detail. LPIPS and FID capture perceptual quality. Reporting both kinds makes the comparison fair.

---

## 12. Results

### 12.1 Main table: synthetic test (100 DIV2K, 256×256, random defect mix)

| Method | PSNR ↑ | SSIM ↑ | LPIPS ↓ | FID ↓ |
|---|---|---|---|---|
| Damaged input | 21.33 | 0.677 | 0.402 | 147.8 |
| **A: Pix2Pix** | **24.11** | **0.769** | **0.238** | **104.0** |
| BM3D + Telea (GT masks) | 23.29 | 0.696 | 0.372 | 153.6 |
| Deep Image Prior | 20.04 | 0.589 | 0.522 | 205.2 |
| B: latent, local only | 19.47 | 0.619 | 0.322 | 179.3 |
| C: local + global (detector masks) | 19.94 | 0.628 | 0.314 | 177.0 |
| C: local + global (GT masks) | 20.19 | 0.640 | 0.299 | 169.6 |
| D: no mask fusion (detector masks) | 19.70 | 0.629 | 0.311 | 177.1 |
| D: no mask fusion (GT masks) | 19.68 | 0.629 | 0.310 | 177.0 |

### 12.2 Heavy damage: all 4 defects on every image

| Method | PSNR ↑ | SSIM ↑ | LPIPS ↓ | FID ↓ |
|---|---|---|---|---|
| Damaged input | 18.74 | 0.624 | 0.501 | 179.4 |
| **A: Pix2Pix** | **22.50** | **0.714** | **0.316** | **128.8** |
| BM3D + Telea (GT masks) | 20.89 | 0.605 | 0.480 | 196.2 |
| DIP | 18.06 | 0.532 | 0.595 | 224.2 |
| B: local only | 18.10 | 0.583 | 0.368 | 192.5 |
| C: local + global (detector) | 19.00 | 0.594 | 0.360 | 187.2 |
| C: local + global (GT) | 19.25 | 0.606 | 0.349 | 183.4 |
| D: no fusion (detector) | 18.45 | 0.592 | 0.357 | 187.7 |
| D: no fusion (GT) | 18.44 | 0.592 | 0.356 | 188.5 |

### 12.3 Ablation findings (the positives)

| Comparison | Standard set | Heavy-damage set | Conclusion |
|---|---|---|---|
| **B → C** (add global branch) | +0.47 dB (det.), +0.72 dB (GT) | **+0.90 dB (det.), +1.15 dB (GT)** | ✅ global branch + partial nonlocal **helps**, more so with more damage. This agrees with the paper's ablation |
| **D → C** (mask-guided fusion) | +0.24 dB (det.), +0.51 dB (GT) | **+0.54 dB (det.), +0.82 dB (GT)** | ✅ mask-guided fusion helps, especially with accurate masks |
| Detector vs. GT masks for C | −0.25 dB | −0.25 dB | a better detector would directly improve results |
| Latent models vs. input on LPIPS | 0.31–0.32 vs. 0.40 | 0.35–0.37 vs. 0.50 | perceptually better than the input, though worse on PSNR |

### 12.4 Latent alignment works (Wasserstein distance during VAE1 training)

| Epoch | 0 | 3 | 6 | 9 |
|---|---|---|---|---|
| W(Z_R, Z_X) ↓ | 1.27 | 0.98 | 0.77 | **0.73** |

The latent discriminator steadily **closed the domain gap by ~43%**. This is measured on the stand-in "real" photos.

### 12.5 Scratch detector (synthetic test)

| Threshold | Precision | Recall | F1 | IoU |
|---|---|---|---|---|
| 0.5 | 0.92 | 0.49 | 0.64 | 0.47 |
| **0.3 (default)** | 0.68 | 0.70 | **0.69** | **0.53** |

### 12.6 VAE round-trip diagnosis (the key negative-result evidence)

| Measurement (100 test images) | PSNR | SSIM |
|---|---|---|
| VAE2 round trip on **clean** images `G_Y(E_Y(y))` | **22.37** | 0.789 |
| VAE1 round trip on degraded images | 23.88 | 0.829 |
| VAE1 encoder → VAE2 decoder, **no T** | 11.89 | 0.287 |
| Full pipeline B | 19.47 | 0.619 |
| **VAE2 v2** (continued, KL 0.001) round trip on clean | **24.37** | **0.868** |

### 12.7 Stand-in "real" photos (BRISQUE, pipeline check only)

Input 44.5 · Pix2Pix 23.7 · Sequential 55.8 · DIP 61.4 · B 2.98 · C 4.25 · D 4.13.
**Don't read the latent scores as "better".** BRISQUE rewards smoothness, and the latent outputs are smooth and recoloured.

Qualitatively, the latent models **removed the sepia and fading** that the stand-in adds (a defect never seen in training), while Pix2Pix, DIP and BM3D **kept the sepia cast**. This hints at the paper's claim that latent translation generalizes better across a domain gap. It is suggestive only, because the stand-in is synthetic.

---

## 13. Analysis: why the latent model loses to Pix2Pix

1. **The VAE2 ceiling.** Any latent method outputs `G_Y(something)`. If `G_Y` can only rebuild a **perfectly clean** latent at 22.37 dB, no mapping can exceed roughly 22.4 dB. Pix2Pix scores 24.11 dB, so **the latent pipeline was capped below the baseline before T even ran.**
2. **T itself works.** Without T (VAE1 → VAE2 directly) the result is 11.89 dB. With T it is 19.47 dB, so T adds **+7.6 dB** and reaches **~87% of the VAE2 ceiling**.
3. **Root causes of the weak VAE2:**
   - **10 epochs vs. 100+** in the paper.
   - **KL weight 0.01** (our guess). A strong KL term forces the posterior towards N(0, I), which limits how much detail the latent carries and makes reconstructions blurry.
4. **Evidence for the fix:** we continued VAE2 training with **KL = 0.001** (`vae2_v2`). The clean round trip rose **22.37 → 24.37 dB** (SSIM 0.789 → 0.868), which is now **above** Pix2Pix's 24.11 dB. The ceiling has moved above the baseline. **The mapping networks have not yet been retrained and evaluated on `vae2_v2`** (`scripts/run_mapping_v2.sh`, in progress), so all result tables use the original v1 models.
5. **Pix2Pix has an easier job on synthetic data.** It is trained and tested on the *same* synthetic distribution and works in pixel space with skip connections, so it can copy fine detail straight through. The latent method's advantage, domain generalization, matters only on **real** photos, which we could not measure.

**One-sentence framing for the presentation:**
> "Our full model doesn't beat Pix2Pix on synthetic data. We traced the cause to the VAE2 reconstruction ceiling, fixed that ceiling (+2 dB) with a smaller KL weight, and confirmed the paper's two architectural claims: the global branch helps, and latent alignment closes the domain gap."

---

## 14. Limitations (presentation section)

### 14.1 Data limitations

| # | Limitation | Impact | What would fix it |
|---|---|---|---|
| L1 | **No real old-photo dataset.** The proposal needed 50 real test photos, ~60 annotated photos for the detector, and unlabeled real photos for VAE1; none were available | VAE1's "real" domain is a **synthetic stand-in**, so **the paper's central claim (generalization to real photos) is unmeasured** | Collect and scan real family or archive photos; annotate scratch masks |
| L2 | **Procedural textures** instead of real scanned scratch and paper textures | Synthetic damage only approximates real damage, which widens the domain gap | Use real texture scans as the paper did |
| L3 | **Creases, folds, tears, stains and colour fading** are not in the degradation model | The model never learned these, and on a real photo **creases were not removed** | Add crease, fold and tear generators and retrain |
| L4 | Test images are only **256×256** crops | Not representative of real scan resolutions | Multi-scale and patch-based evaluation |

### 14.2 Training and model limitations

| # | Limitation | Impact |
|---|---|---|
| L5 | **Short training**: 5–20 epochs vs. the paper's 100+, on one shared GPU | Every model is undertrained, especially VAE2 |
| L6 | **VAE2 reconstruction ceiling** (22.37 dB) | Caps all latent variants below Pix2Pix (§13) |
| L7 | **KL weight not given by the paper** and chosen by us (0.01) | Too strong; v2 with 0.001 is much better, but T is not retrained on it yet |
| L8 | **Single training run per model**, no repeated seeds | Differences below ~0.2 dB are not statistically reliable |
| L9 | **No latent-discriminator ablation** (VAE1 without `D_R,X` not trained) | We can't reproduce the paper's Table 3 comparison |
| L10 | Scratch detector **trained only on synthetic data**, never fine-tuned on real annotations; **recall is modest** (0.70) and **the threshold was tuned on the test set** | Detector masks cost ~0.25 dB vs. GT masks; detector numbers are slightly optimistic |
| L11 | **No face-enhancement stage** (the official release has one) | **Faces get smeared**, which is very visible in family photos |
| L12 | GAN/VAE training **instability** was not stress-tested | We saw no collapse, but didn't test robustness |
| L13 | The paper's known weakness on **complex shading** is not addressed | |

### 14.3 Evaluation limitations

| # | Limitation | Impact |
|---|---|---|
| L14 | **FID on 100 images is noisy** (FID needs thousands for stable estimates) | Treat FID differences as rough |
| L15 | **BRISQUE rewards smoothness**, not correct restoration | The latent models' "great" BRISQUE scores are misleading |
| L16 | Our Wasserstein latent-gap definition **differs from the paper's** | Not numerically comparable to the paper's Table 3 |
| L17 | **User study not run** (tooling built and tested; no participants recruited) | No human-judgement evidence |
| L18 | **EdgeConnect baseline replaced** by BM3D + Telea | Weaker sequential baseline than planned |

### 14.4 Real-world / application limitations

| # | Limitation | Impact |
|---|---|---|
| L19 | **One informal real-photo test was poor**: wide horizontal creases stayed, faces were smeared, and a pink streak appeared (possibly a colour artifact) | Synthetic scores ≠ real-photo quality |
| L20 | **AI engines capped at 512 px** (partial nonlocal attention memory is O((HW)²)) | High-resolution scans are downscaled; enlarging back adds no detail |
| L21 | **Model weights are not in the repo** (git-ignored) | Without `checkpoints/`, the app only offers the OpenCV and enhancement engines |
| L22 | App: mask painting needs a pointer; batch mode uses the automatic mask only; history is lost on reload; real phones, Firefox and Safari not verified | Usability limits |
| L23 | DataLoader worker processes don't write to the log files | Minor observability gap |

### 14.5 Future work (to close the limitations)

1. **Retrain T (B, C, D) on `vae2_v2`** and re-evaluate. This is the most direct path to beating Pix2Pix.
2. Collect a **real old-photo dataset**: use it for VAE1's real domain, fine-tune the detector, test, and run the user study.
3. Add **crease, fold, tear and colour-fading** degradations.
4. Train for the **full paper budget** with several seeds.
5. Run the **VAE1-without-latent-discriminator** ablation (paper Table 3 style).
6. Add a **face-enhancement** stage.
7. Use patch-based or memory-efficient attention for **high-resolution** inputs.

---

## 15. Web application

**Run:** `cd ReviveAl && docker compose up --build`, then open http://localhost:8000. Details: [ReviveAl/docs/WEB_APP.md](ReviveAl/docs/WEB_APP.md). (The project report shows the first version of the interface, built with Streamlit.)

![Web app UI](docs/screenshots/restore.jpg)

### 15.1 Structure

- `web/`: the interface (React, TypeScript, Tailwind), installable as an app
- `api/`: the server (FastAPI): uploads, background jobs with live progress, cancel, one-hour deletion, rate limits
- `src/restoration_service.py`: **all restoration logic, no web code**, so it is testable in isolation

### 15.2 Engines

| Engine | What it does | Needs weights |
|---|---|---|
| AI: latent C (default) | VAE1 → T (local + global) → VAE2, uses the mask | vae1, vae2, map_full |
| AI: latent B / D | variants B / D | vae1, vae2, map_local / map_nofuse |
| AI: Pix2Pix | baseline A (mask inpainted with Telea first, since Pix2Pix takes no mask) | pix2pix |
| Classical | OpenCV morphological scratch detection (top-hat/black-hat) + Telea inpainting | none |
| Enhance only | colour, contrast and sharpening only | none |

Engines without weights are hidden automatically.

### 15.3 Restore pipeline

```
validate upload (by content; ~15 formats, ≤25 MB, EXIF rotation, 16-bit, animated GIF first frame)
 → crop / rotate / flip
 → fit to working size (AI ≤ 512 px, classical ≤ 1600 px)
 → damage mask (AI detector, else OpenCV heuristic; or the user's brush-edited mask)
 → engine
 → optional denoise (non-local means) → gray-world white balance → contrast/brightness/saturation/sharpen
 → blend with original ("strength") → optional resize back → PNG/JPEG download
```

### 15.4 Features

One-click restore · zoomable before/after slider · **mask editor** (brush add/erase, undo, reset) · crop/rotate/flip · compare engines side by side with timings · batch (≤ 20 files → ZIP) · phone scan (crop, straighten, deglare) · optional face restoration, upscaling and colorization with pretrained models by other authors · live progress with cancel and retry · thumbs up/down · installable (PWA) · Results and About pages.

---

## 16. Engineering: logging, tests, reproducibility

- **Tests: 387** (`python -m pytest tests -q`). They cover:
  - degradation determinism, dataset splits and no overlap
  - VAE, mapping, Pix2Pix and detector shapes, plus overfit sanity tests
  - **the partial nonlocal block against an explicit-loop implementation of eq. 7–9**
  - restoration service: 15 image formats, 9 colour modes, all engines
  - logging rules: no `print`, every module has a logger, no silent `except: pass`, uploaded file names never logged
  - user-study tooling
- **Central logging** (`src/logging_config.py`): rotating files in `logs/`, console output, levels from `configs/base.yaml` or `PHOTOREVIVE_LOG_*` env vars, **redaction of secrets, e-mails and the home path**, and a CRITICAL-level hook for uncaught exceptions.
- **Reproducibility:** one global seed (1234); fixed-seed test corruption (md5 identical on re-run); `CONTRACT.md` defines the shared tensor shapes and APIs; result tables are regenerated by scripts; v1 checkpoints were backed up before the v2 experiments.
- **Privacy:** the app never logs uploaded file names or image content; usage statistics are off; the server listens on localhost only.

---

## 17. How to run everything

All commands run from `ReviveAl/`.

```bash
# 0. Install (Python 3.12 + CUDA GPU). Install CUDA torch FIRST, then check it wasn't replaced by a CPU build.
pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
python -c "import torch; print(torch.cuda.is_available())"   # must print True

# 1. Data (put VOC 2012 + DIV2K zips in Dataset/)
python scripts/prepare_data.py
python scripts/make_test_set.py
python scripts/make_standin_real.py

# 2. Train
python -m src.train.train_pix2pix --epochs 20 --decay-epochs 10
python -m src.train.train_vae --which vae2 --epochs 10 --decay-epochs 5
python -m src.train.train_vae --which vae1 --epochs 10 --decay-epochs 5
python -m src.train.train_scratch --epochs 6 --decay-epochs 3
sh scripts/run_mapping_seq.sh                 # B, C, D one after another

# 2b. Improved VAE2 + mapping on top of it
python -m src.train.train_vae --which vae2 --init vae2 --name vae2_v2 --kl-weight 0.001 --epochs 10 --decay-epochs 5
python scripts/vae_roundtrip.py --vae1 vae1 --vae2 vae2_v2
sh scripts/run_mapping_v2.sh

# 3. Restore + evaluate
python -m src.detect --in-dir datasets/real_standin/test --out-dir outputs/masks/real
python -m src.infer --in-dir datasets/div2k_test/x --out-dir outputs/ours_full/synthetic --t map_full --masks outputs/masks/synthetic_detected
python scripts/run_eval.py                    # → outputs/results.csv
sh scripts/run_full_defects.sh                # heavy-damage table
python scripts/make_report_assets.py          # figures + tables → outputs/report/

# 4. Tests and app
python -m pytest tests -q
docker compose up --build
```

> ⚠️ **Demo check before the evaluation:** `checkpoints/` is git-ignored and **empty in this clone**. Without the `.pth` files the app only shows the *Classical* and *Enhance only* engines. Copy the trained weights (`vae1.pth`, `vae2.pth`, `map_full.pth`, `map_local.pth`, `map_nofuse.pth`, `pix2pix.pth`, `scratch_unet.pth`) from the training machine into `ReviveAl/checkpoints/` before demoing.

---

## 18. Repository map

```
GEN_AI_Project/
├── README.md                      ← this file
├── Report/                        report drafts (6-page, 8-page, long), build scripts, figures
│   └── figures/                   architecture.jpg, app_ui.png, real_world_result.png, code_*.png
└── ReviveAl/                      the code repository
    ├── web/                       web app interface (React)
    ├── api/                       web app server (FastAPI)
    ├── src/
    │   ├── degrade/degrade.py     synthetic damage + masks
    │   ├── data/datasets.py       PairedDataset, RealDataset, FixedTestSet
    │   ├── models/
    │   │   ├── vae.py             VAE (encoder/generator), ResBlock, LatentDiscriminator
    │   │   ├── mapping.py         MappingNetwork T (local/global, fusion)
    │   │   ├── pnl.py             PartialNonLocal (masked attention)
    │   │   ├── unet_scratch.py    scratch detector
    │   │   └── pix2pix.py         U-Net G + PatchGAN D
    │   ├── train/                 train_vae, train_mapping, train_pix2pix, train_scratch, losses, common
    │   ├── eval/                  metrics, evaluate, user_study
    │   ├── baselines/             DIP, BM3D + Telea, Pix2Pix inference
    │   ├── infer.py               latent restoration CLI
    │   ├── detect.py              detector → masks
    │   ├── restoration_service.py all web-app logic
    │   └── logging_config.py      central logging
    ├── scripts/                   data prep, test sets, run_*.sh, eval, report assets, vae_roundtrip
    ├── tests/                     387 pytest tests
    ├── configs/base.yaml          seed, sizes, lr, loss weights, logging
    ├── docs/REPORT.md             full implementation report
    ├── GEN_AI_Implementation/     step-by-step plan (step_01 … step_10)
    ├── CONTRACT.md                shared tensor shapes + APIs
    ├── todo.md                    progress tracker
    └── Revive_AI_Project_Report.pdf, GenAi_Project_Proposal.pdf, Research_Paper.pdf
```

---

## 19. Likely evaluation questions and answers

**Q: Why use a latent space at all instead of pixel-to-pixel translation?**
A: Real and synthetic damage differ in pixels but can be made to share one *compact* representation. Aligning them in latent space (a shared VAE1 plus a latent discriminator) lets a mapping trained only on synthetic pairs transfer to real photos. Pixel-space models like Pix2Pix overfit to the synthetic damage distribution.

**Q: Why a VAE and not a plain autoencoder?**
A: The KL term makes the latent space **smooth and regularized** (close to a Gaussian), so the two domains can be pushed into one compact distribution and small latent changes give sensible images. The cost is that too much KL weight makes reconstructions blurry, which is exactly what we observed.

**Q: Why does VAE1 encode both real and synthetic images with shared weights?**
A: Shared weights put both domains in the same coordinate system. The latent discriminator then removes the remaining domain-specific cues.

**Q: Why are the VAEs frozen when training T?**
A: That is how the paper does it. T must map into a *fixed* target space `Z_Y`. If `G_Y` kept changing, the target would move. Freezing also makes training cheaper and more stable.

**Q: What does the partial nonlocal block do that a convolution can't?**
A: A convolution sees only a local window, so inside a large hole or along a long scratch every neighbour is also damaged. The nonlocal block attends to **all positions in the image**, and the *partial* version **excludes damaged positions as sources**, so it fills defects only with information from clean regions.

**Q: Why is there mask-guided fusion instead of just using the global branch everywhere?**
A: Clean regions only need light, local correction (noise and blur). Using the global branch there could pull in unrelated content. `(1 − m)·local + m·global` uses each branch where it is appropriate. Ablation D vs. C shows +0.5 to +0.8 dB with good masks.

**Q: Why is your model worse than Pix2Pix?**
A: See §13. VAE2 could only reconstruct clean images at 22.37 dB, below Pix2Pix's 24.11 dB, so the latent path had a lower ceiling. T itself recovers 87% of that ceiling. With a smaller KL weight we raised the ceiling to 24.37 dB, and the next step is retraining T on that model.

**Q: Then what did the latent approach achieve?**
A: (1) Latent alignment: W(Z_R, Z_X) fell from 1.27 to 0.73. (2) The global branch and mask fusion help as the paper claims. (3) Better LPIPS than the input. (4) On the stand-in photos, the latent models removed a sepia cast never seen in training, while pixel methods kept it. That is a hint of better generalization.

**Q: Why focal loss for the detector?**
A: Scratches cover a tiny fraction of pixels. Plain BCE would be dominated by easy background pixels. Focal loss `(1 − p_t)^γ` down-weights easy examples.

**Q: Why threshold 0.3?**
A: At 0.5 precision was 0.92 but recall only 0.49, so it missed thin scratches. 0.3 balances them (F1 0.64 → 0.69). The caveat is that it was picked on the test set.

**Q: Why LSGAN?**
A: A least-squares loss gives non-saturating gradients and more stable training than the original log-loss GAN. It is also the paper's choice.

**Q: Why feature matching and VGG losses in T?**
A: Latent L1 alone gives blurry decodes. Matching discriminator and VGG feature statistics encourages perceptually realistic texture.

**Q: Why 512 px max in the app?**
A: Attention over the 4×-downsampled latent is O((HW)²) in memory. 512 px means a 128×128 latent, which is about 268 M attention entries.

**Q: Is FID reliable here?**
A: Not very. With 100 images FID is high-variance, so we report it alongside PSNR, SSIM and LPIPS.

**Q: What did you use instead of real photos?**
A: A stand-in: DIV2K images with our degradation plus sepia, fading, vignette and different grain. It tests that the pipeline runs and that alignment works, but it says nothing about true real-photo quality. We tried one real photo informally, and the result was poor (creases, smeared faces).

**Q: What's different from the official Microsoft implementation?**
A: We wrote everything from scratch (the official model is only a reference). Our latent shape (64×64×64) is our own choice. Our textures are procedural. The KL weight is ours. We have no face enhancement. Training was 5–10× shorter. Our sequential baseline uses Telea instead of EdgeConnect.

**Q: How do you know the attention implementation is correct?**
A: A unit test compares the vectorized `scaled_dot_product_attention` version against a direct loop of eq. 7–9, including the all-masked edge case.

---

## 20. Glossary

| Term | Meaning |
|---|---|
| **Domain gap** | Distribution difference between training data (synthetic) and deployment data (real) |
| **Latent space** | The compressed representation produced by an encoder |
| **VAE** | Autoencoder whose encoder outputs a distribution (μ, σ); trained with reconstruction + KL |
| **Reparameterization trick** | `z = μ + σ·ε` lets gradients flow through random sampling |
| **KL divergence** | Measures how far the latent distribution is from N(0, I); a regularizer |
| **GAN / LSGAN** | Generator vs. discriminator game; LSGAN uses a squared-error objective |
| **PatchGAN** | Discriminator that classifies local patches, judging texture realism |
| **Latent discriminator** | Discriminator on latent codes, used here for domain alignment |
| **Nonlocal block** | Self-attention over all spatial positions |
| **Partial nonlocal** | Nonlocal attention that ignores masked (damaged) positions |
| **Mask-guided fusion** | Per-pixel blend of the two branches using the defect mask |
| **Feature matching** | Loss that matches intermediate network features of fake and reference images |
| **Focal loss** | BCE variant that focuses on hard examples; good for class imbalance |
| **Telea inpainting** | Classical fast-marching inpainting algorithm (OpenCV) |
| **BM3D** | Classical block-matching 3-D denoiser |
| **DIP** | Deep Image Prior: an untrained CNN fitted to one image acts as a prior |
| **PSNR / SSIM / LPIPS / FID / BRISQUE** | See §11 |
| **Ablation** | Removing one component at a time to measure its contribution |
| **GT mask** | Ground-truth defect mask (known exactly for synthetic damage) |

---

## 21. References

1. Z. Wan, B. Zhang, D. Chen, P. Zhang, D. Chen, J. Liao, F. Wen, "Bringing Old Photos Back to Life," CVPR 2020. arXiv:2004.09484.
2. Microsoft official code: https://github.com/microsoft/Bringing-Old-Photos-Back-to-Life
3. P. Isola et al., "Image-to-Image Translation with Conditional Adversarial Networks" (Pix2Pix), CVPR 2017.
4. D. Kingma, M. Welling, "Auto-Encoding Variational Bayes," ICLR 2014.
5. X. Mao et al., "Least Squares Generative Adversarial Networks," ICCV 2017.
6. X. Wang et al., "Non-local Neural Networks," CVPR 2018.
7. T.-Y. Lin et al., "Focal Loss for Dense Object Detection," ICCV 2017.
8. D. Ulyanov et al., "Deep Image Prior," CVPR 2018.
9. K. Dabov et al., "Image Denoising by Sparse 3-D Transform-Domain Collaborative Filtering" (BM3D), TIP 2007.
10. A. Telea, "An Image Inpainting Technique Based on the Fast Marching Method," 2004.
11. R. Zhang et al., "The Unreasonable Effectiveness of Deep Features as a Perceptual Metric" (LPIPS), CVPR 2018.
12. M. Heusel et al., "GANs Trained by a Two Time-Scale Update Rule Converge to a Local Nash Equilibrium" (FID), NeurIPS 2017.

---

*Further detail: [`ReviveAl/docs/REPORT.md`](ReviveAl/docs/REPORT.md) (full report), [`ReviveAl/todo.md`](ReviveAl/todo.md) (progress log), [`ReviveAl/CONTRACT.md`](ReviveAl/CONTRACT.md) (interfaces), [`ReviveAl/Revive_AI_Project_Report.pdf`](ReviveAl/Revive_AI_Project_Report.pdf) (final report).*
