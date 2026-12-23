"""Builds PhotoRevive_Project_Report.html; print it to PDF with headless Chrome.

Numbers come from ReviveAl/docs/REPORT.md (rounded in the text).
Older versions: long_version/ (22 pages) and six_page_v1/ (first short version with code).
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID = "#191919", "#555555", "#e2e2e2"

# ---------------------------------------------------------------- charts
PSNR = [  # method, random defect mix, all four defects
    ("Damaged", 21.33, 18.74),
    ("Pix2Pix", 24.11, 22.50),
    ("BM3D+Telea", 23.29, 20.89),
    ("DIP", 20.04, 18.06),
    ("Local only", 19.47, 18.10),
    ("Full model", 19.94, 19.00),
    ("No fusion", 19.70, 18.45),
]


def bar_chart():
    W, H = 660, 280
    left, right, top, bottom = 46, 10, 34, 40
    pw, ph = W - left - right, H - top - bottom
    y = lambda v: top + ph * (1 - v / 25.0)
    g = pw / len(PSNR)
    bw = 22
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="PSNR per method">']
    for t in range(0, 26, 5):
        s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID}"/>')
        s.append(f'<text x="{left-8}" y="{y(t)+4:.1f}" text-anchor="end" font-size="11" fill="{INK2}">{t}</text>')
    s.append(f'<text x="12" y="{top+ph/2}" transform="rotate(-90 12 {top+ph/2})" text-anchor="middle" '
             f'font-size="11" fill="{INK2}">PSNR (dB)</text>')
    for i, (name, a, b) in enumerate(PSNR):
        cx = left + g * i + g / 2
        for v, col, dx in ((a, BLUE, -bw - 1), (b, ORANGE, 1)):
            x0, y0, r = cx + dx, y(v), 4
            s.append(f'<path d="M{x0:.1f},{y(0):.1f} V{y0 + r:.1f} Q{x0:.1f},{y0:.1f} {x0 + r:.1f},{y0:.1f} '
                     f'H{x0 + bw - r:.1f} Q{x0 + bw:.1f},{y0:.1f} {x0 + bw:.1f},{y0 + r:.1f} V{y(0):.1f} Z" fill="{col}"/>')
        s.append(f'<text x="{cx:.1f}" y="{H-bottom+17}" text-anchor="middle" font-size="11" fill="{INK}">{name}</text>')
    s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{INK2}"/>')
    lx = left
    for col, lab in ((BLUE, "Normal test set"), (ORANGE, "Every image has all four defects")):
        s.append(f'<rect x="{lx}" y="10" width="11" height="11" rx="2" fill="{col}"/>')
        s.append(f'<text x="{lx+16}" y="19.5" font-size="11" fill="{INK}">{lab}</text>')
        lx += 150
    s.append("</svg>")
    return "".join(s)


GAP = [(0, 1.27), (3, 0.98), (6, 0.77), (9, 0.73)]


def line_chart():
    W, H = 420, 220
    left, right, top, bottom = 46, 20, 16, 42
    pw, ph = W - left - right, H - top - bottom
    x = lambda e: left + pw * e / 9
    y = lambda v: top + ph * (1 - v / 1.4)
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="Latent gap during VAE1 training">']
    for t in (0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4):
        s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="{GRID}"/>')
        s.append(f'<text x="{left-8}" y="{y(t)+4:.1f}" text-anchor="end" font-size="11" fill="{INK2}">{t:.1f}</text>')
    for e in range(10):
        s.append(f'<text x="{x(e):.1f}" y="{H-bottom+16}" text-anchor="middle" font-size="11" fill="{INK2}">{e}</text>')
    s.append(f'<text x="{left+pw/2}" y="{H-6}" text-anchor="middle" font-size="11" fill="{INK2}">training epoch</text>')
    s.append(f'<text x="12" y="{top+ph/2}" transform="rotate(-90 12 {top+ph/2})" text-anchor="middle" '
             f'font-size="11" fill="{INK2}">gap between domains</text>')
    s.append(f'<line x1="{left}" x2="{W-right}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{INK2}"/>')
    pts = " ".join(f"{x(e):.1f},{y(v):.1f}" for e, v in GAP)
    s.append(f'<polyline points="{pts}" fill="none" stroke="{BLUE}" stroke-width="2"/>')
    for e, v in GAP:
        s.append(f'<circle cx="{x(e):.1f}" cy="{y(v):.1f}" r="4.5" fill="{BLUE}" stroke="#fff" stroke-width="2"/>')
        lx, anchor = (x(e) + 9, "start") if e == 0 else (x(e), "middle")
        s.append(f'<text x="{lx:.1f}" y="{y(v)-10:.1f}" text-anchor="{anchor}" font-size="11" fill="{INK}">{v:.2f}</text>')
    s.append("</svg>")
    return "".join(s)


def pipeline():
    """Simple left-to-right pipeline with as little text as possible."""
    def photo(x, y, faded):
        fill = "#e9dcc3" if faded else "#dceaf8"
        hill = "#b59b72" if faded else "#5f9be0"
        out = [f'<rect x="{x}" y="{y}" width="74" height="58" rx="4" fill="{fill}" stroke="#5b6573" stroke-width="1.5"/>',
               f'<circle cx="{x+54}" cy="{y+16}" r="7" fill="{"#d9c08f" if faded else "#f5c242"}"/>',
               f'<path d="M{x+4},{y+54} L{x+26},{y+28} L{x+42},{y+44} L{x+52},{y+34} L{x+70},{y+54} Z" fill="{hill}"/>']
        if faded:
            out += [f'<path d="M{x+10},{y+6} q14,20 8,48" stroke="#fff" stroke-width="2" fill="none"/>',
                    f'<path d="M{x+46},{y+40} l20,12" stroke="#fff" stroke-width="1.6"/>']
        return "".join(out)

    def box(x, y, w, label, fill):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="50" rx="10" fill="{fill}" stroke="#5b6573" stroke-width="1.3"/>'
                f'<text x="{x+w/2}" y="{y+30}" text-anchor="middle" font-size="14" fill="{INK}">{label}</text>')

    arrow = lambda x1, y1, x2, y2: (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#4a5568" '
                                     f'stroke-width="1.8" marker-end="url(#pa)"/>')
    s = ['<svg viewBox="0 0 760 175" width="100%" role="img" aria-label="Restoration pipeline">',
         '<defs><marker id="pa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" fill="#4a5568"/></marker></defs>']
    s.append(photo(8, 92, True))
    s.append(f'<text x="45" y="168" text-anchor="middle" font-size="13" fill="{INK2}">old photo</text>')
    s.append(box(120, 96, 110, "Encode", "#dceaf8"))
    s.append(box(275, 96, 150, "Fix in latent space", "#dceaf8"))
    s.append(box(470, 96, 110, "Decode", "#dceaf8"))
    s.append(box(275, 10, 150, "Find scratches", "#fde6d7"))
    s.append(photo(676, 92, False))
    s.append(f'<text x="713" y="168" text-anchor="middle" font-size="13" fill="{INK2}">restored</text>')
    s += [arrow(84, 121, 118, 121), arrow(230, 121, 273, 121), arrow(425, 121, 468, 121), arrow(580, 121, 674, 121),
          f'<path d="M45,90 V35 H271" stroke="#4a5568" stroke-width="1.8" fill="none" marker-end="url(#pa)"/>',
          arrow(350, 60, 350, 94)]
    s.append(f'<text x="358" y="82" font-size="12" fill="{INK2}">mask</text>')
    s.append("</svg>")
    return "".join(s)


# ---------------------------------------------------------------- document
HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>PhotoRevive: Project Report</title>
<style>
@page {{ size: A4; margin: 18mm 19mm 18mm 19mm;
  @bottom-center {{ content: counter(page); font-family: 'Liberation Serif', serif; font-size: 9.5pt; color: #555; }} }}
@page :first {{ @bottom-center {{ content: none; }} }}
html {{ font-family: 'Liberation Serif', 'Times New Roman', serif; font-size: 11.5pt; color: #191919; line-height: 1.42; }}
body {{ margin: 0; }}
h1, h2 {{ font-family: 'Liberation Sans', sans-serif; color: #111; }}
h2 {{ font-size: 13.5pt; margin: 14pt 0 5pt; break-after: avoid; }}
p {{ margin: 0 0 7pt; text-align: justify; hyphens: auto; }}
ul {{ margin: 0 0 7pt; padding-left: 18pt; }}
li {{ margin-bottom: 2pt; }}
table {{ border-collapse: collapse; width: 100%; margin: 4pt 0 6pt; font-size: 10pt; }}
tr {{ break-inside: avoid; }}
th, td {{ border-bottom: 0.5pt solid #bbb; padding: 3pt 6pt; text-align: left; }}
thead th {{ border-top: 1.1pt solid #333; border-bottom: 0.9pt solid #333; font-family: 'Liberation Sans', sans-serif; font-size: 9.5pt; }}
tbody tr:last-child td {{ border-bottom: 1.1pt solid #333; }}
td.n, th.n {{ text-align: right; }}
tr.best td {{ font-weight: bold; }}
.tcap {{ font-size: 10pt; margin: 8pt 0 1pt; font-weight: bold; font-family: 'Liberation Sans', sans-serif; break-after: avoid; }}
figure {{ margin: 8pt 0 10pt; break-inside: avoid; text-align: center; }}
figure img {{ max-width: 100%; }}
figcaption {{ font-size: 9.5pt; color: #333; margin-top: 3pt; }}
ol.refs {{ font-size: 9.5pt; padding-left: 16pt; margin: 0; }}

.title-page {{ height: 255mm; display: flex; flex-direction: column; justify-content: space-between; text-align: center; break-after: page; }}
.title-page .course {{ font-family: 'Liberation Sans', sans-serif; font-size: 12pt; color: #333; margin-top: 20mm; }}
.title-page h1 {{ font-size: 24pt; line-height: 1.2; margin: 14mm 0 4mm; }}
.title-page .sub {{ font-size: 14pt; color: #333; }}
.members {{ width: 65%; margin: 0 auto; font-size: 12pt; }}
.members th, .members td {{ padding: 5pt 8pt; }}
.title-page p {{ text-align: center; }}
</style></head><body>

<div class="title-page">
  <div>
    <div class="course">GENERATIVE AI &middot; COURSE PROJECT</div>
    <h1>PhotoRevive</h1>
    <div class="sub">Restoring old, damaged photos with generative models</div>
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
    <p style="font-size:10.5pt;color:#444">Based on the paper &ldquo;Bringing Old Photos Back to Life&rdquo; by Wan et al. (CVPR 2020)</p>
    <p>November 2026</p>
  </div>
</div>

<h2 style="margin-top:0">Abstract</h2>
<p>For this project we tried to rebuild the old photo restoration system from the paper &ldquo;Bringing Old Photos
Back to Life&rdquo; by Wan et al. We wrote the whole thing ourselves in PyTorch instead of using the authors&rsquo;
code. The idea is to fix a photo inside the latent space of a VAE rather than working on the pixels directly. We
trained it on images we damaged ourselves and compared it with simpler methods such as Pix2Pix. Some parts worked the
way the paper said they would, but with the small amount of training we could afford, plain Pix2Pix still gave the
best results. Most of this comes down to one weak part of our model, which we explain in the results.</p>

<h2>1. Introduction</h2>
<p>Most families have old photos that are scratched, faded or blurry. Fixing them by hand in Photoshop takes a lot of
time, so we wanted to see how well a generative model could do it automatically.</p>
<p>The hard part is training data. To train a network you need the damaged photo and the same photo before it was
damaged, and for real old photos the clean version simply does not exist. The common workaround is to take clean
photos and add fake scratches and noise to them. The problem is that fake damage never looks exactly like real
damage, so a model trained this way can look good on our test set and still fail on a real photo from an album.</p>
<p>The paper we followed tries to get around this. It puts real old photos and our fake damaged photos through the
same encoder and forces them to end up in the same latent space. The model then learns to repair photos in that
space. Since real and fake photos look alike there, the hope is that what the model learns on fake damage also works
on real damage.</p>

<h2>2. Dataset Description</h2>
<p>We used two public datasets. For training we took 5,000 random images from PASCAL VOC 2012 (4,500 for training and
500 for checking progress). For testing we used the 100 validation images from DIV2K, which are clean, high quality
photos. All images were cropped to 256&times;256.</p>
<p>None of these photos are old, so we added the damage ourselves with a script. It draws random scratches and dust,
cuts out a few holes and fills them with a paper texture, adds film grain and blurs the image a bit. Not every photo
gets every kind of damage. The script also saves a mask that marks where the scratches and holes are, which we later
used to train the scratch detector. Training photos get new random damage every time they are loaded. The test photos
were damaged once and saved, so that every method is tested on exactly the same images. We also made a second, harder
copy of the test set where every photo has all four kinds of damage.</p>
<p>We did not manage to collect real old photos. The model needs a set of &ldquo;real&rdquo; photos for training, so
we made a stand-in set of 750 DIV2K images with extra effects that the training data never has: a sepia tint,
fading and darker corners. This is still fake, and we keep that in mind when reading the results.</p>

<h2>3. Methodology</h2>
<figure>{pipeline()}<figcaption>Figure 1. How a photo is restored, in short.</figcaption></figure>
<p>Figure 1 shows the basic idea. The old photo is first turned into a compact code by an encoder. A mapping network
then changes that code into the code of a clean photo, and a decoder turns it back into an image. At the same time a
separate network looks for scratches and gives the mapping network a mask of where they are.</p>
<figure><img src="figures/architecture.jpg" alt="Architecture of the triplet domain translation network">
<figcaption>Figure 2. Full architecture of our model. Stage I trains the two VAEs; Stage II freezes them and trains
only the mapping network.</figcaption></figure>
<p>Figure 2 shows the full model. Training happens in two stages.</p>
<p><b>Stage I.</b> We train two VAEs. The first one takes both real and fake damaged photos through one shared
encoder. A small latent discriminator tries to guess whether a code came from a real or a fake photo, and the encoder
is trained to fool it. This is what pushes the two kinds of photos into the same latent space. The second VAE is
trained only on clean photos, so it learns what a clean code looks like.</p>
<p><b>Stage II.</b> Both VAEs are frozen and we train only the mapping network on pairs of damaged and clean photos.
It has two branches. The local branch is a few residual blocks and deals with things like grain and blur, which can be
fixed by looking at nearby pixels. Scratches and holes are different, because the content underneath is gone. For
those the global branch uses attention to copy information from undamaged parts of the photo, and the scratch mask
tells it which areas to ignore as a source. The mask also decides how the two branches are mixed: inside a scratch the
global branch is used, everywhere else the local one. The loss compares the predicted code with the real clean code,
and a discriminator on the final image pushes the output to look sharp and realistic.</p>
<p>To find out whether all this is worth it, we compared it with Pix2Pix, which does the same job directly on
pixels, and with two methods that do not need training: Deep Image Prior, and BM3D denoising followed by OpenCV
inpainting. We also trained two cut-down versions of our model, one without the global branch and one that averages
the two branches instead of using the mask. To score the results we used PSNR and SSIM, which measure how close the
output is to the clean photo, and LPIPS, which is closer to how different two images look to a person.</p>

<h2>4. Implementation</h2>
<p>Everything was written in Python with PyTorch. We split the code into parts for the damage script, the models,
training, evaluation and the baselines. All training was done on one GPU (NVIDIA RTX 4000 Ada) that other
people were also using, which limited how long we could train.</p>
<p class="tcap">Table 1. Main training settings</p>
<table>
<thead><tr><th>Setting</th><th>Value</th></tr></thead>
<tbody>
<tr><td>Image size</td><td>256 &times; 256</td></tr>
<tr><td>Batch size</td><td>8</td></tr>
<tr><td>Optimizer</td><td>Adam, learning rate 0.0002</td></tr>
<tr><td>Epochs</td><td>Pix2Pix 20, each VAE 10, mapping network 5, scratch detector 6</td></tr>
<tr><td>Loss weights</td><td>same as the paper</td></tr>
</tbody></table>
<p>The paper trains for more than 100 epochs, so our numbers come from much shorter training. At one point we
started all three mapping networks at the same time, which filled the GPU memory and slowed everything down, so we
had to stop them and run them one after the other with fewer epochs.</p>
<p>The scratch detector is a U-Net. Scratches only cover a tiny part of each photo, so we trained it with focal loss, which
gives more weight to the rare scratch pixels instead of letting the easy background dominate. For the global branch we used PyTorch&rsquo;s built-in attention function and blocked the damaged areas
through its mask, and we wrote a test to check it against the formula in the paper.</p>
<p>We also built a small web app with Streamlit. You upload a photo, the app finds the scratches, you can correct the
mask with a brush, and then you pick which model to use and compare the result with the original using a slider.</p>

<h2>5. Results</h2>
<p>Table 2 and Figure 3 show the main results. Pix2Pix came out on top. Our model actually has a lower PSNR than the damaged photo itself, although its LPIPS is
better, so its outputs look closer to the clean photo even though the pixel values are further off. Adding the global
branch helped, by about half a dB on the normal test set and almost 1 dB on the harder one, so it does its job on
scratches and holes.</p>
<p class="tcap">Table 2. Results on the 100 test photos (higher PSNR and SSIM is better, lower LPIPS is better)</p>
<table>
<thead><tr><th>Method</th><th class="n">PSNR (dB)</th><th class="n">SSIM</th><th class="n">LPIPS</th></tr></thead>
<tbody>
<tr><td>Damaged photo, no fixing</td><td class="n">21.3</td><td class="n">0.68</td><td class="n">0.40</td></tr>
<tr class="best"><td>Pix2Pix</td><td class="n">24.1</td><td class="n">0.77</td><td class="n">0.24</td></tr>
<tr><td>BM3D + inpainting</td><td class="n">23.3</td><td class="n">0.70</td><td class="n">0.37</td></tr>
<tr><td>Deep Image Prior</td><td class="n">20.0</td><td class="n">0.59</td><td class="n">0.52</td></tr>
<tr><td>Our model, local branch only</td><td class="n">19.5</td><td class="n">0.62</td><td class="n">0.32</td></tr>
<tr><td>Our model, full</td><td class="n">19.9</td><td class="n">0.63</td><td class="n">0.31</td></tr>
<tr><td>Our model, no mask fusion</td><td class="n">19.7</td><td class="n">0.63</td><td class="n">0.31</td></tr>
</tbody></table>
<figure>{bar_chart()}<figcaption>Figure 3. PSNR of each method on the normal test set and on the harder set.</figcaption></figure>
<p>We wanted to know why our model lost to Pix2Pix, so we passed clean photos through the second VAE and back without
changing anything. They came out at only about 22.4 dB. That is the best our model could ever do, and it is already
lower than what Pix2Pix gets from damaged photos. So the problem is mainly the VAE, which was not trained long
enough. When we trained it for 10 more epochs with a smaller KL weight, this went up to about 24.4 dB. We did not have
time to retrain and test the whole model on top of the improved VAE.</p>
<figure style="width:58%;margin-left:auto;margin-right:auto">{line_chart()}<figcaption>Figure 4. Gap between real and
fake photos in the latent space while training the first VAE.</figcaption></figure>
<p>The latent discriminator did what it is supposed to do. The gap between the real and fake photo codes went down
from 1.27 to 0.73 during training (Figure 4). The scratch detector found about 70% of the scratch pixels. On the
stand-in &ldquo;real&rdquo; photos, our model removed the sepia tint and fading even though it never saw them during
training, while Pix2Pix left them in. We also tried one real damaged photo in the app, and the result was bad:
large creases were not removed and faces got smeared.</p>

<h2>6. Observations and Conclusion</h2>
<p>We got the whole system working from start to end, and two of the paper&rsquo;s ideas showed up clearly in our
results. The latent discriminator brought real and fake photos closer together, and the global branch helped with
scratches and holes. The main result of the paper did not show up, though. With our short training, simple Pix2Pix
was better on every score.</p>
<p>The biggest lesson for us was that in a model like this the decoder sets the limit. If the clean VAE cannot
reconstruct a clean photo well, nothing after it can fix that. We should have checked this before training the
mapping networks, not after. It was also interesting that our model handled the sepia tint it had never seen, which
is the kind of behaviour the paper is aiming for.</p>
<p>The main limits of our work are the short training, the lack of real old photos, and damage types like folds and
creases that our script does not create. If we continued, we would test the model on the improved VAE, collect real
old photos, and add folds and creases to the damage script.</p>

<h2>References</h2>
<ol class="refs">
<li>Z. Wan et al., &ldquo;Bringing Old Photos Back to Life,&rdquo; CVPR 2020.</li>
<li>P. Isola et al., &ldquo;Image-to-Image Translation with Conditional Adversarial Networks&rdquo; (Pix2Pix), CVPR 2017.</li>
<li>D. P. Kingma and M. Welling, &ldquo;Auto-Encoding Variational Bayes,&rdquo; ICLR 2014.</li>
<li>D. Ulyanov et al., &ldquo;Deep Image Prior,&rdquo; CVPR 2018.</li>
<li>E. Agustsson and R. Timofte, &ldquo;NTIRE 2017 Challenge on Single Image Super-Resolution&rdquo; (DIV2K), CVPRW 2017.</li>
</ol>
</body></html>
"""

(HERE / "PhotoRevive_Project_Report.html").write_text(HTML, encoding="utf-8")
print("written", HERE / "PhotoRevive_Project_Report.html")
