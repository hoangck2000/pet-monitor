"""Tính năng 15: đồng bộ với mèo trong Claude.

Khi bạn bấm vào cửa sổ Claude (cửa sổ phía trước có tiêu đề chứa "claude_title", mặc định "Claude"),
mèo desktop chạy tới mép cửa sổ đó và nhảy vào: cửa sổ mèo ẩn đi, app tăng "entered_claude" trong
desktop-events.json, mod cho mèo hiện trong khung chat 1 phút. Hết 1 phút mèo "nhảy ra", hiện lại cạnh cửa sổ.
Mỗi lúc chỉ một con mèo hiện. Nghỉ 10 phút giữa hai lần. Đổi từ khóa tiêu đề ở menu "Chọn cửa sổ Claude…".
"""
import ctypes
import random
import time
import tkinter as tk
from tkinter import simpledialog

from i18n import tr

KEY = "claude_sync"
LABEL = "Nhảy vào cửa sổ Claude"
DEFAULT = True
SCOPE = "main"  # main: chỉ con chính (nối Claude); each: mọi con

user32 = ctypes.windll.user32
INSIDE = 60          # giây ở trong Claude
COOLDOWN = 600       # giây giữa hai lần

now = time.monotonic  # tách ra để kiểm tra giả lập


def title_of(h):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, buf, 256)
    return buf.value


def claude_foreground(cat):
    """hwnd cửa sổ Claude nếu nó đang ở phía trước."""
    h = user32.GetForegroundWindow()
    word = (cat.opt("claude_title") or "Claude").lower()
    if h and h != cat.hwnd and word in title_of(h).lower() and user32.IsWindowVisible(h) and not user32.IsIconic(h):
        return h
    return None


def setup(cat):
    cat.cs = {"was_fg": True, "stage": None, "hwnd": None, "target": None, "back_at": 0.0, "cool": 0.0}
    try:
        idx = cat.menu.index("Cài đặt") + 1
    except tk.TclError:
        idx = 0
    cat.menu.insert_command(idx, label="Chọn cửa sổ Claude…", command=lambda: ask_title(cat))


def ask_title(cat):
    word = simpledialog.askstring(tr("Cửa sổ Claude"), tr("Từ khóa trong tiêu đề cửa sổ Claude:"), parent=cat.root,
                                  initialvalue=cat.opt("claude_title") or "Claude")
    if word and word.strip():
        cat.settings.set("claude_title", word.strip())


def hide(cat, hidden):
    wins = [cat.root] + [b.win for b in getattr(cat, "babies", [])]
    if hidden:
        cat.bubble_win.hide()
    for w in wins:
        try:
            w.withdraw() if hidden else w.deiconify()
        except tk.TclError:
            pass
    cat.hidden_in_claude = hidden


def off(cat):
    if getattr(cat, "cs", None) and cat.cs["stage"] == "inside":
        come_back(cat)
    if getattr(cat, "cs", None):
        cat.cs["stage"] = None


def come_back(cat):
    from core import window_rect
    cs = cat.cs
    hide(cat, False)
    cs["stage"] = None
    left, top, right, bottom = cat.area
    rect = window_rect(cs["hwnd"]) if cs["hwnd"] and user32.IsWindow(cs["hwnd"]) else cs.get("rect")
    if rect:  # hiện lại cạnh cửa sổ Claude (cửa sổ đã đóng thì cạnh chỗ cũ)
        wl, wt, wr, wb = rect
        x = wl - 30 * cat.s if wl - 60 > left else wr + 30 * cat.s
        cat.fx = float(min(max(x, left + 40 * cat.s), right - 40 * cat.s))
    cat.place, cat.fy, cat.vy, cat.spin = "floor", float(bottom), 0.0, None
    cat.prev = (cat.fx, cat.fy)
    cat.start_act("hop", 8)
    cat.say(random.choice(["Về rồi nè! Trong đó vui ghê", "Nhảy ra nè~", "Chơi trong Claude xong rồi!"]), 40, kind="happy")


def update(cat):
    cs, t = cat.cs, now()
    if cs["stage"] == "inside":
        if t >= cs["back_at"]:
            come_back(cat)
        return
    h = claude_foreground(cat)
    became = h is not None and not cs["was_fg"]
    cs["was_fg"] = h is not None
    if cs["stage"] is None:
        if became and t >= cs["cool"] and cat.place == "floor" and cat.mood == "idle" and cat.drag_off is None:
            from core import window_rect
            wl, wt, wr, wb = window_rect(h)
            left, top, right, bottom = cat.area
            # mép cửa sổ gần mèo hơn, phía trong cửa sổ một chút (mèo sẽ nhảy vào)
            edge = wl + 40 * cat.s if abs(cat.fx - wl) < abs(cat.fx - wr) else wr - 40 * cat.s
            cs.update(stage="run", hwnd=h, rect=(wl, wt, wr, wb), target=min(max(edge, left + 40 * cat.s), right - 40 * cat.s), cool=t + COOLDOWN)
            cs["run_until"] = t + 8
            cat.say("Ơ, Claude kìa! Cho vào chơi với~", 30, kind="happy")
        return
    if cs["stage"] == "run":
        if cat.place != "floor" or t >= cs["run_until"]:  # bị bế lên / không tới được: thôi
            cs["stage"] = None
            return
        dx = cs["target"] - cat.fx
        if abs(dx) > 12 * cat.s:
            cat.dir = 1 if dx > 0 else -1
            cat.act, cat.until = "run", cat.t + 5
            return
        # tới nơi: nhảy vào
        cat.start_act("jump", 6)
        cat.emit("star", 6, ("#ffd166", "#b69cf0", "#6bcbff"), spread=14, vy=-2.0, life=14)
        cs["stage"] = "inside"
        cs["back_at"] = t + INSIDE
        cat.bump_event("entered_claude")
        cat.stat("claude_visits")
        cat.root.after(400, lambda: hide(cat, True) if cs["stage"] == "inside" else None)
