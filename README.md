<div align="center">

# PhotoRevive

**Bring old, scratched and faded photos back to life**

An installable web app, built on our own PyTorch implementation of *Bringing Old Photos Back to Life* (Wan et al., CVPR 2020, [arXiv:2004.09484](https://arxiv.org/abs/2004.09484)).

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-2.6-EE4C2C?logo=pytorch&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)

**Ali Mobin** (23K-0622) · **Usman Ahmed** (23K-0820) · **Asfand Ahmed** (23K-0698)

![Restoring a photo](docs/screenshots/restore.jpg)

</div>

> The screenshots use a public-domain NASA portrait with damage added by us, restored by the OpenCV engine that runs without trained weights.

## Quick start

You need [Docker](https://docs.docker.com/get-docker/).

```bash
git clone https://github.com/AsfandAhmad/PhotoRevive.git
cd PhotoRevive/ReviveAl
docker compose up --build
```

Open **http://localhost:8000**. The first build downloads PyTorch, so it takes a while.

This runs the OpenCV engine. For more, add model files to `ReviveAl/checkpoints/`:

| To enable | Do this |
|---|---|
| Face restoration, upscaling, colorization | In a Python environment set up as in [WEB_APP.md](ReviveAl/docs/WEB_APP.md), run `python scripts/download_pretrained.py` (about 575 MB) |
| Our own AI engines | Copy in `pix2pix.pth`, `vae1.pth`, `vae2.pth`, `map_full.pth`, `map_local.pth`, `map_nofuse.pth` and `scratch_unet.pth`, or [train them](#train-and-evaluate). They are too large for this repository. |

The app hides whatever is not installed. Running without Docker, HTTPS and all settings: [ReviveAl/docs/WEB_APP.md](ReviveAl/docs/WEB_APP.md).

## What it can do

| | |
|---|---|
| ![Before and after slider](docs/screenshots/slider.jpg) | ![Damage mask editor](docs/screenshots/mask.jpg) |
| **Compare before and after** with a zoomable slider | **Correct the damage mask** with a brush |
| ![Scanning a print](docs/screenshots/scan.jpg) | ![Batch restore](docs/screenshots/batch.jpg) |
| **Scan a print**: crop, straighten, reduce glare | **Batch**: up to 20 photos, downloaded as a ZIP |
| ![Comparing engines](docs/screenshots/compare.jpg) | ![Results page](docs/screenshots/results.jpg) |
| **Compare engines** on the same photo | **Results**: our measured scores |

- **One-click restore** picks the settings from the photo. Manual settings are there too.
- **Optional extras:** face restoration, 2x/4x upscaling and colorization.
- **Live progress** from the server, with cancel and retry.
- **Works on phones** and can be installed like an app.

<p align="center">
  <img src="docs/screenshots/phone-result.jpg" width="260" alt="Restored photo on a phone">
  &nbsp;&nbsp;
  <img src="docs/screenshots/phone-tools.jpg" width="260" alt="Tools panel on a phone">
</p>

The app opens on a simple home screen that leads straight to Restore:

<p align="center"><img src="docs/screenshots/dashboard.jpg" width="420" alt="Home screen with a neon dragon"></p>

**Privacy:** photos stay in the server's memory and are deleted after one hour, or at once when you ask. File names and image content are never logged.

## How it works

Old photos have two kinds of damage. Grain, blur and fading can be fixed from nearby pixels. Scratches and holes need information from the rest of the picture. Clean versions of real old photos do not exist, so models must learn from synthetic damage, which differs from the real thing.

Following the paper:

1. **VAE1** encodes real and synthetically damaged photos into one shared latent space.
2. **VAE2** encodes and decodes clean photos.
3. A **mapping network** translates damaged latents into clean ones.
4. A **scratch detector** finds structured damage, and a **partial nonlocal block** fills it from undamaged areas.

![Architecture](Report/figures/architecture.jpg)

## Results

100 synthetic DIV2K test images at 256×256. Higher PSNR/SSIM and lower LPIPS/FID are better.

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

- The **global branch helps**: +0.47 dB on the standard set and **+0.90 to +1.15 dB** under heavy damage, matching the paper's ablation.
- **Mask-guided fusion helps**: up to +0.82 dB with accurate masks.
- **Latent alignment works**: the Wasserstein gap between real and synthetic latents fell by ~43% during VAE1 training (1.27 → 0.73).
- Scratch detector reaches **F1 0.69 / IoU 0.53** at the default threshold.

**What didn't (yet)**

- The latent model **does not beat Pix2Pix**. The main cause is an undertrained VAE2 (10 epochs vs. the paper's 100+), which caps reconstruction at 22.37 dB. A retrained VAE2 v2 reaches 24.37 dB, but the mapping network has not been retrained on it yet.
- No real old-photo dataset was available, so generalization to real photos is **unmeasured**. A synthetic stand-in was used instead.

The extras (GFPGAN, Real-ESRGAN, DDColor) are models by other authors and are not part of these scores. Full analysis and limitations: [PROJECT_GUIDE.md](PROJECT_GUIDE.md).

## Limitations

- Creases, folds and tears were not part of the training damage. Large missing areas are filled plausibly, not recovered.
- The OpenCV scratch detector misses some scratches and can mistake texture for damage. The mask brush helps.
- **Face restoration may change how a person looks**, and **colorization guesses colours**.
- Our AI engines work at up to 512 px on the long side.

## Train and evaluate

Run from `ReviveAl/`. Put the PASCAL VOC 2012 and DIV2K zips in `Dataset/` first. A CUDA GPU is strongly recommended.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt -r requirements-api.txt
```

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

There are 387 tests. Those that need datasets or trained weights are skipped when these are missing.

## Project layout

```
PhotoRevive/
├── ReviveAl/
│   ├── web/            web app interface (React, TypeScript, Tailwind)
│   ├── api/            web app server (FastAPI)
│   ├── src/            models, training, evaluation, restoration service
│   ├── scripts/        data preparation, training runs, evaluation, model download
│   ├── tests/          test suite
│   ├── third_party/    DDColor network definition (Apache-2.0)
│   └── docs/           web app guide, model licences, implementation report
├── docs/screenshots/   pictures in this README
├── Report/             project report and figures
├── PROJECT_GUIDE.md    full technical guide
└── video_lesson/       generator for the narrated lesson video
```

## Documents

- [Project report](Report/PhotoRevive_Project_Report.pdf) and [technical guide](PROJECT_GUIDE.md). The report and the video show the first version of the interface.
- [Web app guide](ReviveAl/docs/WEB_APP.md)
- [Original proposal](ReviveAl/GenAi_Project_Proposal.pdf) and [the paper](ReviveAl/Research_Paper.pdf)
- [Lesson video in Urdu/Hindi](PhotoRevive_Lesson_Urdu_Hindi.mp4)

## Credits and licences

Based on Z. Wan, B. Zhang, D. Chen, P. Zhang, D. Chen, J. Liao and F. Wen, *Bringing Old Photos Back to Life*, CVPR 2020. Training data: PASCAL VOC 2012 and DIV2K.

The optional extras use GFPGAN, Real-ESRGAN, DDColor and YuNet. **GFPGAN contains parts licensed for non-commercial use only**; see [MODEL_LICENSES.md](ReviveAl/docs/MODEL_LICENSES.md).
