"""Bubble lời thoại đẹp cho từng loài: vẽ bằng PIL (khử răng cưa, bóng, vệt sáng, trang trí),
hiện bằng cửa sổ layered của Windows (trong suốt từng điểm ảnh, chuột bấm xuyên qua).

render(text, species, scale)  -> (ảnh RGBA, điểm mũi đuôi (x, y) trong ảnh)
LayeredWindow(root)           -> cửa sổ hiện ảnh RGBA: .show(img, x, y), .move(x, y), .hide()
"""
import ctypes
import math
from ctypes import wintypes
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

SS = 3  # vẽ to gấp 3 rồi thu nhỏ cho mịn
FONT_DIR = Path(r"C:\Windows\Fonts")

# Mỗi loài: màu nền (trên, dưới), viền ngoài, viền sáng trong, chữ, các màu trang trí, kiểu đuôi, bộ trang trí
STYLES = {
    "dog": {"top": "#fdf3e4", "bottom": "#f0dcbd", "edge": "#d4b07e", "rim": "#fffaf0", "text": "#5a3a1e",
            "ink": "#7a4a26", "ink2": "#a5693a", "gold": "#d9a65a", "tail": "speech",
            "big": "paw", "small": ["paw", "paw"], "extra": ["bone", "bone", "heart", "heart", "bone"]},
    "cat": {"top": "#fdf0f7", "bottom": "#f3d8ea", "edge": "#d7a2c4", "rim": "#fff8fc", "text": "#663152",
            "ink": "#e07aa6", "ink2": "#f3a8c8", "gold": "#8ec5ec", "tail": "speech",
            "big": "yarn", "small": ["fish", "paw"], "extra": ["fish", "heart", "heart", "dot", "fish"]},
    "rabbit": {"top": "#f1fbf3", "bottom": "#d6f0df", "edge": "#98cfab", "rim": "#fbfffc", "text": "#2c5639",
               "ink": "#f0913a", "ink2": "#5fb36b", "gold": "#ffd36e", "tail": "speech",
               "big": "carrot", "small": ["clover", "carrot"], "extra": ["clover", "heart", "carrot", "dot", "clover"]},
    "bird": {"top": "#f0f8ff", "bottom": "#d3e8fb", "edge": "#93bfe8", "rim": "#fbfdff", "text": "#21466a",
             "ink": "#5ea6e6", "ink2": "#9ccbf3", "gold": "#f2c14e", "tail": "cloud",
             "big": "feather", "small": ["note", "feather"], "extra": ["note", "note", "heart", "dot", "feather"]},
    "hamster": {"top": "#fff6e8", "bottom": "#fddcb6", "edge": "#eab17c", "rim": "#fffbf4", "text": "#683c15",
                "ink": "#5a4330", "ink2": "#c8a27a", "gold": "#ffc94a", "tail": "speech",
                "big": "cheese", "small": ["seed", "seed"], "extra": ["seed", "heart", "cheese", "dot", "seed"]},
}


def rgb(h, a=255):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a


@lru_cache(maxsize=8)
def font(size, bold=False):
    for name in (["seguisb.ttf", "segoeuib.ttf"] if bold else ["seguisb.ttf", "segoeui.ttf"]):
        try:
            return ImageFont.truetype(str(FONT_DIR / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


def wrap(text, fnt, max_w):
    """Ngắt dòng theo từ cho vừa max_w."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if fnt.getlength(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines[:4]


# ---------- Hình trang trí (vẽ quanh tâm cx, cy, cỡ r) ----------
def paw(d, cx, cy, r, st, glossy=True):
    ink, ink2, gold = rgb(st["ink"]), rgb(st["ink2"]), rgb(st["gold"])
    pad = [cx - r * 0.55, cy - r * 0.02, cx + r * 0.55, cy + r * 0.8]
    toes = [(-0.78, -0.3, 0.2), (-0.32, -0.74, 0.22), (0.32, -0.74, 0.22), (0.78, -0.3, 0.2)]
    o = max(1, r * 0.09)
    d.ellipse([pad[0] - o, pad[1] - o, pad[2] + o, pad[3] + o], fill=gold)
    for tx, ty, tr in toes:
        d.ellipse([cx + (tx - tr) * r - o, cy + (ty - tr) * r - o, cx + (tx + tr) * r + o, cy + (ty + tr) * r + o], fill=gold)
    d.ellipse(pad, fill=ink)
    for tx, ty, tr in toes:
        d.ellipse([cx + (tx - tr) * r, cy + (ty - tr) * r, cx + (tx + tr) * r, cy + (ty + tr) * r], fill=ink)
    if glossy:  # vệt sáng trên đệm chân
        d.ellipse([cx - r * 0.38, cy + r * 0.02, cx + r * 0.05, cy + r * 0.25], fill=ink2)
        for tx, ty, tr in toes:
            d.ellipse([cx + (tx - tr * 0.5) * r, cy + (ty - tr * 0.6) * r, cx + (tx + tr * 0.1) * r, cy + (ty - tr * 0.1) * r],
                      fill=ink2)


def bone(d, cx, cy, r, st, angle=-25):
    gold, dark = rgb(st["gold"]), rgb(st["edge"])
    a = math.radians(angle)
    dx, dy = math.cos(a) * r * 0.75, math.sin(a) * r * 0.75
    nx, ny = -math.sin(a) * r * 0.22, math.cos(a) * r * 0.22
    for col, grow in ((dark, r * 0.07), (gold, 0)):
        for sx in (-1, 1):
            for sn in (-1, 1):
                ex, ey = cx + sx * dx + sn * nx, cy + sy(sx) * dy + sn * ny
                rr = r * 0.26 + grow
                d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], fill=col)
        w = r * 0.2 + grow
        d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=col, width=int(w * 2))


def sy(sx):
    return sx


def heart(d, cx, cy, r, st, color=None):
    col = rgb(color or st["gold"])
    d.ellipse([cx - r, cy - r * 0.7, cx, cy + r * 0.3], fill=col)
    d.ellipse([cx, cy - r * 0.7, cx + r, cy + r * 0.3], fill=col)
    d.polygon([(cx - r * 0.97, cy - r * 0.05), (cx + r * 0.97, cy - r * 0.05), (cx, cy + r)], fill=col)


def dot(d, cx, cy, r, st):
    rr = r * 0.25
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=rgb(st["gold"]))


def fish(d, cx, cy, r, st):
    col, dark = rgb(st["gold"]), rgb(st["edge"])
    d.polygon([(cx + r * 0.45, cy), (cx + r * 1.0, cy - r * 0.45), (cx + r * 1.0, cy + r * 0.45)], fill=col)
    d.ellipse([cx - r * 0.9, cy - r * 0.45, cx + r * 0.6, cy + r * 0.45], fill=col)
    d.ellipse([cx - r * 0.6, cy - r * 0.14, cx - r * 0.38, cy + r * 0.08], fill=dark)


def yarn(d, cx, cy, r, st):
    ink, ink2 = rgb(st["ink"]), rgb(st["ink2"])
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ink)
    w = max(1, int(r * 0.12))
    for k in range(3):
        off = (k - 1) * r * 0.45
        d.arc([cx - r * 0.85 + off * 0.6, cy - r * 0.7, cx + r * 0.85 + off * 0.6, cy + r * 0.9], 200, 330, fill=ink2, width=w)
    d.line([cx + r * 0.7, cy + r * 0.7, cx + r * 1.1, cy + r * 0.95], fill=ink, width=w)


def carrot(d, cx, cy, r, st):
    ink, leaf = rgb(st["ink"]), rgb(st["ink2"])
    d.polygon([(cx - r * 0.45, cy - r * 0.5), (cx + r * 0.45, cy - r * 0.5), (cx + r * 0.05, cy + r)], fill=ink)
    for k, a in enumerate((-0.35, 0, 0.35)):
        d.ellipse([cx + a * r - r * 0.16, cy - r * 1.05, cx + a * r + r * 0.16, cy - r * 0.45], fill=leaf)
    w = max(1, int(r * 0.08))
    for k in (0.0, 0.3, 0.6):
        y = cy - r * 0.25 + k * r
        d.line([cx - r * 0.3 + k * r * 0.25, y, cx - r * 0.05 + k * r * 0.2, y], fill=rgb(st["edge"]), width=w)


def clover(d, cx, cy, r, st):
    leaf = rgb(st["ink2"])
    for a in (0, 120, 240):
        ang = math.radians(a - 90)
        x, y = cx + math.cos(ang) * r * 0.42, cy + math.sin(ang) * r * 0.42
        d.ellipse([x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42], fill=leaf)
    d.line([cx, cy, cx + r * 0.3, cy + r * 0.9], fill=leaf, width=max(1, int(r * 0.12)))


def feather(d, cx, cy, r, st):
    ink, ink2 = rgb(st["ink"]), rgb(st["ink2"])
    d.ellipse([cx - r * 0.38, cy - r, cx + r * 0.38, cy + r * 0.75], fill=ink2)
    d.ellipse([cx - r * 0.22, cy - r * 0.85, cx + r * 0.3, cy + r * 0.55], fill=ink)
    d.line([cx, cy - r * 0.7, cx - r * 0.12, cy + r], fill=rgb(st["edge"]), width=max(1, int(r * 0.1)))


def note(d, cx, cy, r, st):
    col = rgb(st["gold"])
    w = max(1, int(r * 0.16))
    d.ellipse([cx - r * 0.75, cy + r * 0.25, cx - r * 0.05, cy + r * 0.85], fill=col)
    d.line([cx - r * 0.1, cy + r * 0.55, cx - r * 0.1, cy - r * 0.85], fill=col, width=w)
    d.line([cx - r * 0.1, cy - r * 0.85, cx + r * 0.6, cy - r * 0.55], fill=col, width=w)


def seed(d, cx, cy, r, st):
    ink, ink2 = rgb(st["ink"]), rgb(st["ink2"])
    d.ellipse([cx - r * 0.38, cy - r * 0.7, cx + r * 0.38, cy + r * 0.7], fill=ink)
    w = max(1, int(r * 0.1))
    d.line([cx, cy - r * 0.55, cx, cy + r * 0.55], fill=ink2, width=w)
    d.line([cx - r * 0.2, cy - r * 0.4, cx - r * 0.2, cy + r * 0.4], fill=ink2, width=w)


def cheese(d, cx, cy, r, st):
    gold, dark = rgb(st["gold"]), rgb(st["edge"])
    pts = [(cx - r, cy + r * 0.6), (cx + r, cy + r * 0.6), (cx + r, cy - r * 0.2), (cx - r * 0.9, cy + r * 0.2)]
    d.polygon(pts, fill=gold, outline=dark)
    for hx, hy, hr in ((0.3, 0.25, 0.16), (-0.35, 0.4, 0.1), (0.7, 0.05, 0.1)):
        d.ellipse([cx + (hx - hr) * r, cy + (hy - hr) * r, cx + (hx + hr) * r, cy + (hy + hr) * r], fill=dark)


ICONS = {"paw": paw, "bone": bone, "heart": heart, "dot": dot, "fish": fish, "yarn": yarn, "carrot": carrot,
         "clover": clover, "feather": feather, "note": note, "seed": seed, "cheese": cheese}


def body_path(d, x0, y0, x1, y1, rad, tail, tip, fill, right=False, up=False):
    """Thân bubble + đuôi. right: đuôi ở góc phải; up: đuôi chĩa lên (bubble nằm dưới đầu con vật)."""
    d.rounded_rectangle([x0, y0, x1, y1], rad, fill=fill)
    tx, ty = tip
    sx = -1 if right else 1
    ex = x1 if right else x0          # cạnh phía đuôi
    ey, sy = (y0, -1) if up else (y1, 1)  # mép phía đuôi và hướng
    if tail == "speech":
        base = ex + sx * rad * 0.9
        d.polygon([(base, ey - sy * rad * 0.5), (base + sx * rad * 1.1, ey - sy * rad * 0.2), (tx, ty)], fill=fill)
    else:  # đuôi kiểu đám mây: ba chấm tròn nhỏ dần
        for k, rr in enumerate((0.42, 0.3, 0.2)):
            cx = ex + sx * rad * (1.25 - k * 0.45)
            cy = ey + sy * rad * (0.25 + k * 0.42)
            d.ellipse([cx - rad * rr, cy - rad * rr, cx + rad * rr, cy + rad * rr], fill=fill)


def gradient(size, top, bottom):
    w, h = size
    g = Image.new("RGBA", (1, h))
    t, b = rgb(top), rgb(bottom)
    for y in range(h):
        k = y / max(1, h - 1)
        g.putpixel((0, y), tuple(int(t[i] + (b[i] - t[i]) * k) for i in range(3)) + (255,))
    return g.resize((w, h))


@lru_cache(maxsize=64)
def render(text, species="cat", scale=1.0, mood="", text_scale=1.0, right=False, up=False):
    """Ảnh bubble RGBA đã thu nhỏ, và vị trí mũi đuôi (x, y) trong ảnh.
    right: đuôi ở góc phải (con vật ở bên phải bubble); up: đuôi chĩa lên (bubble nằm dưới con vật)."""
    st = STYLES.get(species, STYLES["cat"])
    k = scale * SS
    fnt = font(round(15 * k * text_scale))  # text_scale: cỡ chữ riêng, khung tự co giãn theo chữ
    lines = wrap(text, fnt, 230 * k * max(1.0, text_scale))
    lh = round(21 * k * text_scale)
    tw = max(fnt.getlength(s) for s in lines) if lines else 0
    left_pad, right_pad, pad_y = 54 * k, 50 * k, 22 * k  # chừa chỗ icon lớn bên trái, icon nhỏ bên phải
    bw = max(tw + left_pad + right_pad, 150 * k)
    bh = max(len(lines) * lh + pad_y * 2, 64 * k)
    rad = min(bh / 2, 26 * k)
    margin = 18 * k  # chừa chỗ cho bóng đổ
    tail_h = (38 if st["tail"] == "cloud" else 18) * k
    W, H = int(bw + margin * 2), int(bh + margin * 2 + tail_h)
    x0, y0 = margin, margin + (tail_h if up else 0)
    x1, y1 = x0 + bw, y0 + bh
    sx, sy = (-1 if right else 1), (-1 if up else 1)
    tip = ((x1 - rad * 0.55) if right else (x0 + rad * 0.55), (y0 - tail_h) if up else (y1 + tail_h))
    bp = {"right": right, "up": up}

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Bóng đổ: một lớp rộng mờ (bóng xa) + một lớp sát đậm hơn (bóng gần), lệch xuống dưới phải
    for off, blur, alpha in (((3 * k, 8 * k), 8 * k, 120), ((1.5 * k, 3 * k), 2.5 * k, 90)):
        sh = Image.new("L", (W, H), 0)
        body_path(ImageDraw.Draw(sh), x0 + off[0], y0 + off[1], x1 + off[0], y1 + off[1], rad, st["tail"],
                  (tip[0] + off[0], tip[1] + off[1]), alpha, **bp)
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        layer = Image.new("RGBA", (W, H), (35, 22, 10, 0))
        layer.putalpha(sh)
        img.alpha_composite(layer)
    # Viền ngoài, rồi thân có màu chuyển
    edge = Image.new("L", (W, H), 0)
    body_path(ImageDraw.Draw(edge), x0, y0, x1, y1, rad, st["tail"], tip, 255, **bp)
    img.paste(rgb(st["edge"]), (0, 0), edge)
    inner = Image.new("L", (W, H), 0)
    o = 2.2 * k
    body_path(ImageDraw.Draw(inner), x0 + o, y0 + o, x1 - o, y1 - o, rad - o, st["tail"],
              (tip[0] + sx * o * 0.6, tip[1] - sy * o * 1.6), 255, **bp)
    img.paste(gradient((W, H), st["top"], st["bottom"]), (0, 0), inner)
    # Viền sáng bên trong (cảm giác thạch / kính)
    rim = Image.new("L", (W, H), 0)
    ImageDraw.Draw(rim).rounded_rectangle([x0 + 5 * k, y0 + 5 * k, x1 - 5 * k, y1 - 5 * k], rad - 5 * k,
                                          outline=150, width=max(1, int(1.6 * k)))
    img.paste(rgb(st["rim"]), (0, 0), rim)
    # Vệt sáng bóng phía trên
    gloss = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(gloss)
    gd.rounded_rectangle([x0 + rad * 0.7, y0 + 7 * k, x1 - rad * 1.4, y0 + 7 * k + max(8 * k, bh * 0.2)], 8 * k, fill=120)
    gd.ellipse([x0 + 11 * k, y1 - rad * 1.1, x0 + 19 * k, y1 - rad * 0.55], fill=140)
    gloss = gloss.filter(ImageFilter.GaussianBlur(2.4 * k))
    img.paste((255, 255, 255, 255), (0, 0), gloss)

    d = ImageDraw.Draw(img)
    # Trang trí: icon lớn góc trái trên, hai icon nhỏ góc phải dưới, chấm / tim / xương rải ở góc
    big = 17 * k
    ICONS[st["big"]](d, x0 + 24 * k, y0 + 22 * k, big, st)
    for i, name in enumerate(st["small"]):
        ICONS[name](d, x1 - (18 + i * 22) * k, y1 - 16 * k - i * 3 * k, 8.5 * k, st)
    spots = [(x0 + 12 * k, y0 + bh * 0.62, 5 * k), (x0 + 46 * k, y0 + 12 * k, 4.5 * k), (x1 - 22 * k, y0 + 17 * k, 6 * k),
             (x1 - 9 * k, y0 + bh * 0.48, 4 * k), (x1 - 46 * k, y0 + 11 * k, 4 * k)]
    for (sx, sy_, sr), name in zip(spots, st["extra"]):
        ICONS[name](d, sx, sy_, sr, st)
    for sx, sy_ in ((x0 + 36 * k, y0 + 7.5 * k), (x1 - 34 * k, y1 - 6.5 * k), (x0 + 9 * k, y0 + bh * 0.38)):
        dot(d, sx, sy_, 4 * k, st)
    # Chữ
    ty0 = y0 + (bh - len(lines) * lh) / 2 - 2 * k
    cx = x0 + left_pad + (bw - left_pad - right_pad) / 2
    # bóng chữ: chữ màu đậm mờ, lệch xuống 1 điểm ảnh, làm nhòe nhẹ
    tsh = Image.new("L", (W, H), 0)
    td = ImageDraw.Draw(tsh)
    for i, line in enumerate(lines):
        td.text((cx + 0.6 * k, ty0 + i * lh + lh / 2 + 1.4 * k), line, font=fnt, fill=150, anchor="mm")
    tsh = tsh.filter(ImageFilter.GaussianBlur(1.1 * k))
    shade = Image.new("RGBA", (W, H), rgb(st["text"])[:3] + (0,))
    shade.putalpha(tsh.point(lambda v: v * 0.55))
    img.alpha_composite(shade)
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        d.text((cx, ty0 + i * lh + lh / 2), line, font=fnt, fill=rgb(st["text"]), anchor="mm")

    out = img.resize((round(W / SS), round(H / SS)), Image.LANCZOS)
    return out, (round(tip[0] / SS), round(tip[1] / SS))


# ---------- Cửa sổ layered (trong suốt từng điểm ảnh, bấm xuyên qua) ----------
user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


user32.UpdateLayeredWindow.argtypes = [wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT),
                                       ctypes.POINTER(wintypes.SIZE), wintypes.HDC, ctypes.POINTER(wintypes.POINT),
                                       wintypes.DWORD, ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p),
                                   wintypes.HANDLE, wintypes.DWORD]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.DeleteDC.argtypes = [wintypes.HDC]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                wintypes.UINT]


def premultiplied_bgra(img):
    r, g, b, a = img.split()
    r, g, b = (ImageChops.multiply(ch, a) for ch in (r, g, b))
    return Image.merge("RGBA", (b, g, r, a)).tobytes()


class LayeredWindow:
    def __init__(self, root):
        import tkinter as tk
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.geometry("1x1+-100+-100")
        self.win.update_idletasks()
        self.hwnd = int(self.win.wm_frame(), 16)
        ex = user32.GetWindowLongW(self.hwnd, -20)
        # LAYERED | TRANSPARENT (bấm xuyên) | TOOLWINDOW (không hiện ở taskbar) | NOACTIVATE
        user32.SetWindowLongW(self.hwnd, -20, ex | 0x80000 | 0x20 | 0x80 | 0x08000000)
        self.size = (0, 0)
        self.img_id = None
        self.pos = None
        self.visible = False

    def show(self, img, x, y):
        x, y = int(x), int(y)
        if id(img) == self.img_id:
            self.move(x, y)
            return
        w, h = img.size
        screen = user32.GetDC(None)
        mem = gdi32.CreateCompatibleDC(screen)
        bmi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        bits = ctypes.c_void_p()
        hbmp = gdi32.CreateDIBSection(mem, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
        data = premultiplied_bgra(img)
        ctypes.memmove(bits, data, len(data))
        old = gdi32.SelectObject(mem, hbmp)
        blend = BLENDFUNCTION(0, 0, 255, 1)
        user32.UpdateLayeredWindow(self.hwnd, screen, ctypes.byref(wintypes.POINT(x, y)), ctypes.byref(wintypes.SIZE(w, h)),
                                   mem, ctypes.byref(wintypes.POINT(0, 0)), 0, ctypes.byref(blend), 2)
        gdi32.SelectObject(mem, old)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(None, screen)
        self.img_id, self.size, self.pos = id(img), (w, h), (x, y)
        if not self.visible:
            self.win.deiconify()
            self.visible = True

    def move(self, x, y):
        if (x, y) != self.pos:
            self.pos = (x, y)
            user32.SetWindowPos(self.hwnd, 0, x, y, 0, 0, 0x0001 | 0x0004 | 0x0010)

    def hide(self):
        if self.visible:
            self.win.withdraw()
            self.visible = False
            self.img_id = None

    def destroy(self):
        try:
            self.win.destroy()
        except Exception:
            pass
