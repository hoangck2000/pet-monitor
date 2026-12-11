"""Pet Monitor - lõi: Windows API, mặt bám, vật lý, hành vi, chuột (chung cho mọi loài)."""
import ctypes
import json
import math
import os
import random
import sys
import time
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

from store import HOME_DIR, log, read_json, write_json  # noqa: F401
import species

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# --- DPI: toạ độ khớp điểm ảnh thật ---
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass

TICK_MS = 100  # một nhịp logic
SUB = 3  # số khung vẽ mỗi nhịp logic (~30 khung/giây)
FRAME_MS = TICK_MS // SUB
GRAVITY = 1.6


# Động tác khi rảnh: (tên, xác suất, số tick ít nhất, nhiều nhất)
# Ném mèo
THROW_MAX = 60        # tốc độ tối đa (px mỗi nhịp, nhân tỉ lệ DPI)
THROW_MIN = 8         # nhanh hơn mức này mới tính là ném
BOUNCE = 0.5          # hệ số nảy khi đập tường / trần
SPIN_ORDER = ("floor", "wallR", "ceil", "wallL")  # các khung xoay khi bay

# Mặt bám và hướng "tiến" (dir = +1) trên màn hình: đi vòng ngược chiều kim đồng hồ
FORWARD = {"floor": (1, 0), "wallR": (0, -1), "ceil": (-1, 0), "wallL": (0, 1), "winL": (0, -1), "winR": (0, 1)}
CLIMB = ("wallR", "ceil", "wallL", "winL", "winR")
# Mép cửa sổ nhìn từ ngoài: mép trái giống tường phải (chân áp sang phải), mép phải giống tường trái
ORIENT = {"wallR": "wallR", "ceil": "ceil", "wallL": "wallL", "winL": "wallR", "winR": "wallL"}


def dpi_scale(root: tk.Tk) -> float:
    try:
        return max(1.0, root.winfo_fpixels("1i") / 96.0)
    except Exception:
        return 1.0


def work_area():
    r = wintypes.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
    return r.left, r.top, r.right, r.bottom


_monitors = {"at": 0.0, "list": []}
MonitorEnumProc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT),
                                     wintypes.LPARAM)


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD)]


def monitors():
    """Vùng làm việc (trừ taskbar) của mọi màn hình; đọc lại mỗi 3 giây (cắm / rút màn hình)."""
    now = time.monotonic()
    if now - _monitors["at"] < 3 and _monitors["list"]:
        return _monitors["list"]
    out = []

    def cb(hmon, _hdc, _rect, _lp):
        info = _MONITORINFO()
        info.cbSize = ctypes.sizeof(_MONITORINFO)
        if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            w = info.rcWork
            out.append((w.left, w.top, w.right, w.bottom))
        return 1
    try:
        user32.EnumDisplayMonitors(None, None, MonitorEnumProc(cb), 0)
    except Exception:
        pass
    _monitors["at"], _monitors["list"] = now, out or [work_area()]
    return _monitors["list"]


def area_at(x, y):
    """Vùng làm việc của màn hình chứa điểm (x, y), hoặc màn hình gần nhất."""
    best, dist = None, None
    for a in monitors():
        dx = max(a[0] - x, 0, x - (a[2] - 1))
        dy = max(a[1] - y, 0, y - (a[3] - 1))
        d = dx * dx + dy * dy
        if dist is None or d < dist:
            best, dist = a, d
    return best or work_area()


def neighbor(area, side):
    """Màn hình nằm sát cạnh trái / phải của area (chung một đoạn theo chiều dọc), hoặc None."""
    for a in monitors():
        if a == area:
            continue
        touch = abs(a[0] - area[2]) <= 2 if side > 0 else abs(a[2] - area[0]) <= 2
        if touch and min(a[3], area[3]) - max(a[1], area[1]) > 100:
            return a
    return None


def window_rect(hwnd):
    r = wintypes.RECT()
    try:  # khung nhìn thấy, không tính viền vô hình của Win10/11
        ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r))
    except Exception:
        user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def window_ok(hwnd):
    """Khung (left, top, right, bottom) của cửa sổ còn bám được, hoặc None (đã đóng, thu nhỏ, phóng to)."""
    if not hwnd or not user32.IsWindow(hwnd) or not user32.IsWindowVisible(hwnd):
        return None
    if user32.IsZoomed(hwnd) or user32.IsIconic(hwnd):
        return None
    left, top, right, bottom = window_rect(hwnd)
    if right - left < 260 or bottom - top < 150 or top < 80:
        return None
    return left, top, right, bottom


def foreground_window(own_hwnd):
    """(hwnd, khung) của cửa sổ đang mở phía trước, hoặc None."""
    hwnd = user32.GetForegroundWindow()
    if not hwnd or hwnd == own_hwnd:
        return None
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    if buf.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        return None
    rect = window_ok(hwnd)
    return (hwnd, rect) if rect else None


def foreground_ledge(own_hwnd):
    """Mép trên của cửa sổ đang mở (left, right, top) để mèo nhảy lên, hoặc None."""
    fw = foreground_window(own_hwnd)
    if not fw:
        return None
    left, top, right, _ = fw[1]
    return left, right, top




class CoreMixin:
    """Di chuyển, leo, nhảy, rơi, kéo thả. Trộn vào DesktopCat."""
    def surface(self):
        return ORIENT.get(self.place, "floor")

    # --- theo loài ---
    def can(self, ability):
        return ability in self.sp.ABILITIES

    def climb_ok(self):
        return self.can("climb") and self.opt("climb_walls")

    def line(self, key):
        return species.line(self, key, "")

    def win_rect(self):
        """Khung cửa sổ mèo đang bám; lần đầu thì lấy cửa sổ phía trước."""
        if self.win is None:
            fw = foreground_window(self.hwnd)
            if fw:
                self.win = fw[0]
        return window_ok(self.win)

    def anchor(self):
        """Điểm chân mèo chạm mặt bám, tính trong cửa sổ."""
        surf = self.surface()
        if surf == "ceil":
            return self.W / 2, 0
        if surf == "wallR":
            return self.W, self.H / 2
        if surf == "wallL":
            return 0, self.H / 2
        return self.W / 2, self.H

    def to_screen(self, cx, cy):
        ax, ay = self.anchor()
        return self.fx - ax + cx, self.fy - ay + cy

    def cell_point(self, col, row):
        """Ô (cột, hàng) của hình mèo chưa xoay -> điểm trên canvas sau khi xoay."""
        x0, y0, _, _ = self.cat_box()
        surf = self.surface()
        if surf == "ceil":
            c, r = 15 - col, 9 - row
        elif surf == "wallR":
            c, r = row, 15 - col
        elif surf == "wallL":
            c, r = 9 - row, col
        else:
            c, r = col, row
        return x0 + (c + 0.5) * self.px, y0 + (r + 0.5) * self.px

    def head_col(self):
        return 12 if self.dir > 0 else 3

    def head_point(self):
        return self.to_screen(*self.cell_point(self.head_col(), 0))

    def feet_point(self, back=True):
        col = (3 if self.dir > 0 else 12) if back else (12 if self.dir > 0 else 3)
        return self.to_screen(*self.cell_point(col, 9))

    def start_act(self, act, length):
        self.act, self.step, self.until = act, 0, self.t + length

    def cursor(self):
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def face_cursor(self, reach=350):
        cx, cy = self.cursor()
        if abs(cx - self.fx) < reach * self.s and abs(cy - self.fy) < 300 * self.s and abs(cx - self.fx) > 12 * self.s:
            self.dir = 1 if cx > self.fx else -1

    def update_hover(self):
        cx, cy = self.cursor()
        x0, y0, x1, y1 = self.cat_box()
        ax, ay = self.anchor()
        lx, ly = cx - (self.fx - ax), cy - (self.fy - ay)
        self.hover = self.hover + 1 if (x0 <= lx <= x1 and y0 <= ly <= y1 and self.drag_off is None) else 0
        if self.hover == 10 and self.t - self.last_purr > 300:
            self.last_purr = self.t
            self.say(self.line("hover"), kind="pet")

    def pick_idle_act(self):
        r = random.random()
        fw = foreground_window(self.hwnd) if self.opt("climb_windows") else None
        if self.place == "floor" and fw and r < (0.32 if self.can("climb") else 0.12):
            self.win = fw[0]
            left, top, right, bottom = fw[1]
            if r < 0.18 or not self.can("climb"):  # nhảy thẳng lên mép trên
                tx = min(max(self.fx + random.randint(-300, 300), left + 40), right - 40)
                self.leap(tx, top)
            else:  # nhảy bám vào mép bên gần nhất rồi leo lên
                side = "winL" if abs(self.fx - left) < abs(self.fx - right) else "winR"
                half = 8 * self.px
                low = min(bottom, self.area[3]) - half
                ty = max(top + half, low - random.randint(0, 120))
                self.leap(left if side == "winL" else right, ty, side)
            return
        if self.place == "ledge" and r < 0.12:
            bottom = self.area[3]
            self.leap(self.fx + self.dir * random.randint(80, 220), bottom)
            return
        r = random.random()
        for act, weight, lo, hi in self.sp.IDLE_ACTS:
            if r < weight:
                self.start_act(act, random.randint(lo, hi))
                if act == "walk" and self.place == "floor" and self.climb_ok() and random.random() < 0.35:
                    left, _, right, _ = self.area  # đi về mép gần nhất rồi leo lên
                    self.want_climb = True
                    self.dir = 1 if right - self.fx < self.fx - left else -1
                    self.until = self.t + 10**6
                return
            r -= weight
        self.start_act("sit", 40)

    def leap(self, tx, ty, to_place=None):
        self.leap_place = to_place
        self.place = "leap"
        self.leap_from = (self.fx, self.fy)
        self.leap_to = (float(tx), float(ty))
        dist = math.hypot(tx - self.fx, ty - self.fy)
        self.leap_len = max(8, int(dist / (40 * self.s)))
        self.step = 0
        self.dir = 1 if tx >= self.fx else -1
        self.act = "walk"
        self.dust(4)

    # ---------- Chuột ----------
    def cat_box(self):
        p = self.px
        ax, ay = self.anchor()
        surf = self.surface()
        if self.spin is not None and self.place == "air":
            tall = SPIN_ORDER[self.spin % 4] in ("wallR", "wallL")
            w, h = (10 * p, 16 * p) if tall else (16 * p, 10 * p)
            x0, y0 = round(ax - w / 2), round(ay - 8 * p - h / 2)
            return x0, y0, x0 + w, y0 + h
        if surf == "ceil":
            x0, y0, w, h = ax - 8 * p, ay, 16 * p, 10 * p
        elif surf == "wallR":
            x0, y0, w, h = ax - 10 * p, ay - 8 * p, 10 * p, 16 * p
        elif surf == "wallL":
            x0, y0, w, h = ax, ay - 8 * p, 10 * p, 16 * p
        else:
            x0, y0, w, h = ax - 8 * p + self.wiggle, ay - 10 * p - self.lift * p, 16 * p, 10 * p
        x0, y0 = round(x0), round(y0)
        return x0, y0, x0 + w, y0 + h

    def on_press(self, ev):
        x0, y0, x1, y1 = self.cat_box()
        if not (x0 <= ev.x <= x1 and y0 <= ev.y <= y1):
            return
        if self.t < self.angry_until:
            self.say(self.line("angry"), 25, kind="oops")
            return
        self.drag_hist = []
        if self.place in CLIMB:
            self.drag_off = (0, -5 * self.px)
        else:
            self.drag_off = (ev.x_root - self.fx, ev.y_root - self.fy)
        self.drag_moved = 0

    def on_drag(self, ev):
        if self.drag_off is None:
            return
        self.place = "drag"
        nx, ny = ev.x_root - self.drag_off[0], ev.y_root - self.drag_off[1]
        self.drag_moved += abs(nx - self.fx) + abs(ny - self.fy)
        self.drag_hist = (self.drag_hist + [(time.perf_counter(), nx, ny)])[-5:]  # 5 vị trí cuối để tính đà
        self.vx = (nx - self.fx) * 0.5
        self.fx, self.fy = nx, ny
        self.move_window()

    def on_release(self, _ev):
        if self.drag_off is None:
            return
        self.drag_off = None
        self.prev = (self.fx, self.fy)
        if self.drag_moved < 6:
            # Bấm (gần như không kéo) = vuốt ve; nếu lỡ nhích khỏi chỗ đứng thì rơi về
            if self.place == "drag":
                self.place, self.vy = "air", 0.0
            self.pet()
        elif not self.throw_from_drag():
            self.place = "air"
            self.vy = 0.0
            self.say(self.line("drop"), 30, kind="oops")

    # ---------- Ném mèo ----------
    def throw_from_drag(self):
        """Thả chuột lúc đang vung: tính vận tốc từ 5 vị trí cuối rồi ném. Trả False nếu không đủ nhanh."""
        h = getattr(self, "drag_hist", [])
        if not self.opt("throw") or len(h) < 2:
            return False
        (t0, x0, y0), (t1, x1, y1) = h[0], h[-1]
        if time.perf_counter() - t1 > 0.12:  # đã đứng yên trước khi thả: không ném
            return False
        dt = max(t1 - t0, 0.008)
        k = TICK_MS / 1000 / dt  # px/giây -> px/nhịp
        vx, vy = (x1 - x0) * k, (y1 - y0) * k
        speed = math.hypot(vx, vy)
        if speed < THROW_MIN * self.s:
            return False
        cap = THROW_MAX * self.s
        if speed > cap:
            vx, vy = vx * cap / speed, vy * cap / speed
        self.throw(vx, vy)
        return True

    def throw(self, vx, vy):
        self.place, self.vx, self.vy = "air", float(vx), float(vy)
        self.thrown, self.spin = True, 0
        self.dir = 1 if vx >= 0 else -1
        self.stat("throws")
        self.throw_times = [t for t in self.throw_times if self.t - t < 600] + [self.t]
        if len(self.throw_times) >= 5:  # 5 lần trong 1 phút: giận 30 giây
            self.angry_until = self.t + 300
            self.throw_times = []
            self.say(self.line("angry_throw"), 50, kind="oops")
        elif random.random() < 0.5:
            self.say("Wheee~!", 18, kind="happy")

    def dizzy(self):
        self.emit("star", 4, ("#ffd166", "#fff3b0"), spread=10, vx=1.6, vy=-1.2, life=12)

    def wall_hit(self, side, impact):
        """Đập tường khi bay: thường thì nảy; đập mạnh có 30% bám luôn vào tường."""
        left, top, right, bottom = self.area
        half = 8 * self.px
        self.dizzy()
        if impact > 30 * self.s and random.random() < 0.3 and self.climb_ok():
            self.thrown, self.spin = False, None
            self.place = side
            self.fx = float(right if side == "wallR" else left)
            self.fy = min(max(self.fy - 5 * self.px, top + half), bottom - half)
            self.dir = 1 if side == "wallR" else -1  # quay đầu lên
            self.vx = self.vy = 0.0
            self.prev = (self.fx, self.fy)
            self.start_act("cling", 25)
            self.say(self.line("grab") or "!", 25, important=True)
            return True
        self.vx = -self.vx * BOUNCE
        return False

    def on_menu(self, ev):
        x0, y0, x1, y1 = self.cat_box()
        if x0 <= ev.x <= x1 and y0 <= ev.y <= y1:
            self.menu.tk_popup(ev.x_root, ev.y_root)

    # ---------- Vòng lặp ----------
    def tick(self):
        try:
            if self.sub == 0:
                self.prev = (self.fx, self.fy)
                self.update()
                self.features_update()
            self.sub = (self.sub + 1) % SUB
            # 1/3, 2/3, 1: trượt dần từ vị trí cũ sang vị trí mới
            self.alpha = 1.0 if self.place == "drag" else (self.sub or SUB) / SUB
            self.place_window()
            self.draw()
            self.features_draw()
        except tk.TclError:
            return
        self.root.after(FRAME_MS, self.tick)

    def view_pos(self):
        """Vị trí đang hiển thị (đã nội suy)."""
        a = self.alpha
        return self.prev[0] + (self.fx - self.prev[0]) * a, self.prev[1] + (self.fy - self.prev[1]) * a

    def place_window(self):
        vx, vy = self.view_pos()
        ax, ay = self.anchor()
        pos = (int(vx - ax), int(vy - ay))
        if pos != self.shown_at:  # chỉ dời cửa sổ khi thật sự đổi chỗ
            self.shown_at = pos
            self.root.geometry(f"+{pos[0]}+{pos[1]}")

    def update(self):
        self.t += 1
        if self.t % 10 == 0:
            self.poll_state()
        self.area = area_at(self.fx, self.fy - 4)  # màn hình đang đứng (nhiều màn hình)
        left, top, right, bottom = self.area
        speed = 3 * self.s * self.sp.SPEED
        self.lift = 0
        self.wiggle = 0
        self.step_particles()
        self.update_hover()
        if self.t >= self.blink_at + 2:
            self.blink_at = self.t + random.randint(25, 70)

        if self.bubble and self.t > self.bubble_until:
            self.bubble = ""

        # Tâm trạng từ Claude ép hành động
        mood = self.mood
        forced = None
        if mood == "sleep":
            forced = "nap"
        elif mood in ("type", "run", "read"):
            forced = "run"
        elif mood in ("happy", "levelup", "oops"):
            forced = "jump"
        elif mood in ("think", "love", "eat", "full"):
            forced = "sit"

        mover = getattr(self.sp, "move", None)
        if mover and self.place != "drag" and mover(self):  # loài tự lo di chuyển (chim bay)
            self.mood_fx()
            self.chatter(mood)
            return
        if self.place == "drag":
            if self.t % 4 == 0:
                self.emit("spark", 1, ("#ffd166", "#ffffff"), at=self.to_screen(self.W / 2, self.H - 4), spread=14, vy=0.6, life=8)
            return
        if self.place == "leap":
            self.step += 1
            k = min(1.0, self.step / self.leap_len)
            (x0, y0), (x1, y1) = self.leap_from, self.leap_to
            arc = math.sin(math.pi * k) * (60 * self.s + abs(y1 - y0) * 0.25)
            self.fx = x0 + (x1 - x0) * k
            self.fy = y0 + (y1 - y0) * k - arc
            if k >= 1.0:
                self.fy = y1
                if self.leap_place:  # bám vào mép bên cửa sổ, quay đầu lên
                    self.place = self.leap_place
                    self.stat("climbs")
                    self.dir = 1 if self.place == "winL" else -1
                    self.prev = (self.fx, self.fy)
                    self.start_act("climb", random.randint(40, 120))
                    return
                self.place = "floor" if abs(y1 - bottom) < 2 else "ledge"
                self.start_act("sit", 20)
                self.move_window()
                self.land()
            self.move_window()
            return
        if self.place == "air":
            self.vy += GRAVITY * self.s
            self.fy += self.vy
            self.fx += self.vx
            self.vx *= 0.99 if self.thrown else 0.95
            if self.thrown:
                self.spin += 1 if self.vx >= 0 else -1
                half, body = 8 * self.px, 10 * self.px
                if self.fx <= left + half and self.vx < 0:
                    self.fx = float(left + half)
                    if self.wall_hit("wallL", abs(self.vx)):
                        return
                elif self.fx >= right - half and self.vx > 0:
                    self.fx = float(right - half)
                    if self.wall_hit("wallR", abs(self.vx)):
                        return
                if self.fy - body <= top and self.vy < 0:  # đập trần
                    self.fy = float(top + body)
                    self.vy = -self.vy * BOUNCE
                    self.dizzy()
            fw = foreground_window(self.hwnd)
            landed = False
            if fw and self.opt("climb_windows") and fw[1][0] < self.fx < fw[1][2] and self.fy - self.vy <= fw[1][1] <= self.fy:
                self.fy, self.place, landed, self.win = float(fw[1][1]), "ledge", True, fw[0]
            elif self.fy >= bottom:
                self.fy, self.place, self.vy, landed = float(bottom), "floor", 0.0, True
            self.fx = min(max(self.fx, left + 40 * self.s), right - 40 * self.s)
            self.move_window()
            if landed:
                self.start_act("sit", 15)
                self.land()
                if self.thrown:
                    self.thrown, self.spin = False, None
                    self.say(self.line("throw"), 30)
            return

        if self.place in CLIMB:
            self.update_climb(forced, speed)
            self.mood_fx()
            self.chatter(mood)
            return

        # Đứng trên mép cửa sổ: theo cửa sổ, rơi khi mất chỗ đứng
        if self.place == "ledge":
            rect = self.win_rect() if self.opt("climb_windows") else None
            if not rect or not (rect[0] + 10 < self.fx < rect[2] - 10):
                self.place, self.vy, self.vx, self.win = "air", 0.0, 0.0, None
                return
            self.fy = float(rect[1])
            lo, hi = rect[0] + 8 * self.px, rect[2] - 8 * self.px
        else:
            self.fy = float(bottom)
            lo, hi = left + 8 * self.px, right - 8 * self.px

        if forced and self.act != forced:
            self.start_act(forced, 10**9)
        elif not forced and (self.t >= self.until or self.until > 10**8):
            self.pick_idle_act()
            if self.place == "leap":
                return

        self.step += 1
        act, st = self.act, self.step
        if act == "walk":
            self.fx += self.dir * speed
            if random.random() < 0.01:
                self.dir *= -1
        elif act == "run":
            self.fx += self.dir * speed * 2.4
        elif act == "zoomies":  # chạy loạn xạ
            self.fx += self.dir * speed * 3.4
            if random.random() < 0.05:
                self.dir *= -1
                self.dust(3)
        elif act == "hop":
            self.lift = [0, 1, 2, 3, 3, 2, 1, 0][st % 8]
            self.fx += self.dir * speed
        elif act == "jump":
            self.lift = [0, 1, 2, 3, 3, 2, 1, 0, 0, 0][st % 10]
            if st % 10 == 8:
                self.dust(2, back=False)
        elif act == "spin" and st % 2 == 0:
            self.dir *= -1
        elif act == "pounce":  # nhổm mông lắc lắc rồi vồ
            if st < 10:
                self.wiggle = (1 if st % 2 else -1) * max(1, self.px // 3)
            elif st < 17:
                self.lift = [1, 2, 3, 3, 2, 1, 0][st - 10]
                self.fx += self.dir * speed * 3
            elif st == 17:
                self.dust(5, back=False)
                self.emit("spark", 3, ("#ffd166", "#ffffff"), at=self.feet_point(False), spread=8, vy=-1.0, life=8)
        elif act in ("sit", "watch", "groom", "yawn"):
            self.face_cursor(500 if act == "watch" else 250)
        moving = act in ("walk", "run", "zoomies")
        if self.place == "floor" and moving and (self.fx <= lo and self.dir < 0 or self.fx >= hi and self.dir > 0):
            # Tới mép màn hình: leo lên (khi đang muốn leo, hoặc đôi khi hứng lên)
            if self.climb_ok() and (self.want_climb or random.random() < 0.3):
                self.start_climb("wallR" if self.dir > 0 else "wallL")
                return
            nb = neighbor(self.area, self.dir)
            if nb is not None and random.random() < 0.5:  # đi sang màn hình bên cạnh
                self.fx = float(nb[0] + 10 * self.px if self.dir > 0 else nb[2] - 10 * self.px)
                self.prev = (self.fx, self.fy)
                self.area = nb
                if abs(nb[3] - self.fy) > 2:  # đáy màn hình kia cao / thấp hơn: rơi hoặc nhảy tới
                    self.place, self.vx, self.vy = "air", 0.0, 0.0
                    if nb[3] < self.fy:
                        self.fy = float(nb[3])
                        self.prev = (self.fx, self.fy)
                        self.place = "floor"
                return
        if self.place == "ledge" and moving and (self.fx <= lo and self.dir < 0 or self.fx >= hi and self.dir > 0):
            if self.can("climb") and random.random() < 0.45:  # leo xuống mép bên cửa sổ
                rect = self.win_rect()
                half = 8 * self.px
                self.place = "winR" if self.dir > 0 else "winL"
                self.fx = float(rect[2] if self.place == "winR" else rect[0])
                self.fy = float(rect[1] + half)
                self.dir = 1 if self.place == "winR" else -1  # hướng xuống
                self.prev = (self.fx, self.fy)
                if self.act != "run":
                    self.start_act("climb", random.randint(40, 120))
                return
        if self.fx <= lo:
            self.fx, self.dir = lo, 1
        elif self.fx >= hi:
            self.fx, self.dir = hi, -1

        habit = getattr(self.sp, "habit", None)
        if habit:  # thói quen riêng của loài
            habit(self)
            if self.place == "floor":
                self.fx = min(max(self.fx, lo), hi)
        self.mood_fx()
        self.chatter(mood)

    def chatter(self, mood):
        # Nói vu vơ
        if mood == "idle" and not self.bubble and self.opt("idle_chat"):
            self.next_chat -= 1
            if self.next_chat <= 0:
                self.say(self.line("climb" if self.place in CLIMB else "idle"))
                self.next_chat = random.randint(600, 1200)

    # ---------- Leo tường, bò trần ----------
    def start_climb(self, wall):
        left, top, right, bottom = self.area
        self.place = wall
        self.stat("climbs")
        self.fx = float(right if wall == "wallR" else left)
        self.fy = float(bottom - 8 * self.px)
        self.prev = (self.fx, self.fy)
        self.want_climb = False
        if self.act != "run":
            self.start_act("climb", random.randint(40, 120))

    def drop(self):
        """Buông tay rơi xuống (thân mèo giữ nguyên chỗ, chỉ đổi tư thế)."""
        left, top, right, bottom = self.area
        surf, p = self.surface(), self.px
        self.win = None
        self.stat("drops")
        if surf == "ceil":
            self.fy += 10 * p
        elif surf == "wallR":
            self.fx, self.fy = self.fx - 6 * p, self.fy + 5 * p
        elif surf == "wallL":
            self.fx, self.fy = self.fx + 6 * p, self.fy + 5 * p
        self.prev = (self.fx, self.fy)
        self.place, self.vy = "air", 0.0
        self.vx = {"wallR": -3.0, "wallL": 3.0}.get(surf, 0.0) * self.s
        self.dir = {"wallR": -1, "wallL": 1}.get(surf, self.dir)
        if random.random() < 0.4:
            self.say(self.line("leap") or "!", 25)

    def update_climb(self, forced, speed):
        left, top, right, bottom = self.area
        half = 8 * self.px
        allowed = (self.opt("climb_windows") if self.place in ("winL", "winR") else self.opt("climb_walls")) and self.can("climb")
        if forced in ("nap", "jump") or not allowed:  # ngủ / nhảy mừng / bị tắt trong cài đặt: xuống đất
            self.drop()
            return
        if forced == "run":
            if self.act != "run":
                self.start_act("run", 10**9)
        elif forced == "sit":
            if self.act != "cling":
                self.start_act("cling", 10**9)
        elif self.t >= self.until or self.until > 10**8:
            r = random.random()
            if r < 0.6:
                self.start_act("climb", random.randint(30, 100))
            elif r < 0.8:
                self.start_act("cling", random.randint(15, 45))
            elif r < 0.9:
                self.dir *= -1
                self.start_act("climb", random.randint(20, 60))
            else:
                self.drop()
                return
        self.step += 1
        v = {"climb": 0.8, "run": 2.0}.get(self.act, 0.0) * speed
        fx_, fy_ = FORWARD[self.place]
        self.fx += fx_ * self.dir * v
        self.fy += fy_ * self.dir * v
        surf, d = self.place, self.dir
        if surf in ("winL", "winR"):
            rect = self.win_rect()
            if not rect:  # cửa sổ đóng / thu nhỏ / phóng to: rơi
                self.drop()
                return
            wl, wt, wr, wb = rect
            low = min(wb, bottom) - half  # đáy chỗ bám được
            self.fx = float(wl if surf == "winL" else wr)
            self.fy = min(max(self.fy, wt + half), low)
            up = d > 0 if surf == "winL" else d < 0
            if up and self.fy <= wt + half:  # lên tới mép trên: trèo lên đứng
                self.place, self.fy = "ledge", float(wt)
                self.fx = float(wl + half if surf == "winL" else wr - half)
                self.dir = 1 if surf == "winL" else -1
            elif not up and self.fy >= low:  # xuống tới đáy
                if wb >= bottom - 2:  # cửa sổ chạm sàn: bước xuống sàn
                    self.place, self.fy = "floor", float(bottom)
                    self.fx = float(wl - half if surf == "winL" else wr + half)
                    self.dir = -1 if surf == "winL" else 1
                else:
                    self.drop()
                    return
            if self.place != surf:
                self.prev = (self.fx, self.fy)
                if self.act != "run":
                    self.start_act("walk", random.randint(20, 50))
            return
        # Bám sát mép, rẽ ở góc
        if surf == "wallR":
            self.fx = float(right)
            if d > 0 and self.fy <= top + half:
                self.place, self.fx, self.fy = "ceil", float(right - half), float(top)
            elif d < 0 and self.fy >= bottom - half:
                self.place, self.fx, self.fy = "floor", float(right - half), float(bottom)
        elif surf == "ceil":
            self.fy = float(top)
            if d > 0 and self.fx <= left + half:
                self.place, self.fx, self.fy = "wallL", float(left), float(top + half)
            elif d < 0 and self.fx >= right - half:
                self.place, self.fx, self.fy = "wallR", float(right), float(top + half)
        elif surf == "wallL":
            self.fx = float(left)
            if d > 0 and self.fy >= bottom - half:
                self.place, self.fx, self.fy = "floor", float(left + half), float(bottom)
            elif d < 0 and self.fy <= top + half:
                self.place, self.fx, self.fy = "ceil", float(left + half), float(top)
        if self.place != surf:
            self.prev = (self.fx, self.fy)  # đổi mặt: không trượt chéo qua góc
            if self.place == "floor" and self.act != "run":
                self.start_act("walk", random.randint(20, 50))

    def move_window(self):
        if self.place == "drag":  # đi theo chuột ngay, không nội suy
            self.prev = (self.fx, self.fy)
            self.alpha = 1.0
            self.place_window()

