"""Make the app icons, tab icons and header logo from the Maa Durga artwork.

Run from the repo root after changing tools/logo/maa-durga-art.webp or maa-durga-face.jpg:
    python3 tools/logo/make_icons.py
It writes tools/pwa/icons/{icon-192,icon-512,maskable-512,apple-touch-icon,favicon-32,favicon-48}.png
and replaces the header logo inside tools/index.html. Then build as usual with sh tools/deploy.sh.
"""
import base64, io, os, re
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ICONS = os.path.join(TOOLS, "pwa", "icons")
ART = Image.open(os.path.join(HERE, "maa-durga-art.webp")).convert("RGBA")   # square, transparent outside the art
FACE = Image.open(os.path.join(HERE, "maa-durga-face.jpg")).convert("RGBA")  # square crop of Maa's face and crown
GOLD = (242, 165, 22, 255)


def art_radius():
    """Distance from the centre to the furthest painted pixel, as a share of the half-width."""
    a = np.asarray(ART)[:, :, 3]
    ys, xs = np.where(a > 8)
    n = ART.size[0]
    return np.hypot(xs - n / 2, ys - n / 2).max() / (n / 2)


def maroon(n):
    y, x = np.mgrid[0:n, 0:n]
    r = np.clip(np.hypot(x - n / 2, y - n * 0.42) / (n * 0.75), 0, 1)[..., None]
    c = np.array((176, 20, 28)) * (1 - r) + np.array((110, 6, 12)) * r
    return Image.fromarray(c.astype(np.uint8), "RGB").convert("RGBA")


def icon(n, art_share):
    im = maroon(n)
    s = int(n * art_share)
    im.alpha_composite(ART.resize((s, s), Image.LANCZOS), ((n - s) // 2, (n - s) // 2))
    return im.convert("RGB")


def face_badge(n):
    big = n * 4
    im = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((0, 0, big - 1, big - 1), fill=GOLD)
    w = int(big * 0.06)
    m = Image.new("L", (big, big), 0)
    ImageDraw.Draw(m).ellipse((w, w, big - 1 - w, big - 1 - w), fill=255)
    im.paste(FACE.resize((big, big), Image.LANCZOS), (0, 0), m)
    return im.resize((n, n), Image.LANCZOS)


def main():
    R = art_radius()
    for n, name in ((192, "icon-192.png"), (512, "icon-512.png"), (180, "apple-touch-icon.png")):
        icon(n, 0.94).save(os.path.join(ICONS, name))
    # maskable: launchers may crop to a circle of 40% radius, so the whole art sits inside 42%
    icon(512, 0.84 / R).save(os.path.join(ICONS, "maskable-512.png"))
    for n in (32, 48):
        face_badge(n).save(os.path.join(ICONS, f"favicon-{n}.png"))
    # header logo: art drawn at 44 css px, stored at 3x for sharp phone screens
    buf = io.BytesIO()
    ART.resize((132, 132), Image.LANCZOS).save(buf, "WEBP", quality=88, method=6)
    uri = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
    path = os.path.join(TOOLS, "index.html")
    h = open(path, encoding="utf-8").read()
    h, n = re.subn(r'<img class="logo" src="data:image/[a-z]+;base64,[A-Za-z0-9+/=]+"', f'<img class="logo" src="{uri}"', h)
    assert n == 1, "header logo not found in tools/index.html"
    open(path, "w", encoding="utf-8").write(h)
    print("icons and header logo updated")


if __name__ == "__main__":
    main()
