"""Một con vật trên màn hình: cửa sổ trong suốt riêng, hình theo loài, bubble riêng, menu chuột phải.

Stage (stage.py) giữ vòng lặp, cài đặt, danh sách con vật; Pet chỉ lo một con.
Con đầu tiên (cfg["claude"] = True) nối với Claude: đọc desktop-state.json, ghi desktop-events.json.
"""
import random
import sys
import time
import tkinter as tk
from pathlib import Path

import i18n
import species
from babies import Baby
from bubbles import LayeredWindow, render
from core import *  # noqa: F401,F403
from draw import *  # noqa: F401,F403
from i18n import tr
from store import read_json, write_json

KEYCOLOR = "#010203"  # màu trong suốt (chuột bấm xuyên qua)
PER_PET = ("species", "name", "skin", "babies")
FOOD_PIX = {"fish": ("fish", ("#6bcbff",)), "bone": ("bone", ("#f4e6c8",)), "carrot": ("carrot", ("#f0913a",)),
            "seed": ("seed", ("#5a4330", "#c8a27a"))}


class Pet(CoreMixin, DrawMixin):
    def __init__(self, stage, cfg, greet=None):
        self.stage, self.cfg = stage, dict(cfg)
        self.settings, self.pet_state = stage.settings, stage.state
        self.sp = species.get(cfg["species"])
        self.is_main = bool(cfg.get("claude"))
        self.lang = i18n.lang
        self.features = [f for f in stage.features if self.is_main or getattr(f, "SCOPE", "each") == "each"]
        self.broken_features = set()

        self.root = tk.Toplevel(stage.root)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=KEYCOLOR)
        self.root.attributes("-transparentcolor", KEYCOLOR)
        self.s = stage.s * float(self.opt("scale") or 1.0)
        self.px = max(2, round(5 * self.s * self.sp.SIZE))
        self.W, self.H = round(330 * self.s), round(250 * self.s)
        self.canvas = tk.Canvas(self.root, width=self.W, height=self.H, bg=KEYCOLOR, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.bubble_win = LayeredWindow(stage.root)
        self.apply_skin()

        # Trạng thái Claude (chỉ con chính dùng)
        self.mood, self.level = "idle", 0
        self.name = cfg.get("name") or tr(self.sp.NAME.get(i18n.lang, self.sp.NAME["vi"]))
        self.say_id = None
        self.bubble_important = False
        self.suppressed = False  # đang ẩn vì toàn màn hình / không làm phiền (Stage.update_visibility)
        self.state_mtime = 0.0
        self.updated = 0
        self.claude_event = None
        self.started_ms = time.time() * 1000

        left, _, right, bottom = work_area()
        self.fx = float(random.randint(left + 200, max(left + 201, right - 200)))
        self.fy = float(bottom)
        self.vx = self.vy = 0.0
        self.dir = random.choice((-1, 1))
        self.place = "floor"
        self.act, self.until, self.step, self.t = "sit", 30, 0, 0
        self.lift = 0
        self.leap_from = self.leap_to = (0.0, 0.0)
        self.leap_len = 1
        self.bubble, self.bubble_until, self.bubble_kind, self.bubble_start = "", 0, "idle", 0
        self.particles = []
        self.hover, self.last_purr, self.wiggle = 0, -1000, 0
        self.blink_at = random.randint(20, 50)
        self.prev = (self.fx, self.fy)
        self.sub, self.alpha = 0, 1.0
        self.shown_at = None
        self.want_climb = False
        self.area = work_area()
        self.win = None
        self.leap_place = None
        self.next_chat = random.randint(400, 900)
        self.drag_off, self.drag_moved, self.drag_hist = None, 0, []
        self.thrown, self.spin = False, None
        self.throw_times, self.angry_until = [], 0
        self.social = None  # tương tác đang diễn ra với con khác
        self.hidden_until = 0.0
        self.babies = []

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Button-3>", self.on_menu)
        self.build_menu()

        self.root.geometry(f"{self.W}x{self.H}+{int(self.fx - self.W / 2)}+{int(self.fy - self.H)}")
        self.root.update_idletasks()
        self.hwnd = int(self.root.wm_frame(), 16)
        for f in self.features:
            self.call_feature(f, "setup")
        i18n.translate_menu(self.menu)
        self.sync_babies()
        self.say(greet or self.greeting())

    # ---------- Cài đặt ----------
    def opt(self, key):
        if key in PER_PET:
            return self.cfg.get(key)
        over = self.cfg.get("over") or {}
        if key in over:  # cài đặt riêng của con này (Thú cưng > Tùy chỉnh riêng)
            return over[key]
        return self.settings.get(key)

    def apply_skin(self):
        skins = self.sp.SKINS
        over = skins.get(self.cfg.get("skin"), next(iter(skins.values())))[1]
        self.pal = {**self.sp.PAL, **over}

    def update_cfg(self, cfg):
        """Đổi tên / bộ lông / con non tại chỗ (đổi loài thì Stage tạo con mới)."""
        self.cfg = dict(cfg)
        self.name = (cfg.get("name") or self.name).strip()[:24]
        self.apply_skin()
        self.sync_babies()

    def relabel(self):
        self.lang = i18n.lang
        i18n.translate_menu(self.menu)

    def build_menu(self):
        m = self.menu = tk.Menu(self.root, tearoff=0)
        m.add_command(label="Vuốt ve", command=self.pet)
        m.add_command(label="Cho ăn", command=self.feed)
        m.add_command(label="Đi ngủ", command=lambda: self.start_act("nap", 600))
        m.add_command(label="Đặt tên…", command=self.ask_name)
        m.add_separator()
        add = tk.Menu(m, tearoff=0)
        for sp in species.all_species():
            add.add_command(label=sp.NAME["vi"], command=lambda k=sp.KEY: self.stage.add_pet(k))
        m.add_cascade(label="Thêm con vật", menu=add)
        m.add_command(label="Bỏ con này", command=lambda: self.stage.remove_pet(self))
        m.add_command(label="Cài đặt", command=self.stage.open_settings)
        m.add_command(label="Ẩn 10 phút", command=lambda: self.stage.hide_all(600))
        m.add_separator()
        m.add_command(label="Thoát", command=self.stage.quit)

    def ask_name(self):
        import dialogs
        name = dialogs.ask_text(self.stage.root, tr("Đặt tên"), tr("Tên mới:"), self.name)
        if name and name.strip():
            self.stage.rename_pet(self, name)
            self.say(tr("Từ giờ gọi mình là {name} nha!"), 40, important=True)

    def on_menu(self, ev):
        x0, y0, x1, y1 = self.cat_box()
        if x0 <= ev.x <= x1 and y0 <= ev.y <= y1:
            last = self.menu.index("end")
            for i in range(last + 1):  # tên loài theo ngôn ngữ hiện tại
                if self.menu.type(i) == "cascade" and getattr(self.menu, "_orig_labels", {}).get(i) == "Thêm con vật":
                    sub = self.menu.nametowidget(self.menu.entrycget(i, "menu"))
                    for j, sp in enumerate(species.all_species()):
                        sub.entryconfigure(j, label=sp.NAME.get(i18n.lang, sp.NAME["vi"]))
            try:
                self.menu.entryconfigure(self.menu.index(tr("Bỏ con này")),
                                         state="normal" if len(self.stage.pets) > 1 else "disabled")
            except tk.TclError:
                pass
            self.menu.tk_popup(ev.x_root, ev.y_root)

    # ---------- Tính năng thêm (features/) ----------
    def call_feature(self, f, hook):
        fn = getattr(f, hook, None)
        if fn is None or f.KEY in self.broken_features:
            return
        try:
            fn(self)
        except Exception:  # tắt riêng tính năng lỗi, con vật vẫn chạy; ghi log và báo người dùng
            self.broken_features.add(f.KEY)
            import applog
            applog.exception(f"{self.sp.KEY} ({self.name}): tính năng {f.KEY} lỗi ở {hook}")
            self.stage.feature_failed(f)

    def features_update(self):
        for f in self.features:
            self.call_feature(f, "update" if self.opt(f.KEY) else "off")

    def features_draw(self):
        for f in self.features:
            if self.opt(f.KEY):
                self.call_feature(f, "draw")

    def stat(self, key, n=1):
        self.pet_state.bump(key, n)

    # ---------- Vòng lặp (Stage gọi) ----------
    def logic(self):
        if self.hidden_until and time.time() < self.hidden_until:
            return
        self.prev = (self.fx, self.fy)
        self.update()
        self.features_update()
        for b in self.babies:
            b.advance()

    def frame(self, alpha):
        if getattr(self, "suppressed", False):  # màn hình này đang có app toàn màn hình / đang ẩn (không làm phiền)
            return
        if self.hidden_until:
            if time.time() < self.hidden_until:
                return
            self.show(True)
        if getattr(self, "hidden_in_claude", False):
            return
        self.alpha = 1.0 if self.place == "drag" else alpha
        self.place_window()
        # Hình con vật chỉ đổi theo nhịp logic (10 lần/giây); giữa hai nhịp chỉ cần dời cửa sổ.
        # Vẽ lại mỗi khung khi có hạt hiệu ứng / dấu "…" (chúng trôi mượt theo alpha).
        if (self.t != getattr(self, "drawn_t", None) or self.particles
                or (self.mood == "think" and not self.bubble)):
            self.drawn_t = self.t
            self.draw()
            self.features_draw()
        for b in self.babies:
            b.draw(alpha)

    def tick(self):  # tương thích: lõi cũ tự hẹn nhịp; giờ Stage lo
        pass

    def show(self, visible):
        self.hidden_until = 0.0 if visible else self.hidden_until
        for w in [self.root] + [b.win for b in self.babies]:
            try:
                w.deiconify() if visible else w.withdraw()
            except tk.TclError:
                pass
        if not visible:
            self.bubble_win.hide()

    def hide_for(self, seconds):
        self.hidden_until = time.time() + seconds
        self.show(False)
        self.hidden_until = time.time() + seconds

    def poll_state(self):  # lõi gọi mỗi giây; Claude chỉ nối với con chính
        if self.is_main:
            self.stage.claude.poll(self)

    def bump_event(self, key):
        self.stage.claude.bump(key)

    @property
    def events_file(self):
        return self.stage.claude.events_file

    @property
    def events(self):
        return self.stage.claude.events

    @events.setter
    def events(self, value):
        self.stage.claude.events = value

    # ---------- Con non ----------
    def sync_babies(self):
        want = int(self.cfg.get("babies") or 0)
        while len(self.babies) > want:
            self.babies.pop().destroy()
        while len(self.babies) < want:
            self.babies.append(Baby(self, len(self.babies)))

    # ---------- Lời thoại, bubble ----------
    def greeting(self):
        h = time.localtime().tm_hour
        if h >= 23 or h < 5:
            return "Khuya rồi đó, ngủ sớm nha"
        if h < 11:
            return "Chào buổi sáng! {name} đây~"
        if h < 14:
            return "Ăn trưa chưa đó?"
        if h < 18:
            return "Chiều rồi, cố lên!"
        return "Tối rồi, {name} ở đây với bạn"

    def say(self, text, ticks=None, kind=None, important=False):
        """Nói một câu. important=True: thông báo cần thấy (lỗi, bản mới, bạn vừa bấm gì đó) - vẫn nói khi bạn
        đang gõ hay ở chế độ im lặng; câu thường thì bỏ qua lúc đó (xem quiet.py)."""
        if not text:
            return
        important = important or kind in ("pet", "eat")  # bạn vừa vuốt ve / cho ăn: luôn đáp lại
        quiet = getattr(self.stage, "quiet", None)
        if quiet is not None and not quiet.allows(important):
            return
        self.bubble_important = important
        text = tr(text).replace("{name}", self.name).replace("{{name}}", self.name)
        self.bubble = text if len(text) <= 90 else text[:89] + "…"
        self.bubble_start = self.t
        self.bubble_until = self.t + (ticks or max(45, 25 + int(len(self.bubble) * 1.3)))
        self.bubble_kind = kind or "idle"

    def place_bubble(self):
        if not self.bubble or self.t > self.bubble_until:
            self.bubble_rect = None
            self.bubble_win.hide()
            return
        scale = round(self.stage.s * float(self.opt("bubble_scale") or 0.8), 2)
        ts = round(float(self.opt("text_scale") or 1.0), 2)
        vx, vy = self.view_pos()
        ax, ay = self.anchor()
        hx, hy = self.cell_point(self.head_col(), 0)
        sx, sy = vx - ax + hx, vy - ay + hy  # đầu con vật trên màn hình
        left, top, right, bottom = self.area
        surf = self.surface()
        up = surf == "ceil"  # treo trên trần: bubble nằm dưới, đuôi chĩa lên
        # đuôi bên phải khi con vật bám tường phải, hoặc khi bubble đuôi trái sẽ tràn mép phải
        img, (tx, ty) = render(self.bubble, self.sp.BUBBLE, scale, text_scale=ts, up=up)
        flip = surf == "wallR" or (surf != "wallL" and sx - tx + img.width > right - 2)
        if flip:
            img, (tx, ty) = render(self.bubble, self.sp.BUBBLE, scale, text_scale=ts, right=True, up=up)
        age = (self.t - self.bubble_start) + self.alpha
        rise = max(0.0, 1.0 - age / 3) * 8 * self.s  # trồi nhẹ khi mới hiện
        gap = 6 * self.s
        x = sx - tx + (-4 if flip else 4) * self.s
        y = (sy - ty + gap - rise) if up else (sy - ty - gap + rise)
        x = min(max(x, left + 2), right - img.width - 2)
        y = min(max(y, top + 2), bottom - img.height - 2)
        # tránh chồng bubble của con vẽ trước (Stage vẽ theo thứ tự danh sách)
        for other in self.stage.pets:
            if other is self:
                break
            r = getattr(other, "bubble_rect", None)
            if r and x < r[2] and x + img.width > r[0] and y < r[3] and y + img.height > r[1]:
                y = max(top + 2, r[1] - img.height - 4)
        self.bubble_rect = (x, y, x + img.width, y + img.height)
        self.bubble_win.show(img, x, y)

    def mark(self, text, ticks=30):
        self.emit("heart" if text == "♥" else "note", 3, ("#f49ac1", "#ffd166"))

    def pet(self):
        self.bump_event("pets")
        self.stat("pets")
        self.say(self.line("pet"), kind="pet")
        self.emit("heart", 7, ("#f49ac1", "#ff6b8b", "#ffb3d1"), spread=16, vx=1.4, vy=-2.0, life=22)
        if self.place != "fly":
            self.start_act("hop", 8)

    def feed(self):
        self.bump_event("feeds")
        self.stat("feeds")
        self.say(self.line("feed"), kind="eat")
        kind, colors = FOOD_PIX.get(getattr(self.sp, "FOOD", "fish"), FOOD_PIX["fish"])
        self.emit(kind, 2, colors, vy=-1.2, life=24)
        self.emit("note", 3, ("#f2a65a", "#ffd166"), spread=16, vy=-1.4, life=22)
        if self.place in ("floor", "ledge"):
            self.start_act("stuff" if self.sp.KEY == "hamster" else "sit", 40)

    def destroy(self):
        self.bubble_rect = None
        for b in self.babies:
            b.destroy()
        self.babies = []
        self.bubble_win.destroy()
        try:
            self.root.destroy()
        except tk.TclError:
            pass
