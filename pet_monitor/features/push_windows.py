"""Tính năng 10: đẩy cửa sổ (mặc định TẮT, bật ở Cài đặt > "Đẩy cửa sổ").

Thỉnh thoảng, khi đang bám mép trái / phải của một cửa sổ, mèo đẩy nó sang bên: 2 px mỗi nhịp, tối đa 30 px.
An toàn:
- Chỉ cửa sổ thường (không phóng to / thu nhỏ); không đẩy cửa sổ có tiêu đề chứa "Claude" hay trong danh sách
  "push_skip" của settings.json.
- Không đẩy khi bạn đang bấm chuột hoặc vừa gõ / di chuột trong 1,5 giây (đang kéo hay gõ vào nó).
- Cửa sổ chạy quyền admin: Windows tự chặn SetWindowPos, mèo bỏ qua.
"""
import ctypes
import random
from ctypes import wintypes

KEY = "push_windows"
LABEL = "Đẩy cửa sổ"
DEFAULT = False
SCOPE = "each"  # main: chỉ con chính (nối Claude); each: mọi con

user32 = ctypes.windll.user32
STEP = 2
MAX_PUSH = 30
SWP = 0x0001 | 0x0004 | 0x0010  # NOSIZE | NOZORDER | NOACTIVATE
SKIP_DEFAULT = ("Claude",)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def user_busy():
    if user32.GetAsyncKeyState(0x01) & 0x8000 or user32.GetAsyncKeyState(0x02) & 0x8000:
        return True
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    user32.GetLastInputInfo(ctypes.byref(li))
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) < 1500


def title(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, buf, 256)
    return buf.value


def move_by(hwnd, dx):
    """Dời cửa sổ dx px theo chiều ngang. False nếu Windows từ chối (vd. app admin)."""
    r = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return False
    return bool(user32.SetWindowPos(hwnd, 0, r.left + dx, r.top, 0, 0, SWP))


COOLDOWN = 300  # nhịp (30 giây) nghỉ giữa hai lượt đẩy


def setup(cat):
    cat.push = None  # {"hwnd", "dir", "done"}
    cat.push_cool = 0


def can_push(cat, hwnd):
    from core import window_ok
    if not window_ok(hwnd) or user32.IsZoomed(hwnd):
        return False
    skip = list(SKIP_DEFAULT) + list(cat.opt("push_skip") or [])
    t = title(hwnd)
    return not any(word and word.lower() in t.lower() for word in skip)


def off(cat):
    cat.push = None


def update(cat):
    p = cat.push
    if cat.place not in ("winL", "winR") or cat.win is None or cat.mood != "idle":
        cat.push = None
        return
    if p is None:
        if cat.t >= cat.push_cool and random.random() < 0.02 and can_push(cat, cat.win) and not user_busy():
            # trái của cửa sổ -> đẩy sang phải, và ngược lại
            cat.push = {"hwnd": cat.win, "dir": 1 if cat.place == "winL" else -1, "done": 0}
            cat.say(random.choice(["Hự… đẩy nè!", "Dịch qua chút coi~", "Cửa sổ này nằm sai chỗ rồi"]), 25)
            cat.stat("window_pushes")
        return
    if p["hwnd"] != cat.win or user_busy() or not can_push(cat, p["hwnd"]):
        cat.push = None
        return
    cat.act, cat.until = "cling", cat.t + 3
    if not move_by(p["hwnd"], p["dir"] * STEP):
        cat.push = None  # bị Windows chặn
        return
    p["done"] += STEP
    if p["done"] >= MAX_PUSH:
        cat.push = None
        cat.push_cool = cat.t + COOLDOWN
