"""Builds PhotoRevive_Project_Report.html (then printed to PDF with headless Chrome).

Charts are drawn as inline SVG from the numbers below, which are copied from
ReviveAl/docs/REPORT.md and ReviveAl/todo.md.
"""
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID = "#191919", "#555555", "#e2e2e2"

# ---------------------------------------------------------------- charts
PSNR = [  # method, standard set, all-defects set
    ("Input", 21.33, 18.74),
    ("A: Pix2Pix", 24.11, 22.50),
    ("BM3D+Telea", 23.29, 20.89),
    ("DIP", 20.04, 18.06),
    ("B: local", 19.47, 18.10),
    ("C: full", 19.94, 19.00),
    ("D: no fusion", 19.70, 18.45),
]


def bar_chart():
    W, H = 660, 300
    left, right, top, bottom = 46, 10, 34, 46
    pw, ph = W - left - right, H - top - bottom
    ymax = 25.0
    y = lambda v: top + ph * (1 - v / ymax)
    g = pw / len(PSNR)
    bw = 22
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="PSNR per method on both test sets">']
    for t in range(0, 26, 5):
        s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID}" stroke-width="1"/>')
        s.append(f'<text x="{left-8}" y="{y(t)+4:.1f}" text-anchor="end" font-size="11" fill="{INK2}">{t}</text>')
    s.append(f'<text x="12" y="{top+ph/2}" transform="rotate(-90 12 {top+ph/2})" text-anchor="middle" '
             f'font-size="11" fill="{INK2}">PSNR (dB)</text>')
    for i, (name, a, b) in enumerate(PSNR):
        cx = left + g * i + g / 2
        for v, col, dx in ((a, BLUE, -bw - 1), (b, ORANGE, 1)):
            x0, y0, h = cx + dx, y(v), y(0) - y(v)
            r = 4
            s.append(f'<path d="M{x0:.1f},{y(0):.1f} V{y0 + r:.1f} Q{x0:.1f},{y0:.1f} {x0 + r:.1f},{y0:.1f} '
                     f'H{x0 + bw - r:.1f} Q{x0 + bw:.1f},{y0:.1f} {x0 + bw:.1f},{y0 + r:.1f} V{y(0):.1f} Z" fill="{col}"/>')
        s.append(f'<text x="{cx:.1f}" y="{H-bottom+18}" text-anchor="middle" font-size="11" fill="{INK}">{name}</text>')
    s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{INK2}" stroke-width="1"/>')
    # legend
    lx = left
    for col, lab in ((BLUE, "Standard test set (random defect mix)"), (ORANGE, "All four defects on every image")):
        s.append(f'<rect x="{lx}" y="10" width="11" height="11" rx="2" fill="{col}"/>')
        s.append(f'<text x="{lx+16}" y="19.5" font-size="11" fill="{INK}">{lab}</text>')
        lx += 250
    s.append("</svg>")
    return "".join(s)


GAP = [(0, 1.27), (3, 0.98), (6, 0.77), (9, 0.73)]


def line_chart():
    W, H = 420, 230
    left, right, top, bottom = 46, 20, 16, 42
    pw, ph = W - left - right, H - top - bottom
    x = lambda e: left + pw * e / 9
    y = lambda v: top + ph * (1 - v / 1.4)
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Latent gap during VAE1 training">']
    for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4):
        s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID}"/>')
        s.append(f'<text x="{left-8}" y="{y(t)+4:.1f}" text-anchor="end" font-size="11" fill="{INK2}">{t:.1f}</text>')
    for e in range(0, 10):
        s.append(f'<text x="{x(e):.1f}" y="{H-bottom+16}" text-anchor="middle" font-size="11" fill="{INK2}">{e}</text>')
    s.append(f'<text x="{left+pw/2}" y="{H-6}" text-anchor="middle" font-size="11" fill="{INK2}">VAE1 training epoch</text>')
    s.append(f'<text x="12" y="{top+ph/2}" transform="rotate(-90 12 {top+ph/2})" text-anchor="middle" '
             f'font-size="11" fill="{INK2}">W(Z_R, Z_X)</text>')
    s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{INK2}"/>')
    pts = " ".join(f"{x(e):.1f},{y(v):.1f}" for e, v in GAP)
    s.append(f'<polyline points="{pts}" fill="none" stroke="{BLUE}" stroke-width="2"/>')
    for e, v in GAP:
        s.append(f'<circle cx="{x(e):.1f}" cy="{y(v):.1f}" r="4.5" fill="{BLUE}" stroke="#fff" stroke-width="2"/>')
        lx, anchor = (x(e) + 9, "start") if e == 0 else (x(e), "middle")
        s.append(f'<text x="{lx:.1f}" y="{y(v)-10:.1f}" text-anchor="{anchor}" font-size="11" fill="{INK}">{v:.2f}</text>')
    s.append("</svg>")
    return "".join(s)


def pipeline_diagram():
    box = lambda x, y, w, t, sub="", fill="#f4f6fa": (
        f'<rect x="{x}" y="{y}" width="{w}" height="46" rx="6" fill="{fill}" stroke="#7a8699"/>'
        f'<text x="{x+w/2}" y="{y+(20 if sub else 28)}" text-anchor="middle" font-size="12.5" fill="{INK}">{t}</text>'
        + (f'<text x="{x+w/2}" y="{y+36}" text-anchor="middle" font-size="10.5" fill="{INK2}">{sub}</text>' if sub else ""))
    arrow = lambda x1, y1, x2, y2, dash=False: (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#4a5568" stroke-width="1.4" marker-end="url(#ah)"'
        + (' stroke-dasharray="4 3"' if dash else "") + "/>")
    s = ['<svg viewBox="0 0 700 250" width="100%" role="img" aria-label="Pipeline diagram">',
         '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#4a5568"/></marker></defs>']
    s.append(box(10, 20, 110, "Real photo r", "domain R"))
    s.append(box(10, 90, 110, "Synthetic x", "domain X"))
    s.append(box(160, 55, 110, "Encoder E_R,X", "VAE1"))
    s.append(box(310, 55, 110, "Mapping T", "local + global"))
    s.append(box(460, 55, 110, "Generator G_Y", "VAE2"))
    s.append(box(600, 55, 90, "Restored", "image"))
    s.append(box(160, 175, 110, "Latent disc.", "D_R,X", "#fdf3ec"))
    s.append(box(310, 175, 110, "Scratch U-Net", "mask m", "#fdf3ec"))
    s.append(box(10, 175, 110, "Clean y", "domain Y"))
    s.append(box(460, 175, 110, "Encoder E_Y", "VAE2"))
    s += [arrow(120, 43, 158, 70), arrow(120, 113, 158, 92), arrow(270, 78, 308, 78), arrow(420, 78, 458, 78),
          arrow(570, 78, 598, 78), arrow(215, 101, 215, 173, True), arrow(365, 173, 365, 103),
          arrow(120, 198, 458, 198, True), arrow(515, 175, 420, 95, True)]
    s.append(f'<text x="222" y="145" font-size="10.5" fill="{INK2}">aligns Z_R and Z_X</text>')
    s.append(f'<text x="372" y="145" font-size="10.5" fill="{INK2}">mask for fusion</text>')
    s.append(f'<text x="478" y="140" font-size="10.5" fill="{INK2}">target z_y (training only)</text>')
    s.append("</svg>")
    return "".join(s)


def code(fig_no, name, caption):
    # same scale for every excerpt: the widest image (1049 px) fills about 98% of the text width
    w = Image.open(HERE / "figures" / f"{name}.png").width
    return (f'<figure class="code"><img style="width:{min(w / 1070 * 100, 100):.1f}%" src="figures/{name}.png" alt="{caption}">'
            f'<figcaption>Figure {fig_no}. {caption}</figcaption></figure>')


# ---------------------------------------------------------------- document
HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>PhotoRevive: Project Report</title>
<style>
@page {{ size: A4; margin: 22mm 20mm 22mm 20mm;
  @bottom-center {{ content: counter(page); font-family: 'Liberation Serif', 'DejaVu Serif', serif; font-size: 10pt; color: #555; }} }}
@page :first {{ @bottom-center {{ content: none; }} }}
html {{ font-family: 'Liberation Serif', 'Times New Roman', 'DejaVu Serif', serif; font-size: 11.5pt; color: #191919; line-height: 1.45; }}
body {{ margin: 0; }}
h1, h2, h3 {{ font-family: 'Liberation Sans', 'DejaVu Sans', sans-serif; color: #111; }}
h2 {{ font-size: 16pt; margin: 0 0 8pt; padding-bottom: 3pt; border-bottom: 1.2pt solid #333; break-after: avoid; }}
h3 {{ font-size: 12.5pt; margin: 14pt 0 5pt; break-after: avoid; }}
section.chapter {{ break-before: page; }}
p {{ margin: 0 0 7pt; text-align: justify; hyphens: auto; }}
ul, ol {{ margin: 0 0 8pt; padding-left: 20pt; }}
li {{ margin-bottom: 3pt; }}
table {{ border-collapse: collapse; width: 100%; margin: 6pt 0 4pt; font-size: 10pt; }}
tr {{ break-inside: avoid; }}
thead {{ display: table-header-group; }}
th, td {{ border-bottom: 0.6pt solid #bbb; padding: 3.5pt 6pt; text-align: left; vertical-align: top; }}
thead th {{ border-top: 1.2pt solid #333; border-bottom: 1pt solid #333; font-family: 'Liberation Sans', sans-serif; font-size: 9.5pt; }}
tbody tr:last-child td {{ border-bottom: 1.2pt solid #333; }}
td.n, th.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
tr.best td {{ font-weight: bold; }}
.tcap {{ font-size: 10pt; margin: 10pt 0 2pt; font-weight: bold; font-family: 'Liberation Sans', sans-serif; break-after: avoid; }}
.note {{ font-size: 9.5pt; color: #444; margin-top: 2pt; }}
figure {{ margin: 10pt 0 12pt; break-inside: avoid; text-align: center; }}
figure img {{ max-width: 100%; border: 0.6pt solid #ccc; }}
figure.code img {{ max-height: 118mm; }}
figcaption {{ font-size: 9.5pt; color: #333; margin-top: 4pt; text-align: center; }}
.eq {{ text-align: center; margin: 6pt 0 8pt; font-style: italic; }}
.eq span.r {{ font-style: normal; }}
code {{ font-family: 'DejaVu Sans Mono', monospace; font-size: 9pt; background: #f2f2f2; padding: 0 2pt; }}
.concept {{ border-left: 2.5pt solid #257de0; padding: 2pt 0 2pt 9pt; margin: 4pt 0 10pt; font-size: 10.5pt; }}

/* title page */
.title-page {{ height: 250mm; display: flex; flex-direction: column; justify-content: space-between; text-align: center; }}
.title-page .course {{ font-family: 'Liberation Sans', sans-serif; font-size: 13pt; letter-spacing: 0.5pt; color: #333; margin-top: 18mm; }}
.title-page h1 {{ font-size: 24pt; line-height: 1.2; margin: 14mm 0 4mm; }}
.title-page .sub {{ font-size: 14pt; color: #333; margin: 0 10mm; }}
.title-page .kind {{ font-family: 'Liberation Sans', sans-serif; font-size: 12pt; margin-top: 10mm; color: #444; }}
.members {{ width: 70%; margin: 0 auto; font-size: 12pt; }}
.members th, .members td {{ padding: 5pt 8pt; }}
.title-page .based {{ font-size: 10.5pt; color: #444; margin: 0 12mm; }}
.title-page .date {{ font-size: 11.5pt; margin-bottom: 8mm; }}
.abstract p {{ font-size: 11pt; }}
.toc {{ font-size: 11pt; }}
.toc li {{ margin-bottom: 2pt; }}
</style></head><body>

<div class="title-page">
  <div>
    <div class="course">GENERATIVE AI &middot; COURSE PROJECT</div>
    <h1>Bringing Old Photos Back to Life</h1>
    <div class="sub">Latent-Space Triplet Domain Translation for Old Photo Restoration (PhotoRevive)</div>
    <div class="kind">Final Project Report</div>
  </div>
  <div>
    <p style="text-align:center;font-family:'Liberation Sans',sans-serif;font-weight:bold;margin-bottom:4pt">Group Members</p>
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
    <p class="based" style="text-align:center">Based on: Z. Wan, B. Zhang, D. Chen, P. Zhang, D. Chen, J. Liao and F. Wen,
    &ldquo;Bringing Old Photos Back to Life,&rdquo; IEEE/CVF CVPR 2020, pp. 2747&ndash;2757.</p>
    <p class="date" style="text-align:center">November 2026</p>
  </div>
</div>

<section class="chapter abstract">
<h2>Abstract</h2>
<p>Old photographs that have been stored for decades usually carry several kinds of damage at once: scratches, dust,
torn or missing areas, film grain, blur and faded colour. Restoring them with a neural network is difficult because
there are no pairs of damaged and undamaged versions of the same real photograph to train on, and networks trained on
synthetically damaged images tend to fail on real ones. Wan et al. (CVPR 2020) address this with triplet domain
translation: two variational autoencoders place real and synthetic old photos in one shared latent space, and a
mapping network trained only on synthetic pairs translates that latent space to the latent space of clean images.</p>
<p>In this project we implemented the method from scratch in PyTorch. This includes a synthetic degradation pipeline,
a Pix2Pix baseline, both VAEs with a latent adversarial discriminator, a mapping network with a local branch and a
mask-guided global branch built on a partial nonlocal block, a U-Net scratch detector, two further baselines (Deep
Image Prior and BM3D with inpainting) and a full metric suite. All models were trained on 5,000 PASCAL VOC images and
evaluated on 100 corrupted DIV2K images. The latent alignment behaved as described in the paper: the Wasserstein
distance between real-domain and synthetic-domain latents fell from 1.27 to 0.73 during training, and adding the
global branch improved PSNR by 0.47 dB on the standard test set and by 0.90 dB when every image had all four defects.
However, at our training budget (10 VAE epochs against the paper's 100 or more), the Pix2Pix baseline was the best
method on every metric (24.11 dB PSNR against 19.94 dB for our full latent model). We traced this to the second VAE,
which reconstructs even clean images at only 22.37 dB. No real old photographs were available, so claims about real
photos could not be measured.</p>

<div class="toc" style="margin-top:16pt">
<h2>Contents</h2>
<ol>
  <li>Introduction</li>
  <li>Dataset Description</li>
  <li>Methodology</li>
  <li>Implementation</li>
  <li>Results</li>
  <li>Observations and Conclusion</li>
  <li>References</li>
</ol>
</div>
</section>

<section class="chapter">
<h2>1. Introduction</h2>
<p>Family albums, newspaper archives and library collections hold millions of prints that have been scanned but are
scratched, grainy, blurred and faded. Retouching them by hand in an image editor takes a skilled person a long time
per photo, so automatic restoration is useful to archives and to ordinary users.</p>
<p>The damage in an old photo falls into two groups. <em>Unstructured</em> defects such as film grain, blur and colour
fading spread over the whole image and can be repaired from a pixel's local neighbourhood. <em>Structured</em>
defects such as scratches, dust spots and missing patches cover a region completely, so the content underneath has to
be filled in from other parts of the image. A restoration method has to handle both in the same photo.</p>
<p>The obvious approach is supervised image-to-image translation: damage clean images synthetically and train a
network to undo the damage. The weakness is the <em>domain gap</em>. Real ageing produces damage that a synthetic
generator cannot reproduce exactly, so a network that does well on synthetic test images can do poorly on real
photographs. Collecting real pairs is not possible, because the undamaged original of an old photo no longer exists.</p>
<p>Wan et al. [1] propose to restore photos in a latent space instead of in pixel space. Real old photos
(domain R), synthetically degraded photos (domain X) and clean photos (domain Y) are each encoded by a variational
autoencoder. R and X share one encoder whose latent codes are pushed together by an adversarial discriminator, so a
real photo and a synthetic photo with similar damage end up with similar codes. A mapping network, trained on synthetic
pairs only, then translates codes from the damaged space to the clean space. Because R and X share the latent space,
the mapping is expected to transfer to real photos.</p>
<p>Our goal was to implement this architecture ourselves rather than run the authors' released code, train it within
the budget of a single shared GPU, and compare it against simpler baselines under one fixed evaluation protocol. The
face-enhancement network in the official release was out of scope. The work was planned in four stages with go/no-go
gates: a degradation pipeline and Pix2Pix baseline, the latent translation model, the scratch-handling global branch
(stretch goal), and evaluation. All four stages were implemented. The real-photo parts of the evaluation could not be
carried out because no real old photos were available; Section 2 explains what we used instead.</p>
<p>The rest of the report is organised as follows. Section 2 describes the data and the degradation pipeline,
Section 3 the method, Section 4 the implementation with code excerpts, Section 5 the results, and Section 6 our
observations, the limitations and the conclusion.</p>
</section>

<section class="chapter">
<h2>2. Dataset Description</h2>
<p>Three kinds of data are needed: clean images to build synthetic training pairs, a fixed synthetic test set with a
clean reference, and real old photographs. Table 1 lists what was used.</p>
<p class="tcap">Table 1. Datasets</p>
<table>
<thead><tr><th>Purpose</th><th>Source</th><th class="n">Images</th><th>Use</th></tr></thead>
<tbody>
<tr><td>Synthetic training pairs (x, y)</td><td>PASCAL VOC 2012 train/val</td><td class="n">5,000 (4,500 train / 500 val)</td><td>Pix2Pix, VAE1 (x), VAE2 (y), mapping T, detector</td></tr>
<tr><td>Synthetic test, standard</td><td>DIV2K validation (HR)</td><td class="n">100</td><td>All methods, metrics with clean reference</td></tr>
<tr><td>Synthetic test, all defects</td><td>DIV2K validation (HR)</td><td class="n">100</td><td>Same images, all four defects on every image</td></tr>
<tr><td>Stand-in for real photos</td><td>DIV2K train (HR), extra ageing effects</td><td class="n">700 train / 50 test</td><td>VAE1 domain R, latent gap, BRISQUE</td></tr>
<tr><td>Real old photos</td><td>Not available</td><td class="n">0</td><td>Planned: 50 test, 60 annotated for the detector</td></tr>
</tbody></table>

<h3>2.1 PASCAL VOC 2012 (training)</h3>
<p>The VOC 2012 train/val archive contains 17,125 JPEG images of everyday scenes. Following the paper, we sampled 5,000
of them with the project seed (1234) and split them 4,500 for training and 500 for validation. The split is saved to
<code>datasets/splits/voc_split.json</code> and checked for overlap by a test. Training images are not stored in
damaged form: each time an image is loaded, a random 256&times;256 crop is taken (images with a shorter side below
256 are upscaled first), it is flipped horizontally with probability 0.5, and a fresh random degradation is applied.
Validation images use a centre crop and a degradation seeded by (1234, index), so they are identical every time.</p>

<h3>2.2 DIV2K validation (synthetic test)</h3>
<p>DIV2K is a set of high-resolution, high-quality photographs. Its 100 validation images were resized so the shorter
side is 256 pixels, centre-cropped to 256&times;256 and corrupted <em>once</em> with seeds (1234, 1, i). The damaged
image x, clean image y and defect mask are stored as PNG files, and every method is evaluated on exactly these files.
Running the script twice gives byte-identical output (checked with md5). Two versions were made: <code>div2k_test</code>,
where each defect type is applied at random with the probabilities in Table 2, and <code>div2k_test_full</code>,
where all four defect types are applied to every image.</p>

<h3>2.3 Synthetic degradation</h3>
<p>No scratch or paper texture files came with the project, so both textures are generated procedurally. The four
defect types follow Section 4.1 of the paper. Table 2 gives the parameters used. The defect mask marks scratch and
hole pixels only (1 = defect), because grain and blur affect every pixel and are handled by the local branch.</p>
<p class="tcap">Table 2. Degradation parameters (<code>src/degrade/degrade.py</code>)</p>
<table>
<thead><tr><th>Defect</th><th class="n">Probability</th><th>How it is generated</th><th>Mask</th></tr></thead>
<tbody>
<tr><td>Scratches and dust</td><td class="n">0.9</td><td>3&ndash;25 curved polylines (length 10&ndash;90% of image size, width 1&ndash;2 px, intensity 150&ndash;255) and 0&ndash;29 dust specks, elastic distortion (&alpha; = 6, &sigma; = 8), blended by addition, lighten-only or screen at opacity U(0.4, 1.0)</td><td>texture &times; opacity &gt; 0.2</td></tr>
<tr><td>Holes</td><td class="n">0.5</td><td>1&ndash;4 random polygons (8&ndash;16 vertices, radius 3&ndash;15% of image size) with edges feathered by a Gaussian (&sigma; 2&ndash;6), revealing a procedural aged-paper texture</td><td>alpha &gt; 0.5</td></tr>
<tr><td>Film grain</td><td class="n">0.9</td><td>Gaussian noise, &sigma; ~ U(4, 25) on the 0&ndash;255 scale, same value on all channels</td><td>no</td></tr>
<tr><td>Blur</td><td class="n">0.7</td><td>Gaussian blur, &sigma; ~ U(0.5, 2.5)</td><td>no</td></tr>
</tbody></table>

<h3>2.4 Real photos and the stand-in set</h3>
<p>The proposal planned 50 public-domain old photographs from the Library of Congress and Wikimedia Commons for testing,
60 more with hand-annotated scratch masks for the detector (40 to fine-tune, 20 to evaluate), and an unlabeled set of
real photos to train VAE1 on domain R. None of these were collected, and the loader for them
(<code>RealDataset</code> with <code>configs/real_photos.csv</code>) is in place but empty.</p>
<p>VAE1 cannot be trained with a latent discriminator without some second domain, so we built a <strong>stand-in</strong>
from DIV2K training images (which do not overlap the DIV2K validation test set). Each image was resized to a
384-pixel shorter side, given the normal synthetic damage, and then given four effects that the training degradation
never uses: a sepia tone (strength 0.5&ndash;1.0), colour fading towards a light grey (10&ndash;40%), a vignette
(10&ndash;50% darkening at the corners) and a different grain. Images 0&ndash;699 form the training set for domain R and
images 700&ndash;749 the test set. This set is still synthetic. It lets us exercise the full pipeline and measure
whether the two domains are aligned, but numbers measured on it say nothing about quality on real photos.</p>
</section>

<section class="chapter">
<h2>3. Methodology</h2>
<h3>3.1 Overview</h3>
<p>Figure 1 shows the pipeline. A real photo r and a synthetic damaged photo x both go through the encoder of VAE1.
The mapping network T turns the resulting code into a code of the clean domain, and the decoder of VAE2 turns that
code into the restored image:</p>
<p class="eq">r<sub>R&rarr;Y</sub> = G<sub>Y</sub> &#8728; T &#8728; E<sub>R,X</sub>(r)</p>
<figure>{pipeline_diagram()}<figcaption>Figure 1. Triplet domain translation. Solid arrows are used at inference;
dashed arrows only during training.</figcaption></figure>
<p>Training happens in two stages. First the two VAEs are trained separately. Then both are frozen and only T (with
its own discriminator) is trained on synthetic pairs (x, y).</p>

<h3>3.2 The two variational autoencoders</h3>
<p>VAE1 consists of the encoder E<sub>R,X</sub> and generator G<sub>R,X</sub> and is trained on both r and x. VAE2
consists of E<sub>Y</sub> and G<sub>Y</sub> and is trained on clean images y. Both have the same architecture. For an
input image the encoder outputs a mean &mu; and log-variance log &sigma;<sup>2</sup>, a code is sampled with the
reparameterisation trick z = &mu; + &epsilon; &middot; &sigma;, and the generator reconstructs the image. The loss for
one domain (paper Eq. 2) is</p>
<p class="eq">L<sub>VAE</sub>(r) = w<sub>KL</sub> &middot; KL( N(&mu;, &sigma;<sup>2</sup>) &#8214; N(0, I) ) + &alpha; &middot; &#8214;r &minus; G(z)&#8214;<sub>1</sub> + L<sub>GAN</sub></p>
<p>where L<sub>GAN</sub> is a least-squares GAN (LSGAN) loss from a PatchGAN discriminator on the reconstructed image,
&alpha; = 10 as in the paper, and w<sub>KL</sub> = 0.01. The paper does not give a KL weight, so this value is our
choice. The KL term keeps the latent space dense and close to a standard normal, which the paper's ablation shows
reduces the gap between the real and synthetic domains compared with a plain autoencoder.</p>

<h3>3.3 Latent domain alignment</h3>
<p>For VAE1, a latent discriminator D<sub>R,X</sub> sees codes from both domains and tries to tell them apart, while
the encoder is trained to make them indistinguishable (paper Eq. 3&ndash;4). In LSGAN form:</p>
<p class="eq">L<sub>D</sub> = E[ D(z<sub>x</sub>)<sup>2</sup> ] + E[ (1 &minus; D(z<sub>r</sub>))<sup>2</sup> ],
&nbsp;&nbsp; L<sub>E</sub> = &frac12; E[ (D(z<sub>x</sub>) &minus; 1)<sup>2</sup> ] + &frac12; E[ D(z<sub>r</sub>)<sup>2</sup> ]</p>
<p>The VAE1 objective is L<sub>VAE</sub>(r) + L<sub>VAE</sub>(x) + L<sub>E</sub>. The proposal included a fallback of
dropping D<sub>R,X</sub> if adversarial training became unstable by week 6; this was not needed. We measure alignment with
a 2-Wasserstein distance between Gaussians fitted to the two sets of codes (Section 3.8).</p>

<h3>3.4 Mapping network T</h3>
<p>T maps z<sub>x</sub> = E<sub>R,X</sub>(x) to an estimate of z<sub>y</sub> = E<sub>Y</sub>(y). Its loss (paper
Eq. 5&ndash;6) is</p>
<p class="eq">L<sub>T</sub> = &lambda;<sub>1</sub> &middot; &#8214;T(z<sub>x</sub>) &minus; z<sub>y</sub>&#8214;<sub>1</sub> + L<sub>T,GAN</sub> + &lambda;<sub>2</sub> &middot; L<sub>FM</sub>, &nbsp;&nbsp; &lambda;<sub>1</sub> = 60, &lambda;<sub>2</sub> = 10</p>
<p>The first term compares codes directly. L<sub>T,GAN</sub> is an LSGAN loss on the decoded image
G<sub>Y</sub>(T(z<sub>x</sub>)) against real clean images. L<sub>FM</sub> is feature matching: the mean L1 distance
between intermediate features of G<sub>Y</sub>(T(z<sub>x</sub>)) and of G<sub>Y</sub>(z<sub>y</sub>), taken both from
the discriminator and from a pretrained VGG19 network (layers relu1_1 to relu5_1). The latent L1 term alone gives blurry
output; the adversarial and feature-matching terms sharpen it. The VAEs are frozen, but gradients still pass through
the fixed decoder G<sub>Y</sub> into T.</p>

<h3>3.5 Local and global branches with the partial nonlocal block</h3>
<p>The local branch of T is a stack of residual blocks, which is enough for grain, blur and fading. A scratch or hole
covers its area completely, so its content has to come from elsewhere in the image. The global branch uses a
<em>partial nonlocal block</em> (paper Eq. 7&ndash;9). For latent positions i and j and a mask m (1 = defect,
downscaled to latent size):</p>
<p class="eq">f<sub>ij</sub> = exp( &theta;(F<sub>i</sub>)<sup>T</sup> &phi;(F<sub>j</sub>) ), &nbsp;&nbsp;
s<sub>ij</sub> = (1 &minus; m<sub>j</sub>) f<sub>ij</sub> / &Sigma;<sub>k</sub> (1 &minus; m<sub>k</sub>) f<sub>ik</sub>, &nbsp;&nbsp;
O<sub>i</sub> = &Sigma;<sub>j</sub> s<sub>ij</sub> &mu;(F<sub>j</sub>)</p>
<p>where &theta;, &phi; and &mu; are 1&times;1 convolutions. This is attention in which damaged positions can never be
used as a source, so holes are filled only from intact context. The two branches are combined with the mask (paper
Eq. 10):</p>
<p class="eq">F<sub>fuse</sub> = (1 &minus; m) &#8857; &rho;<sub>local</sub>(F) + m &#8857; &rho;<sub>global</sub>(O)</p>
<p>During training the ground-truth mask from the degradation pipeline is used; at test time the mask comes from the
scratch detector.</p>

<h3>3.6 Scratch detector</h3>
<p>The detector is a U-Net that outputs a per-pixel defect probability. Defect pixels are a small fraction of an image,
so it is trained with focal loss, FL = &minus;&alpha;<sub>t</sub>(1 &minus; p<sub>t</sub>)<sup>&gamma;</sup> log
p<sub>t</sub> with &alpha; = 0.25 and &gamma; = 2, which down-weights the many easy background pixels. It was trained
on the synthetic masks. The planned fine-tuning on annotated real photos was not possible.</p>

<h3>3.7 Baselines and ablation variants</h3>
<ul>
<li><strong>Pix2Pix (variant A):</strong> a U-Net generator and a conditional 70&times;70 PatchGAN discriminator trained
directly in pixel space with LSGAN + 100 &times; L1. This is the standard supervised approach the paper improves on.</li>
<li><strong>Deep Image Prior (DIP):</strong> a randomly initialised encoder-decoder fitted to each damaged image
separately for 400 iterations; the network structure itself acts as the prior. It is blind (no mask).</li>
<li><strong>Sequential BM3D + Telea:</strong> BM3D denoising (&sigma; = 0.08) followed by OpenCV Telea inpainting of
the defect mask (ground-truth mask, dilated by 3&times;3). The proposal named EdgeConnect for the inpainting step, but
no pretrained weights were available and training it was outside our budget.</li>
</ul>
<p>The ablation variants of our model, as in the proposal, are: <strong>B</strong>, the latent model with the local
branch only; <strong>C</strong>, the full model with local and global branches and mask-guided fusion; and
<strong>D</strong>, the full model with the mask-guided fusion replaced by a plain average of the two branches. A,
B, C and D were all trained with the same data.</p>

<h3>3.8 Evaluation protocol</h3>
<p class="tcap">Table 3. Metrics</p>
<table>
<thead><tr><th>Metric</th><th>Measures</th><th>Applied to</th></tr></thead>
<tbody>
<tr><td>PSNR, SSIM</td><td>pixel and structural fidelity to the clean image (higher is better)</td><td>synthetic test sets</td></tr>
<tr><td>LPIPS (AlexNet)</td><td>perceptual distance to the clean image (lower is better)</td><td>synthetic test sets</td></tr>
<tr><td>FID</td><td>distance between Inception feature distributions of outputs and clean images (lower is better)</td><td>synthetic test sets (noisy with 100 images)</td></tr>
<tr><td>Wasserstein distance</td><td>gap between latent codes of domain R and domain X</td><td>VAE1, 100 held-out images per domain</td></tr>
<tr><td>BRISQUE</td><td>no-reference naturalness score (lower is better)</td><td>stand-in real test set</td></tr>
<tr><td>Precision, recall, F1, IoU</td><td>pixel-level quality of the detected defect mask</td><td>scratch detector on the synthetic test set</td></tr>
</tbody></table>
<p>PSNR and SSIM are never reported on real photos because there is no clean reference. For the Wasserstein distance,
each image's latent mean &mu; is summarised by the mean and standard deviation of each of its 64 channels (a
128-dimensional vector), a Gaussian is fitted to each domain, and the closed-form 2-Wasserstein distance between the
two Gaussians is reported. This differs from the paper's exact procedure, so our numbers are not comparable with its
Table 3. The proposal also planned a blind user study (15 participants ranking all methods on 20 real photos for defect
removal, detail and naturalness). The tooling for it was written but the study was not run.</p>
</section>

<section class="chapter">
<h2>4. Implementation</h2>
<h3>4.1 Environment and code layout</h3>
<p>Everything is written in Python 3.12 with PyTorch 2.6.0 (CUDA 12.4). Other libraries are NumPy, OpenCV,
scikit-image (PSNR, SSIM), lpips, pytorch-fid, piq (BRISQUE), bm3d, PyYAML and Streamlit. All training ran on one NVIDIA
RTX 4000 Ada GPU, which was shared between jobs. The code is organised as one package:</p>
<table>
<thead><tr><th>Folder</th><th>Contents</th></tr></thead>
<tbody>
<tr><td><code>src/degrade/</code></td><td>synthetic degradation and defect masks</td></tr>
<tr><td><code>src/data/</code></td><td>paired, real and fixed-test-set datasets</td></tr>
<tr><td><code>src/models/</code></td><td><code>pix2pix.py</code>, <code>vae.py</code>, <code>mapping.py</code>, <code>pnl.py</code>, <code>unet_scratch.py</code></td></tr>
<tr><td><code>src/train/</code></td><td>training scripts for each model, shared losses and LR schedule</td></tr>
<tr><td><code>src/eval/</code></td><td>metrics, evaluation driver, user-study tool</td></tr>
<tr><td><code>src/baselines/</code></td><td>DIP, BM3D + Telea, Pix2Pix inference</td></tr>
<tr><td><code>src/infer.py</code>, <code>src/detect.py</code></td><td>restoration with G<sub>Y</sub> &#8728; T &#8728; E<sub>R,X</sub>; mask detection</td></tr>
<tr><td><code>scripts/</code>, <code>configs/</code>, <code>tests/</code></td><td>data preparation and evaluation scripts, <code>base.yaml</code>, pytest suite</td></tr>
</tbody></table>
<p>A shared contract (<code>CONTRACT.md</code>) fixed the tensor formats before any model was written: images are
[B, 3, 256, 256] in [&minus;1, 1], masks [B, 1, 256, 256] in {{0, 1}}, and latent codes [B, 64, 64, 64]
(a 4&times; downsampling to 64 channels). The paper does not state the latent shape, so this is our choice.</p>

<h3>4.2 Hyperparameters</h3>
<p class="tcap">Table 4. Training settings (<code>configs/base.yaml</code> and training scripts)</p>
<table>
<thead><tr><th>Setting</th><th>Value</th><th>Source</th></tr></thead>
<tbody>
<tr><td>Seed</td><td>1234 (data split, test corruption, training)</td><td>ours</td></tr>
<tr><td>Image / crop size</td><td>256 &times; 256</td><td>proposal</td></tr>
<tr><td>Batch size</td><td>8</td><td>ours (GPU memory)</td></tr>
<tr><td>Optimiser</td><td>Adam, lr = 2 &times; 10<sup>&minus;4</sup>, &beta; = (0.5, 0.999), for all networks</td><td>paper</td></tr>
<tr><td>LR schedule</td><td>constant, then linear decay to 0 over the last N epochs</td><td>paper</td></tr>
<tr><td>&alpha; (VAE L1 weight)</td><td>10</td><td>paper</td></tr>
<tr><td>&lambda;<sub>1</sub> (latent L1 in T)</td><td>60</td><td>paper</td></tr>
<tr><td>&lambda;<sub>2</sub> (feature matching in T)</td><td>10</td><td>paper</td></tr>
<tr><td>KL weight</td><td>0.01 (0.001 in the VAE2 follow-up run)</td><td>ours, not given in paper</td></tr>
<tr><td>Pix2Pix L1 weight</td><td>100</td><td>Pix2Pix default</td></tr>
<tr><td>Focal loss</td><td>&alpha; = 0.25, &gamma; = 2</td><td>Lin et al. default</td></tr>
<tr><td>Detector threshold</td><td>0.3</td><td>ours (chosen on the test set)</td></tr>
<tr><td>Weight initialisation</td><td>N(0, 0.02) for Pix2Pix and discriminators</td><td>Pix2Pix default</td></tr>
</tbody></table>

<h3>4.3 Network architectures</h3>
<p class="tcap">Table 5. Architectures (<code>src/models/</code>)</p>
<table>
<thead><tr><th>Network</th><th>Structure</th></tr></thead>
<tbody>
<tr><td>Pix2Pix generator</td><td>U-Net with 8 down-sampling stages (4&times;4 conv, stride 2; channels 64, 128, 256, 512, 512, 512, 512, 512), BatchNorm, skip connections, dropout 0.5 in the first three up-sampling stages, tanh output</td></tr>
<tr><td>PatchGAN discriminator</td><td>70&times;70 receptive field, 3 strided layers from 64 channels, BatchNorm, LeakyReLU 0.2; 6 input channels (conditional) for Pix2Pix, 3 for the VAEs and T; also returns intermediate features for feature matching</td></tr>
<tr><td>VAE encoder</td><td>7&times;7 conv (64) &rarr; two stride-2 convs (128, 256) &rarr; 4 residual blocks &rarr; two 3&times;3 heads for &mu; and log &sigma;<sup>2</sup> (64 channels each); InstanceNorm, reflection padding</td></tr>
<tr><td>VAE generator</td><td>3&times;3 conv (64 &rarr; 256) &rarr; 4 residual blocks &rarr; two transposed convs (128, 64) &rarr; 7&times;7 conv to RGB, tanh</td></tr>
<tr><td>Latent discriminator D<sub>R,X</sub></td><td>four convolutions on the 64&times;64&times;64 code (128, 256, 256, 1 channels), InstanceNorm, LeakyReLU 0.2</td></tr>
<tr><td>Mapping network T</td><td>3&times;3 conv (64 &rarr; 128); local branch: 3 residual blocks; global branch: partial nonlocal block (embedding 64) + 3 residual blocks; 3&times;3 conv back to 64; output added to the input code (residual)</td></tr>
<tr><td>Scratch U-Net</td><td>depth 4, channels 32 to 512, two 3&times;3 conv + BatchNorm + ReLU per stage, max-pool down, 2&times;2 transposed conv up, 1&times;1 output</td></tr>
</tbody></table>

<h3>4.4 Training runs</h3>
<p class="tcap">Table 6. Training budget actually used</p>
<table>
<thead><tr><th>Model</th><th class="n">Epochs (constant + decay)</th><th class="n">Time</th><th class="n">Paper</th></tr></thead>
<tbody>
<tr><td>Pix2Pix (A)</td><td class="n">20 (10 + 10)</td><td class="n">&ndash;</td><td class="n">100 + decay</td></tr>
<tr><td>VAE2 (clean y)</td><td class="n">10 (5 + 5)</td><td class="n">4,637 s</td><td class="n">100 + decay</td></tr>
<tr><td>VAE1 (r and x, with D<sub>R,X</sub>)</td><td class="n">10 (5 + 5)</td><td class="n">8,245 s</td><td class="n">100 + decay</td></tr>
<tr><td>Scratch detector</td><td class="n">6 (3 + 3)</td><td class="n">&ndash;</td><td class="n">not stated</td></tr>
<tr><td>T, local only (B)</td><td class="n">5 (3 + 2)</td><td class="n">2,157 s</td><td class="n">100 + decay</td></tr>
<tr><td>T, full (C)</td><td class="n">5 (3 + 2)</td><td class="n">1,034 s</td><td class="n">100 + decay</td></tr>
<tr><td>T, no mask fusion (D)</td><td class="n">5 (3 + 2)</td><td class="n">1,049 s</td><td class="n">100 + decay</td></tr>
<tr><td>VAE2 follow-up (from VAE2, KL weight 0.001)</td><td class="n">10 (5 + 5)</td><td class="n">1,344 s</td><td class="n">&ndash;</td></tr>
</tbody></table>
<p class="note">Times are wall-clock on a shared GPU and are not comparable between rows. The mapping runs were first
started in parallel with 8 epochs each; this filled GPU memory and slowed all three, so they were restarted one after
another with 5 epochs each and identical settings. Dashes mark runs whose duration was not recorded.</p>

<h3>4.5 Where the generative AI concepts are applied in the code</h3>
<p>The figures below are excerpts from the project source. The line numbers match the files in the repository.</p>

{code(2, "code_degrade", "Synthetic degradation, <code>src/degrade/degrade.py</code>. Builds the synthetic domain X.")}
<div class="concept"><strong>Concept: synthetic data generation and the domain gap.</strong> Every training pair (x, y)
is produced on the fly from a clean image, with a defect mask as a by-product. All randomness comes from the
<code>rng</code> argument, so the test set can be rebuilt exactly. The domain gap that the method is meant to close is
the difference between this generator and real ageing.</div>

{code(3, "code_losses", "Loss functions, <code>src/train/losses.py</code>.")}
<div class="concept"><strong>Concept: variational inference and adversarial training.</strong>
<code>kl_divergence</code> is the closed-form KL divergence between the encoder's Gaussian and N(0, I) that makes the
autoencoder variational. <code>latent_d_loss</code> and <code>latent_enc_loss</code> are the two sides of the latent
adversarial game: the discriminator labels real-photo codes 1 and synthetic codes 0, and the encoder is trained with the
labels flipped. <code>focal_loss</code> handles the class imbalance of the scratch masks.</div>

{code(4, "code_vae1_step", "One VAE1 training step, <code>src/train/train_vae.py</code>.")}
<div class="concept"><strong>Concept: shared latent space for two domains.</strong> The same <code>vae</code> encodes
a synthetic batch and a real batch (line 91). Codes are drawn with the reparameterisation trick (line 94) so gradients
pass through the sampling step. Three optimisers alternate: the image discriminator, the latent discriminator (lines
101&ndash;107) and the VAE, whose total loss adds the latent adversarial term (lines 115&ndash;116).</div>

{code(5, "code_frozen", "Loading the two VAEs frozen for mapping training, <code>src/train/train_mapping.py</code>.")}

{code(6, "code_mapping_step", "One training step of the mapping network T, <code>src/train/train_mapping.py</code>.")}
<div class="concept"><strong>Concept: translation in latent space.</strong> Codes of x and y are computed without
gradients (lines 115&ndash;117). T maps z<sub>x</sub> and the frozen VAE2 decoder turns the result into an image; gradients
flow through the fixed decoder into T (lines 118&ndash;119). Line 133 is L<sub>T</sub> = 60 &middot; latent L1 + GAN + 10 &middot;
feature matching, with feature matching computed on the discriminator and on VGG19.</div>

{code(7, "code_pnl", "Partial nonlocal block, <code>src/models/pnl.py</code>.")}
<div class="concept"><strong>Concept: masked attention for structured defects.</strong> The affinity of Eq. 7&ndash;9
is a softmax over non-defect positions, which is what scaled dot-product attention computes when damaged positions are
excluded through <code>attn_mask</code>. <code>scale=1.0</code> matches the paper, which has no 1/&radic;d factor. A
unit test compares this against a direct loop over the formula.</div>

{code(8, "code_mapping", "Mapping network with local and global branches, <code>src/models/mapping.py</code>.")}
<div class="concept"><strong>Concept: mask-guided fusion.</strong> Line 39 is F<sub>fuse</sub> = (1 &minus; m) &middot;
local + m &middot; global (variant C); <code>fusion="sum"</code> gives the plain average used for variant D. Without a mask
only the local branch runs (variant B). The final residual connection means T learns a correction to the code rather than
a new code.</div>

{code(9, "code_infer", "Inference, <code>src/infer.py</code>: restored = G<sub>Y</sub>(T(E<sub>R,X</sub>(x), m)).")}

{code(10, "code_w2", "Latent gap measure, <code>src/eval/metrics.py</code>.")}

<h3>4.6 Web application, logging and testing</h3>
<p>To try the models on arbitrary photos we built a Streamlit web app. A user uploads an image (most formats, up to
25 MB), can crop, rotate and flip it, edit the detected damage mask with a brush, choose a restoration engine and
compare the result with the original using a slider. The engines are the latent variants C, B and D, Pix2Pix, a
classical OpenCV scratch remover and an enhancement-only mode. Optional post-processing covers denoising,
grey-world white balance, CLAHE contrast, saturation, sharpening and a blend with the original. The AI engines run
at up to 512 pixels on the long side, because the memory of the partial nonlocal block grows with the square of the
latent area. The app also has an engine comparison mode, batch processing of up to 20 photos and a results tab that
shows the saved evaluation tables.</p>
<p>Logging is configured in one module (<code>src/logging_config.py</code>) with rotating log files and masking of
secrets and personal paths. The pytest suite (328 test cases) covers tensor shapes, an overfit test for the VAE,
reproducibility of the degradation, the partial nonlocal block against its formula, the metrics, the user-study tool,
the restoration service and the app.</p>
</section>

<section class="chapter">
<h2>5. Results</h2>
<h3>5.1 Standard synthetic test set</h3>
<p>Table 7 gives the results on the 100 DIV2K images with a random mix of defects. For C and D, &ldquo;detector&rdquo;
means the mask came from our scratch detector, as it would in practice, and &ldquo;ground truth&rdquo; means the true
mask was given, which shows what the model can do with a perfect detector.</p>
<p class="tcap">Table 7. Standard test set (100 DIV2K images, 256&times;256)</p>
<table>
<thead><tr><th>Method</th><th class="n">PSNR &uarr;</th><th class="n">SSIM &uarr;</th><th class="n">LPIPS &darr;</th><th class="n">FID &darr;</th></tr></thead>
<tbody>
<tr><td>Input (degraded)</td><td class="n">21.33</td><td class="n">0.677</td><td class="n">0.402</td><td class="n">147.8</td></tr>
<tr class="best"><td>A: Pix2Pix</td><td class="n">24.11</td><td class="n">0.769</td><td class="n">0.238</td><td class="n">104.0</td></tr>
<tr><td>BM3D + Telea (ground-truth masks)</td><td class="n">23.29</td><td class="n">0.696</td><td class="n">0.372</td><td class="n">153.6</td></tr>
<tr><td>DIP (blind, 400 iterations)</td><td class="n">20.04</td><td class="n">0.589</td><td class="n">0.522</td><td class="n">205.2</td></tr>
<tr><td>B: latent, local branch only</td><td class="n">19.47</td><td class="n">0.619</td><td class="n">0.322</td><td class="n">179.3</td></tr>
<tr><td>C: local + global, detector masks</td><td class="n">19.94</td><td class="n">0.628</td><td class="n">0.314</td><td class="n">177.0</td></tr>
<tr><td>C: local + global, ground-truth masks</td><td class="n">20.19</td><td class="n">0.640</td><td class="n">0.299</td><td class="n">169.6</td></tr>
<tr><td>D: no mask fusion, detector masks</td><td class="n">19.70</td><td class="n">0.629</td><td class="n">0.311</td><td class="n">177.1</td></tr>
<tr><td>D: no mask fusion, ground-truth masks</td><td class="n">19.68</td><td class="n">0.629</td><td class="n">0.310</td><td class="n">177.0</td></tr>
</tbody></table>
<p>Pix2Pix is the best method on all four metrics. Only Pix2Pix (+2.78 dB) and BM3D + Telea (+1.96 dB) improve PSNR
over the damaged input. The three latent variants are below the input in PSNR, SSIM and FID, but all of them
improve LPIPS (0.31&ndash;0.32 against 0.40), so their outputs are perceptually closer to the clean image even though
pixel values differ more.</p>

<h3>5.2 Heavier damage: all four defects on every image</h3>
<p class="tcap">Table 8. All-defects test set (same 100 images)</p>
<table>
<thead><tr><th>Method</th><th class="n">PSNR &uarr;</th><th class="n">SSIM &uarr;</th><th class="n">LPIPS &darr;</th><th class="n">FID &darr;</th></tr></thead>
<tbody>
<tr><td>Input (degraded)</td><td class="n">18.74</td><td class="n">0.624</td><td class="n">0.501</td><td class="n">179.4</td></tr>
<tr class="best"><td>A: Pix2Pix</td><td class="n">22.50</td><td class="n">0.714</td><td class="n">0.316</td><td class="n">128.8</td></tr>
<tr><td>BM3D + Telea (ground-truth masks)</td><td class="n">20.89</td><td class="n">0.605</td><td class="n">0.480</td><td class="n">196.2</td></tr>
<tr><td>DIP (blind, 400 iterations)</td><td class="n">18.06</td><td class="n">0.532</td><td class="n">0.595</td><td class="n">224.2</td></tr>
<tr><td>B: latent, local branch only</td><td class="n">18.10</td><td class="n">0.583</td><td class="n">0.368</td><td class="n">192.5</td></tr>
<tr><td>C: local + global, detector masks</td><td class="n">19.00</td><td class="n">0.594</td><td class="n">0.360</td><td class="n">187.2</td></tr>
<tr><td>C: local + global, ground-truth masks</td><td class="n">19.25</td><td class="n">0.606</td><td class="n">0.349</td><td class="n">183.4</td></tr>
<tr><td>D: no mask fusion, detector masks</td><td class="n">18.45</td><td class="n">0.592</td><td class="n">0.357</td><td class="n">187.7</td></tr>
<tr><td>D: no mask fusion, ground-truth masks</td><td class="n">18.44</td><td class="n">0.592</td><td class="n">0.356</td><td class="n">188.5</td></tr>
</tbody></table>
<figure>{bar_chart()}<figcaption>Figure 11. PSNR of each method on the two test sets (C and D with detector masks).
Values are in Tables 7 and 8.</figcaption></figure>
<p>With heavier damage the ranking stays the same, but the full model C is now slightly above the damaged input in
PSNR (19.00 against 18.74 dB), while B and D are below it.</p>

<h3>5.3 Ablation</h3>
<p class="tcap">Table 9. Effect of each component (PSNR difference in dB)</p>
<table>
<thead><tr><th>Comparison</th><th class="n">Standard set</th><th class="n">All defects</th></tr></thead>
<tbody>
<tr><td>Global branch: C &minus; B, detector masks</td><td class="n">+0.47</td><td class="n">+0.90</td></tr>
<tr><td>Global branch: C &minus; B, ground-truth masks</td><td class="n">+0.72</td><td class="n">+1.15</td></tr>
<tr><td>Mask-guided fusion: C &minus; D, detector masks</td><td class="n">+0.24</td><td class="n">+0.55</td></tr>
<tr><td>Mask-guided fusion: C &minus; D, ground-truth masks</td><td class="n">+0.51</td><td class="n">+0.81</td></tr>
<tr><td>Pixel vs latent: A &minus; C, detector masks</td><td class="n">+4.17</td><td class="n">+3.50</td></tr>
</tbody></table>
<p>The global branch helps in every case, and it helps more when there is more structured damage, which is what the
paper's ablation also found. Mask-guided fusion helps clearly when the mask is correct; with detector masks the gain
on the standard set is small (and SSIM and LPIPS for C and D are practically equal there). Every model was trained once,
so differences of a few tenths of a decibel should not be read as established.</p>

<h3>5.4 Why the latent pipeline falls behind Pix2Pix</h3>
<p>A latent model can never produce a better image than its decoder can. To find the limit, we passed the clean test
images through VAE2 and back (Table 10).</p>
<p class="tcap">Table 10. Round-trip measurements on the 100 test images</p>
<table>
<thead><tr><th>Measurement</th><th class="n">PSNR</th><th class="n">SSIM</th></tr></thead>
<tbody>
<tr><td>VAE2 round trip on clean images, G<sub>Y</sub>(E<sub>Y</sub>(y))</td><td class="n">22.37</td><td class="n">0.789</td></tr>
<tr><td>VAE1 round trip on degraded images</td><td class="n">23.88</td><td class="n">0.829</td></tr>
<tr><td>VAE1 encoder straight into VAE2 decoder, no T</td><td class="n">11.89</td><td class="n">0.287</td></tr>
<tr><td>Full pipeline, variant B</td><td class="n">19.47</td><td class="n">0.619</td></tr>
<tr><td>Follow-up: VAE2 retrained with KL weight 0.001, clean round trip</td><td class="n">24.37</td><td class="n">0.868</td></tr>
<tr><td>Follow-up: VAE1 encoder into the retrained VAE2, no T</td><td class="n">12.15</td><td class="n">0.313</td></tr>
</tbody></table>
<p>VAE2 reconstructs undamaged images at only 22.37 dB, already below what Pix2Pix achieves on damaged ones (24.11 dB).
The mapping itself works: without T the codes decode to an unusable image (11.89 dB), and T raises this by about
7.6 dB to 19.47 dB, about 87% of the VAE2 limit. The weak point is VAE2, most likely because of the short training
(10 epochs) and the KL weight. A follow-up run continued VAE2 for 10 more epochs with a KL weight of 0.001 and raised
its clean round trip to 24.37 dB / 0.868, above the Pix2Pix result. Retraining T on this improved VAE2 was started,
but the new mapping networks had not been evaluated when this report was written, so we cannot say how much of the gap
to Pix2Pix it closes.</p>

<h3>5.5 Latent domain alignment</h3>
<figure style="width:62%;margin-left:auto;margin-right:auto">{line_chart()}<figcaption>Figure 12. Wasserstein distance between
codes of the stand-in real set (R) and the synthetic set (X) during VAE1 training.</figcaption></figure>
<p>The distance between the two domains in VAE1's latent space fell from 1.27 after the first epoch to 0.73 after the
last, with most of the reduction in the first six epochs. The latent discriminator therefore did pull the two domains
together, as in the paper. Because domain R here is the stand-in set and the distance is our own definition, the values
cannot be compared with the paper's Table 3. We did not train VAE1 without the latent discriminator, so we have no
measurement of how much of this reduction is due to the discriminator rather than the shared encoder alone.</p>

<h3>5.6 Scratch detector</h3>
<p class="tcap">Table 11. Detector on the standard synthetic test set (pixel level)</p>
<table>
<thead><tr><th>Threshold</th><th class="n">Precision</th><th class="n">Recall</th><th class="n">F1</th><th class="n">IoU</th></tr></thead>
<tbody>
<tr><td>0.5</td><td class="n">0.92</td><td class="n">0.49</td><td class="n">0.64</td><td class="n">0.47</td></tr>
<tr><td>0.3 (used)</td><td class="n">0.68</td><td class="n">0.70</td><td class="n">0.69</td><td class="n">0.53</td></tr>
</tbody></table>
<p>At the usual threshold of 0.5 the detector is precise but misses about half of the defect pixels, mostly thin and
faint scratches. Lowering the threshold to 0.3 balances precision and recall. This threshold was chosen on the same
100 images it is evaluated on, so these numbers are slightly optimistic. Evaluation on real annotated photos was not
possible.</p>

<h3>5.7 Stand-in &ldquo;real&rdquo; photos</h3>
<p class="tcap">Table 12. BRISQUE on the 50 stand-in test photos (lower is reported as better)</p>
<table>
<thead><tr><th>Input</th><th>A: Pix2Pix</th><th>BM3D + Telea</th><th>DIP</th><th>B</th><th>C</th><th>D</th></tr></thead>
<tbody><tr><td>44.5</td><td>23.7</td><td>55.8</td><td>61.4</td><td>2.98</td><td>4.25</td><td>4.13</td></tr></tbody>
</table>
<p>The latent models get far lower BRISQUE scores than everything else, but this should not be read as better
restoration. Their outputs are smooth and recoloured, and BRISQUE rewards smoothness; it measures image statistics,
not whether the content was restored correctly. Looking at the images, the latent models removed the sepia tone and
fading that the stand-in adds and that the training degradation never contained, while Pix2Pix, DIP and BM3D left the
sepia cast in place. This is the kind of generalisation across the domain gap that the paper argues for. The latent
outputs also showed over-saturated colour, some remaining pale blotches and texture artifacts. Since the stand-in is
synthetic, this observation is only suggestive.</p>

<h3>5.8 One real photograph</h3>
<p>As an informal check, one damaged real photograph (473&times;600 pixels, processed at 404&times;512) was restored in
the web app with variant C. The result was poor: wide horizontal creases were not removed, faces were smeared and lost
detail, and a pink streak appeared. Creases and folds are not among our synthetic defects, the detector learned only thin
scratches and holes, the VAE reconstruction is weak (Section 5.4) and there is no face-specific component. This was a
single image, not a measurement, but it shows that the synthetic scores above do not carry over to real photos.</p>
</section>

<section class="chapter">
<h2>6. Observations and Conclusion</h2>
<h3>6.1 Observations</h3>
<ol>
<li><strong>The architecture works as designed, but the budget limits it.</strong> Every part of the method was
implemented, trained and run end to end. With 10 VAE epochs and 5 mapping epochs, against the paper's 100 or more,
the latent model did not beat a pixel-space Pix2Pix trained for 20 epochs on any metric.</li>
<li><strong>The decoder sets the ceiling.</strong> In a two-stage latent method, a weak VAE2 caps every later result.
Measuring the VAE2 round trip early would have shown this before the mapping networks were trained. Lowering the KL
weight to 0.001 and training longer raised the ceiling from 22.37 to 24.37 dB.</li>
<li><strong>The global branch earns its place.</strong> The partial nonlocal block improved PSNR in every comparison,
by up to 1.15 dB, and more on images with more scratches and holes.</li>
<li><strong>Mask quality matters.</strong> Mask-guided fusion gave a clear gain with true masks but only a small one
with our detector's masks. A better detector would help the full model directly.</li>
<li><strong>Latent models trade pixel accuracy for perceptual quality.</strong> They lose to the damaged input in PSNR
but beat it in LPIPS, and they removed colour casts they had never been trained on. Pixel metrics alone understate
what they do and BRISQUE overstates it.</li>
<li><strong>Synthetic results do not predict real results.</strong> The one real photo we tried failed on damage
types (creases, folds) that the degradation pipeline does not produce.</li>
</ol>

<h3>6.2 Deviations from the proposal</h3>
<ul>
<li>No real old photos were collected; a synthetic stand-in replaced them for VAE1 training and all &ldquo;real&rdquo;
measurements.</li>
<li>The scratch detector was not fine-tuned or evaluated on real annotated photos.</li>
<li>BM3D was followed by Telea inpainting instead of EdgeConnect.</li>
<li>The user study was not run (the tooling exists).</li>
<li>Mapping training was cut from 8 to 5 epochs per variant; VAE1 was not trained without the latent discriminator,
so the paper's Table 3 style comparison was not made.</li>
<li>Each model was trained once, with one seed.</li>
</ul>

<h3>6.3 Limitations</h3>
<ul>
<li>256&times;256 crops, batch size 8, a 5,000-image training subset and far fewer epochs than the paper.</li>
<li>Synthetic degradation only approximates real damage and does not include creases, folds or tears.</li>
<li>FID on 100 images is noisy, and BRISQUE indicates image statistics rather than correct restoration.</li>
<li>The detector threshold was tuned on the test images.</li>
<li>No face-specific restoration; the web app processes AI engines at up to 512 pixels.</li>
<li>GAN and VAE training can be unstable. We saw no collapse, but did not test this systematically.</li>
</ul>

<h3>6.4 Future work</h3>
<p>The next steps, in order of expected value, are: evaluate the mapping networks retrained on the improved VAE2;
collect and license real old photographs so that VAE1 can be trained on real domain R and the user study can be run;
annotate real scratch masks to fine-tune and evaluate the detector; add creases, folds and tears to the degradation
pipeline; train VAE1 without the latent discriminator to measure its effect; and repeat the main runs with several seeds.</p>

<h3>6.5 Conclusion</h3>
<p>We implemented the triplet domain translation method of Wan et al. from scratch, with all of its components:
the two VAEs with latent adversarial alignment, the latent mapping network, the partial nonlocal block with
mask-guided fusion and the scratch detector, together with three baselines and a fixed evaluation protocol. The
experiments reproduce the direction of two of the paper's findings: the latent discriminator narrows the gap between
domains (1.27 to 0.73), and the global branch improves restoration of structured damage (up to +1.15 dB). They do not
reproduce the paper's main result. At our training budget the simpler Pix2Pix baseline restored synthetic images
best, and the latent model is held back by the reconstruction quality of its clean-image VAE. Whether the method
generalises better to real photographs, which is its central claim, remains untested here because no real photographs
were available.</p>
</section>

<section class="chapter">
<h2>7. References</h2>
<ol>
<li>Z. Wan, B. Zhang, D. Chen, P. Zhang, D. Chen, J. Liao and F. Wen, &ldquo;Bringing Old Photos Back to Life,&rdquo;
in <em>Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)</em>, 2020, pp. 2747&ndash;2757.
arXiv:2004.09484.</li>
<li>Microsoft, &ldquo;Bringing-Old-Photos-Back-to-Life,&rdquo; official code. https://github.com/microsoft/Bringing-Old-Photos-Back-to-Life</li>
<li>P. Isola, J.-Y. Zhu, T. Zhou and A. A. Efros, &ldquo;Image-to-Image Translation with Conditional Adversarial
Networks,&rdquo; CVPR 2017.</li>
<li>D. P. Kingma and M. Welling, &ldquo;Auto-Encoding Variational Bayes,&rdquo; ICLR 2014.</li>
<li>X. Mao, Q. Li, H. Xie, R. Y. K. Lau, Z. Wang and S. P. Smolley, &ldquo;Least Squares Generative Adversarial
Networks,&rdquo; ICCV 2017.</li>
<li>X. Wang, R. Girshick, A. Gupta and K. He, &ldquo;Non-local Neural Networks,&rdquo; CVPR 2018.</li>
<li>T.-Y. Lin, P. Goyal, R. Girshick, K. He and P. Doll&aacute;r, &ldquo;Focal Loss for Dense Object Detection,&rdquo;
ICCV 2017.</li>
<li>D. Ulyanov, A. Vedaldi and V. Lempitsky, &ldquo;Deep Image Prior,&rdquo; CVPR 2018.</li>
<li>K. Dabov, A. Foi, V. Katkovnik and K. Egiazarian, &ldquo;Image Denoising by Sparse 3-D Transform-Domain
Collaborative Filtering,&rdquo; IEEE Trans. Image Processing, 16(8), 2007.</li>
<li>A. Telea, &ldquo;An Image Inpainting Technique Based on the Fast Marching Method,&rdquo; Journal of Graphics
Tools, 9(1), 2004.</li>
<li>O. Ronneberger, P. Fischer and T. Brox, &ldquo;U-Net: Convolutional Networks for Biomedical Image
Segmentation,&rdquo; MICCAI 2015.</li>
<li>R. Zhang, P. Isola, A. A. Efros, E. Shechtman and O. Wang, &ldquo;The Unreasonable Effectiveness of Deep Features
as a Perceptual Metric,&rdquo; CVPR 2018 (LPIPS).</li>
<li>M. Heusel, H. Ramsauer, T. Unterthiner, B. Nessler and S. Hochreiter, &ldquo;GANs Trained by a Two Time-Scale
Update Rule Converge to a Local Nash Equilibrium,&rdquo; NeurIPS 2017 (FID).</li>
<li>A. Mittal, A. K. Moorthy and A. C. Bovik, &ldquo;No-Reference Image Quality Assessment in the Spatial Domain,&rdquo;
IEEE Trans. Image Processing, 21(12), 2012 (BRISQUE).</li>
<li>E. Agustsson and R. Timofte, &ldquo;NTIRE 2017 Challenge on Single Image Super-Resolution: Dataset and Study,&rdquo;
CVPR Workshops 2017 (DIV2K).</li>
<li>M. Everingham et al., &ldquo;The PASCAL Visual Object Classes Challenge: A Retrospective,&rdquo; IJCV 111(1), 2015.</li>
</ol>
</section>
</body></html>
"""

(HERE / "PhotoRevive_Project_Report.html").write_text(HTML, encoding="utf-8")
print("written", HERE / "PhotoRevive_Project_Report.html")
