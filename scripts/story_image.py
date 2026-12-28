"""Preview image for one story page (the picture X, Bluesky, Facebook and iMessage show for a shared link).

Needs Pillow (the "Update launches" GitHub Action installs it). Fonts: Inter, in scripts/fonts (SIL Open Font License).
An image is redrawn only when its text changes: the text is stored in the JPEG's comment and compared first.
"""
import hashlib
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(__file__).resolve().parent / "fonts"
LOGO = ROOT / "images" / "orbitall-logo.png"
VERSION = "1"                # change to redraw every image after a design change
W, H = 1200, 630
ACCENT = {"deep-space-news": (167, 139, 250), "human-spaceflight": (251, 191, 36),
          "spacex": (226, 232, 240), "future-of-space": (45, 212, 191)}
_cache = {}


def _font(name, size):
    key = (name, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(str(FONTS / f"Inter-{name}.otf"), size)
    return _cache[key]


def _background(seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H), (5, 7, 15))
    glow = Image.new("RGB", (W // 4, H // 4), (0, 0, 0))     # drawn small and blurred, then enlarged: much faster
    d = ImageDraw.Draw(glow)
    for color, (x, y, r) in (((70, 40, 140), (rnd.randint(700, 1100), rnd.randint(-50, 250), 380)),
                             ((20, 60, 140), (rnd.randint(-100, 300), rnd.randint(350, 700), 360))):
        x, y, r = x / 4, y / 4, r / 4
        d.ellipse((x - r, y - r, x + r, y + r), fill=color)
    glow = glow.filter(ImageFilter.GaussianBlur(35)).resize((W, H), Image.BILINEAR)
    img = Image.blend(img, glow, 0.55)
    d = ImageDraw.Draw(img)
    for _ in range(170):
        x, y, b = rnd.randrange(W), rnd.randrange(H), rnd.randint(90, 230)
        r = 1 if rnd.random() < 0.85 else 2
        d.ellipse((x - r / 2, y - r / 2, x + r / 2, y + r / 2), fill=(b, b, min(255, b + 20)))
    return img


def _wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if line and draw.textlength(test, font=fnt) > width:
            lines.append(line)
            line = word
        else:
            line = test
    return lines + [line]


def draw(headline, tag, section, section_name, date):
    img = _background(int(hashlib.md5(headline.encode()).hexdigest()[:8], 16))
    d = ImageDraw.Draw(img)
    acc = ACCENT.get(section, ACCENT["deep-space-news"])
    d.rectangle((0, 0, 14, H), fill=acc)
    tf, tag = _font("Bold", 26), tag.upper()
    while d.textlength(tag, font=tf) > W - 200 and " " in tag:
        tag = tag.rsplit(" ", 1)[0]
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle((70, 62, 70 + tw + 40, 112), radius=25, fill=tuple(int(c * 0.28) for c in acc))
    d.text((90, 87), tag, font=tf, fill=acc, anchor="lm")
    for size in (74, 68, 62, 56, 50, 46):
        hf = _font("Bold", size)
        lines = _wrap(d, headline, hf, W - 150)
        if len(lines) <= 4:
            break
    step = int(size * 1.2)
    y = 140 + max(0, (310 - step * len(lines)) // 2)
    for ln in lines[:4]:
        d.text((70, y), ln, font=hf, fill=(240, 244, 255))
        y += step
    logo = Image.open(LOGO).convert("RGBA")
    lh = 104
    logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
    img.paste(logo, (64, H - lh - 34), logo)
    ff, mid = _font("Medium", 28), H - 34 - lh / 2
    d.text((64 + logo.width + 22, mid), "orbitallspace.com", font=ff, fill=(180, 194, 222), anchor="lm")
    d.text((W - 60, mid), f"{section_name}  ·  {date}", font=ff, fill=(180, 194, 222), anchor="rm")
    return img


def write(path, headline, tag, section, section_name, date):
    """Save the image at path unless an identical one is already there. Returns True if it wrote one."""
    key = hashlib.sha1("|".join((VERSION, headline, tag, section, section_name, date)).encode()).hexdigest()
    if path.exists():
        try:
            with Image.open(path) as old:
                if (old.info.get("comment") or b"").decode("ascii", "ignore") == key:
                    return False
        except Exception:
            pass
    draw(headline, tag, section, section_name, date).save(path, "JPEG", quality=78, optimize=True,
                                                          progressive=True, comment=key.encode())
    return True
