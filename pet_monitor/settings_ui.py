"""Cửa sổ Cài đặt của Pet Monitor.

Bố cục: thanh bên trái (icon app, tên, 6 mục có icon) + vùng nội dung cuộn được, chia thành các thẻ trắng.
Điều khiển tự vẽ cho hợp tông kem / cam ấm của bong bóng thoại: công tắc gạt, thanh trượt, nút chọn nhiều lựa
chọn, ô chọn thả xuống, bộ tăng giảm. Đổi gì là lưu và áp dụng ngay (không có nút Lưu).
"""
import copy
import math
import os
import tkinter as tk

from PIL import Image, ImageDraw, ImageTk

import bubbles
import i18n
import species
from applog import LOG_DIR, LOG_FILE
from i18n import ui
from store import APP_VERSION, HOME_DIR, MAX_PETS
from tray import pet_icon

VERSION = APP_VERSION.rsplit(".0", 1)[0] if APP_VERSION.endswith(".0") else APP_VERSION
# Bảng màu
BG = "#f7f1e8"        # nền vùng nội dung
SIDE = "#efe4d3"      # thanh bên
CARD = "#ffffff"
BORDER = "#e8dccb"
DIVIDER = "#f3ece1"
INK = "#4a3a2c"
MUTED = "#7f6e5c"  # đủ tương phản trên nền trắng (≈5:1)
ACCENT = "#e07b4f"
ACCENT_DARK = "#c8653b"
ACCENT_SOFT = "#fbe6d8"
HOVER = "#f7ede0"
OFF = "#d8cdbf"
FONT = "Segoe UI"
SEMI = "Segoe UI Semibold"

PAGES = ["general", "pets", "behavior", "fun", "reminders", "claude"]
# Cài đặt chỉnh riêng được cho từng con (Thú cưng > Tùy chỉnh riêng)
PET_OPTIONS = ("climb_walls", "climb_windows", "cursor_chase", "typing", "push_windows", "idle_chat", "effects")


# ---------- icon menu (vẽ PIL, phóng 4 lần rồi thu nhỏ cho mịn) ----------
def nav_icon(key, size):
    big = size * 4
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, r = big / 2, big * 0.36
    if key == "general":  # bánh răng
        col = (122, 104, 86, 255)
        for i in range(8):
            a = i * math.pi / 4
            x, y = c + math.cos(a) * r * 1.02, c + math.sin(a) * r * 1.02
            d.ellipse([x - r * 0.28, y - r * 0.28, x + r * 0.28, y + r * 0.28], fill=col)
        d.ellipse([c - r * 0.92, c - r * 0.92, c + r * 0.92, c + r * 0.92], fill=col)
        d.ellipse([c - r * 0.38, c - r * 0.38, c + r * 0.38, c + r * 0.38], fill=(0, 0, 0, 0))
    elif key == "pets":
        bubbles.paw(d, c, c - r * 0.1, r * 0.95, bubbles.STYLES["dog"], glossy=False)
    elif key == "behavior":
        bubbles.bone(d, c, c, r * 1.05, bubbles.STYLES["dog"], angle=-35)
    elif key == "fun":
        bubbles.yarn(d, c, c, r * 0.95, bubbles.STYLES["cat"])
    elif key == "reminders":  # đồng hồ
        d.ellipse([c - r, c - r, c + r, c + r], fill=(224, 123, 79, 255))
        d.ellipse([c - r * 0.78, c - r * 0.78, c + r * 0.78, c + r * 0.78], fill=(255, 248, 240, 255))
        w = max(2, int(r * 0.14))
        d.line([c, c, c, c - r * 0.55], fill=(74, 58, 44, 255), width=w)
        d.line([c, c, c + r * 0.4, c + r * 0.12], fill=(74, 58, 44, 255), width=w)
        d.ellipse([c - w, c - w, c + w, c + w], fill=(74, 58, 44, 255))
    elif key == "claude":  # ngôi sao 4 cánh
        pts = []
        for i in range(8):
            a = i * math.pi / 4 - math.pi / 2
            rr = r * (1.05 if i % 2 == 0 else 0.34)
            pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
        d.polygon(pts, fill=(232, 160, 60, 255))
        d.ellipse([c + r * 0.45, c - r * 0.95, c + r * 0.85, c - r * 0.55], fill=(240, 196, 90, 255))
    return img.resize((size, size), Image.LANCZOS)


def mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


# ---------- vẽ mịn (khử răng cưa) ----------
_AA = {}  # ảnh đã vẽ của công tắc / thanh trượt, theo (loại, cỡ, trạng thái, màu nền)


def rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))


def aa_image(widget, w, h, bg, paint, S=4):
    """Vẽ ở cỡ gấp S lần trên nền bg rồi thu nhỏ (LANCZOS): cạnh tròn mịn như ảnh, thay cho hình Tk răng cưa."""
    img = Image.new("RGB", (w * S, h * S), rgb(bg))
    paint(ImageDraw.Draw(img), S)
    return ImageTk.PhotoImage(img.resize((w, h), Image.LANCZOS), master=widget)


# ---------- bàn phím ----------
RING = 2  # độ dày viền focus (cam) quanh điều khiển đang chọn bằng Tab
def keyable(w, keys, ring_bg=None):
    """Cho widget nhận focus bằng Tab: viền cam khi đang focus, xử lý phím (dict chuỗi phím -> hàm)."""
    w.configure(takefocus=1, highlightcolor=ACCENT)
    if ring_bg is not None:
        w.configure(highlightthickness=RING, highlightbackground=ring_bg)
    for seq, fn in keys.items():
        w.bind(seq, lambda _e, fn=fn: (fn(), "break")[1])
    return w


# ---------- điều khiển tự vẽ ----------
class Toggle(tk.Canvas):
    """Công tắc gạt: bấm để bật / tắt, có hiệu ứng trượt."""

    def __init__(self, parent, k, value, command):
        self.W, self.H = round(42 * k), round(24 * k)
        super().__init__(parent, width=self.W, height=self.H, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        self.value, self.command, self.pos = bool(value), command, 1.0 if value else 0.0
        self.bind("<Button-1>", self.flip)
        keyable(self, {"<space>": self.flip, "<Return>": self.flip}, parent["bg"])
        self.configure(width=self.W + 2 * RING, height=self.H + 2 * RING)  # chừa chỗ cho viền focus
        self.draw()

    def flip(self, _e=None):
        self.value = not self.value
        self.animate()
        self.command(self.value)

    def animate(self):
        target = 1.0 if self.value else 0.0
        self.pos += (target - self.pos) * 0.5
        if abs(target - self.pos) < 0.03:
            self.pos = target
        self.draw()
        if self.pos != target:
            self.after(16, self.animate)

    def draw(self):
        step = round(self.pos * 20)  # 21 khung trượt, mỗi khung vẽ một lần rồi dùng lại
        key = ("toggle", self.W, self.H, step, self["bg"])
        if key not in _AA:
            W, H, p = self.W, self.H, step / 20
            col = rgb(mix(OFF, ACCENT, p))

            def paint(d, S):
                d.rounded_rectangle([0, 0, W * S - 1, H * S - 1], H * S / 2, fill=col)
                m = H * 0.14 * S
                x = m + (W - H) * p * S
                knob = H * S - 2 * m
                d.ellipse([x + 0.6 * S, m + 1.2 * S, x + knob + 0.6 * S, m + knob + 1.2 * S],
                          fill=rgb(mix(mix(OFF, ACCENT, p), "#000000", 0.22)))
                d.ellipse([x, m, x + knob, m + knob], fill=(255, 255, 255))
            _AA[key] = aa_image(self, W, H, self["bg"], paint)
        self.delete("all")
        self.create_image(RING, RING, image=_AA[key], anchor="nw")


class Slider(tk.Canvas):
    """Thanh trượt: kéo gọi on_move(giá trị), thả gọi on_release(giá trị). Bước 5%."""

    def __init__(self, parent, k, lo, hi, value, on_move, on_release, width=220):
        self.W, self.H, self.k = round(width * k), round(26 * k), k
        super().__init__(parent, width=self.W, height=self.H, bg=parent["bg"], highlightthickness=0, cursor="hand2")
        self.lo, self.hi, self.value = lo, hi, value
        self.on_move, self.on_release = on_move, on_release
        self.bind("<Button-1>", self.drag)
        self.bind("<B1-Motion>", self.drag)
        self.bind("<ButtonRelease-1>", lambda _e: self.on_release(self.value))
        keyable(self, {"<Left>": lambda: self.nudge(-1), "<Right>": lambda: self.nudge(1),
                       "<Down>": lambda: self.nudge(-1), "<Up>": lambda: self.nudge(1)}, parent["bg"])
        self.configure(width=self.W + 2 * RING, height=self.H + 2 * RING)
        self.draw()

    def nudge(self, sign):
        v = round(min(self.hi, max(self.lo, self.value + sign * 0.05)), 2)
        if abs(v - self.value) > 1e-6:
            self.value = v
            self.draw()
            self.on_move(v)
            self.on_release(v)

    def drag(self, e):
        pad = 10 * self.k
        f = min(1.0, max(0.0, (e.x - RING - pad) / (self.W - 2 * pad)))
        v = round((self.lo + f * (self.hi - self.lo)) / 0.05) * 0.05
        if abs(v - self.value) > 1e-6:
            self.value = round(v, 2)
            self.draw()
            self.on_move(self.value)

    def draw(self):
        key = ("slider", self.W, self.H, round(self.value, 2), self.lo, self.hi, self["bg"])
        if key not in _AA:
            k, W, H = self.k, self.W, self.H
            pad = 10 * k
            xv = pad + (self.value - self.lo) / (self.hi - self.lo) * (W - 2 * pad)

            def paint(d, S):
                y, t = H / 2 * S, 3 * k * S  # tâm, nửa bề dày rãnh
                d.rounded_rectangle([pad * S - t, y - t, (W - pad) * S + t, y + t], t, fill=rgb(BORDER))
                d.rounded_rectangle([pad * S - t, y - t, xv * S + t, y + t], t, fill=rgb(ACCENT))
                r, x = 8 * k * S, xv * S
                d.ellipse([x - r, y - r + 1.2 * S, x + r, y + r + 1.2 * S], fill=rgb("#e2d3c0"))
                d.ellipse([x - r, y - r, x + r, y + r], fill=rgb(ACCENT))
                rin = r - 2 * k * S
                d.ellipse([x - rin, y - rin, x + rin, y + rin], fill=(255, 255, 255))
            _AA[key] = aa_image(self, W, H, self["bg"], paint)
        self.delete("all")
        self.create_image(RING, RING, image=_AA[key], anchor="nw")


class Segmented(tk.Frame):
    """Nhóm nút chọn một: [Tiếng Việt | English]."""

    def __init__(self, parent, options, value, command):
        super().__init__(parent, bg=BORDER, padx=1, pady=1)
        self.items, self.value, self.command = {}, value, command
        for n, (val, label) in enumerate(options):
            lb = tk.Label(self, text=label, font=(FONT, 9), padx=12, pady=4, cursor="hand2")
            lb.pack(side="left", padx=(0, 1) if n < len(options) - 1 else 0)
            lb.bind("<Button-1>", lambda _e, v=val: self.pick(v))
            self.items[val] = lb
        keyable(self, {"<Left>": lambda: self.step(-1), "<Right>": lambda: self.step(1)}, parent["bg"])
        self.paint()

    def step(self, d):
        keys = list(self.items)
        i = keys.index(self.value) if self.value in keys else 0
        self.pick(keys[max(0, min(len(keys) - 1, i + d))])

    def pick(self, v):
        if v == self.value:
            return
        self.value = v
        self.paint()
        self.command(v)

    def paint(self):
        for v, lb in self.items.items():
            on = v == self.value
            lb.configure(bg=ACCENT if on else CARD, fg="#ffffff" if on else INK, font=(SEMI if on else FONT, 9))


class Dropdown(tk.Label):
    """Ô chọn thả xuống dạng nhãn; bấm hiện menu."""

    def __init__(self, parent, options, value, command, width=14):
        self.options, self.command = options, command  # options: [(giá trị, nhãn)]
        super().__init__(parent, bg=CARD, fg=INK, font=(FONT, 9), anchor="w", padx=8, pady=3, width=width,
                         cursor="hand2", highlightthickness=1, highlightbackground=BORDER)
        self.set(value)
        self.bind("<Button-1>", self.open)
        keyable(self, {"<space>": self.open, "<Return>": self.open, "<Down>": self.open})
        self.bind("<Enter>", lambda _e: self.configure(highlightbackground=ACCENT))
        self.bind("<Leave>", lambda _e: self.configure(highlightbackground=BORDER))

    def set(self, value):
        self.value = value
        label = next((lb for v, lb in self.options if v == value), str(value))
        self.configure(text=f"{label}   ▾")

    def open(self, _e=None):
        m = tk.Menu(self, tearoff=0, font=(FONT, 9), bg=CARD, fg=INK, activebackground=ACCENT_SOFT,
                    activeforeground=INK, bd=0)
        for v, lb in self.options:
            m.add_command(label=("✓  " if v == self.value else "     ") + lb, command=lambda v=v: self.choose(v))
        m.tk_popup(self.winfo_rootx(), self.winfo_rooty() + self.winfo_height())

    def choose(self, v):
        if v != self.value:
            self.set(v)
            self.command(v)


class Stepper(tk.Frame):
    """[ − ] 2 [ + ]"""

    def __init__(self, parent, lo, hi, value, command):
        super().__init__(parent, bg=BORDER, padx=1, pady=1)
        self.lo, self.hi, self.value, self.command = lo, hi, int(value), command
        self.minus = self.button("−", -1)
        self.label = tk.Label(self, text=str(self.value), bg=CARD, fg=INK, font=(SEMI, 9), width=3, pady=3)
        self.label.pack(side="left", padx=1)
        self.plus = self.button("+", 1)
        keyable(self, {"<Left>": lambda: self.change(-1), "<Down>": lambda: self.change(-1), "<minus>": lambda: self.change(-1),
                       "<Right>": lambda: self.change(1), "<Up>": lambda: self.change(1), "<plus>": lambda: self.change(1)},
                parent["bg"])
        self.paint()

    def button(self, text, step):
        b = tk.Label(self, text=text, bg=CARD, fg=INK, font=(SEMI, 10), width=2, cursor="hand2")
        b.pack(side="left")
        b.bind("<Button-1>", lambda _e: self.change(step))
        return b

    def change(self, step):
        v = min(self.hi, max(self.lo, self.value + step))
        if v != self.value:
            self.value = v
            self.paint()
            self.command(v)

    def paint(self):
        self.label.configure(text=str(self.value))
        self.minus.configure(fg=MUTED if self.value <= self.lo else INK)
        self.plus.configure(fg=MUTED if self.value >= self.hi else INK)


class NumberBox(tk.Frame):
    """[ − ] [ 50 ] phút [ + ]: gõ số tùy ý (Enter hoặc bấm ra ngoài để lưu), hoặc bấm −/+ (bước step)."""

    def __init__(self, parent, lo, hi, value, command, step=5, unit=""):
        super().__init__(parent, bg=parent["bg"])
        self.lo, self.hi, self.step, self.command = lo, hi, step, command
        self.value = int(value)
        box = tk.Frame(self, bg=BORDER, padx=1, pady=1)
        box.pack(side="left")
        self.minus = self.button(box, "−", -1)
        self.var = tk.StringVar(master=self, value=str(self.value))
        vcmd = (self.register(lambda t: t == "" or (t.isdigit() and len(t) <= 4)), "%P")
        self.entry = tk.Entry(box, textvariable=self.var, width=5, justify="center", font=(SEMI, 10), relief="flat",
                              bg=CARD, fg=INK, insertbackground=INK, validate="key", validatecommand=vcmd)
        self.entry.pack(side="left", padx=1, ipady=3)
        self.plus = self.button(box, "+", 1)
        if unit:
            tk.Label(self, text=unit, bg=parent["bg"], fg=MUTED, font=(FONT, 9)).pack(side="left", padx=(6, 0))
        self.entry.bind("<Return>", self.commit)
        self.entry.bind("<FocusOut>", self.commit)
        self.entry.bind("<Up>", lambda _e: self.bump(1))
        self.entry.bind("<Down>", lambda _e: self.bump(-1))

    def button(self, box, text, sign):
        b = tk.Label(box, text=text, bg=CARD, fg=INK, font=(SEMI, 10), width=2, cursor="hand2")
        b.pack(side="left")
        b.bind("<Button-1>", lambda _e: self.bump(sign))
        return b

    def bump(self, sign):
        self.commit(None, quiet=True)
        v = self.value + sign * self.step
        v = (v // self.step) * self.step if sign > 0 else -((-v) // self.step) * self.step  # về bội số của bước
        self.apply(v)

    def commit(self, _e=None, quiet=False):
        t = self.var.get().strip()
        if not t.isdigit():
            self.var.set(str(self.value))
            return
        if not quiet or int(t) != self.value:
            self.apply(int(t))

    def apply(self, v):
        v = min(self.hi, max(self.lo, int(v)))
        self.var.set(str(v))
        if v != self.value:
            self.value = v
            self.command(v)


class Button(tk.Label):
    """Nút phẳng: kind = primary (cam), ghost (viền), danger (chữ đỏ)."""

    def __init__(self, parent, text, command, kind="ghost", image=None):
        self.kind, self.command, self.enabled = kind, command, True
        super().__init__(parent, text=text, compound="left", font=(SEMI, 9), padx=14, pady=5,
                         cursor="hand2", highlightthickness=1)
        if image is not None:
            self.configure(image=image)
        self.bind("<Button-1>", lambda _e: self.enabled and self.command())
        keyable(self, {"<space>": lambda: self.enabled and self.command(), "<Return>": lambda: self.enabled and self.command()})
        self.bind("<Enter>", lambda _e: self.paint(True))
        self.bind("<Leave>", lambda _e: self.paint(False))
        self.paint(False)

    def disable(self):
        self.enabled = False
        self.configure(cursor="arrow")
        self.paint(False)

    def paint(self, hover):
        if not self.enabled:
            self.configure(bg=DIVIDER, fg=MUTED, highlightbackground=BORDER, takefocus=0)
        elif self.kind == "primary":
            col = ACCENT_DARK if hover else ACCENT
            self.configure(bg=col, fg="#ffffff", highlightbackground=col)
        elif self.kind == "danger":
            self.configure(bg="#fdecea" if hover else CARD, fg="#c0453a", highlightbackground="#f1c9c4")
        else:
            self.configure(bg=HOVER if hover else CARD, fg=INK, highlightbackground=ACCENT if hover else BORDER)


# ---------- hộp thoại chào mừng (lần mở đầu tiên) ----------
def ask_autostart(stage, answer):
    """Hỏi có tự mở Pet Monitor cùng Windows không. Đóng hộp thoại = Không."""
    import dialogs
    return dialogs.show(stage.root, "Pet Monitor", ui("welcome"), ui("welcome_ask"), ui("welcome_hint"),
                        [(ui("welcome_no"), False, "ghost"), (ui("welcome_yes"), True, "primary")],
                        on_done=lambda value, _text: answer(bool(value)))


# ---------- cửa sổ ----------
class SettingsWindow:
    def __init__(self, stage):
        self.stage, self.settings = stage, stage.settings
        self.k = max(1.0, stage.s)
        self.page = "general"
        self.images = []
        self.win = tk.Toplevel(stage.root)
        self.win.title(ui("title"))
        self.win.configure(bg=BG)
        W, H = round(800 * self.k), round(600 * self.k)
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        self.win.geometry(f"{W}x{H}+{(sw - W) // 2}+{max(0, (sh - H) // 2 - 30)}")
        self.win.minsize(round(700 * self.k), round(480 * self.k))
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.win.bind("<MouseWheel>", self.wheel)
        self.win.bind("<FocusIn>", self.ensure_visible, add="+")
        self.win.bind("<Escape>", lambda _e: self.close())
        self.set_icon()
        self.win.attributes("-topmost", True)
        self.win.after(400, lambda: self.alive() and self.win.attributes("-topmost", False))
        self.body = None
        self.build()

    def set_icon(self):
        self.icon_imgs = [ImageTk.PhotoImage(pet_icon(n), master=self.win) for n in (16, 32, 64)]
        self.win.iconphoto(False, *self.icon_imgs)

    def S(self, x):
        return round(x * self.k)

    def img(self, pil):
        im = ImageTk.PhotoImage(pil, master=self.win)
        self.images.append(im)
        return im

    # ---------- vòng đời ----------
    def alive(self):
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    def focus(self):
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()

    def close(self):
        self.stage.settings_win = None
        self.win.destroy()

    def refresh(self, rebuild=True):
        if self.alive():
            self.win.title(ui("title"))
            self.build()

    # ---------- khung chính ----------
    def build(self):
        if self.body is not None:
            self.body.destroy()
        self.images = []
        self.body = tk.Frame(self.win, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.build_sidebar()
        right = tk.Frame(self.body, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        self.head = tk.Frame(right, bg=BG, padx=self.S(26), pady=self.S(18))
        self.head.pack(fill="x")
        foot = tk.Frame(right, bg=BG, padx=self.S(26), pady=self.S(14))
        foot.pack(side="bottom", fill="x")
        tk.Frame(right, bg=BORDER, height=1).pack(side="bottom", fill="x")
        wrap = tk.Frame(right, bg=BG)
        wrap.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=BG, padx=self.S(26))
        cid = self.canvas.create_window(0, 0, window=self.content, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(cid, width=e.width))
        self.content.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.status = tk.Label(foot, text="", bg=BG, fg="#5f8a5a", font=(SEMI, 9))
        self.status.pack(side="left")
        Button(foot, ui("close"), self.close, "primary").pack(side="right")
        self.reset_btn = Button(foot, ui("reset"), self.reset_page)
        self.reset_btn.pack(side="right", padx=(0, self.S(8)))
        self.show_page(self.page)

    def build_sidebar(self):
        side = tk.Frame(self.body, bg=SIDE, width=self.S(214))
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        top = tk.Frame(side, bg=SIDE, padx=self.S(18), pady=self.S(20))
        top.pack(fill="x")
        tk.Label(top, image=self.img(pet_icon(self.S(44))), bg=SIDE).pack(side="left")
        names = tk.Frame(top, bg=SIDE, padx=self.S(10))
        names.pack(side="left")
        tk.Label(names, text="Pet Monitor", bg=SIDE, fg=INK, font=(SEMI, 13)).pack(anchor="w")
        tk.Label(names, text=ui("settings_word"), bg=SIDE, fg=MUTED, font=(FONT, 9)).pack(anchor="w")
        self.nav = {}
        for key in PAGES:
            item = tk.Frame(side, bg=SIDE, cursor="hand2")
            item.pack(fill="x", padx=self.S(10), pady=1)
            bar = tk.Frame(item, bg=SIDE, width=self.S(3))
            bar.pack(side="left", fill="y")
            ic = tk.Label(item, image=self.img(nav_icon(key, self.S(20))), bg=SIDE, padx=self.S(10), pady=self.S(8))
            ic.pack(side="left")
            tx = tk.Label(item, text=ui(key), bg=SIDE, fg=INK, font=(FONT, 10), anchor="w")
            tx.pack(side="left", fill="x", expand=True)
            for w in (item, ic, tx):
                w.bind("<Button-1>", lambda _e, k=key: self.show_page(k))
                w.bind("<Enter>", lambda _e, k=key: self.hover_nav(k, True))
                w.bind("<Leave>", lambda _e, k=key: self.hover_nav(k, False))
            keyable(item, {"<Return>": lambda k=key: self.show_page(k), "<space>": lambda k=key: self.show_page(k),
                           "<Down>": lambda k=key: self.nav_move(k, 1), "<Up>": lambda k=key: self.nav_move(k, -1)}, SIDE)
            self.nav[key] = (item, bar, ic, tx)
        bottom = tk.Frame(side, bg=SIDE, padx=self.S(18), pady=self.S(16))
        bottom.pack(side="bottom", fill="x")
        link = tk.Label(bottom, text=ui("data_folder"), bg=SIDE, fg=ACCENT_DARK, font=(FONT, 9, "underline"),
                        cursor="hand2")
        link.pack(anchor="w")
        link.bind("<Button-1>", lambda _e: os.startfile(str(HOME_DIR)))
        keyable(link, {"<Return>": lambda: os.startfile(str(HOME_DIR))}, SIDE)
        logl = tk.Label(bottom, text=ui("error_log"), bg=SIDE, fg=ACCENT_DARK, font=(FONT, 9, "underline"), cursor="hand2")
        logl.pack(anchor="w", pady=(2, 0))
        logl.bind("<Button-1>", lambda _e: os.startfile(str(LOG_FILE if LOG_FILE.exists() else LOG_DIR)))
        keyable(logl, {"<Return>": lambda: os.startfile(str(LOG_FILE if LOG_FILE.exists() else LOG_DIR))}, SIDE)
        tk.Label(bottom, text=f"{ui('version')} {VERSION}", bg=SIDE, fg=MUTED, font=(FONT, 9)).pack(anchor="w", pady=(4, 0))

    def paint_nav(self):
        for key, (item, bar, ic, tx) in self.nav.items():
            on = key == self.page
            bg = CARD if on else SIDE
            for w in (item, ic, tx):
                w.configure(bg=bg)
            item.configure(highlightbackground=bg)
            bar.configure(bg=ACCENT if on else bg)
            tx.configure(font=(SEMI if on else FONT, 10), fg=INK if on else "#6f5f50")

    def hover_nav(self, key, inside):
        if key == self.page:
            return
        bg = HOVER if inside else SIDE
        for w in self.nav[key]:
            w.configure(bg=bg)

    def nav_move(self, key, d):
        i = max(0, min(len(PAGES) - 1, PAGES.index(key) + d))
        self.nav[PAGES[i]][0].focus_set()

    def ensure_visible(self, e):
        """Tab tới một ô nằm ngoài vùng nhìn thấy: cuộn tới ô đó."""
        w = e.widget
        try:
            if not isinstance(w, tk.Misc) or not str(w).startswith(str(self.content) + "."):
                return
            y = w.winfo_rooty() - self.content.winfo_rooty()
            h, ch, total = w.winfo_height(), self.canvas.winfo_height(), max(1, self.content.winfo_height())
            top = self.canvas.canvasy(0)
            pad = self.S(24)
            if y < top:
                self.canvas.yview_moveto(max(0, y - pad) / total)
            elif y + h > top + ch:
                self.canvas.yview_moveto((y + h - ch + pad) / total)
        except (tk.TclError, AttributeError):
            pass

    def nav_text(self, key):
        return self.nav[key][3].cget("text")

    def show_page(self, key):
        self.page = key
        self.paint_nav()
        for w in self.head.winfo_children():
            w.destroy()
        tk.Label(self.head, text=ui(key), bg=BG, fg=INK, font=(SEMI, 17)).pack(anchor="w")
        tk.Label(self.head, text=ui("sub_" + key), bg=BG, fg=MUTED, font=(FONT, 9)).pack(anchor="w")
        for w in self.content.winfo_children():
            w.destroy()
        getattr(self, "page_" + key)()
        tk.Frame(self.content, bg=BG, height=self.S(10)).pack()
        self.canvas.yview_moveto(0)
        if key == "pets":
            self.reset_btn.pack_forget()
        else:
            self.reset_btn.pack(side="right", padx=(0, self.S(8)))

    def wheel(self, e):
        box = self.canvas.bbox("all")
        if box and box[3] > self.canvas.winfo_height():
            self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")

    # ---------- khối dựng ----------
    def saved(self):
        self.status.configure(text="✓  " + ui("saved"))
        self.win.after(1600, lambda: self.alive() and self.status.configure(text=""))

    def set(self, key, value):
        self.settings.set(key, value)
        self.saved()

    def card(self, title=None):
        if title:
            tk.Label(self.content, text=title.upper(), bg=BG, fg=MUTED, font=(SEMI, 9)).pack(
                anchor="w", pady=(self.S(10), self.S(5)))
        c = tk.Frame(self.content, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        c.pack(fill="x", pady=(0, self.S(6)))
        c.rows = 0
        return c

    def row(self, card, key):
        """Một dòng trong thẻ: tên (+ dòng giải thích) bên trái, chỗ đặt điều khiển bên phải."""
        if card.rows:
            tk.Frame(card, bg=DIVIDER, height=1).pack(fill="x", padx=self.S(16))
        card.rows += 1
        r = tk.Frame(card, bg=CARD, padx=self.S(16), pady=self.S(11))
        r.pack(fill="x")
        right = tk.Frame(r, bg=CARD)
        right.pack(side="right")
        left = tk.Frame(r, bg=CARD)
        left.pack(side="left", fill="x", expand=True)
        name = key.split(".")[-1]
        tk.Label(left, text=ui(name), bg=CARD, fg=INK, font=(FONT, 10), anchor="w").pack(anchor="w")
        h = ui("h_" + name)
        if h != "h_" + name:
            tk.Label(left, text=h, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="w", justify="left",
                     wraplength=self.S(320)).pack(anchor="w")
        return right

    def toggle(self, card, key):
        Toggle(self.row(card, key), self.k, self.settings.get(key), lambda v: self.set(key, v)).pack()

    def segmented(self, card, key, options, cast=lambda v: v):
        Segmented(self.row(card, key), options, self.settings.get(key), lambda v: self.set(key, cast(v))).pack()

    def slider(self, card, key, lo, hi):
        right = self.row(card, key)
        cur = float(self.settings.get(key) or 1.0)
        pct = tk.Label(right, text=f"{cur:.0%}", bg=CARD, fg=INK, font=(SEMI, 9), width=5, anchor="e")
        name = key.split(".")[-1]

        def moved(v):
            pct.configure(text=f"{v:.0%}")
            self.settings.values["general"][name] = v  # xem thử ngay, thả chuột mới ghi file
            if self.stage.pets:
                self.stage.pets[0].say("Cỡ thế này được chưa?", 40, important=True)
        Slider(right, self.k, lo, hi, cur, moved, lambda v: self.set(key, v), width=200).pack(side="left")
        pct.pack(side="left", padx=(self.S(6), 0))

    def time_range(self, card):
        """Dòng "Từ [22:00] đến [07:00]" cho giờ yên lặng; gõ giờ:phút, Enter hoặc bấm ra ngoài để lưu."""
        right = self.row(card, "general.quiet_span")

        def box(key, label):
            tk.Label(right, text=label, bg=CARD, fg=MUTED, font=(FONT, 9)).pack(side="left", padx=(self.S(6), self.S(4)))
            v = tk.StringVar(master=self.win, value=self.settings.get(key) or "")
            e = tk.Entry(right, textvariable=v, width=6, justify="center", font=(SEMI, 10), relief="flat", bg="#fbf8f3",
                         fg=INK, insertbackground=INK, highlightthickness=1, highlightbackground=BORDER,
                         highlightcolor=ACCENT)
            e.pack(side="left", ipady=self.S(3))

            def save(_e=None):
                import quiet
                mins = quiet.parse_hm(v.get(), None)
                if mins is None:  # sai định dạng: trả lại giá trị cũ
                    v.set(self.settings.get(key) or "")
                    return
                text = f"{mins // 60:02d}:{mins % 60:02d}"
                v.set(text)
                if text != self.settings.get(key):
                    self.set(key, text)
            e.bind("<FocusOut>", save)
            e.bind("<Return>", save)
        box("general.quiet_from", ui("from"))
        box("general.quiet_to", ui("to"))

    def entry(self, card, key):
        v = tk.StringVar(master=self.win, value=self.settings.get(key) or "")
        e = tk.Entry(self.row(card, key), textvariable=v, width=22, font=(FONT, 10), relief="flat", bg="#fbf8f3",
                     fg=INK, insertbackground=INK, highlightthickness=1, highlightbackground=BORDER,
                     highlightcolor=ACCENT)
        e.pack(ipady=self.S(3))

        def save(_e=None):
            if v.get().strip() != (self.settings.get(key) or ""):
                self.set(key, v.get().strip())
        e.bind("<FocusOut>", save)
        e.bind("<Return>", save)

    def reset_page(self):
        groups = {"general": ["general"], "behavior": ["behavior"], "fun": ["fun"], "reminders": ["reminders"],
                  "claude": ["claude", "weather"]}.get(self.page, [])
        if not groups:
            return
        import dialogs
        if not dialogs.confirm(self.win, ui("reset_q"), ui("reset_msg").replace("{page}", ui(self.page)),
                               ui("reset_yes"), danger=True):
            return
        before = {g: copy.deepcopy(self.settings.values[g]) for g in groups}
        if self.page == "general":  # giữ lựa chọn tự chạy và câu hỏi đã trả lời
            keep = {k: before["general"].get(k) for k in ("autostart", "autostart_asked")}
        for g in groups:
            self.settings.reset_group(g)
        if self.page == "general":
            self.settings.values["general"].update(keep)
            self.settings.save()
        self.show_page(self.page)
        self.offer_undo(before)

    def offer_undo(self, before):
        """Sau khi khôi phục: hiện nút Hoàn tác ở chân cửa sổ trong 10 giây."""
        self.status.configure(text="✓  " + ui("reset_done"))
        link = tk.Label(self.status.master, text=ui("undo"), bg=BG, fg=ACCENT_DARK, font=(SEMI, 9, "underline"),
                        cursor="hand2")
        link.pack(side="left", padx=(self.S(8), 0))

        def undo():
            for g, vals in before.items():
                self.settings.values[g] = vals
            self.settings.save()
            self.settings.notify()
            link.destroy()
            self.show_page(self.page)
            self.saved()
        link.bind("<Button-1>", lambda _e: undo())
        keyable(link, {"<Return>": undo}, BG)
        self.win.after(10000, lambda: self.alive() and link.winfo_exists() and (link.destroy(), self.status.configure(text="")))

    # ---------- các trang ----------
    def page_general(self):
        c = self.card(ui("c_display"))
        self.segmented(c, "general.language", list(i18n.LANGS.items()))
        self.segmented(c, "general.scale", [(0.75, "75%"), (1.0, "100%"), (1.25, "125%"), (1.5, "150%")], float)
        self.slider(c, "general.bubble_scale", 0.5, 1.3)
        self.slider(c, "general.text_scale", 0.7, 1.5)
        c = self.card(ui("c_perf"))
        self.segmented(c, "general.fps", [(v, str(v)) for v in (15, 30, 45, 60)], int)
        self.toggle(c, "general.show_fps")
        self.toggle(c, "general.battery_saver")
        c = self.card(ui("c_together"))
        self.toggle(c, "general.interact")
        Stepper(self.row(c, "general.interact_min"), 2, MAX_PETS, int(self.settings.get("general.interact_min") or 2),
                lambda v: self.set("general.interact_min", v)).pack()
        c = self.card(ui("c_quiet"))
        self.toggle(c, "general.hide_fullscreen")
        self.toggle(c, "general.quiet_typing")
        self.toggle(c, "general.quiet_dnd")
        self.toggle(c, "general.quiet_hours")
        self.time_range(c)
        self.segmented(c, "general.quiet_mode", [("silent", ui("mode_silent")), ("hide", ui("mode_hide"))])
        c = self.card(ui("c_system"))
        self.toggle(c, "general.update_check")
        self.toggle(c, "general.autostart")

    def page_behavior(self):
        c = self.card()
        for k in ("climb_walls", "climb_windows", "throw", "cursor_chase", "typing", "push_windows"):
            self.toggle(c, "behavior." + k)

    def page_fun(self):
        c = self.card()
        for k in ("idle_chat", "effects", "toys", "seasons"):
            self.toggle(c, "fun." + k)

    def page_reminders(self):
        c = self.card()
        self.toggle(c, "reminders.break_reminder")
        NumberBox(self.row(c, "reminders.break_minutes"), 5, 240, int(self.settings.get("reminders.break_minutes") or 50),
                  lambda v: self.set("reminders.break_minutes", v), step=5, unit=ui("minutes")).pack()
        self.toggle(c, "reminders.notify")

    def page_claude(self):
        c = self.card("Claude")
        self.claude_hook_row(c)
        self.toggle(c, "claude.claude_events")
        self.toggle(c, "claude.claude_sync")
        self.entry(c, "claude.claude_title")
        c = self.card(ui("c_weather"))
        self.toggle(c, "weather.weather")
        self.entry(c, "weather.weather_city")

    def claude_hook_row(self, card):
        """Cài / gỡ hook Claude Code (sửa ~/.claude/settings.json, có bản sao lưu)."""
        import claude_hook
        right = self.row(card, "claude.claude_hook")
        on = claude_hook.installed()

        def flip():
            try:
                steps = claude_hook.setup(remove=on)
            except OSError as e:
                self.status.configure(text="✗  " + str(e)[:60])
                return
            if steps and steps[0][0] == "lỗi":
                self.status.configure(text="✗  " + steps[0][1][:60])
                return
            self.show_page("claude")
            self.status.configure(text="✓  " + ui("hook_removed" if on else "hook_added"))
        tk.Label(right, text="✓ " + ui("hook_on") if on else "", bg=CARD, fg="#5f8a5a",
                 font=(SEMI, 9)).pack(side="left", padx=(0, self.S(10)))
        Button(right, ui("hook_remove") if on else ui("hook_add"), flip, "ghost" if on else "primary").pack(side="left")

    def page_pets(self):
        """Mỗi con một thẻ: ảnh, tên, ★ con chính (nối Claude), lên / xuống, Bỏ; loài, bộ lông, con non;
        "Tùy chỉnh riêng" mở các công tắc riêng cho con đó (Theo chung / Bật / Tắt)."""
        pets = copy.deepcopy(self.settings.values["pets"])
        lang = i18n.lang
        self.open_over = getattr(self, "open_over", set())

        def save(rebuild=False):
            self.settings.set_pets(pets)
            self.saved()
            if rebuild:
                self.show_page("pets")

        def move(i, j):
            pets.insert(j, pets.pop(i))
            save(rebuild=True)

        for i, cfg in enumerate(pets):
            sp = species.get(cfg["species"])
            skins = sp.SKINS
            skin = skins.get(cfg["skin"], next(iter(skins.values())))
            c = self.card()
            r = tk.Frame(c, bg=CARD, padx=self.S(14), pady=self.S(12))
            r.pack(fill="x")
            pic = tk.Frame(r, bg="#f6eee2", width=self.S(64), height=self.S(64))
            pic.pack(side="left", anchor="n")
            pic.pack_propagate(False)
            tk.Label(pic, image=self.img(pet_icon(self.S(56), sp.KEY, pal=skin[1], bg=False)),
                     bg="#f6eee2").pack(expand=True)
            mid = tk.Frame(r, bg=CARD, padx=self.S(14))
            mid.pack(side="left", fill="x", expand=True)
            top = tk.Frame(mid, bg=CARD)
            top.pack(fill="x", anchor="w")
            nv = tk.StringVar(master=self.win, value=cfg["name"])
            e = tk.Entry(top, textvariable=nv, width=14, font=(SEMI, 11), relief="flat", bg=CARD, fg=INK,
                         insertbackground=INK, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
            e.pack(side="left", ipady=self.S(2))
            pen = tk.Label(top, text="✎", bg=CARD, fg=MUTED, font=(FONT, 11), cursor="hand2")
            pen.pack(side="left", padx=(self.S(4), 0))
            pen.bind("<Button-1>", lambda _e, e=e: (e.focus_set(), e.select_range(0, "end")))

            def on_name(_e=None, i=i, nv=nv):
                name = nv.get().strip()[:24]
                if name and name != pets[i]["name"]:
                    pets[i]["name"] = name
                    save()
            e.bind("<FocusOut>", on_name)
            e.bind("<Return>", on_name)
            # bên phải hàng tên: ↑ ↓ đổi thứ tự, Bỏ (con chính không bỏ được)
            if len(pets) > 1:
                if not cfg.get("claude"):
                    def on_remove(i=i):
                        del pets[i]
                        save(rebuild=True)
                    Button(top, ui("remove"), on_remove, "danger").pack(side="right", padx=(self.S(6), 0))
                dn = Button(top, "↓", lambda i=i: move(i, i + 1))
                dn.configure(padx=8, font=("Segoe UI Symbol", 9))
                dn.pack(side="right")
                up = Button(top, "↑", lambda i=i: move(i, i - 1))
                up.configure(padx=8, font=("Segoe UI Symbol", 9))
                up.pack(side="right", padx=(0, self.S(4)))
                if i == len(pets) - 1:
                    dn.disable()
                if i == 0:
                    up.disable()
            if cfg.get("claude"):
                tk.Label(top, text="★ " + ui("main_pet"), bg=ACCENT_SOFT, fg=ACCENT_DARK, font=(SEMI, 9),
                         padx=self.S(8), pady=self.S(2)).pack(side="left", padx=self.S(8))
            ctl = tk.Frame(mid, bg=CARD)
            ctl.pack(fill="x", anchor="w", pady=(self.S(8), 0))

            def on_species(key, i=i):
                old = species.get(pets[i]["species"])
                defaults = {n.casefold() for names in getattr(old, "PET_NAMES", {}).values() for n in names}
                if pets[i]["name"].casefold() in defaults or species.is_species_word(pets[i]["name"]):
                    others = [p["name"] for j, p in enumerate(pets) if j != i]
                    pets[i]["name"] = species.default_name(key, lang, others)
                pets[i]["species"] = key
                pets[i]["skin"] = next(iter(species.get(key).SKINS))
                save(rebuild=True)
            Dropdown(ctl, [(k, species.get(k).NAME.get(lang, species.get(k).NAME["vi"])) for k in species.ORDER],
                     cfg["species"], on_species, width=9).pack(side="left")

            def on_skin(key, i=i):
                pets[i]["skin"] = key
                save(rebuild=True)
            Dropdown(ctl, [(k, v[0].get(lang, v[0]["vi"])) for k, v in skins.items()], cfg["skin"], on_skin,
                     width=15).pack(side="left", padx=self.S(8))
            tk.Label(ctl, text=ui("babies"), bg=CARD, fg=MUTED, font=(FONT, 9)).pack(side="left", padx=self.S(6))

            def on_babies(v, i=i):
                pets[i]["babies"] = v
                save()
            Stepper(ctl, 0, 2, int(cfg.get("babies") or 0), on_babies).pack(side="left")
            # dòng dưới: đặt làm con chính, tùy chỉnh riêng
            low = tk.Frame(mid, bg=CARD)
            low.pack(fill="x", anchor="w", pady=(self.S(8), 0))
            if not cfg.get("claude"):
                self.link(low, "★ " + ui("make_main"), lambda i=i: move(i, 0)).pack(side="left", padx=(0, self.S(14)))
            over = {k: v for k, v in (cfg.get("over") or {}).items() if k in PET_OPTIONS}
            label = ui("own_settings") + (f" ({len(over)})" if over else "")
            opened = cfg["id"] in self.open_over

            def flip_over(pid=cfg["id"]):
                self.open_over.symmetric_difference_update({pid})
                self.show_page("pets")
            self.link(low, ("▾ " if opened else "▸ ") + label, flip_over).pack(side="left")
            if opened:
                self.pet_overrides(mid, pets, i, sp, save)
        # thêm con: lưới 3 cột để không tràn
        tk.Label(self.content, text=ui("add").upper() + f"  ·  {len(pets)}/{MAX_PETS}", bg=BG, fg=MUTED,
                 font=(SEMI, 9)).pack(anchor="w", pady=(self.S(12), self.S(5)))
        bar = tk.Frame(self.content, bg=BG)
        bar.pack(fill="x")
        for n, k in enumerate(species.ORDER):
            sp = species.get(k)

            def on_add(k=k):
                self.stage.add_pet(k)
                self.show_page("pets")
            b = Button(bar, " " + sp.NAME.get(lang, sp.NAME["vi"]), on_add,
                       image=self.img(pet_icon(self.S(22), k, bg=False)))
            b.grid(row=n // 3, column=n % 3, sticky="we", padx=(0, self.S(6)), pady=(0, self.S(6)))
            if len(pets) >= MAX_PETS:
                b.disable()

    def link(self, parent, text, command):
        lb = tk.Label(parent, text=text, bg=parent["bg"], fg=ACCENT_DARK, font=(SEMI, 9), cursor="hand2")
        lb.bind("<Button-1>", lambda _e: command())
        keyable(lb, {"<Return>": command, "<space>": command}, parent["bg"])
        return lb

    def pet_overrides(self, parent, pets, i, sp, save):
        """Công tắc riêng của một con: Theo chung / Bật / Tắt (ghi vào pets[i]["over"])."""
        box = tk.Frame(parent, bg="#fbf7f1", highlightthickness=1, highlightbackground=DIVIDER,
                       padx=self.S(12), pady=self.S(6))
        box.pack(fill="x", pady=(self.S(8), 0))
        over = pets[i].setdefault("over", {})
        for key in PET_OPTIONS:
            if key == "climb_walls" and "climb" not in sp.ABILITIES:
                continue
            row = tk.Frame(box, bg=box["bg"])
            row.pack(fill="x", pady=self.S(3))
            tk.Label(row, text=ui(key), bg=box["bg"], fg=INK, font=(FONT, 9), anchor="w").pack(side="left")
            cur = "on" if over.get(key) is True else "off" if over.get(key) is False else "auto"
            glob = ui("on") if self.settings.get(key) else ui("off")

            def pick(v, key=key):
                if v == "auto":
                    over.pop(key, None)
                else:
                    over[key] = v == "on"
                save()
            Segmented(row, [("auto", ui("follow_all") + f" ({glob})"), ("on", ui("on")), ("off", ui("off"))],
                      cur, pick).pack(side="right")
