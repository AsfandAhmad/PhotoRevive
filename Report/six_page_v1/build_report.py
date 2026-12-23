"""Builds the short (6-page) PhotoRevive_Project_Report.html; print it to PDF with headless Chrome.

Numbers are copied from ReviveAl/docs/REPORT.md. The earlier 22-page version is in long_version/.
"""
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
INK, INK2 = "#191919", "#555555"


def pipeline_diagram():
    box = lambda x, y, w, t, sub="", fill="#f4f6fa": (
        f'<rect x="{x}" y="{y}" width="{w}" height="46" rx="6" fill="{fill}" stroke="#7a8699"/>'
        f'<text x="{x+w/2}" y="{y+(20 if sub else 28)}" text-anchor="middle" font-size="12.5" fill="{INK}">{t}</text>'
        + (f'<text x="{x+w/2}" y="{y+36}" text-anchor="middle" font-size="10.5" fill="{INK2}">{sub}</text>' if sub else ""))
    arrow = lambda x1, y1, x2, y2, dash=False: (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#4a5568" stroke-width="1.4" marker-end="url(#ah)"'
        + (' stroke-dasharray="4 3"' if dash else "") + "/>")
    s = ['<svg viewBox="0 0 700 230" width="100%" role="img" aria-label="Pipeline diagram">',
         '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#4a5568"/></marker></defs>']
    s.append(box(10, 10, 110, "Real photo r", "domain R"))
    s.append(box(10, 80, 110, "Synthetic x", "domain X"))
    s.append(box(160, 45, 110, "Encoder E_R,X", "VAE1"))
    s.append(box(310, 45, 110, "Mapping T", "local + global"))
    s.append(box(460, 45, 110, "Generator G_Y", "VAE2"))
    s.append(box(600, 45, 90, "Restored", "image"))
    s.append(box(160, 165, 110, "Latent disc.", "D_R,X", "#fdf3ec"))
    s.append(box(310, 165, 110, "Scratch U-Net", "mask m", "#fdf3ec"))
    s.append(box(10, 165, 110, "Clean y", "domain Y"))
    s.append(box(460, 165, 110, "Encoder E_Y", "VAE2"))
    s += [arrow(120, 33, 158, 60), arrow(120, 103, 158, 82), arrow(270, 68, 308, 68), arrow(420, 68, 458, 68),
          arrow(570, 68, 598, 68), arrow(215, 91, 215, 163, True), arrow(365, 163, 365, 93),
          arrow(120, 188, 458, 188, True), arrow(515, 165, 420, 85, True)]
    s.append(f'<text x="222" y="135" font-size="10.5" fill="{INK2}">aligns Z_R and Z_X</text>')
    s.append(f'<text x="372" y="135" font-size="10.5" fill="{INK2}">mask for fusion</text>')
    s.append(f'<text x="478" y="130" font-size="10.5" fill="{INK2}">target z_y (training only)</text>')
    s.append("</svg>")
    return "".join(s)


def code(fig_no, name, caption):
    w = Image.open(HERE / "figures" / f"{name}.png").width
    return (f'<figure class="code"><img style="width:{w / 1070 * 92:.1f}%" src="figures/{name}.png" alt="">'
            f'<figcaption>Figure {fig_no}. {caption}</figcaption></figure>')


HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>PhotoRevive: Project Report</title>
<style>
@page {{ size: A4; margin: 17mm 18mm 17mm 18mm;
  @bottom-center {{ content: counter(page); font-family: 'Liberation Serif', serif; font-size: 9.5pt; color: #555; }} }}
@page :first {{ @bottom-center {{ content: none; }} }}
html {{ font-family: 'Liberation Serif', 'Times New Roman', serif; font-size: 11pt; color: #191919; line-height: 1.38; }}
body {{ margin: 0; }}
h1, h2 {{ font-family: 'Liberation Sans', sans-serif; color: #111; }}
h2 {{ font-size: 13pt; margin: 13pt 0 5pt; break-after: avoid; }}
p {{ margin: 0 0 6pt; text-align: justify; hyphens: auto; }}
table {{ border-collapse: collapse; width: 100%; margin: 4pt 0 6pt; font-size: 9.5pt; }}
tr {{ break-inside: avoid; }}
th, td {{ border-bottom: 0.5pt solid #bbb; padding: 2.5pt 5pt; text-align: left; vertical-align: top; }}
thead th {{ border-top: 1.1pt solid #333; border-bottom: 0.9pt solid #333; font-family: 'Liberation Sans', sans-serif; font-size: 9pt; }}
tbody tr:last-child td {{ border-bottom: 1.1pt solid #333; }}
td.n, th.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
tr.best td {{ font-weight: bold; }}
.tcap {{ font-size: 9.5pt; margin: 8pt 0 1pt; font-weight: bold; font-family: 'Liberation Sans', sans-serif; break-after: avoid; }}
figure {{ margin: 6pt 0 8pt; break-inside: avoid; text-align: center; }}
figure img {{ border: 0.5pt solid #ccc; }}
figcaption {{ font-size: 9pt; color: #333; margin-top: 3pt; }}
.eq {{ text-align: center; margin: 4pt 0 6pt; font-style: italic; }}
code {{ font-family: 'DejaVu Sans Mono', monospace; font-size: 8.5pt; }}
ol.refs {{ font-size: 9pt; padding-left: 16pt; margin: 0; }}
ol.refs li {{ margin-bottom: 1pt; }}

.title-page {{ height: 255mm; display: flex; flex-direction: column; justify-content: space-between; text-align: center; break-after: page; }}
.title-page .course {{ font-family: 'Liberation Sans', sans-serif; font-size: 12pt; color: #333; margin-top: 20mm; }}
.title-page h1 {{ font-size: 23pt; line-height: 1.2; margin: 14mm 0 4mm; }}
.title-page .sub {{ font-size: 13.5pt; color: #333; }}
.members {{ width: 65%; margin: 0 auto; font-size: 12pt; }}
.members th, .members td {{ padding: 5pt 8pt; }}
.title-page p {{ text-align: center; }}
</style></head><body>

<div class="title-page">
  <div>
    <div class="course">GENERATIVE AI &middot; COURSE PROJECT</div>
    <h1>Bringing Old Photos Back to Life</h1>
    <div class="sub">PhotoRevive: restoring old photos with latent-space triplet domain translation</div>
    <p style="margin-top:9mm;font-family:'Liberation Sans',sans-serif">Final Project Report</p>
  </div>
  <div>
    <p style="font-family:'Liberation Sans',sans-serif;font-weight:bold;margin-bottom:4pt">Group Members</p>
    <table class="members">
      <thead><tr><th>Name</th><th>Roll Number</th></tr></thead>
      <tbody>
        <tr><td>Ali Mobin</td><td>23K-0622</td></tr>
        <tr><td>Usman Ahmed</td><td>23K-0820</td></tr>
        <tr><td>Asfand Ahmed</td><td>23K-0698</td></tr>
      </tbody>
    </table>
  </div>
  <div>
    <p style="font-size:10.5pt;color:#444">Based on: Z. Wan et al., &ldquo;Bringing Old Photos Back to Life,&rdquo; CVPR 2020.</p>
    <p>November 2026</p>
  </div>
</div>

<h2 style="margin-top:0">Abstract</h2>
<p>We re-implemented the old photo restoration method of Wan et al. (CVPR 2020) in PyTorch. Two variational
autoencoders map photos into latent spaces, a latent discriminator pulls real and synthetic damaged photos into the
same space, and a mapping network trained on synthetic pairs translates damaged codes into clean ones. A partial
nonlocal block, guided by a scratch mask from a U-Net detector, fills in scratches and holes. We trained on 5,000
PASCAL VOC images and tested on 100 damaged DIV2K images. The latent alignment worked (the gap between domains fell
from 1.27 to 0.73), and the global branch added up to 1.15 dB PSNR. With only 10 VAE epochs, though, a plain Pix2Pix
baseline scored best (24.11 dB against 19.94 dB for our full model). The main reason is the clean-image VAE, which
reconstructs undamaged images at only 22.37 dB.</p>

<h2>1. Introduction</h2>
<p>Old photographs usually have several kinds of damage at once. Grain, blur and fading are spread over the whole
image. Scratches, dust and missing patches cover small regions completely, so the content under them has to be
filled in from elsewhere. The usual approach is to damage clean images artificially and train a network to undo it,
but real ageing looks different from synthetic damage, and a network trained this way often fails on real photos.
Real training pairs cannot be collected, because the undamaged originals no longer exist.</p>
<p>Wan et al. [1] restore photos in latent space instead of pixel space. Real old photos (R) and synthetic damaged
photos (X) share one VAE, so similar damage gives similar codes, and clean photos (Y) get their own VAE. A mapping
network learns X&rarr;Y on synthetic pairs and is then applied to real photos as well. Our aim was to build this
ourselves on one shared GPU and compare it with simpler baselines. We left out the face enhancement network.</p>

<h2>2. Dataset Description</h2>
<p class="tcap">Table 1. Data used</p>
<table>
<thead><tr><th>Purpose</th><th>Source</th><th class="n">Images</th></tr></thead>
<tbody>
<tr><td>Training pairs (x, y)</td><td>PASCAL VOC 2012, random sample (seed 1234)</td><td class="n">4,500 train / 500 val</td></tr>
<tr><td>Test set, random defect mix</td><td>DIV2K validation, 256&times;256 centre crop</td><td class="n">100</td></tr>
<tr><td>Test set, all four defects</td><td>same 100 DIV2K images</td><td class="n">100</td></tr>
<tr><td>Stand-in for real photos (domain R)</td><td>DIV2K train + sepia, fading, vignette</td><td class="n">700 train / 50 test</td></tr>
</tbody></table>
<p>Training images are damaged on the fly: a random 256&times;256 crop, a random flip, then a fresh random
degradation. The degradation has four parts, following Section 4.1 of the paper: scratches and dust (p = 0.9),
holes with a paper texture (p = 0.5), Gaussian grain with &sigma; between 4 and 25 (p = 0.9) and Gaussian blur with
&sigma; between 0.5 and 2.5 (p = 0.7). Scratch and hole pixels are also written to a defect mask. The test sets were
damaged once with fixed seeds and saved, so every method sees the same files.</p>
<p>We had no real old photos. To train VAE1 with a second domain, we made a stand-in set from DIV2K training images
with effects the training data never has (sepia, fading towards grey, vignette, different grain). It is still
synthetic, so it can show whether the two domains align in latent space but says nothing about quality on real
photos.</p>

<h2>3. Methodology</h2>
<figure style="width:86%;margin-left:auto;margin-right:auto">{pipeline_diagram()}<figcaption>Figure 1. Pipeline.
Solid arrows are used at inference, dashed arrows only in training.</figcaption></figure>
<p>A photo is restored as G<sub>Y</sub>(T(E<sub>R,X</sub>(x), m)). Training has two stages. First, VAE1 (on r and
x) and VAE2 (on y) are trained separately with the usual VAE loss plus a PatchGAN loss on the reconstruction:</p>
<p class="eq">L<sub>VAE</sub> = 0.01 &middot; KL(N(&mu;, &sigma;<sup>2</sup>) &#8214; N(0, I)) + 10 &middot; &#8214;x &minus; G(z)&#8214;<sub>1</sub> + L<sub>GAN</sub></p>
<p>For VAE1, a latent discriminator D<sub>R,X</sub> tries to tell codes of r from codes of x, and the encoder is
trained to fool it (LSGAN form). This is what places real and synthetic photos in one latent space. In the second
stage both VAEs are frozen and only T is trained, on synthetic pairs:</p>
<p class="eq">L<sub>T</sub> = 60 &middot; &#8214;T(z<sub>x</sub>) &minus; z<sub>y</sub>&#8214;<sub>1</sub> + L<sub>GAN</sub> + 10 &middot; L<sub>FM</sub></p>
<p>where the GAN and feature matching terms (discriminator and VGG19 features) are computed on the decoded image
G<sub>Y</sub>(T(z<sub>x</sub>)). T has two branches. The local branch is three residual blocks and handles grain and
blur. The global branch is a partial nonlocal block, which is attention over latent positions where positions inside
the mask are never used as a source, so holes are filled only from undamaged parts. The two are combined as
(1 &minus; m) &middot; local + m &middot; global. During training m is the true mask; at test time it comes from the
scratch detector, a U-Net trained with focal loss (&alpha; = 0.25, &gamma; = 2).</p>
<p>We compare four variants: A is Pix2Pix in pixel space, B is the latent model with the local branch only, C is the
full model, and D is the full model with the two branches averaged instead of mask-fused. Deep Image Prior and BM3D
denoising followed by Telea inpainting are extra baselines. We report PSNR, SSIM, LPIPS and FID against the clean
images, and a 2-Wasserstein distance between Gaussians fitted to the VAE1 codes of R and X.</p>

<h2>4. Implementation</h2>
<p>The code is Python 3.12 and PyTorch 2.6 and ran on one NVIDIA RTX 4000 Ada GPU that other jobs were also using.
Images are 256&times;256 in [&minus;1, 1] and latent codes are 64&times;64&times;64. All networks use Adam with a
learning rate of 2&times;10<sup>&minus;4</sup>, &beta; = (0.5, 0.999), batch size 8, a constant learning rate for
the first half of training and linear decay to zero in the second half. The loss weights (10, 60, 10) are the
paper's; the KL weight of 0.01 is ours, since the paper does not give one. We could only afford short runs:
Pix2Pix 20 epochs, each VAE 10, the detector 6 and each mapping variant 5. The paper uses over 100 epochs. The
figures below are taken from our source files, and the line numbers are the real ones.</p>

{code(2, "code_vae1_step", "VAE1 training step (<code>src/train/train_vae.py</code>). Lines 91&ndash;94 encode the synthetic and real batch with the same encoder and sample codes with the reparameterisation trick. Lines 101&ndash;107 update the latent discriminator; lines 115&ndash;116 add the encoder's side of that game to the VAE loss.")}

{code(3, "code_mapping_step", "Mapping step (<code>src/train/train_mapping.py</code>). Both codes come from the frozen VAEs (115&ndash;117), T translates z<sub>x</sub> and the frozen VAE2 decoder turns it into an image (118&ndash;119). Line 133 is L<sub>T</sub>.")}

{code(4, "code_mapping", "Mapping network (<code>src/models/mapping.py</code>). Line 39 is the mask-guided fusion of variant C; <code>fusion=&quot;sum&quot;</code> gives variant D, and no mask gives variant B.")}

<p>The partial nonlocal block (<code>src/models/pnl.py</code>) is written with PyTorch's scaled dot-product attention,
with defect positions removed through the attention mask, and a unit test checks it against a direct loop over the
paper's formula. We also built a Streamlit app for uploading a photo, editing the detected mask and comparing
engines, and a pytest suite of 328 tests.</p>

<h2>5. Results</h2>
<p class="tcap">Table 2. Results on the 100 DIV2K test images (C and D use detector masks unless marked)</p>
<table>
<thead>
<tr><th rowspan="2">Method</th><th class="n" colspan="4" style="text-align:center">Random defect mix</th><th class="n" colspan="3" style="text-align:center">All four defects</th></tr>
<tr><th class="n">PSNR</th><th class="n">SSIM</th><th class="n">LPIPS</th><th class="n">FID</th><th class="n">PSNR</th><th class="n">SSIM</th><th class="n">LPIPS</th></tr>
</thead>
<tbody>
<tr><td>Damaged input</td><td class="n">21.33</td><td class="n">0.677</td><td class="n">0.402</td><td class="n">147.8</td><td class="n">18.74</td><td class="n">0.624</td><td class="n">0.501</td></tr>
<tr class="best"><td>A: Pix2Pix</td><td class="n">24.11</td><td class="n">0.769</td><td class="n">0.238</td><td class="n">104.0</td><td class="n">22.50</td><td class="n">0.714</td><td class="n">0.316</td></tr>
<tr><td>BM3D + Telea</td><td class="n">23.29</td><td class="n">0.696</td><td class="n">0.372</td><td class="n">153.6</td><td class="n">20.89</td><td class="n">0.605</td><td class="n">0.480</td></tr>
<tr><td>Deep Image Prior</td><td class="n">20.04</td><td class="n">0.589</td><td class="n">0.522</td><td class="n">205.2</td><td class="n">18.06</td><td class="n">0.532</td><td class="n">0.595</td></tr>
<tr><td>B: latent, local only</td><td class="n">19.47</td><td class="n">0.619</td><td class="n">0.322</td><td class="n">179.3</td><td class="n">18.10</td><td class="n">0.583</td><td class="n">0.368</td></tr>
<tr><td>C: full model</td><td class="n">19.94</td><td class="n">0.628</td><td class="n">0.314</td><td class="n">177.0</td><td class="n">19.00</td><td class="n">0.594</td><td class="n">0.360</td></tr>
<tr><td>C: full model, true masks</td><td class="n">20.19</td><td class="n">0.640</td><td class="n">0.299</td><td class="n">169.6</td><td class="n">19.25</td><td class="n">0.606</td><td class="n">0.349</td></tr>
<tr><td>D: no mask fusion</td><td class="n">19.70</td><td class="n">0.629</td><td class="n">0.311</td><td class="n">177.1</td><td class="n">18.45</td><td class="n">0.592</td><td class="n">0.357</td></tr>
</tbody></table>
<p>Pix2Pix is best on every metric. Only Pix2Pix and BM3D + Telea raise PSNR above the damaged input. Our latent
variants are below the input in PSNR and SSIM but better in LPIPS (about 0.31 against 0.40).</p>

<p class="tcap">Table 3. Ablation (PSNR gain in dB)</p>
<table>
<thead><tr><th>Comparison</th><th class="n">Random mix</th><th class="n">All defects</th></tr></thead>
<tbody>
<tr><td>Global branch (C &minus; B), detector / true masks</td><td class="n">+0.47 / +0.72</td><td class="n">+0.90 / +1.15</td></tr>
<tr><td>Mask-guided fusion (C &minus; D), detector / true masks</td><td class="n">+0.24 / +0.51</td><td class="n">+0.55 / +0.81</td></tr>
</tbody></table>
<p>To see why the latent model lags, we passed the clean test images through VAE2 and back. They come out at only
22.37 dB / 0.789, already below what Pix2Pix gets from damaged images, so no mapping can do better than this. T itself
does its job: feeding VAE1 codes straight into the VAE2 decoder gives 11.89 dB, and T raises that to 19.47 dB. A later
VAE2 run with KL weight 0.001 and 10 more epochs reached 24.37 dB / 0.868 on the same round trip. We retrained the
mapping networks on it but have not evaluated them yet.</p>
<p>The other measurements are smaller. During VAE1 training the Wasserstein distance between R and X codes fell from
1.27 after the first epoch to 0.98, 0.77 and 0.73 after epochs 3, 6 and 9. The scratch detector reached precision
0.92 and recall 0.49 at threshold 0.5. At 0.3, which we used, it reached 0.68 and 0.70 (F1 0.69, IoU 0.53). That threshold
was picked on the test images, so these numbers are a little optimistic. On the 50 stand-in photos the latent models
removed the sepia tone and fading, which they never saw in training, while Pix2Pix, DIP and BM3D kept it. Their BRISQUE
scores (3 to 4, against 23.7 for Pix2Pix) are much lower, but BRISQUE rewards smooth images, so we do not count this as
a real win. On one real damaged photo, variant C did not remove wide creases and smeared the faces.</p>

<h2>6. Observations and Conclusion</h2>
<p>All parts of the method were built and run end to end, and two of the paper's findings showed up in our results.
The latent discriminator narrowed the gap between the two domains, and the global branch helped most on images with
the most scratches and holes. Mask-guided fusion gave a clear gain with true masks but a small one with detector
masks, so a better detector would help the full model directly.</p>
<p>The paper's main result did not appear. At our budget, Pix2Pix restored synthetic images better than the latent
model on every metric. The main limit was VAE2: in a two-stage model the clean-image decoder sets the best possible
output, and ours was too weak after 10 epochs. We should have measured its round trip before training the mapping
networks. The latent models gave lower pixel accuracy but better perceptual scores, and they handled colour casts they
had not seen, which fits the paper's argument about the domain gap.</p>
<p>The main limitations are the short training, a single seed per model, no real old photos for training or testing,
no user study, and a degradation model without creases, folds or tears. The next steps are to evaluate the mapping
networks on the improved VAE2, collect real photos for domain R and for detector fine-tuning, and add fold and crease
damage to the pipeline.</p>

<h2>References</h2>
<ol class="refs">
<li>Z. Wan, B. Zhang, D. Chen, P. Zhang, D. Chen, J. Liao and F. Wen, &ldquo;Bringing Old Photos Back to Life,&rdquo; CVPR 2020, pp. 2747&ndash;2757.</li>
<li>P. Isola, J.-Y. Zhu, T. Zhou and A. A. Efros, &ldquo;Image-to-Image Translation with Conditional Adversarial Networks,&rdquo; CVPR 2017.</li>
<li>D. P. Kingma and M. Welling, &ldquo;Auto-Encoding Variational Bayes,&rdquo; ICLR 2014.</li>
<li>X. Wang, R. Girshick, A. Gupta and K. He, &ldquo;Non-local Neural Networks,&rdquo; CVPR 2018.</li>
<li>D. Ulyanov, A. Vedaldi and V. Lempitsky, &ldquo;Deep Image Prior,&rdquo; CVPR 2018.</li>
<li>E. Agustsson and R. Timofte, &ldquo;NTIRE 2017 Challenge on Single Image Super-Resolution: Dataset and Study,&rdquo; CVPR Workshops 2017 (DIV2K).</li>
</ol>
</body></html>
"""

(HERE / "PhotoRevive_Project_Report.html").write_text(HTML, encoding="utf-8")
print("written", HERE / "PhotoRevive_Project_Report.html")
