<div align="center">

# 📸 PhotoRevive

**Old photo restoration with latent-space triplet domain translation**

A from-scratch PyTorch re-implementation of Wan et al., *"Bringing Old Photos Back to Life"* (CVPR 2020, [arXiv:2004.09484](https://arxiv.org/abs/2004.09484)), with a full evaluation suite and a Streamlit web app.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.6-EE4C2C?logo=pytorch&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![Tests](https://img.shields.io/badge/tests-328-brightgreen)

**Ali Mobin** (23K-0622) · **Usman Ahmed** (23K-0820) · **Asfand Ahmed** (23K-0698)

</div>

---

## ✨ What it does

Old photographs suffer from two very different kinds of damage at once:

| Damage | Examples | What fixes it |
|---|---|---|
| **Unstructured** | grain, blur, fading, colour shift | local context (nearby pixels) |
| **Structured** | scratches, cracks, holes, dust | **global** context: borrow content from elsewhere in the image |

On top of that, a clean version of a real old photo never exists, so models must train on *synthetic* damage, and synthetic damage is not real damage (the **domain gap**).

PhotoRevive tackles both, following the paper:

1. **VAE1** encodes real old photos *and* synthetically damaged photos into one shared latent space. A latent discriminator makes the two indistinguishable.
2. **VAE2** encodes and decodes clean photos.
3. A **mapping network T** translates damaged latents into clean latents, using synthetic pairs only.
4. A **scratch detector** (U-Net) finds structured damage, and a **partial nonlocal block** in T's global branch fills it using undamaged regions anywhere in the image.

```
restored = G_Y( T( E_X(photo), mask ) )
```

![Architecture](Report/figures/architecture.jpg)

---

## 🖥️ Web app

![Web app](Report/figures/app_ui.png)

- **Single photo:** upload, crop/rotate, edit the damage mask with a brush, restore, then compare in a zoomable before/after slider and download.
- **Compare engines:** run several engines on the same photo, with timings.
- **Batch:** up to 20 photos at once, downloaded as a ZIP.
- **Results** and **About & Limitations** tabs.

| Engine | Needs trained weights |
|---|---|
| AI: latent C (local + global, default) | `vae1`, `vae2`, `map_full` |
| AI: latent B / D (ablations) | `vae1`, `vae2`, `map_local` / `map_nofuse` |
| AI: Pix2Pix | `pix2pix` |
| Classical (OpenCV scratch detection + Telea inpainting) | none |
| Enhance only (colour, contrast, sharpening) | none |

Engines whose weights are missing are hidden automatically.

---

## 🚀 Quick start

```bash
git clone https://github.com/AsfandAhmad/PhotoRevive.git
cd PhotoRevive/ReviveAl

python3.12 -m venv .venv && source .venv/bin/activate

# Install PyTorch first (CUDA build shown; use the CPU index URL if you have no GPU)
pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt

streamlit run Streamlit_Frontend.py        # → http://localhost:8501
```

> **Model weights are not in this repository** (they are too large for git). Without them the app runs the *Classical* and *Enhance only* engines. To enable the AI engines, put `vae1.pth`, `vae2.pth`, `map_full.pth`, `map_local.pth`, `map_nofuse.pth`, `pix2pix.pth` and `scratch_unet.pth` in `ReviveAl/checkpoints/`, or train them yourself (below).

### Train and evaluate from scratch

All commands run from `ReviveAl/`. Put the PASCAL VOC 2012 and DIV2K zips in `Dataset/` first.

```bash
# Data
python scripts/prepare_data.py
python scripts/make_test_set.py
python scripts/make_standin_real.py

# Train
python -m src.train.train_pix2pix --epochs 20 --decay-epochs 10
python -m src.train.train_vae --which vae2 --epochs 10 --decay-epochs 5
python -m src.train.train_vae --which vae1 --epochs 10 --decay-epochs 5
python -m src.train.train_scratch --epochs 6 --decay-epochs 3
sh scripts/run_mapping_seq.sh              # mapping variants B, C, D

# Restore + evaluate
python -m src.infer --in-dir datasets/div2k_test/x --out-dir outputs/ours_full/synthetic --t map_full --masks outputs/masks/synthetic_detected
python scripts/run_eval.py                 # → outputs/results.csv
python scripts/make_report_assets.py       # figures + tables

# Tests
python -m pytest tests -q
```

---

## 📊 Results

Synthetic test set: 100 DIV2K images at 256×256 with a random mix of defects. Higher PSNR/SSIM and lower LPIPS/FID are better.

| Method | PSNR ↑ | SSIM ↑ | LPIPS ↓ | FID ↓ |
|---|---|---|---|---|
| Damaged input | 21.33 | 0.677 | 0.402 | 147.8 |
| **A: Pix2Pix** | **24.11** | **0.769** | **0.238** | **104.0** |
| BM3D + Telea (GT masks) | 23.29 | 0.696 | 0.372 | 153.6 |
| Deep Image Prior | 20.04 | 0.589 | 0.522 | 205.2 |
| B: latent, local only | 19.47 | 0.619 | 0.322 | 179.3 |
| C: local + global (detector masks) | 19.94 | 0.628 | 0.314 | 177.0 |
| D: no mask fusion (detector masks) | 19.70 | 0.629 | 0.311 | 177.1 |

**What worked**

- ✅ The **global branch helps**: +0.47 dB on the standard set and **+0.90 to +1.15 dB** under heavy damage, matching the paper's ablation.
- ✅ **Mask-guided fusion helps**: up to +0.82 dB with accurate masks.
- ✅ **Latent alignment works**: the Wasserstein gap between real and synthetic latents fell by ~43% during VAE1 training (1.27 → 0.73).
- ✅ Scratch detector reaches **F1 0.69 / IoU 0.53** at the default threshold.

**What didn't (yet)**

- ❌ The latent model **does not beat Pix2Pix**. The main cause is an undertrained VAE2 (10 epochs vs. the paper's 100+), which caps reconstruction at 22.37 dB. A retrained VAE2 v2 reaches 24.37 dB, but the mapping network has not been retrained on it yet.
- ❌ No real old-photo dataset was available, so generalization to real photos is **unmeasured**. A synthetic stand-in was used instead.

The full analysis, all tables and 23 documented limitations are in [`PROJECT_GUIDE.md`](PROJECT_GUIDE.md).

---

## 🗂️ Repository layout

```
PhotoRevive/
├── README.md                     ← you are here
├── PROJECT_GUIDE.md              complete guide: every network, loss, table, limitation, Q&A
├── ReviveAl/                     the code
│   ├── Streamlit_Frontend.py     web app entry point
│   ├── app/                      UI (tabs, sidebar, JS compare slider and mask editor)
│   ├── src/
│   │   ├── degrade/              synthetic damage generator + masks
│   │   ├── data/                 datasets and fixed test set
│   │   ├── models/               VAE, mapping network, partial nonlocal, scratch U-Net, Pix2Pix
│   │   ├── train/                training scripts and losses
│   │   ├── eval/                 PSNR, SSIM, LPIPS, FID, BRISQUE, user-study tooling
│   │   ├── baselines/            DIP, BM3D + Telea, Pix2Pix inference
│   │   ├── infer.py / detect.py  restoration and scratch-detection CLIs
│   │   └── restoration_service.py  all web-app logic (no Streamlit code)
│   ├── scripts/                  data prep, training runners, evaluation, report assets
│   ├── tests/                    328 pytest tests
│   ├── configs/base.yaml         seeds, sizes, learning rates, loss weights, logging
│   ├── docs/REPORT.md            implementation report
│   └── GEN_AI_Implementation/    step-by-step build plan (steps 1–10)
├── Report/                       project report (PDF/HTML versions), build scripts, figures
├── video_lesson/                 generator for the narrated Urdu/Hindi lesson video
├── PhotoRevive_Lesson_Urdu_Hindi.mp4   the lesson video
└── PhotoRevive_Lesson_Urdu_Hindi.srt   its subtitles
```

---

## 🧪 Engineering

- **328 tests**, covering degradation determinism, model shapes, overfit sanity checks, the partial nonlocal block against an explicit-loop reference, 15 image formats in the app service, and logging rules.
- **Central logging** with rotating files and redaction of secrets, e-mail addresses and home paths. Uploaded file names and image content are never logged.
- **Reproducible**: one global seed, fixed-seed test corruption, and shared tensor contracts in [`ReviveAl/CONTRACT.md`](ReviveAl/CONTRACT.md).

---

## 📚 Documents

| Document | Description |
|---|---|
| [`Report/PhotoRevive_Project_Report.pdf`](Report/PhotoRevive_Project_Report.pdf) | Final project report |
| [`PROJECT_GUIDE.md`](PROJECT_GUIDE.md) | Full technical guide and evaluation prep |
| [`ReviveAl/GenAi_Project_Proposal.pdf`](ReviveAl/GenAi_Project_Proposal.pdf) | Original proposal |
| [`ReviveAl/Research_Paper.pdf`](ReviveAl/Research_Paper.pdf) | The paper we re-implemented |
| [`PhotoRevive_Lesson_Urdu_Hindi.mp4`](PhotoRevive_Lesson_Urdu_Hindi.mp4) | Narrated lesson video (Urdu/Hindi) |

---

## 🙏 Acknowledgements

Based on Z. Wan, B. Zhang, D. Chen, P. Zhang, D. Chen, J. Liao and F. Wen, *Bringing Old Photos Back to Life*, CVPR 2020. Training data from PASCAL VOC 2012 and DIV2K. All code in this repository was written from scratch by the team. The authors' released model was used only as an outside reference.
