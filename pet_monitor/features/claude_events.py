"""Tính năng 3: phản ứng chi tiết với việc Claude làm (mod gửi "event" trong desktop-state.json).

- build_fail: ôm đầu, dấu "!" đỏ lắc.
- tests_pass: nhảy cẫng, tung pháo sao.
- ask: chạy tới cạnh cửa sổ Claude, giơ chân gõ gõ.
- long_task: ngáp, ngồi đợi cùng bạn.
- commit: đội mũ tiệc ăn mừng, hoa giấy.
"""
import ctypes
import math
import random
from ctypes import wintypes

KEY = "claude_events"
LABEL = "Phản ứng với Claude"
DEFAULT = True
SCOPE = "main"  # main: chỉ con chính (nối Claude); each: mọi con

user32 = ctypes.windll.user32
RAINBOW = ["#ff6b8b", "#ffb86b", "#ffd166", "#8bd5a0", "#6bcbff", "#b69cf0"]
LINES = {
    "build_fail": ["Ối, build hỏng rồi!", "Lỗi rồi… {name} ôm đầu luôn", "Đỏ lòm hết rồi kìa!"],
    "tests_pass": ["Test qua hết rồi! 🎉", "Xanh lè! Giỏi quá!", "Pass hết luôn~"],
    "ask": ["Claude đang hỏi bạn kìa!", "Có câu hỏi cho bạn nè!"],
    "long_task": ["Việc này lâu ghê… {name} đợi cùng bạn", "Claude vẫn đang làm, uống nước đi~"],
    "commit": ["Commit rồi! Ăn mừng nào 🎉", "Lưu lại rồi, yên tâm nha!"],
}
KIND = {"build_fail": "oops", "tests_pass": "happy", "ask": "think", "long_task": "sleep", "commit": "levelup"}


def find_claude_window(own):
    """Cửa sổ đang hiện có tiêu đề chứa 'Claude' (ưu tiên cửa sổ phía trước)."""
    fg = user32.GetForegroundWindow()
    found = []

    def title(h):
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, buf, 256)
        return buf.value

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _l):
        if h != own and user32.IsWindowVisible(h) and not user32.IsIconic(h) and "Claude" in title(h):
            found.append(h)
        return True

    if fg and fg != own and "Claude" in title(fg):
        return fg
    user32.EnumWindows(each, 0)
    return found[0] if found else None


def setup(cat):
    cat.claude_event = None     # loại sự kiện chờ xử lý (desktop_cat.pyw đặt khi đọc state)
    cat.ev = {"type": None, "until": 0, "target": None}


def start(cat, typ):
    from core import window_rect
    left, top, right, bottom = cat.area
    cat.say(cat.line(typ) or random.choice(LINES[typ]), 50, kind=KIND[typ])
    ev = cat.ev
    ev.update(type=typ, until=cat.t + {"commit": 300, "ask": 150}.get(typ, 50), target=None)
    cat.stat(f"event_{typ}")
    if typ == "tests_pass":
        cat.emit("star", 14, RAINBOW, spread=30, vx=2.5, vy=-2.4, life=22, gravity=0.1)
    elif typ == "commit":
        cat.emit("spark", 16, RAINBOW, spread=30, vx=2.4, vy=-2.6, life=24, gravity=0.12)
    elif typ == "ask":
        h = find_claude_window(cat.hwnd)
        if h:
            wl, wt, wr, wb = window_rect(h)
            # Đứng ngay ngoài mép cửa sổ Claude, phía gần mèo hơn (trong màn hình)
            side = wl - 30 * cat.s if abs(cat.fx - wl) < abs(cat.fx - wr) else wr + 30 * cat.s
            if not (left + 60 < side < right - 60):
                side = wl + 60 * cat.s if side < left + 60 else wr - 60 * cat.s
            ev["target"] = min(max(side, left + 8 * cat.px), right - 8 * cat.px)


def update(cat):
    if cat.claude_event:
        typ, cat.claude_event = cat.claude_event, None
        if typ in LINES:
            start(cat, typ)
    ev = cat.ev
    if ev["type"] is None:
        return
    if cat.t >= ev["until"]:
        ev["type"] = None
        return
    typ = ev["type"]
    if cat.place != "floor":
        return
    if typ == "build_fail":
        cat.act, cat.until = "sit", cat.t + 5
    elif typ == "tests_pass":
        cat.act, cat.until = "jump", cat.t + 5
    elif typ == "long_task":
        cat.act, cat.until = "yawn", cat.t + 5
    elif typ == "ask" and ev["target"] is not None:
        dx = ev["target"] - cat.fx
        if abs(dx) > 10 * cat.s:  # tự chạy tới (kể cả khi Claude ép mèo ngồi)
            cat.dir = 1 if dx > 0 else -1
            cat.fx += cat.dir * min(abs(dx), 7 * cat.s)
            cat.act, cat.until = "run", cat.t + 5
        else:
            cat.act, cat.until = "groom", cat.t + 5  # giơ chân gõ gõ
            if cat.t % 6 == 0:
                cat.emit("note", 1, ("#b69cf0",), vy=-1.0, life=12)
    elif typ == "commit" and cat.t % 7 == 0:
        cat.emit("spark", 2, RAINBOW, spread=20, vx=1.5, vy=-1.8, life=16)


def draw(cat):
    ev = cat.ev
    if ev["type"] is None or cat.surface() != "floor":
        return
    q = max(2, round(2 * cat.s))
    hx, hy = cat.cell_point(cat.head_col(), 0)
    if ev["type"] == "build_fail":  # "!" đỏ lắc
        cat.pix(["x", "x", "x", ".", "x"], hx + random.choice((-1, 0, 1)) * q, hy - 12 * cat.s, q, "#f07178")
        for side in (-1, 1):  # hai chân ôm đầu
            cat.canvas.create_rectangle(hx + side * 5 * cat.px / 2 - cat.px / 2, hy, hx + side * 5 * cat.px / 2 + cat.px / 2,
                                        hy + 2 * cat.px, fill="#fbefe0", width=0)
    elif ev["type"] == "commit":  # mũ tiệc sọc
        p = cat.px
        tip = (hx, hy - 4 * p)
        cat.canvas.create_polygon(hx - 2 * p, hy, hx + 2 * p, hy, *tip, fill="#b69cf0", outline="#1d1b2b", width=max(1, round(cat.s)))
        for k in (0.33, 0.66):
            y = hy - 4 * p * k
            half = 2 * p * (1 - k)
            cat.canvas.create_line(hx - half, y, hx + half, y, fill="#ffd166", width=max(1, round(1.5 * cat.s)))
        bob = math.sin((cat.t + cat.alpha) / 2) * cat.s
        cat.pix([".x.", "xxx", ".x."], tip[0], tip[1] - q + bob, q, "#ff6b8b")
