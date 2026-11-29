"""Post: bloom, vignette, chromatic aberration, film grain, letterbox and HUD text.
   python post.py frames_bl frames_post"""
import sys, os, glob, math
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
FPS, DUR = 30, 5
files = sorted(glob.glob(os.path.join(src, 'f*.png')))
rng = np.random.default_rng(3)
clamp01 = lambda x: min(max(x, 0.0), 1.0)
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'

def blur(arr, radius):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255

def text_layer(size, t):
    W, H = size
    layer = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rpm = int(900 + (t / DUR) ** 1.6 * 5600 + clamp01((t - 3.6) / 1.2) * 1500)
    d.text((44, H - 112), 'RPM', font=ImageFont.truetype(MONO, 16), fill=(255, 170, 90, 255))
    d.text((44, H - 92), f'{rpm:,}', font=ImageFont.truetype(BOLD, 40), fill=(255, 255, 255, 255))
    a = clamp01((t - 3.9) / 0.6)
    if a > 0:
        f = ImageFont.truetype(BOLD, 72)
        s = 'INLINE-4'
        w = d.textlength(s, font=f) + 14 * (len(s) - 1)
        x = (W - w) / 2
        for ch in s:
            d.text((x, H * 0.42), ch, font=f, fill=(255, 255, 255, int(255 * a)))
            x += d.textlength(ch, font=f) + 14
        sub = 'EVERY FRAME GENERATED FROM CODE'
        f2 = ImageFont.truetype(MONO, 18)
        w2 = d.textlength(sub, font=f2) + 4 * (len(sub) - 1)
        x = (W - w2) / 2
        a2 = clamp01((t - 4.3) / 0.5)
        for ch in sub:
            d.text((x, H * 0.42 + 90), ch, font=f2, fill=(255, 180, 100, int(255 * a2)))
            x += d.textlength(ch, font=f2) + 4
    # soft glow behind the text
    glow = layer.filter(ImageFilter.GaussianBlur(10))
    return Image.alpha_composite(glow, layer)

for n, fpath in enumerate(files):
    n = int(os.path.basename(fpath)[1:5]); t = n / FPS
    img = np.asarray(Image.open(fpath).convert('RGB'), dtype=np.float32) / 255
    H, W, _ = img.shape
    # bloom
    lum = img.max(axis=2, keepdims=True)
    bright = img * np.clip((lum - 0.72) / 0.28, 0, 1)
    bloom = blur(bright, 6) * 0.9 + blur(bright, 22) * 0.9 + blur(bright, 60) * 0.7
    img = img + bloom * (0.55 + 0.25 * clamp01((t - 3.6) / 1.2))
    # chromatic aberration (grows toward the edges)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xs - W / 2) / (W / 2); ny = (ys - H / 2) / (H / 2)
    r2 = nx ** 2 + ny ** 2
    out = np.empty_like(img)
    for c, k in zip(range(3), (1.0015, 1.0, 0.9985)):
        sx = np.clip(((xs - W / 2) * k + W / 2), 0, W - 1).astype(np.int32)
        sy = np.clip(((ys - H / 2) * k + H / 2), 0, H - 1).astype(np.int32)
        out[..., c] = img[sy, sx, c]
    img = out
    # grade: gentle teal/orange split + contrast, vignette, grain
    lum = img.mean(axis=2, keepdims=True)
    img = img * (1 + 0.06 * (lum - 0.5)) + np.array([-0.008, 0.0, 0.012]) * (1 - lum) + np.array([0.012, 0.004, -0.008]) * lum
    img = (img - 0.5) * 1.06 + 0.5
    img *= (1 - 0.38 * r2 / 2)[..., None]
    img += rng.normal(0, 0.012, img.shape).astype(np.float32) * (1 - lum * 0.6)
    img = np.clip(img, 0, 1)
    pil = Image.fromarray((img * 255).astype(np.uint8)).convert('RGBA')
    pil = Image.alpha_composite(pil, text_layer((W, H), t)).convert('RGB')
    # letterbox
    d = ImageDraw.Draw(pil); bar = int(H * 0.075)
    d.rectangle([0, 0, W, bar], fill=(0, 0, 0)); d.rectangle([0, H - bar, W, H], fill=(0, 0, 0))
    # fade from black
    fade = clamp01(t / 0.25)
    if fade < 1:
        pil = Image.fromarray((np.asarray(pil, dtype=np.float32) * fade).astype(np.uint8))
    pil.save(os.path.join(dst, os.path.basename(fpath)))
    if n % 15 == 0: print('post', n, flush=True)
