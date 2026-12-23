# -*- coding: utf-8 -*-
"""Lesson script: scenes -> steps -> (Urdu/Hindi narration, visual elements added in that step)."""
import os
from engine import *  # noqa

FIG = os.path.join(os.path.dirname(__file__), "..", "Report", "figures")

# ---- shared pictures
CLEAN = make_photo()
SCR, MASK1 = add_scratches(CLEAN)
HOLE, MASK2 = add_holes(SCR, MASK1)
GRAIN = add_grain(HOLE)
DAMAGED = add_blur(GRAIN)
NOISY = add_blur(add_grain(CLEAN, 22), 1.6)
REALOLD = sepia(DAMAGED)
MASK_RGB = MASK2.convert("RGB")
LAT_X = latent_img(1, hue=(0.9, 0.5, 0.3))
LAT_Y = latent_img(2, hue=(0.3, 0.8, 0.6))

S = []  # scenes


def scene(en, ur, steps):
    S.append(dict(en=en, ur=ur, steps=steps))


# ============================================================== 0 intro
scene("PhotoRevive: Bringing Old Photos Back to Life", "پرانی تصویروں کو نئی زندگی", [
    ("السلام علیکم! آج کی اس class میں ہم آپ کے پورے project، PhotoRevive کو شروع سے آخر تک سمجھیں گے۔ "
     "یہ project پرانی، خراب اور دھندلی تصویروں کو دوبارہ صاف اور نیا بنانے کے بارے میں ہے۔",
     [image(DAMAGED, 120, 120, 400, 300, "Old damaged photo"), arrow(545, 270, 735, 270, CYAN, 6, "AI restore"),
      image(CLEAN, 760, 120, 400, 300, "Restored photo")]),
    ("یہ CVPR 2020 کے مشہور research paper، Bringing Old Photos Back to Life، کا PyTorch میں شروع سے بنایا گیا implementation ہے۔ "
     "Team میں Ali Mobin، Usman Ahmed اور Asfand Ahmed شامل ہیں۔",
     [txt(640, 470, "Wan et al., CVPR 2020  ·  re-implemented from scratch in PyTorch", 22, GREY, True, "mm"),
      txt(640, 510, "Ali Mobin · Usman Ahmed · Asfand Ahmed", 22, YELLOW, True, "mm")]),
    ("ہم ہر topic کو ایک استاد کی طرح آسان مثالوں اور تصویروں کے ساتھ سمجھیں گے۔ "
     "Problem، Generative AI کے concepts جیسے VAE اور GAN، architecture، loss functions، data، training، results، اور limitations۔ "
     "تو چلیے شروع کرتے ہیں۔",
     [custom(lambda img, d, hl: d.rectangle([0, 70, W, 560], fill=BG)),
      txt(640, 100, "What we will learn", 30, YELLOW, True, "ma"),
      bullets(80, 160, ["The problem & the domain gap", "GenAI concepts: Autoencoder, VAE, GAN, PatchGAN",
                         "Latent domain alignment", "Architecture: VAE1, VAE2, mapping network T",
                         "Attention: partial nonlocal block", "Scratch detector & Pix2Pix baseline"], 22),
      bullets(760, 160, ["All loss functions", "Data & degradation pipeline", "Training & inference",
                         "Metrics & results", "Why we lost to Pix2Pix", "Limitations, web app, viva Q&A"], 22)]),
])

# ============================================================== 1 sixty seconds
scene("1. The project in 60 seconds", "ایک منٹ میں پورا project", [
    ("سب سے پہلے پورا project ایک منٹ میں۔ "
     "ہمارا goal یہ ہے کہ ایک پرانی تصویر جس پر scratches ہوں، noise ہو، blur ہو اور رنگ اڑے ہوئے ہوں، اس سے ایک صاف تصویر generate کی جائے۔",
     [image(DAMAGED, 40, 90, 260, 195, "scratches + holes + noise + blur"), arrow(310, 190, 400, 190, CYAN),
      image(CLEAN, 410, 90, 260, 195, "clean (generated)")]),
    ("Paper کا اصل idea یہ ہے کہ خراب pixels کو سیدھا صاف pixels میں نہ بدلو۔ "
     "بلکہ پہلے تصویر کو ایک چھوٹی سی compressed شکل میں لے جاؤ، جسے latent space کہتے ہیں، اور وہاں مرمت کرو۔",
     [box(720, 100, 520, 80, "Don't fix pixels directly.\nFix the compressed LATENT code!", ORANGE, 22)]),
    ("اس کے لیے تین networks ہیں۔ "
     "VAE1 پرانی اور مصنوعی طور پر خراب کی گئی، دونوں تصویروں کو ایک ہی latent space میں لاتا ہے۔ "
     "VAE2 صاف تصویروں کا latent space سیکھتا ہے۔ "
     "اور mapping network T خراب latent کو صاف latent میں بدلتا ہے۔",
     [box(720, 200, 160, 80, "VAE1\nold + synthetic", BLUE, 18), box(900, 200, 160, 80, "Mapping T\nfix latent", ORANGE, 18),
      box(1080, 200, 160, 80, "VAE2\nclean photos", GREEN, 18)]),
    ("تو restoration کا پورا formula ایک لائن میں یہ ہے: restored برابر ہے G_Y of T of E_X of photo۔ "
     "یعنی پہلے encode کرو، پھر latent کو ٹھیک کرو، پھر صاف decoder سے تصویر بناؤ۔",
     [formula(640, 335, "restored = G_Y( T( E_X(photo) ) )", 30, YELLOW, "mm")]),
    ("Scratches اور سوراخوں کے لیے ایک scratch detector ہے جو damage کا mask بناتا ہے۔ "
     "اور T کے اندر ایک global branch ہے جو attention کے ذریعے تصویر کے صاف حصوں سے معلومات لا کر خراب جگہ بھرتی ہے۔",
     [image(MASK_RGB, 60, 390, 200, 150, "scratch mask"),
      box(300, 410, 400, 110, "Scratch detector (U-Net) -> mask\nGlobal branch = masked attention", PURPLE, 18)]),
    ("ایمانداری والا نتیجہ یہ ہے کہ پورا pipeline کام کرتا ہے، اور global branch سے 0.5 سے 1.15 dB تک فائدہ ہوتا ہے۔ "
     "لیکن ہمارا latent model سادہ Pix2Pix baseline سے بہتر نہیں نکلا، کیونکہ VAE2 کی training کم ہوئی تھی، صرف 10 epochs، جبکہ paper میں سو سے زیادہ۔",
     [box(740, 400, 240, 120, "Works end-to-end\nGlobal branch\n+0.5 to +1.15 dB", GREEN, 18),
      box(1000, 400, 240, 120, "Loses to Pix2Pix\n(VAE2 undertrained:\n10 vs 100+ epochs)", RED, 18)]),
])

# ============================================================== 2 damage types
scene("2. The problem: two kinds of damage", "دو قسم کا damage", [
    ("اب problem کو سمجھتے ہیں۔ پرانی تصویروں میں دو قسم کا damage ہوتا ہے۔",
     [image(CLEAN, 80, 90, 300, 225, "original")]),
    ("پہلا ہے unstructured damage، جیسے film grain یعنی noise، blur، اور رنگ کا اڑ جانا۔ "
     "یہ پوری تصویر پر پھیلا ہوتا ہے، اور اسے ٹھیک کرنے کے لیے صرف آس پاس کے pixels کافی ہوتے ہیں۔ "
     "اس کے لیے T کی local branch ہے۔",
     [image(NOISY, 490, 90, 300, 225, "UNSTRUCTURED: noise, blur, fading", CYAN),
      box(470, 360, 340, 90, "needs LOCAL context\n-> local branch of T", CYAN, 18)]),
    ("دوسرا ہے structured damage، جیسے scratches، cracks، سوراخ اور دھول۔ "
     "یہاں آس پاس کے pixels بھی خراب ہوتے ہیں، اس لیے تصویر کے کسی دور والے صاف حصے سے مناسب content copy کرنا پڑتا ہے۔ "
     "اس کے لیے global branch اور scratch detector ہیں۔",
     [image(HOLE, 900, 90, 300, 225, "STRUCTURED: scratches, holes", ORANGE),
      box(880, 360, 340, 90, "needs GLOBAL context\n-> global branch + mask", ORANGE, 18)]),
    ("اصل مشکل یہ ہے کہ پرانی تصویر میں دونوں قسم کا damage ایک ساتھ ہوتا ہے، اس لیے کوئی ایک سادہ filter کام نہیں کرتا۔",
     [box(80, 470, 1120, 60, "Real old photos = MIXED degradation  ->  one simple filter cannot fix both", RED, 22)]),
])

# ============================================================== 3 domain gap
scene("3. The domain gap & triplet domain translation", "domain gap کا مسئلہ", [
    ("اب سب سے اہم concept: domain gap۔ "
     "Supervised learning کے لیے ہمیں جوڑیاں چاہئیں، یعنی خراب تصویر اور اس کی صاف تصویر۔ "
     "مگر ایک حقیقی پرانی تصویر کا صاف version تو دنیا میں موجود ہی نہیں۔",
     [image(REALOLD, 60, 95, 220, 165, "real old photo"), arrow(290, 178, 380, 178, GREY),
      box(390, 128, 200, 100, "clean version\n= ???\n(does not exist)", RED, 18)]),
    ("اس کا حل یہ ہے کہ صاف تصویروں پر خود مصنوعی damage لگاؤ، اور ان جوڑیوں پر training کرو۔ "
     "لیکن مسئلہ یہ ہے کہ مصنوعی damage اصلی damage جیسا بالکل نہیں ہوتا۔",
     [image(CLEAN, 680, 95, 220, 165, "clean y"), arrow(910, 178, 980, 178, ORANGE, 4, "degrade"),
      image(DAMAGED, 990, 95, 220, 165, "synthetic x")]),
    ("اسے یوں سمجھیں: ایک طالب علم نے صرف کتاب کے سوال رٹے ہوں، تو امتحان میں نئے انداز کا سوال آئے تو وہ پھنس جاتا ہے۔ "
     "Synthetic domain X اور real domain R کے اس فرق کو domain gap کہتے ہیں۔",
     [box(250, 300, 780, 60, "Synthetic damage  !=  real damage    ->    DOMAIN GAP", RED, 24)]),
    ("Paper تین domains بناتا ہے: R یعنی اصلی پرانی تصویریں، X یعنی مصنوعی خراب تصویریں، اور Y یعنی صاف تصویریں۔",
     [circle(200, 460, 70, "R\nreal old", ORANGE, 20), circle(420, 460, 70, "X\nsynthetic", BLUE, 20),
      circle(640, 460, 70, "Y\nclean", GREEN, 20)]),
    ("Paper کا کمال کا idea یہ ہے کہ pixel space میں R اور X مختلف ہیں، مگر latent space میں انہیں ایک جیسا بنایا جا سکتا ہے۔ "
     "اگر Z_R تقریباً Z_X کے برابر ہو، تو synthetic جوڑیوں پر سیکھی گئی mapping اصلی تصویروں پر بھی کام کرے گی۔ "
     "اسے triplet domain translation کہتے ہیں۔",
     [formula(760, 400, "Pixel space :  R  !=  X\nLatent space: Z_R ~= Z_X\n        Z_X --T--> Z_Y\n        Z_Y --G_Y--> clean", 21, YELLOW, "la")]),
])

# ============================================================== 4 why genai
CARDS = [("VAE", "VAE1, VAE2", BLUE), ("GAN / LSGAN", "PatchGAN critics", RED),
         ("Adversarial\nalignment", "latent discriminator", PURPLE), ("Conditional\nimage translation", "Pix2Pix", ORANGE),
         ("Attention", "partial nonlocal", CYAN), ("Perceptual loss", "VGG19 + feature match", PINK),
         ("Generative\ninpainting", "fill holes", GREEN), ("Gen. metrics", "FID, LPIPS, BRISQUE", TEAL),
         ("Image prior", "Deep Image Prior", YELLOW)]


def card(i):
    t, s_, c = CARDS[i]
    x, y = 70 + (i % 3) * 390, 95 + (i // 3) * 150
    return [box(x, y, 360, 130, t, c, 21), txt(x + 180, y + 108, s_, 16, lighten(c, .5), True, "mm")]


scene("3. Why is this a Generative AI project?", "یہ Generative AI کیوں ہے؟", [
    ("یہ project Generative AI کا کیوں ہے؟ کیونکہ اس میں generative models کی تقریباً ساری بڑی families استعمال ہوئی ہیں۔", []),
    ("Variational Autoencoder یعنی VAE، جو latent سے تصویر generate کرتا ہے۔ "
     "Generative Adversarial Network یعنی GAN، جہاں discriminator تصویروں کو حقیقی بناتا ہے۔ "
     "اور adversarial domain alignment، جو real اور synthetic latents کو آپس میں ملاتا ہے۔",
     card(0) + card(1) + card(2)),
    ("پھر Pix2Pix، جو conditional image to image translation ہے۔ Attention، جو partial nonlocal block میں ہے۔ "
     "اور perceptual losses، generative inpainting یعنی سوراخ بھرنا، اور FID جیسے generative metrics۔ "
     "اب ان سب کو ایک ایک کر کے سمجھتے ہیں۔",
     card(3) + card(4) + card(5) + card(6) + card(7) + card(8)),
])


# ============================================================== 5 autoencoder
def trap(x, y, w, h1, h2, col, text):
    cy = y + max(h1, h2) / 2

    def f(img, d, hl):
        pts = [(x, cy - h1 / 2), (x + w, cy - h2 / 2), (x + w, cy + h2 / 2), (x, cy + h1 / 2)]
        d.polygon(pts, fill=darken(col, .35), outline=YELLOW if hl else col, width=3)
        d.multiline_text((x + w / 2, cy), text, font=font(20, True), fill=WHITE, anchor="mm", align="center")
    return f


scene("4. GenAI concept: the Autoencoder", "Autoencoder کیا ہے؟", [
    ("سب سے پہلے autoencoder۔ اس کے دو حصے ہوتے ہیں: encoder اور decoder۔",
     [image(CLEAN, 40, 160, 220, 165, "input image")]),
    ("Encoder ایک بڑی تصویر کو ایک چھوٹے سے code میں دبا دیتا ہے، جسے latent کہتے ہیں۔ "
     "جیسے ایک پوری کتاب کا خلاصہ چند صفحات میں لکھ دیا جائے۔",
     [trap(290, 130, 220, 260, 90, BLUE, "ENCODER\nE"), image(LAT_Y, 540, 175, 130, 130, "latent z")]),
    ("Decoder، جسے generator بھی کہتے ہیں، اسی خلاصے سے دوبارہ پوری تصویر بناتا ہے۔ "
     "Training میں ہم کوشش کرتے ہیں کہ output تصویر input جیسی ہو۔ اسے reconstruction loss کہتے ہیں۔",
     [trap(700, 130, 220, 90, 260, GREEN, "DECODER\nG"), image(add_blur(CLEAN, .7), 950, 160, 220, 165, "reconstruction"),
      formula(640, 430, "reconstruction loss = | G(E(img)) - img |  (L1)", 22, YELLOW, "mm")]),
    ("ہمارے project میں تصویر 256 ضرب 256 ضرب 3 ہے، اور latent 64 ضرب 64 ضرب 64 ہے۔ "
     "یعنی چوڑائی اور اونچائی چار گنا چھوٹی، مگر 64 channels۔ "
     "Spatial latent اس لیے رکھا تاکہ جگہ کی معلومات رہے، جو mask کے لیے ضروری ہے۔",
     [table(250, 470, [260, 260, 260], [["Tensor", "Shape", "Range"], ["image", "[B, 3, 256, 256]", "[-1, 1]"]], 17, 32),
      txt(640, 545, "latent [B, 64, 64, 64]  (4x smaller, 64 channels)  ·  mask [B, 1, 256, 256] {0,1}", 17, CYAN, True, "mm")]),
])


# ============================================================== 6 VAE
def gauss(cx, cy, sx, amp, col, label):
    import math as m
    pts = [(cx + t, cy - amp * m.exp(-(t / sx) ** 2 / 2)) for t in range(-150, 151, 4)]

    def f(img, d, hl):
        d.line(pts, fill=YELLOW if hl else col, width=4)
        d.line([cx - 160, cy, cx + 160, cy], fill=GREY, width=2)
        d.text((cx, cy + 10), label, font=font(17, True), fill=col, anchor="ma")
    return f


scene("5. GenAI concept: the Variational Autoencoder (VAE)", "VAE کیا ہے؟", [
    ("اب VAE یعنی Variational Autoencoder۔ عام autoencoder ہر تصویر کو latent space میں ایک fixed نقطے پر رکھتا ہے۔ "
     "VAE کا encoder ایک نقطہ نہیں بلکہ ایک distribution دیتا ہے: ایک mean یعنی mu، اور ایک variance یعنی sigma square۔",
     [image(CLEAN, 40, 110, 200, 150), arrow(250, 185, 320, 185, GREY),
      box(330, 120, 180, 60, "μ (mean)", BLUE, 22), box(330, 195, 180, 60, "log σ² (variance)", PURPLE, 18),
      gauss(800, 260, 30, 130, CYAN, "N(μ, σ²)  - encoder output")]),
    ("پھر ہم اس distribution سے sample لیتے ہیں۔ مگر random sampling سے gradient نہیں گزرتا، اس لیے reparameterization trick استعمال ہوتی ہے۔ "
     "z برابر mu جمع epsilon ضرب sigma، جہاں epsilon ایک standard normal noise ہے۔ "
     "اب randomness epsilon میں چلی گئی، اور mu اور sigma تک gradient پہنچ سکتا ہے۔",
     [formula(330, 320, "z = μ + ε · exp(½ log σ²),   ε ~ N(0, I)", 24, YELLOW, "la")]),
    ("اس کے ساتھ KL divergence کا loss ہوتا ہے، جو ہر distribution کو standard normal، یعنی N zero I، کے قریب کھینچتا ہے۔ "
     "اس سے latent space ہموار اور منظم بنتا ہے، یعنی latent میں چھوٹی تبدیلی سے تصویر میں بھی چھوٹی، سمجھ دار تبدیلی آتی ہے۔",
     [gauss(800, 260, 55, 90, GREEN, ""), txt(1000, 150, "KL pulls N(μ,σ²)\ntowards N(0, I)", 18, GREEN, True),
      formula(330, 400, "KL = 0.5 · mean( μ² + σ² - 1 - log σ² )", 24, GREEN, "la")]),
    ("مگر یاد رکھیں، اگر KL کا وزن زیادہ ہو تو latent میں detail کم رہ جاتی ہے، اور تصویریں دھندلی بنتی ہیں۔ "
     "یہی بات ہمارے project کے نتائج میں بہت اہم ثابت ہوئی۔ "
     "Inference پر ہم صرف mu استعمال کرتے ہیں، تاکہ نتیجہ ہر بار ایک جیسا ہو۔",
     [box(330, 470, 430, 70, "Too much KL weight -> blurry images!", RED, 18),
      box(780, 470, 440, 70, "Inference: use μ only (deterministic)", BLUE, 18)]),
])

# ============================================================== 7 GAN
scene("6. GenAI concept: GAN and LSGAN", "GAN: نقلی اور پولیس کا کھیل", [
    ("اب GAN، یعنی Generative Adversarial Network۔ اس میں دو networks آپس میں مقابلہ کرتے ہیں: generator اور discriminator۔",
     [box(80, 130, 260, 110, "GENERATOR G\nmakes fake images", GREEN, 20),
      box(800, 130, 300, 110, "DISCRIMINATOR D\nreal or fake?", RED, 20)]),
    ("اسے جعلی نوٹ بنانے والے اور پولیس کی مثال سے سمجھیں۔ "
     "Generator جعلی نوٹ بناتا ہے، اور discriminator یعنی پولیس اصلی اور نقلی میں فرق پکڑنے کی کوشش کرتی ہے۔ "
     "دونوں ایک دوسرے سے سیکھتے ہیں، اور آخر میں جعلی نوٹ اتنے اچھے بن جاتے ہیں کہ پہچانے نہیں جاتے۔",
     [arrow(340, 185, 530, 185, GREEN, 4, "fake"), image(add_blur(CLEAN, 2), 540, 120, 160, 120),
      arrow(700, 185, 795, 185, GREY), image(CLEAN, 540, 260, 160, 120, "real photo"), arrow(700, 320, 870, 245, GREY),
      txt(950, 260, "score: 1 = real, 0 = fake", 18, GREY, True, "ma"),
      arrow(1000, 412, 220, 412, YELLOW, 3, None, dashed=True), txt(230, 385, "feedback: how to fool D", 16, YELLOW, True)]),
    ("ہمارے project میں LSGAN استعمال ہوا ہے، یعنی least squares GAN۔ "
     "Discriminator کا loss ہے: آدھا ضرب، D of real منفی ایک کا square، جمع D of fake کا square۔ "
     "اور generator کا loss ہے: آدھا ضرب، D of fake منفی ایک کا square۔",
     [formula(80, 450, "D loss:  ½ [ (D(real) - 1)²  +  D(fake)² ]\nG loss:  ½ (D(fake) - 1)²", 24, YELLOW, "la")]),
    ("یعنی discriminator اصلی کو ایک اور نقلی کو صفر دینا چاہتا ہے، اور generator چاہتا ہے کہ اس کی نقلی تصویر کو بھی ایک ملے۔ "
     "Squared loss سے gradients saturate نہیں ہوتے، اور training پرانے log loss والے GAN سے زیادہ stable رہتی ہے۔",
     [box(800, 445, 400, 90, "LSGAN = non-saturating gradients\n= more stable training", TEAL, 19)]),
])


# ============================================================== 8 PatchGAN
def patch_grid(x, y, w, h, n=5, seed=5):
    import numpy as _np
    r = _np.random.default_rng(seed)

    def f(img, d, hl):
        for i in range(n):
            for j in range(n):
                real = r.random() > 0.35 if False else ((i * 7 + j * 3 + seed) % 5 != 0)
                c = GREEN if real else RED
                x0, y0 = x + j * w / n, y + i * h / n
                d.rectangle([x0 + 2, y0 + 2, x0 + w / n - 2, y0 + h / n - 2], outline=c, width=3)
                d.text((x0 + w / n / 2, y0 + h / n / 2), "R" if real else "F", font=font(18, True), fill=c, anchor="mm")
    return f


scene("7. PatchGAN: judging texture patch by patch", "PatchGAN", [
    ("ہمارا image discriminator ایک PatchGAN ہے۔ یہ پوری تصویر کو ایک ہی جواب نہیں دیتا، "
     "بلکہ تصویر کے چھوٹے چھوٹے، 70 ضرب 70 کے patches کو الگ الگ اصلی یا نقلی کہتا ہے۔",
     [image(add_blur(CLEAN, 1), 80, 100, 400, 300), patch_grid(80, 100, 400, 300),
      txt(280, 420, "one real/fake score per 70x70 patch", 18, GREY, True, "ma")]),
    ("اس طرح یہ local texture کی حقیقت پسندی جانچتا ہے، اور تصویریں دھندلی ہونے کے بجائے sharp بنتی ہیں۔",
     [box(560, 110, 640, 70, "Judges LOCAL TEXTURE realism  ->  sharper outputs", GREEN, 20)]),
    ("یہ تین جگہ استعمال ہوتا ہے۔ VAE training میں۔ Pix2Pix میں، جہاں یہ input اور output دونوں کو ساتھ دیکھتا ہے، یعنی چھ channels۔ "
     "اور mapping training میں، جہاں یہ feature matching کے لیے اپنے اندرونی features بھی دیتا ہے۔",
     [bullets(580, 220, ["1. VAE training (3 channels): realistic reconstructions",
                         "2. Pix2Pix (6 channels): sees [input, output]",
                         "3. Mapping training: judges G_Y(T(z_x)),",
                         "    also returns features for feature matching"], 19)]),
])


# ============================================================== 9 alignment
def clusters(merge):
    import numpy as _np
    r = _np.random.default_rng(11)
    a = r.normal(0, 1, (40, 2))
    b = r.normal(0, 1, (40, 2))
    if merge:
        ca, cb = (1060, 400), (1075, 405)
    else:
        ca, cb = (500, 250), (640, 290)
    pa = [(ca[0] + 28 * p[0], ca[1] + 28 * p[1]) for p in a]
    pb = [(cb[0] + 28 * p[0], cb[1] + 28 * p[1]) for p in b]
    return [scatter(pa, ORANGE), scatter(pb, BLUE)]


scene("8. Adversarial latent alignment (VAE1 + latent discriminator)", "Latent alignment", [
    ("اب domain alignment۔ VAE1 ایک ہی shared encoder سے اصلی اور مصنوعی، دونوں تصویروں کو encode کرتا ہے، "
     "تاکہ دونوں ایک ہی coordinate system میں آئیں۔",
     [image(REALOLD, 40, 90, 150, 112, "real r"), image(DAMAGED, 40, 240, 150, 112, "synthetic x"),
      trap(220, 110, 150, 230, 100, BLUE, "shared\nE_R,X"), arrow(190, 146, 225, 190), arrow(190, 296, 225, 260)]),
    ("مگر شروع میں دونوں کے latents الگ الگ گروہ بناتے ہیں۔ "
     "یہاں latent discriminator آتا ہے، جو latent دیکھ کر بتانے کی کوشش کرتا ہے کہ یہ اصلی تصویر سے آیا یا مصنوعی سے۔",
     [txt(570, 390, "before: Z_R (orange), Z_X (blue)\nare separate", 17, GREY, True, "ma", align="center")] + clusters(False) +
     [box(760, 95, 240, 80, "Latent D_R,X\nreal or synthetic?", RED, 18), arrow(690, 230, 790, 180, RED)]),
    ("Encoder کو اسے دھوکہ دینے کے لیے train کیا جاتا ہے، یعنی labels الٹ دیے جاتے ہیں۔ "
     "Encoder مصنوعی latents کو اصلی جیسا اور اصلی کو مصنوعی جیسا بنانے کی کوشش کرتا ہے، یہاں تک کہ discriminator فرق نہ کر سکے۔",
     [formula(770, 215, "D:   D(z_r) -> 1 ,  D(z_x) -> 0\nEnc: flipped labels -> fool D", 18, YELLOW, "la")]),
    ("نتیجہ یہ کہ دونوں گروہ آپس میں مل جاتے ہیں۔ "
     "ہمارے experiment میں Wasserstein فاصلہ 1.27 سے کم ہو کر 0.73 ہو گیا، یعنی domain gap تقریباً 43 فیصد بند ہوا۔",
     clusters(True) + [txt(1065, 500, "after: Z_R ≈ Z_X (mixed)", 17, GREEN, True, "ma"),
                       linechart(120, 440, 380, 70, [0, 3, 6, 9], [1.27, 0.98, 0.77, 0.73], "VAE1 epoch", "W(Z_R, Z_X)",
                                 GREEN, ymin=0.6, ymax=1.6)]),
])

# ============================================================== 10 architecture figure
AX, AY, AS = 200, 74, 0.655  # architecture.jpg placement/scale (1080x745 -> ~707x488)


def ar(x, y, w, h, label=None, col=YELLOW):
    return outline(AX + x * AS, AY + y * AS, w * AS, h * AS, col, 5, label)


scene("9. Full architecture (from the report)", "پورا architecture", [
    ("اب پورا architecture دیکھتے ہیں۔ بائیں طرف Stage One ہے، جہاں دونوں VAEs اپنے latent spaces سیکھتے ہیں۔ "
     "دائیں طرف Stage Two ہے، جہاں دونوں VAEs کو freeze کر دیا جاتا ہے، اور صرف mapping network train ہوتا ہے۔",
     [image(os.path.join(FIG, "architecture.jpg"), AX, AY, 1080 * AS, 745 * AS), ar(38, 62, 480, 580, None, CYAN),
      ar(525, 62, 520, 580, None, ORANGE)]),
    ("اوپر بائیں حصے میں اصلی اور مصنوعی تصویریں shared encoder میں جاتی ہیں، aligned latent بنتا ہے، "
     "اور latent discriminator ان کو آپس میں ملاتا ہے۔ نیچے بائیں حصے میں صاف تصویر کا اپنا encoder اور generator ہے۔",
     [ar(60, 100, 450, 290, "VAE1"), ar(60, 450, 450, 170, "VAE2", GREEN)]),
    ("دائیں طرف input latent mapping network میں جاتا ہے، scratch detector mask دیتا ہے، global اور local branches ملتی ہیں، "
     "اور restored latent، frozen generator سے گزر کر restored photo بنتا ہے۔ نیلا راستہ inference کا راستہ ہے۔",
     [ar(530, 180, 505, 190, "Mapping T", PINK), ar(530, 415, 230, 130, "decode", BLUE)]),
])


# ============================================================== 11 VAE architecture
def layer(x, h, col, label, sub):
    y = 265 - h / 2
    return [box(x, y, 70, h, "", col), txt(x + 35, 265 + h / 2 + 8, label, 14, WHITE, True, "ma", align="center"),
            txt(x + 35, y - 8, sub, 14, GREY, True, "md")]


scene("10. Inside the VAE (src/models/vae.py)", "VAE کے اندر", [
    ("اب VAE کے اندر چلتے ہیں۔ دونوں VAEs کا architecture ایک جیسا ہے، صرف training data مختلف ہے۔",
     [image(CLEAN, 30, 200, 110, 140, "256x256x3")]),
    ("Encoder میں پہلے 7 ضرب 7 کی convolution سے 64 channels بنتے ہیں۔ "
     "پھر دو stride 2 والی convolutions، جو تصویر کو 256 سے 128، اور پھر 64 تک چھوٹا کرتی ہیں، اور channels 256 تک جاتے ہیں۔ "
     "ہر layer کے بعد InstanceNorm اور ReLU ہے۔",
     layer(160, 240, BLUE, "Conv7x7\n3->64", "256²") + layer(250, 180, BLUE, "Conv4x4 s2\n->128", "128²") +
     layer(340, 120, BLUE, "Conv4x4 s2\n->256", "64²")),
    ("پھر چار residual blocks۔ Residual block میں input کو output میں جمع کر دیا جاتا ہے، یعنی x جمع f of x، "
     "تاکہ network صرف تبدیلی سیکھے، اور gradient آسانی سے بہے۔",
     layer(430, 120, PURPLE, "4 x\nResBlock", "64²") +
     [formula(40, 480, "ResBlock(x) = x + [Pad-Conv3x3-IN-ReLU-Pad-Conv3x3-IN](x)", 18, YELLOW, "la")]),
    ("آخر میں دو، 3 ضرب 3 convolutions۔ ایک mu دیتی ہے، اور دوسری log sigma square، دونوں 64 channels کی۔ "
     "Generator بالکل اس کا الٹا ہے، اور آخر میں Tanh لگتا ہے، تاکہ output منفی ایک سے ایک کے بیچ رہے۔",
     [box(530, 220, 110, 60, "μ\n64ch", CYAN, 16), box(530, 320, 110, 60, "log σ²\n64ch", CYAN, 16),
      image(LAT_Y, 670, 235, 120, 120, "z 64x64x64"),
      trap(820, 150, 200, 110, 300, GREEN, "Generator G\nmirror:\n4 ResBlocks\n2x ConvT\nConv7x7 + Tanh"),
      image(add_blur(CLEAN, .6), 1050, 230, 200, 150, "output in [-1, 1]")]),
    ("VAE1 مصنوعی خراب اور اصلی تصویروں، دونوں پر train ہوتا ہے، اور VAE2 صرف صاف تصویروں پر۔",
     [box(820, 470, 200, 60, "VAE1: x + r", BLUE, 19), box(1040, 470, 200, 60, "VAE2: clean y", GREEN, 19)]),
])

# ============================================================== 12 mapping T
scene("11. The heart: mapping network T (src/models/mapping.py)", "Mapping network T", [
    ("اب project کا دل: mapping network T۔ یہ خراب latent z_x لیتا ہے، اور صاف latent z hat y بناتا ہے۔ "
     "پہلے ایک 3 ضرب 3 convolution سے 128 channels کا feature F بنتا ہے۔",
     [image(LAT_X, 30, 230, 110, 110, "z_x (damaged)"), arrow(145, 285, 190, 285),
      box(195, 245, 130, 80, "Conv3x3\n64->128\nF", BLUE, 16)]),
    ("پھر یہ دو راستوں میں بٹتا ہے۔ Local branch میں تین residual blocks ہیں، جو noise اور blur جیسا مقامی damage ٹھیک کرتے ہیں۔",
     [arrow(325, 270, 420, 160), box(425, 115, 300, 80, "LOCAL branch\n3 x ResBlock(128)", CYAN, 18)]),
    ("Global branch میں پہلے partial nonlocal block ہے، یعنی attention، پھر تین residual blocks۔ "
     "یہ scratches اور سوراخوں کو دور کے صاف حصوں کی مدد سے بھرتی ہے۔",
     [arrow(325, 300, 420, 400), box(425, 360, 300, 80, "GLOBAL branch\nPartialNonLocal + 3 x ResBlock", ORANGE, 17),
      image(MASK_RGB, 330, 445, 80, 60), arrow(415, 470, 450, 442, GREY, 3, None), txt(320, 475, "mask m", 15, GREY, True, "rm")]),
    ("پھر fusion۔ F fuse برابر، ایک منفی m ضرب local، جمع m ضرب global۔ "
     "جہاں mask ایک ہے، یعنی damage ہے، وہاں global branch کا output، اور جہاں mask صفر ہے، وہاں local branch کا۔ "
     "Latent size کا mask، pixel mask پر 4 کا max pooling کر کے بنتا ہے۔",
     [arrow(725, 155, 800, 255), arrow(725, 400, 800, 310), box(805, 235, 190, 90, "FUSION", PINK, 22),
      formula(640, 535, "F_fuse = (1 - m) · local  +  m · global      m = maxpool(pixel_mask, 4)", 18, YELLOW, "mm")]),
    ("آخر میں ایک convolution، 128 سے واپس 64 channels پر لاتی ہے، اور اسے z_x میں جمع کر دیا جاتا ہے۔ "
     "اس residual connection کا مطلب ہے کہ T پورا latent نہیں، بلکہ صرف correction سیکھتا ہے، جو آسان ہے۔",
     [arrow(995, 280, 1030, 280), box(1035, 240, 100, 80, "Conv\n128->64\n+ z_x", BLUE, 15),
      arrow(1135, 280, 1160, 280), image(LAT_Y, 1162, 230, 100, 100, "ẑ_y")]),
    ("Variants یہ ہیں۔ B میں صرف local branch ہے۔ C ہمارا پورا model ہے، mask fusion کے ساتھ۔ "
     "اور D میں دونوں branches کا سادہ اوسط ہے، بغیر mask کے۔",
     [table(790, 360, [60, 400], [["ID", "Fusion"], ["B", "local only"], ["C", "(1-m)·local + m·global  (full)"],
                                   ["D", "0.5·(local + global)  (no mask)"]], 16, 30)]),
])


# ============================================================== 13 attention
def attn_grid(x0, y0, n=8, c=44, arrows_on=False):
    holes = {(2, 3), (2, 4), (3, 3), (3, 4), (3, 5), (4, 4), (5, 1), (6, 1)}
    q = (3, 4)
    srcs = [(0, 0), (0, 6), (1, 2), (5, 5), (7, 3), (6, 6), (1, 7), (4, 0)]

    def f(img, d, hl):
        for i in range(n):
            for j in range(n):
                bad = (i, j) in holes
                col = RED if bad else (40, 110, 70)
                if (i, j) == q:
                    col = YELLOW
                d.rectangle([x0 + j * c + 2, y0 + i * c + 2, x0 + (j + 1) * c - 2, y0 + (i + 1) * c - 2],
                            fill=darken(col, .3), outline=col, width=2)
        if arrows_on:
            qx, qy = x0 + q[1] * c + c / 2, y0 + q[0] * c + c / 2
            for (i, j) in srcs:
                d.line([qx, qy, x0 + j * c + c / 2, y0 + i * c + c / 2], fill=GREEN, width=3)
            for (i, j) in [(2, 3), (4, 4)]:
                ex, ey = x0 + j * c + c / 2, y0 + i * c + c / 2
                d.line([qx, qy, ex, ey], fill=RED, width=2)
                d.line([ex - 8, ey - 8, ex + 8, ey + 8], fill=WHITE, width=3)
                d.line([ex - 8, ey + 8, ex + 8, ey - 8], fill=WHITE, width=3)
    return f


scene("12. Attention: the partial nonlocal block (src/models/pnl.py)", "Attention کیسے کام کرتی ہے", [
    ("اب attention کو سمجھتے ہیں۔ عام convolution صرف ایک چھوٹی کھڑکی دیکھتی ہے۔ "
     "اگر ایک بڑا سوراخ ہو، تو اس کے سارے پڑوسی بھی خراب ہوتے ہیں، تو convolution کو صحیح معلومات ملتی ہی نہیں۔",
     [attn_grid(40, 100), outline(40 + 3 * 44 - 2, 100 + 2 * 44 - 2, 3 * 44 + 4, 3 * 44 + 4, CYAN, 4, "3x3 conv window"),
      txt(216, 470, "red = damaged latent cells (mask m = 1)", 16, RED, True, "ma")]),
    ("Nonlocal block، یعنی self attention، ہر position کو تصویر کی ہر دوسری position سے موازنہ کرنے دیتا ہے۔ "
     "ہر position ایک query بناتی ہے، باقی سب keys بناتی ہیں، اور جو زیادہ ملتی جلتی ہوں، ان کی values کو زیادہ وزن ملتا ہے۔",
     [attn_grid(40, 100, arrows_on=True), txt(216, 495, "yellow query attends to CLEAN\ncells anywhere (green lines)", 16, GREEN, True, "ma", align="center")]),
    ("Formula یہ ہے۔ f i j برابر exponential of theta of F i transpose، phi of F j۔ یہ position i اور j کی similarity ہے۔ "
     "پھر s i j میں، ایک منفی m j سے ضرب دیتے ہیں، یعنی خراب positions کا وزن صفر، اور صرف صاف positions پر softmax لیتے ہیں۔",
     [formula(440, 110, "f_ij = exp( θ(F_i)ᵀ φ(F_j) )", 22, YELLOW),
      formula(440, 185, "s_ij = (1 - m_j) f_ij / Σ_k (1 - m_k) f_ik", 22, YELLOW),
      txt(450, 235, "softmax over NON-defect positions only", 17, GREEN, True)]),
    ("آخر میں O i برابر، s i j ضرب mu of F j کا مجموعہ۔ "
     "لفظ partial کا مطلب یہی ہے کہ خراب جگہیں کبھی key یا value نہیں بنتیں۔ تو ایک سوراخ، دوسرے سوراخ سے کچرا copy نہیں کر سکتا۔",
     [formula(440, 290, "O_i = Σ_j s_ij · μ(F_j)      θ, φ: 1x1 conv 128->64,  μ: 1x1 conv", 19, YELLOW),
      box(440, 340, 780, 50, "Holes never copy garbage from other holes", RED, 20)]),
    ("اس کی قیمت یہ ہے کہ attention، HW ضرب HW کا ہوتا ہے۔ 256 کی تصویر کا latent 64 ضرب 64 ہے، یعنی تقریباً 1 کروڑ 68 لاکھ affinities۔ "
     "اور 512 کی تصویر پر یہ 26 کروڑ 80 لاکھ ہو جاتے ہیں۔ "
     "اسی quadratic memory کی وجہ سے web app میں AI engines کی حد 512 pixels رکھی گئی ہے۔",
     [table(440, 410, [260, 260, 260], [["Image", "Latent", "Attention entries"], ["256 x 256", "64 x 64 = 4096", "4096² ≈ 16.8 M"],
                                        ["512 x 512", "128 x 128 = 16384", "16384² ≈ 268 M"]], 16, 32)]),
    ("Correctness کے لیے ایک unit test، اس vectorized implementation کو equations کے سیدھے loop سے compare کرتا ہے۔ "
     "اور اگر پوری تصویر ہی masked ہو، تو NaN کو صفر سے بدل دیا جاتا ہے۔",
     [txt(830, 530, "unit test: vectorized == explicit loop of eq. 7-9", 16, CYAN, True, "mm")]),
])


# ============================================================== 14 scratch detector
def unet(x, y):
    def f(img, d, hl):
        hs = [200, 150, 100, 60]
        for k, h in enumerate(hs):
            xl = x + k * 55
            xr = x + 440 - k * 55
            d.rectangle([xl, y + (200 - h) / 2, xl + 35, y + (200 + h) / 2], fill=darken(BLUE, .3), outline=BLUE, width=2)
            d.rectangle([xr, y + (200 - h) / 2, xr + 35, y + (200 + h) / 2], fill=darken(GREEN, .3), outline=GREEN, width=2)
            if k < 3:
                d.line([xl + 35, y + (200 - h) / 2 + 8, xr, y + (200 - h) / 2 + 8], fill=YELLOW, width=2)
        d.rectangle([x + 220, y + 80, x + 255, y + 120], fill=darken(PURPLE, .3), outline=PURPLE, width=2)
        d.text((x + 237, y + 215), "U-Net (yellow = skip connections)", font=font(15, True),
               fill=GREY, anchor="ma")
    return f


scene("13. The scratch detector (src/models/unet_scratch.py)", "Scratch detector", [
    ("اب scratch detector۔ یہ ایک U-Net ہے۔ "
     "U-Net میں پہلے تصویر نیچے کی طرف چھوٹی ہوتی ہے، پھر اوپر کی طرف بڑی، اور skip connections برابر کے levels کو جوڑتے ہیں، تاکہ باریک detail ضائع نہ ہو۔",
     [image(DAMAGED, 30, 120, 200, 150, "damaged input"), unet(260, 100)]),
    ("یہ ہر pixel کے لیے ایک logit دیتا ہے۔ Sigmoid کے بعد، اگر value threshold سے زیادہ ہو، تو وہ pixel damage مانا جاتا ہے، اور یوں mask بنتا ہے۔",
     [image(MASK_RGB, 780, 120, 200, 150, "mask = sigmoid(logit) > 0.3"), arrow(740, 195, 775, 195)]),
    ("مسئلہ یہ ہے کہ scratches تصویر کے بہت تھوڑے pixels ہوتے ہیں، یعنی class imbalance۔ "
     "اس لیے focal loss استعمال ہوا، جو آسان background pixels کا وزن کم کر دیتا ہے، تاکہ model مشکل اور باریک scratches پر توجہ دے۔ "
     "Alpha 0.25 اور gamma 2۔",
     [formula(40, 380, "Focal = α_t·(1 - p_t)^γ·BCE   α=0.25, γ=2", 19, YELLOW),
      txt(40, 430, "easy background pixel: p_t ≈ 1\n-> (1-p_t)^2 ≈ 0 -> almost ignored", 17, GREEN, True)]),
    ("Threshold 0.5 پر precision 0.92 تھی، مگر recall صرف 0.49، یعنی آدھے scratches چھوٹ رہے تھے۔ "
     "اس لیے threshold 0.3 رکھا گیا، جہاں precision 0.68، recall 0.70، اور F1 0.69 ہے۔",
     [table(700, 370, [140, 110, 90, 80, 80], [["Threshold", "Precision", "Recall", "F1", "IoU"],
                                                ["0.5", "0.92", "0.49", "0.64", "0.47"],
                                                ["0.3 (default)", "0.68", "0.70", "0.69", "0.53"]], 16, 34, hl_rows=(2,))]),
])

# ============================================================== 15 pix2pix
scene("14. The baseline: Pix2Pix (variant A)", "Pix2Pix baseline", [
    ("اب baseline، یعنی Pix2Pix، جسے variant A کہا گیا ہے۔ "
     "یہ ایک conditional GAN ہے، جو سیدھا pixel space میں خراب تصویر کو صاف تصویر میں بدلتا ہے۔",
     [image(DAMAGED, 40, 120, 240, 180, "damaged x"), arrow(290, 210, 360, 210),
      box(370, 150, 260, 120, "U-Net generator\n8 down blocks\n256 -> 1x1, skips", GREEN, 18),
      arrow(630, 210, 700, 210), image(CLEAN, 710, 120, 240, 180, "output")]),
    ("اس کا generator ایک U-Net ہے، جس میں آٹھ downsampling blocks ہیں، 256 سے 1 ضرب 1 تک، اور skip connections ہیں۔ "
     "Discriminator ایک conditional PatchGAN ہے، جو input اور output کو ساتھ دیکھتا ہے۔",
     [box(980, 150, 260, 120, "Conditional\nPatchGAN D\nsees [x, y] (6ch)", RED, 18)]),
    ("Loss ہے، LSGAN جمع 100 ضرب L1۔ اس میں نہ latent space ہے، نہ domain alignment۔ "
     "یہ سادہ ہے، مگر جیسا ہم آگے دیکھیں گے، synthetic data پر یہ بہت مضبوط نکلا۔",
     [formula(640, 380, "L_Pix2Pix = LSGAN + 100 · L1", 28, YELLOW, "mm"),
      box(240, 450, 800, 60, "Pixel space only: no latent, no domain alignment", ORANGE, 20)]),
])

# ============================================================== 16 losses
scene("15. All the loss functions", "Loss functions", [
    ("اب تمام loss functions ایک جگہ۔ پہلا VAE loss۔ KL کا وزن ضرب KL، جمع alpha ضرب reconstruction کا L1، جمع image GAN loss۔ "
     "Alpha 10، paper سے ہے، اور KL کا وزن 0.01 ہم نے خود چنا، کیونکہ paper میں نہیں دیا گیا تھا۔",
     [txt(40, 90, "1) VAE loss (each domain)", 20, CYAN, True),
      formula(60, 125, "L_VAE = w_KL·KL(N(μ,σ²) || N(0,I)) + α·|G(z) - img|₁ + L_GAN    α=10, w_KL=0.01 (ours!)", 17)]),
    ("دوسرا latent adversarial loss، جو صرف VAE1 میں ہے۔ "
     "Discriminator اصلی latent کو ایک، اور مصنوعی کو صفر دیتا ہے، اور encoder الٹے labels سے اسے دھوکہ دیتا ہے۔",
     [txt(40, 175, "2) Latent adversarial loss (VAE1 only)", 20, PURPLE, True),
      formula(60, 210, "L_D   = mean(D(z_x)²) + mean((1 - D(z_r))²)\nL_enc = ½ mean((D(z_x) - 1)²) + ½ mean(D(z_r)²)", 17)]),
    ("تیسرا mapping loss، جب دونوں VAEs frozen ہوں۔ "
     "lambda one، یعنی 60، ضرب latent L1، جمع GAN loss، جمع lambda two، یعنی 10، ضرب feature matching۔",
     [txt(40, 290, "3) Mapping loss (VAEs frozen)", 20, ORANGE, True),
      formula(60, 325, "L_T = λ1·|T(z_x) - z_y|₁ + L_GAN(G_Y(T(z_x))) + λ2·L_FM      λ1=60, λ2=10", 17)]),
    ("Feature matching میں ہم output تصویر اور صاف reference کے PatchGAN features، اور frozen VGG19 کی پانچ layers کے features کو ملاتے ہیں۔ "
     "صرف latent L1 سے تصویر دھندلی آتی ہے، یہ perceptual loss حقیقی texture لاتا ہے۔ "
     "Gradient، frozen decoder سے گزر کر T تک جاتا ہے۔",
     [txt(70, 365, "L_FM: L1 between features of G_Y(T(z_x)) and G_Y(z_y): PatchGAN feats + VGG19 relu1_1..relu5_1",
          16, GREY, True)]),
    ("چوتھا detector کا focal loss۔ "
     "اور optimizer، Adam ہے، learning rate دو ضرب دس کی طاقت منفی چار، batch size 8، اور seed 1234۔",
     [txt(40, 400, "4) Detector: focal loss (α=0.25, γ=2)", 20, GREEN, True),
      table(60, 440, [270, 380], [["Hyper-parameter", "Value"], ["Optimizer", "Adam, lr 2e-4, betas (0.5, 0.999)"],
                                  ["Batch / seed / size", "8 / 1234 / 256"]], 16, 30),
      table(740, 440, [220, 260], [["Schedule", "constant -> linear decay"], ["KL weight", "0.01 (v1) · 0.001 (v2)"],
                                   ["α / λ1 / λ2", "10 / 60 / 10"]], 16, 30)]),
])

# ============================================================== 17 data & degradation
scene("16. Data & the synthetic degradation pipeline", "Data اور مصنوعی damage", [
    ("اب data۔ Training کے لیے PASCAL VOC 2012 کی پانچ ہزار تصویریں لی گئیں، 4500 training اور 500 validation۔ "
     "ان پر damage on the fly لگتا ہے، یعنی ہر epoch میں نیا random damage، جو augmentation کا کام کرتا ہے۔",
     [table(40, 90, [200, 380, 580], [["Purpose", "Data", "Notes"],
                                      ["Train pairs (x, y)", "5000 PASCAL VOC 2012", "4500 / 500, damaged on the fly"]], 16, 32)]),
    ("Test کے لیے DIV2K کی 100 تصویریں، جن پر fixed seed سے ایک بار damage لگایا گیا، تاکہ results reproducible ہوں۔ "
     "ایک heavy damage set بھی ہے، جس میں ہر تصویر پر چاروں defects ہیں۔",
     [table(40, 154, [200, 380, 580], [["Test", "100 DIV2K val", "fixed seeds; heavy set = all 4 defects"]], 16, 32)]),
    ("اب degradation pipeline دیکھیں۔ پہلے scratches، 90 فیصد امکان کے ساتھ۔ 3 سے 25 تک random walk لکیریں، دھول کے ذرات، اور elastic warp۔",
     [image(CLEAN, 30, 215, 190, 142, "clean y"), arrow(222, 286, 248, 286),
      image(SCR, 250, 215, 190, 142, "1. scratches p=0.9")]),
    ("پھر holes، 50 فیصد امکان۔ ایک سے چار random blobs، جن کے نیچے پرانے کاغذ کا procedural texture نظر آتا ہے۔",
     [arrow(442, 286, 468, 286), image(HOLE, 470, 215, 190, 142, "2. holes p=0.5")]),
    ("پھر film grain، 90 فیصد امکان، Gaussian noise جس کا sigma 4 سے 25 تک ہے۔ اور آخر میں blur، 70 فیصد امکان۔ "
     "یہ ترتیب اس لیے، کہ grain اور blur، scratches پر بھی اثر کریں، جیسے اصلی تصویر میں ہوتا ہے۔",
     [arrow(662, 286, 688, 286), image(GRAIN, 690, 215, 190, 142, "3. grain σ 4-25"),
      arrow(882, 286, 908, 286), image(DAMAGED, 910, 215, 190, 142, "4. blur p=0.7 = x")]),
    ("اہم بات یہ کہ ہر defect کے ساتھ ایک mask بھی بنتا ہے، جو detector کی training اور mapping میں استعمال ہوتا ہے۔ "
     "اور اصلی پرانی تصویروں کی جگہ ایک stand-in استعمال ہوا: DIV2K تصویریں، جن پر sepia، رنگ کا fading، اور vignette لگایا گیا۔",
     [image(MASK_RGB, 1110, 215, 150, 142, "GT mask"),
      image(REALOLD, 200, 400, 180, 135, "stand-in 'real' r"),
      box(420, 420, 800, 100, "Stand-in 'real' photos: 700 train + 50 test from DIV2K\n+ sepia, colour fading, vignette, different grain\n(NOT real old photos!)", ORANGE, 17)]),
])

# ============================================================== 18 training
scene("17. Training procedure & budget", "Training کیسے ہوئی", [
    ("اب training کی ترتیب۔ پہلے Pix2Pix، جو بالکل الگ ہے۔ پھر VAE2 صاف تصویروں پر۔ "
     "پھر VAE1، اصلی اور مصنوعی تصویروں پر، latent discriminator کے ساتھ۔ پھر scratch detector۔ "
     "اور آخر میں mapping network T، جب دونوں VAEs frozen ہوں۔",
     [box(40 + i * 245, 95, 225, 70, t, c, 16) for i, (t, c) in enumerate(
         [("1. Pix2Pix\nindependent", ORANGE), ("2. VAE2\nclean y -> Z_Y", GREEN), ("3. VAE1 + D_R,X\nx + r -> aligned", BLUE),
          ("4. Scratch detector\nsynthetic masks", PURPLE), ("5. Mapping T (B,C,D)\nVAEs FROZEN", PINK)])]),
    ("VAE1 کے ایک step میں، دونوں batches encode اور reconstruct ہوتے ہیں۔ پھر image PatchGAN update ہوتا ہے، پھر latent discriminator، اور پھر VAE۔ "
     "ہر epoch کے بعد، Wasserstein فاصلہ ناپا جاتا ہے۔",
     [txt(40, 190, "VAE1 step", 19, BLUE, True),
      bullets(40, 220, ["encode + reconstruct x and r", "update image PatchGAN", "update latent D (z_r->1, z_x->0)",
                        "update VAE: KL + α·L1 + GAN + L_enc", "each epoch: W(Z_R,Z_X), checkpoint"], 16, gap=1.6)]),
    ("Mapping کے ایک step میں، بغیر gradient کے z_x اور z_y نکالے جاتے ہیں۔ "
     "پھر T سے z hat بنتا ہے، اور G_Y سے تصویر۔ پھر discriminator، اور پھر T update ہوتا ہے۔",
     [txt(420, 190, "Mapping step", 19, PINK, True),
      bullets(420, 220, ["no_grad: z_x=E_X(x).μ, z_y=E_Y(y).μ", "ẑ = T(z_x, m);  x_xy = G_Y(ẑ)", "update D: real y vs fake x_xy",
                         "update T: 60·L1 + GAN + 10·FM"], 16, gap=1.6)]),
    ("Training budget دیکھیں۔ Paper نے ہر model کو سو سے زیادہ epochs دیے، "
     "جبکہ ہم نے ایک shared RTX 4000 GPU پر VAEs کو 10، mapping کو 5، اور Pix2Pix کو 20 epochs دیے۔ "
     "یہ فرق نتائج میں بہت اہم ہے۔",
     [txt(800, 190, "Epochs: ours vs paper (100+)", 19, YELLOW, True),
      hbars(780, 230, 480, [("Pix2Pix", 20, ORANGE), ("VAE2", 10, GREEN), ("VAE1", 10, BLUE), ("Mapping", 5, PINK),
                            ("Paper", 100, GREY)], 0, 100, "{:.0f}", 30, 10, 110, 16)]),
])

# ============================================================== 19 inference
scene("18. Inference: how one photo is restored (src/infer.py)", "Inference", [
    ("اب inference، یعنی ایک نئی تصویر کیسے restore ہوتی ہے۔ "
     "پہلے تصویر کو reflect padding سے 4 کے multiple تک بڑھاتے ہیں، کیونکہ latent چار گنا چھوٹا ہوتا ہے۔",
     [image(DAMAGED, 30, 180, 180, 135, "photo"), arrow(212, 248, 240, 248),
      box(242, 208, 150, 80, "pad to\nmultiple of 4", GREY, 16)]),
    ("پھر detector سے mask بنتا ہے، threshold 0.3 پر، اور اسے latent size تک max pool کیا جاتا ہے۔",
     [arrow(320, 208, 320, 150), box(242, 90, 300, 58, "detector (0.3) -> mask -> maxpool /4", PURPLE, 15)]),
    ("پھر VAE1 کے encoder سے mu، پھر T، پھر VAE2 کا decoder، اور آخر میں padding کاٹ کر PNG save۔ "
     "Network fully convolutional ہے، اس لیے پوری size پر چل سکتا ہے، مگر attention کی وجہ سے memory تیزی سے بڑھتی ہے۔",
     [arrow(392, 248, 420, 248), box(422, 208, 150, 80, "E_X\n(VAE1) μ", BLUE, 16), arrow(572, 248, 600, 248),
      box(602, 208, 130, 80, "T(z_x, m)", ORANGE, 17), arrow(532, 150, 650, 205),
      arrow(732, 248, 760, 248), box(762, 208, 150, 80, "G_Y\n(VAE2)", GREEN, 16), arrow(912, 248, 940, 248),
      box(942, 208, 110, 80, "crop\nsave PNG", GREY, 15), arrow(1052, 248, 1075, 248),
      image(CLEAN, 1077, 180, 180, 135, "restored"),
      formula(640, 430, "restored = G_Y.decode( T( E_X.encode(x).μ , m ) )", 24, YELLOW, "mm")]),
])

# ============================================================== 20 baselines
scene("19. Baselines and ablation variants", "Baselines اور ablation", [
    ("اب comparison کے لیے baselines اور ablations۔ "
     "Ablation کا مطلب ہے، ایک وقت میں ایک حصہ ہٹا کر دیکھنا کہ اس کا کتنا فائدہ ہے۔",
     [box(240, 90, 800, 60, "Ablation = remove ONE part, measure the change", TEAL, 22)]),
    ("A ہے Pix2Pix، جو پوچھتا ہے کہ کیا latent translation، سیدھی pixel translation سے بہتر ہے؟ "
     "B میں صرف local branch۔ C ہمارا پورا model۔ اور D بغیر mask fusion کے۔",
     [table(60, 175, [90, 480, 590], [["ID", "Method", "What it tests"],
                                      ["A", "Pix2Pix (pixel-space cGAN)", "latent vs direct pixel translation?"],
                                      ["B", "latent, local branch only", "base latent model"],
                                      ["C", "local + global, mask fusion (FULL)", "does global context help?"],
                                      ["D", "local + global, average fusion", "does mask guidance matter?"]], 17, 36)]),
    ("دو classical baselines بھی ہیں۔ BM3D سے denoising، پھر OpenCV کی Telea inpainting۔ "
     "اور Deep Image Prior، جو بغیر کسی training data کے، ایک untrained network کو ایک ہی تصویر پر fit کرتا ہے۔",
     [table(60, 355, [90, 480, 590], [["Seq.", "BM3D denoise -> Telea inpaint (GT masks)", "classical two-step"],
                                      ["DIP", "Deep Image Prior, 400 iterations", "untrained-network prior"]], 17, 36)]),
    ("C اور D کو دو طرح evaluate کیا گیا۔ detector کے mask سے، جو حقیقت پسند ہے۔ "
     "اور ground truth mask سے، جو ایک perfect detector کی upper bound ہے۔",
     [box(60, 450, 560, 70, "detector masks = realistic", PURPLE, 20),
      box(660, 450, 560, 70, "GT masks = upper bound (perfect detector)", GREEN, 20)]),
])

# ============================================================== 21 metrics
scene("20. Evaluation metrics explained", "Metrics کا مطلب", [
    ("اب evaluation metrics۔ PSNR، decibel میں pixel کی غلطی ناپتا ہے، زیادہ بہتر ہے۔ مگر یہ دھندلے، اوسط جواب کو انعام دیتا ہے۔",
     [table(40, 90, [140, 120, 70, 520, 350], [["Metric", "Type", "Better", "Measures", "Caveat"],
                                               ["PSNR (dB)", "full-ref", "↑", "pixel error (log of MSE)", "rewards blurry answers"]], 16, 36)]),
    ("SSIM، مقامی structure، روشنی اور contrast کو دیکھتا ہے، یہ بھی زیادہ بہتر ہے۔ "
     "LPIPS، deep network کے features سے perceptual فاصلہ ناپتا ہے، کم بہتر ہے، اور یہ انسانی آنکھ کے زیادہ قریب ہے۔",
     [table(40, 162, [140, 120, 70, 520, 350], [["SSIM", "full-ref", "↑", "structure, luminance, contrast", "still low-level"],
                                                ["LPIPS", "learned", "↓", "perceptual distance (deep features)", "closer to humans"]], 16, 36)]),
    ("FID، پوری distribution کا موازنہ کرتا ہے، Inception features کے Gaussians کے بیچ Fréchet فاصلہ۔ "
     "کم بہتر ہے، مگر صرف 100 تصویروں پر یہ noisy ہے۔",
     [table(40, 234, [140, 120, 70, 520, 350], [["FID", "distribution", "↓", "Fréchet dist. of Inception Gaussians", "noisy with 100 imgs"]], 16, 36)]),
    ("BRISQUE، بغیر reference کے دیکھتا ہے کہ تصویر قدرتی لگتی ہے یا نہیں، مگر یہ ہمواری کو انعام دیتا ہے۔ "
     "اور W، یعنی Wasserstein فاصلہ، latent space میں real اور synthetic کا فرق ناپتا ہے۔",
     [table(40, 270, [140, 120, 70, 520, 350], [["BRISQUE", "no-ref", "↓", "natural-image statistics", "rewards smoothness"],
                                                ["W(Z_R,Z_X)", "latent", "↓", "2-Wasserstein of latent Gaussians", "our own definition"],
                                                ["P/R/F1/IoU", "segment.", "↑", "scratch mask quality", "thr. tuned on test"]], 16, 36)]),
    ("کئی metrics اس لیے، کہ PSNR اور SSIM محتاط، دھندلے output پسند کرتے ہیں، جبکہ GANs sharp مگر بنائی ہوئی detail دیتے ہیں۔ "
     "دونوں قسم کے metrics سے موازنہ منصفانہ ہوتا ہے۔",
     [box(140, 410, 1000, 90, "PSNR/SSIM like smooth & safe  ·  GANs give sharp but invented detail\n-> report BOTH pixel and perceptual metrics", YELLOW, 20)]),
])

# ============================================================== 22 results
R1 = [("Damaged input", 21.33, GREY), ("A: Pix2Pix", 24.11, GREEN), ("BM3D + Telea (GT)", 23.29, TEAL),
      ("Deep Image Prior", 20.04, DIM), ("B: local only", 19.47, BLUE), ("C: full (detector)", 19.94, ORANGE),
      ("C: full (GT mask)", 20.19, ORANGE), ("D: no fusion (det.)", 19.70, PURPLE), ("D: no fusion (GT)", 19.68, PURPLE)]
scene("21. Results: synthetic test set (100 DIV2K)", "نتائج", [
    ("اب نتائج۔ یہ 100 DIV2K تصویروں پر PSNR ہے۔ خراب input کا PSNR، 21.33 ہے۔",
     [txt(40, 85, "PSNR (dB) ↑  — standard random-defect test set", 19, YELLOW, True),
      hbars(40, 120, 760, R1[:1], 15, 25, "{:.2f}", 34, 8, 250, 16)]),
    ("Pix2Pix سب سے آگے ہے: 24.11 dB، SSIM 0.769، اور LPIPS 0.238۔ BM3D اور Telea، 23.29 پر ہے۔",
     [hbars(40, 162, 760, R1[1:4], 15, 25, "{:.2f}", 34, 8, 250, 16)]),
    ("ہمارے latent models: B، 19.47۔ C، detector mask کے ساتھ 19.94، اور ground truth mask کے ساتھ 20.19۔ "
     "یہ PSNR میں input سے بھی کم ہیں۔ مگر LPIPS میں input سے بہتر ہیں، یعنی 0.31 بمقابلہ 0.40۔",
     [hbars(40, 288, 760, R1[4:], 15, 25, "{:.2f}", 34, 8, 250, 16),
      table(830, 120, [220, 100, 100], [["Method", "SSIM↑", "LPIPS↓"], ["Input", "0.677", "0.402"], ["A Pix2Pix", "0.769", "0.238"],
                                        ["B", "0.619", "0.322"], ["C (GT)", "0.640", "0.299"]], 16, 32)]),
    ("Heavy damage set پر بھی یہی کہانی ہے۔ Pix2Pix، 22.50 پر سب سے بہتر، اور C، ground truth mask کے ساتھ، 19.25۔",
     [table(830, 330, [220, 100, 100], [["Heavy set", "PSNR", "LPIPS"], ["Input", "18.74", "0.501"], ["A Pix2Pix", "22.50", "0.316"],
                                        ["B", "18.10", "0.368"], ["C (GT)", "19.25", "0.349"]], 16, 32)]),
])

# ============================================================== 23 positives
scene("22. Ablation findings: what DID work", "کیا کام کیا", [
    ("اب اچھی خبر، یعنی ablation کے نتائج۔ B سے C تک، یعنی global branch جوڑنے سے، standard set پر 0.47 سے 0.72 dB کا فائدہ ہوا، "
     "اور heavy damage پر 0.90 سے 1.15 dB کا۔ جتنا زیادہ damage، اتنا زیادہ فائدہ۔ یہ paper کے دعوے کی تصدیق ہے۔",
     [txt(40, 85, "PSNR gain (dB) from adding pieces", 19, YELLOW, True),
      hbars(40, 120, 640, [("B->C std (det.)", .47, ORANGE), ("B->C std (GT)", .72, ORANGE), ("B->C heavy (det.)", .90, ORANGE),
                           ("B->C heavy (GT)", 1.15, ORANGE)], 0, 1.3, "+{:.2f}", 30, 8, 200, 15)]),
    ("D سے C تک، یعنی mask guided fusion سے، 0.24 سے 0.82 dB کا فائدہ، خاص طور پر اچھے mask کے ساتھ۔ "
     "اور detector اور perfect mask کا فرق تقریباً 0.25 dB ہے، یعنی بہتر detector سے نتائج سیدھا بہتر ہوں گے۔",
     [hbars(40, 272, 640, [("D->C std (det.)", .24, PURPLE), ("D->C std (GT)", .51, PURPLE), ("D->C heavy (det.)", .54, PURPLE),
                           ("D->C heavy (GT)", .82, PURPLE)], 0, 1.3, "+{:.2f}", 30, 8, 200, 15),
      txt(40, 440, "detector vs GT mask for C: -0.25 dB  ->  better detector = better results", 16, CYAN, True)]),
    ("اور latent alignment بھی کام کرتا ہے۔ Wasserstein فاصلہ، epoch صفر پر 1.27، epoch تین پر 0.98، epoch چھ پر 0.77، اور epoch نو پر 0.73۔",
     [linechart(760, 140, 460, 260, [0, 3, 6, 9], [1.27, 0.98, 0.77, 0.73], "VAE1 epoch", "W(Z_R, Z_X) ↓  (-43%)", GREEN,
                ymin=0.5, ymax=1.4)]),
])

# ============================================================== 24 ceiling
scene("23. Why the latent model loses to Pix2Pix", "Pix2Pix سے کیوں ہارے؟", [
    ("اب سب سے اہم analysis۔ ہمارا model، Pix2Pix سے کیوں ہارا؟ جواب ہے، VAE2 کی ceiling، یعنی چھت۔",
     [box(40, 90, 1200, 50, "Every latent method outputs G_Y(something)  ->  limited by how well G_Y reconstructs", RED, 20)]),
    ("ہر latent method کا output، G_Y سے بنتا ہے۔ اگر VAE2 ایک بالکل صاف تصویر کو بھی صرف 22.37 dB پر دوبارہ بنا سکتا ہے، تو کوئی mapping اس سے اوپر نہیں جا سکتی۔ "
     "جبکہ Pix2Pix، 24.11 پر ہے۔ یعنی T کے چلنے سے پہلے ہی، latent pipeline کی چھت baseline سے نیچے تھی۔",
     [hbars(40, 190, 900, [("VAE2 round-trip (ceiling)", 22.37, RED), ("A: Pix2Pix", 24.11, GREEN)], 0, 26, "{:.2f} dB",
            36, 10, 260, 16, ref=(22.37, "ceiling 22.37"))]),
    ("T خود اچھا کام کرتا ہے۔ T کے بغیر، یعنی VAE1 سے سیدھا VAE2، نتیجہ صرف 11.89 dB۔ "
     "T کے ساتھ 19.47۔ یعنی T نے 7.6 dB جوڑے، اور چھت کا تقریباً 87 فیصد حاصل کیا۔",
     [hbars(40, 282, 900, [("VAE1 -> VAE2, no T", 11.89, DIM), ("Full pipeline B (with T)", 19.47, BLUE)], 0, 26, "{:.2f} dB",
            36, 10, 260, 16), txt(980, 290, "T adds +7.6 dB\n= 87% of ceiling", 20, CYAN, True)]),
    ("VAE2 کمزور کیوں تھا؟ ایک، صرف 10 epochs۔ دو، KL کا وزن 0.01 زیادہ تھا، جو latent کو N zero I کی طرف زیادہ کھینچتا ہے، "
     "اور detail کم کر کے تصویر دھندلی کرتا ہے۔",
     [box(980, 170, 260, 80, "Root causes:\n10 epochs\nKL weight 0.01 too strong", ORANGE, 15)]),
    ("Fix کا ثبوت۔ KL کا وزن 0.001 کر کے VAE2 کو مزید train کیا، تو round trip 22.37 سے 24.37 dB ہو گیا، جو Pix2Pix سے اوپر ہے۔ "
     "یعنی چھت اب baseline سے اوپر ہے۔ مگر mapping کو ابھی اس نئے VAE2 پر دوبارہ train کرنا باقی ہے۔",
     [hbars(40, 374, 900, [("VAE2 v2 (KL 0.001) ceiling", 24.37, YELLOW)], 0, 26, "{:.2f} dB", 36, 10, 260, 16),
      txt(40, 430, "v2 is ABOVE Pix2Pix!  SSIM 0.789 -> 0.868   ·   next step: retrain T on vae2_v2 (scripts/run_mapping_v2.sh)", 16, GREY, True)]),
    ("ایک اور وجہ۔ Pix2Pix اسی synthetic distribution پر train اور test ہوتا ہے، اور skip connections سے detail سیدھی پار کر لیتا ہے۔ "
     "Latent method کا اصل فائدہ، یعنی اصلی تصویروں پر generalization، ہم ناپ ہی نہیں سکے۔ "
     "Stand-in تصویروں پر، latent models نے sepia کا رنگ ہٹا دیا، جو training میں کبھی نہیں دیکھا تھا، جبکہ pixel methods نے نہیں ہٹایا۔",
     [box(40, 470, 1200, 70, "Pix2Pix: same synthetic train/test distribution + skip connections (easier job)\n"
                              "Latent models removed unseen sepia on stand-in photos -> hint of better generalization", TEAL, 17)]),
])

# ============================================================== 25 limitations
scene("24. Limitations (say these honestly!)", "Limitations", [
    ("اب limitations، جو presentation میں ایمانداری سے بتانی ہیں۔ "
     "Data کی سب سے بڑی کمی یہ کہ اصلی پرانی تصویروں کا کوئی dataset نہیں تھا۔ "
     "اس لیے paper کا مرکزی دعوی، یعنی اصلی تصویروں پر generalization، ناپا نہیں گیا۔",
     [txt(40, 85, "Data", 20, RED, True), bullets(40, 115, ["L1  No real old-photo dataset -> generalization unmeasured"], 16)]),
    ("Scratch اور کاغذ کے textures، اصلی scan کے بجائے procedural تھے۔ "
     "Creases، folds، tears اور stains، degradation model میں نہیں تھے، اس لیے اصلی تصویر میں creases نہیں ہٹیں۔",
     [bullets(40, 145, ["L2  Procedural textures, not real scans", "L3  No creases / folds / tears / stains",
                        "L4  Only 256x256 test crops"], 16)]),
    ("Training کی کمیاں۔ بہت کم epochs، VAE2 کی ceiling، KL weight کا اندازہ، ہر model کا ایک ہی run، "
     "latent discriminator کا ablation نہیں ہوا، اور face enhancement stage نہیں ہے، اس لیے چہرے دھندلے ہو جاتے ہیں۔",
     [txt(40, 245, "Training / model", 20, ORANGE, True),
      bullets(40, 275, ["L5-L7  Short training, VAE2 ceiling, guessed KL", "L8   Single run per model (no seeds)",
                        "L9   No latent-discriminator ablation", "L10  Detector synthetic-only, recall 0.70",
                        "L11  No face enhancement -> smeared faces"], 16)]),
    ("Evaluation کی کمیاں۔ 100 تصویروں پر FID noisy ہے، BRISQUE ہمواری کو انعام دیتا ہے، user study نہیں ہوئی، اور EdgeConnect کی جگہ Telea استعمال ہوا۔",
     [txt(40, 425, "Evaluation", 20, PURPLE, True),
      bullets(40, 455, ["L14-L16  noisy FID, BRISQUE likes smooth, own W", "L17-L18  no user study, Telea not EdgeConnect"], 16)]),
    ("یہ اصلی تصویر کا ایک informal test ہے۔ یہاں دیکھیں، چوڑی افقی creases باقی رہیں، چہرہ دھندلا ہوا، اور ایک گلابی لکیر آئی۔ "
     "یعنی synthetic scores، اصلی تصویر کی quality کے برابر نہیں۔",
     [image(os.path.join(FIG, "real_world_result.png"), 560, 90, 690, 300, "L19: informal real-photo test (before / after)")]),
    ("آگے کا کام۔ نئے VAE2 پر T کو دوبارہ train کرنا، اصلی پرانی تصویروں کا dataset جمع کرنا، creases اور folds کا damage شامل کرنا، "
     "پوری training budget، face enhancement، اور بڑی تصویروں کے لیے memory efficient attention۔",
     [box(560, 425, 690, 115, "Future work: retrain T on vae2_v2 · real dataset · crease/fold/tear\n"
                              "degradations · full budget + seeds · D_R,X ablation · face stage\n"
                              "· memory-efficient attention for high-res", GREEN, 15)]),
])

# ============================================================== 26 web app
scene("25. The web application (Streamlit)", "Web app", [
    ("اب web application۔ یہ Streamlit میں بنی ہے، اور اسے streamlit run Streamlit_Frontend.py سے چلایا جاتا ہے۔",
     [image(os.path.join(FIG, "app_ui.png"), 40, 85, 700, 305, "cd ReviveAl && streamlit run Streamlit_Frontend.py")]),
    ("اس میں کئی engines ہیں۔ AI latent C، جو default ہے۔ latent B اور D۔ Pix2Pix۔ "
     "ایک classical engine، جو OpenCV سے scratch ڈھونڈ کر Telea inpainting کرتا ہے، اور صرف enhancement۔ "
     "جن engines کے weights نہ ہوں، وہ خود چھپ جاتے ہیں۔",
     [table(770, 85, [200, 280], [["Engine", "Uses"], ["AI latent C (default)", "VAE1 -> T -> VAE2 + mask"],
                                  ["AI latent B / D", "variants"], ["AI Pix2Pix", "Telea first, then A"],
                                  ["Classical", "top-hat mask + Telea"], ["Enhance only", "colour/contrast/sharpen"]], 15, 32)]),
    ("Restore pipeline یہ ہے۔ upload validate، crop اور rotate، working size تک چھوٹا کرنا، AI کے لیے 512 تک۔ "
     "پھر damage mask، پھر engine، پھر denoise، white balance اور contrast، اور آخر میں original سے blend کر کے download۔",
     [box(40 + i * 175, 420, 160, 60, t, c, 14) for i, (t, c) in enumerate(
         [("validate\nupload", GREY), ("crop/rotate", GREY), ("fit size\nAI ≤ 512px", ORANGE), ("damage\nmask", PURPLE),
          ("engine", BLUE), ("denoise, WB,\ncontrast", TEAL), ("blend +\ndownload", GREEN)])]),
    ("Features میں before after slider، mask editor جس میں brush سے mask بدل سکتے ہیں، engines کا side by side موازنہ، batch mode، اور light اور dark theme شامل ہیں۔ "
     "ایک اہم بات: demo سے پہلے checkpoints folder میں trained weights ڈالنا ضروری ہے۔",
     [box(40, 500, 1200, 50, "Demo check: copy vae1/vae2/map_*/pix2pix/scratch_unet .pth into ReviveAl/checkpoints/ !", RED, 18)]),
])

# ============================================================== 27 engineering
scene("26. Engineering: tests, logging, reproducibility", "Engineering", [
    ("Engineering کی طرف دیکھیں تو project میں 328 automated tests ہیں، "
     "جو degradation کی determinism، models کی shapes، partial nonlocal کی correctness، اور web service کو check کرتے ہیں۔",
     [box(60, 110, 320, 160, "328\nautomated tests", GREEN, 32),
      bullets(420, 110, ["degradation determinism, no split overlap", "model shapes + overfit sanity tests",
                         "partial nonlocal vs explicit loop (eq. 7-9)", "15 image formats, 9 colour modes, all engines",
                         "logging rules: no print, no silent except"], 18)]),
    ("Central logging ہے، جو secrets، emails اور home path کو چھپا دیتی ہے۔ "
     "Reproducibility کے لیے ایک global seed 1234، fixed seed test set، اور CONTRACT.md، جو tensor shapes طے کرتا ہے۔ "
     "Privacy کے لیے app، uploaded files کے نام log نہیں کرتی، اور صرف localhost پر چلتی ہے۔",
     [box(60, 330, 360, 150, "Central logging\nrotating files,\nredacts secrets", BLUE, 19),
      box(460, 330, 360, 150, "Reproducibility\nseed 1234 · fixed test md5\nCONTRACT.md", PURPLE, 19),
      box(860, 330, 360, 150, "Privacy\nno file names logged\nlocalhost only", TEAL, 19)]),
])

# ============================================================== 28 viva
QA = [("Why latent space?", "R and X differ in pixels but share one compact latent;\nmapping learned on synthetic pairs transfers."),
      ("Why VAE, not plain AE?", "KL makes latent smooth / Gaussian -> domains\ncan be pushed into one distribution."),
      ("Why freeze VAEs for T?", "T needs a FIXED target Z_Y; cheaper + stable."),
      ("PNL vs convolution?", "Sees whole image; damaged cells never used as sources."),
      ("Why worse than Pix2Pix?", "VAE2 ceiling 22.37 < 24.11; T got 87%;\nKL 0.001 -> ceiling 24.37.")]


def qa(i):
    q, a = QA[i]
    y = 85 + i * 94
    return [box(40, y, 330, 82, q, BLUE, 17), txt(395, y + 41, a, 17, WHITE, False, "lm")]


scene("27. Likely viva questions", "Viva کے سوالات", [
    ("اب کچھ اہم سوالات، جو evaluation میں پوچھے جا سکتے ہیں۔ سوال: latent space کیوں؟ "
     "جواب: اصلی اور مصنوعی damage، pixels میں مختلف ہیں، مگر ایک compact latent میں ایک جیسے بنائے جا سکتے ہیں۔ "
     "تو synthetic جوڑیوں پر سیکھی mapping، اصلی تصویروں پر بھی لگتی ہے۔", qa(0)),
    ("سوال: سادہ autoencoder کے بجائے VAE کیوں؟ "
     "جواب: KL term، latent space کو ہموار اور Gaussian جیسا بناتا ہے، تاکہ دونوں domains ایک compact distribution میں دھکیلے جا سکیں۔", qa(1)),
    ("سوال: T کی training میں VAEs کو freeze کیوں کیا؟ "
     "جواب: T کو ایک fixed target space، Z_Y، میں map کرنا ہے۔ اگر G_Y بدلتا رہے، تو target ہلتا رہے گا۔ Freeze کرنے سے training سستی اور stable بھی ہوتی ہے۔", qa(2)),
    ("سوال: partial nonlocal block وہ کیا کرتا ہے، جو convolution نہیں کر سکتی؟ "
     "جواب: convolution صرف مقامی کھڑکی دیکھتی ہے، جبکہ یہ پوری تصویر دیکھتا ہے، اور خراب positions کو source نہیں بناتا۔", qa(3)),
    ("سوال: model، Pix2Pix سے کمزور کیوں؟ "
     "جواب: VAE2 کی ceiling 22.37 dB تھی، جو Pix2Pix کے 24.11 سے کم تھی۔ T نے اس چھت کا 87 فیصد حاصل کیا، اور چھوٹے KL weight سے ہم نے چھت 24.37 تک بڑھا دی۔", qa(4)),
])

# ============================================================== 29 summary
scene("Summary", "خلاصہ", [
    ("تو خلاصہ یہ ہے۔ پرانی تصویروں کی restoration میں سب سے بڑا مسئلہ domain gap ہے۔ "
     "Paper اسے latent space میں triplet domain translation سے حل کرتا ہے۔",
     [image(DAMAGED, 60, 100, 280, 210, "old photo"), arrow(350, 205, 420, 205),
      formula(430, 190, "G_Y( T( E_X(x), m ) )", 26, YELLOW), arrow(860, 205, 920, 205), image(CLEAN, 930, 100, 280, 210, "restored")]),
    ("ہم نے سب کچھ شروع سے بنایا۔ global branch اور mask fusion کے فائدے کی تصدیق کی، latent alignment کو کام کرتے دیکھا، "
     "اور Pix2Pix سے ہارنے کی اصل وجہ ڈھونڈ کر اس کا حل بھی دکھایا۔",
     [bullets(80, 350, ["Built everything from scratch (+ 328 tests, web app)", "Global branch +0.5..1.15 dB, mask fusion helps",
                        "Latent alignment: W 1.27 -> 0.73", "Found the VAE2 ceiling and raised it to 24.37 dB"], 20)]),
    ("اپنی presentation کے لیے ایک جملہ یاد رکھیں۔ ہمارا model، synthetic data پر Pix2Pix کو نہیں ہراتا۔ "
     "ہم نے اس کی وجہ VAE2 کی ceiling میں ڈھونڈی، اسے چھوٹے KL weight سے دو dB بڑھایا، اور paper کے دونوں architectural دعووں کی تصدیق کی۔ "
     "شکریہ، اور آپ کی evaluation کے لیے بہت سی نیک خواہشات!",
     [box(700, 350, 520, 180, "\"We traced the gap to the VAE2 ceiling,\nraised it (+2 dB) with a smaller KL\nweight, and confirmed the paper's two\narchitectural claims.\"", YELLOW, 18)]),
])
