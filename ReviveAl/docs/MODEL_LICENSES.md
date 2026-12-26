# Licences of the optional pretrained models

These models are by other authors. They are not in this repository; `scripts/download_pretrained.py` fetches them. This is a summary of what the published licence files say, not legal advice.

| Feature | Model | Licence | Limits |
|---|---|---|---|
| Face restoration | [GFPGAN](https://github.com/TencentARC/GFPGAN) v1.4 | Apache-2.0, **except listed third-party parts** | The licence file includes StyleGAN2 code under an NVIDIA licence that allows non-commercial use only, and DFDNet code under CC BY-NC-SA 4.0. **Treat it as non-commercial** unless you get legal advice. |
| Upscaling | [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) general x4v3 | BSD-3-Clause | Keep the copyright notice. |
| Colorization | [DDColor](https://github.com/piddnad/DDColor) tiny | Apache-2.0 | Trained on ImageNet, whose images have their own terms. Model code is in `third_party/ddcolor/` with its licence. |
| Face detection | [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | MIT | Keep the copyright notice. |
| Model loader | [spandrel](https://github.com/chaiNNer-org/spandrel) | MIT | |

CodeFormer was considered and not used: its S-Lab licence allows non-commercial use only.

For commercial use, leave face restoration out: `python scripts/download_pretrained.py upscale colorize`. The app hides features whose files are missing.
