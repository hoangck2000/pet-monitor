"""Mèo desktop - vẽ: hình mèo, hạt hiệu ứng, bong bóng thoại."""
from core import *  # noqa: F401,F403

# --- Sprite (giống hooks/roam.tsx): mèo nhìn nghiêng quay phải, 16 x 10 ---
PAL = {
    "k": "#1d1b2b", "o": "#f2a65a", "d": "#c9773a", "w": "#fbefe0", "p": "#f49ac1",
    "e": "#23263a", "r": "#e5484d", "y": "#ffd166",
}

# Hình pixel cho hạt hiệu ứng ("x" = tô màu)
PIX = {
    "heart": [".x.x.", "xxxxx", "xxxxx", ".xxx.", "..x.."],
    "spark": ["..x..", "..x..", "xx.xx", "..x..", "..x.."],
    "star": ["..x..", ".xxx.", "xxxxx", ".xxx.", ".x.x."],
    "z": ["xxxx", "..x.", ".x..", "xxxx"],
    "note": ["..xx", "..x.", "..x.", "xxx.", "xx.."],
    "fish": ["x.xx.", "xxxxx", "x.xx."],
    "dot": ["xx", "xx"],
    "px": ["x"],
    "bang": ["x", "x", "x", ".", "x"],
    "bone": ["x...x", ".xxx.", "x...x"],
    "carrot": [".x.x.", "..x..", ".xxx.", ".xxx.", "..x.."],
    "seed": [".x.", "xxx", "xxx", ".x."],
}


def rotate(rows, surf):
    """Xoay hình mèo (16 x 10, chân dưới) cho khớp mặt đang bám."""
    if surf == "ceil":
        return [r[::-1] for r in rows[::-1]]
    if surf == "wallR":
        return ["".join(rows[c][15 - r] for c in range(10)) for r in range(16)]
    if surf == "wallL":
        return ["".join(rows[9 - c][r] for c in range(10)) for r in range(16)]
    return rows


RAINBOW = ["#ff6b8b", "#ffb86b", "#ffd166", "#8bd5a0", "#6bcbff", "#b69cf0"]
# Bong bóng theo tâm trạng: (nền, viền, vệt sáng, biểu tượng)
BUBBLE = {
    "idle": ("#1c2340", "#7aa2f7", "#2d3a68", "spark"),
    "happy": ("#3a2c10", "#ffd166", "#5a4620", "star"),
    "levelup": ("#3a2c10", "#ffd166", "#5a4620", "star"),
    "love": ("#3d1631", "#f49ac1", "#5e2650", "heart"),
    "pet": ("#3d1631", "#f49ac1", "#5e2650", "heart"),
    "oops": ("#3d1418", "#f07178", "#5e2329", "bang"),
    "think": ("#271d42", "#b69cf0", "#3d2f66", "dot"),
    "work": ("#10302a", "#8bd5a0", "#1d4d42", "note"),
    "sleep": ("#1a1f33", "#959fba", "#2a3150", "z"),
    "eat": ("#36240e", "#f2a65a", "#56391a", "fish"),
    "rest": ("#103a33", "#7ee0c3", "#1d5a4e", "heart"),  # nhắc nghỉ: xanh mint
}
MOOD_BUBBLE = {"type": "work", "run": "work", "read": "work", "full": "eat", "eat": "eat"}


_shadows = {}


def backdrop_dark(x, y, half_w):
    """Nền quanh chân (x, y) có tối không? Lấy mẫu hai bên, ngay ngoài cửa sổ con vật (không đọc nhầm bóng của
    chính nó), hơi cao hơn chân (dưới chân thường là taskbar)."""
    try:
        import ctypes
        user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
        dc = user32.GetDC(None)
        lum = []
        for sx in (x - half_w - 6, x + half_w + 6):
            for dy in (4, 14):
                c = gdi32.GetPixel(dc, int(sx), int(y - dy))
                if c != -1 and c != 0xFFFFFFFF:
                    r, g, b = c & 0xFF, (c >> 8) & 0xFF, (c >> 16) & 0xFF
                    lum.append(0.299 * r + 0.587 * g + 0.114 * b)
        user32.ReleaseDC(None, dc)
        return bool(lum) and sum(lum) / len(lum) < 70
    except Exception:
        return False


def shadow_image(widget, w, h, light=False):
    """Ảnh bóng bầu dục dither 1 điểm ảnh (chỉ đặc / trong suốt, vì nền cửa sổ là màu khóa trong suốt).
    Dày ở giữa, thưa dần ra mép. Nền tối thì dùng quầng sáng thay cho bóng tối (để còn thấy).
    Lưu đệm theo cỡ."""
    key = (w, h, light)
    if key not in _shadows:
        from PIL import Image, ImageTk
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        px = img.load()
        for y in range(h):
            for x in range(w):
                d = ((x + 0.5 - w / 2) / (w / 2)) ** 2 + ((y + 0.5 - h / 2) / (h / 2)) ** 2
                if d > 1:
                    continue
                dense = d < 0.35  # lõi: 50%; viền: 25%
                if (x + y) % 2 == 0 and (dense or (x % 2 == 0 and y % 2 == 0)):
                    px[x, y] = (205, 196, 184, 255) if light else (34, 27, 22, 255)
        _shadows[key] = ImageTk.PhotoImage(img, master=widget)
    return _shadows[key]


class DrawMixin:
    """Hình mèo, hạt, bong bóng. Trộn vào DesktopCat."""
    def emit(self, kind, n=1, colors=("#f49ac1",), at=None, spread=10, vx=0.8, vy=-1.6, life=18, gravity=0.0):
        """Thả n hạt pixel (toạ độ màn hình, nên hạt ở lại chỗ cũ khi mèo đi tiếp)."""
        if not self.opt("effects"):
            return
        x, y = at or self.head_point()
        for _ in range(n):
            self.particles.append({
                "k": kind, "c": random.choice(colors), "life": life, "max": life,
                "x": x + random.uniform(-spread, spread) * self.s, "y": y + random.uniform(-3, 3) * self.s,
                "vx": random.uniform(-vx, vx) * self.s, "vy": vy * self.s * random.uniform(0.7, 1.3),
                "g": gravity * self.s,
            })
        del self.particles[:-60]  # giữ tối đa 60 hạt

    def step_particles(self):
        for q in self.particles:
            q["x"] += q["vx"]
            q["y"] += q["vy"]
            q["vy"] += q["g"]
            q["life"] -= 1
            if q["k"] == "z":  # Zzz bay lượn sang ngang
                q["x"] += math.sin(q["life"] / 3) * 0.6 * self.s
        self.particles = [q for q in self.particles if q["life"] > 0]

    def dust(self, n=2, back=True):
        self.emit("dot", n, ("#9aa0b5", "#c3c8d8"), at=self.feet_point(back), spread=4, vx=1.2, vy=-0.6, life=7, gravity=0.08)

    def land(self):
        x, y = self.to_screen(*self.cell_point(8, 9))
        self.emit("dot", 7, ("#9aa0b5", "#c3c8d8"), at=(x, y), spread=10, vx=2.2, vy=-0.9, life=8, gravity=0.12)

    def shared_mood(self):
        """Hiệu ứng tâm trạng: con chính theo Claude; các con khác "lây" tâm trạng của con chính (chỉ hiệu ứng)."""
        if getattr(self, "is_main", True) or not getattr(self, "stage", None) or not self.stage.pets:
            return self.mood
        main = self.stage.pets[0]
        return main.mood if main.mood in ("happy", "levelup", "love", "eat") else self.mood

    def mood_fx(self):
        t, act = self.t, self.act
        mood = self.shared_mood()
        self.species_fx()
        if act == "nap" and t % 14 == 0:
            self.emit("z", 1, ("#b8c0d6", "#7aa2f7"), vx=0.2, vy=-0.9, life=26, spread=2)
        if (mood == "love" or self.hover > 8) and t % 6 == 0:
            self.emit("heart", 1, ("#f49ac1", "#ff6b8b"), vy=-1.4, life=20)
        if mood in ("happy", "levelup") and t % 3 == 0:
            self.emit("spark" if mood == "happy" else "star", 1, RAINBOW, spread=22, vx=1.4, vy=-1.8, life=14)
        if mood == "eat" and t % 9 == 0:
            self.emit("note", 1, ("#f2a65a", "#ffd166"), vy=-1.2, life=20)
        if act in ("run", "zoomies", "scurry") and t % 2 == 0:
            self.dust(1)

    def species_fx(self):
        """Hiệu ứng khi di chuyển / làm thói quen, theo loài (mọi con đều có)."""
        t, act, place = self.t, self.act, self.place
        if act == "walk" and place in ("floor", "ledge") and t % 6 == 0:
            self.dust(1)
        if act == "hopwalk" and self.step % 4 == 0:  # thỏ: mỗi cú nhảy chạm đất tung bụi
            self.dust(2, back=True)
        elif act == "binky" and t % 3 == 0:
            self.emit("heart", 1, ("#f49ac1", "#ffb3d1"), spread=10, vy=-1.6, life=16)
        elif act == "wag" and t % 5 == 0:  # chó vẫy đuôi
            self.emit("heart", 1, ("#ffb3d1", "#f49ac1"), at=self.feet_point(True), spread=4, vy=-1.2, life=14)
        elif act == "dig" and t % 2 == 0:
            self.emit("dot", 1, ("#8b5a2b", "#a8743f"), at=self.feet_point(False), spread=5, vx=-self.dir * 1.6, vy=-1.3,
                      life=10, gravity=0.15)
        elif act == "sniff" and t % 7 == 0:
            self.emit("note", 1, ("#c3c8d8",), at=self.head_point(), spread=3, vy=-0.5, life=10)
        elif act == "wheel" and t % 3 == 0:  # hamster chạy bánh xe
            self.emit("spark", 1, ("#ffd166", "#ffffff"), at=self.feet_point(False), spread=10, vy=-0.8, life=8)
        elif act == "stuff" and t % 8 == 0:
            self.emit("heart", 1, ("#f2a65a", "#ffd166"), spread=6, vy=-1.0, life=14)
        if place == "fly" and t % 4 == 0:  # chim: vệt lông và lấp lánh khi bay
            self.emit("spark", 1, ("#ffffff", "#bfe3ff", "#ffd166"), at=self.feet_point(True), spread=6,
                      vx=-self.dir * 0.6, vy=0.4, life=12)

    # ---------- Vẽ ----------
    # --- trạng thái chung các loài dùng khi chọn khung hình ---
    def sitting_pose(self, acts):
        return (self.spin is not None and self.place == "air") or self.act in acts or (self.act == "pounce" and self.step < 10)

    def excited(self):
        return (self.hover > 8 or self.mood in ("love", "happy", "levelup") or self.act in ("pounce", "zoomies")
                or self.place in ("drag", "air"))

    def eyes_closed(self):
        return self.act == "nap" or self.blink_at <= self.t < self.blink_at + 2 or self.hover > 8 or self.act == "yawn"

    def sprite(self):
        rows = list(self.sp.rows(self))  # hình 16 x 10 quay phải, do loài vẽ
        if self.dir < 0:
            rows = [r[::-1] for r in rows]
        if self.spin is not None and self.place == "air":  # bị ném: xoay vòng
            return rotate(rows, SPIN_ORDER[self.spin % 4])
        return rotate(rows, self.surface())

    def pix(self, pattern, cx, cy, q, color):
        """Vẽ một hình pixel (căn giữa tại cx, cy), gộp ô liền nhau cho nhẹ."""
        c = self.canvas
        w, h = len(pattern[0]) * q, len(pattern) * q
        x0, y0 = cx - w / 2, cy - h / 2
        for y, row in enumerate(pattern):
            x = 0
            while x < len(row):
                if row[x] != "x":
                    x += 1
                    continue
                n = 1
                while x + n < len(row) and row[x + n] == "x":
                    n += 1
                c.create_rectangle(x0 + x * q, y0 + y * q, x0 + (x + n) * q, y0 + (y + 1) * q, fill=color, width=0)
                x += n

    def draw(self):
        c = self.canvas
        c.delete("all")
        x0, y0, x1, y1 = self.cat_box()
        p = self.px
        surf = self.surface()
        # Thở: phần thân phập phồng khi ngồi / ngủ (chỉ khi ở dưới đất)
        rest = surf == "floor" and self.act in ("sit", "nap", "watch", "groom", "yawn", "type") and self.lift == 0
        bob = round(self.s) if rest and (self.t // (12 if self.act == "nap" else 7)) % 2 else 0
        pal = getattr(self, "pal", PAL)
        # Bóng dưới chân (đứng trên sàn / mép cửa sổ): bầu dục dẹt kiểu dither 50%, nhảy lên thì nhỏ lại
        if surf == "floor" and self.place in ("floor", "ledge", "winL", "winR") and self.spin is None:
            ax, ay = self.anchor()
            if self.t % 20 == 0 or not hasattr(self, "dark_under"):  # 2 giây xem lại nền một lần
                self.dark_under = backdrop_dark(self.fx, self.fy, self.W / 2)  # (fx, fy) = chân con vật trên màn hình
            img = shadow_image(self.canvas, round(max(4, 12 - 2 * self.lift) * p), max(4, round(p * 1.6)),
                               self.dark_under)
            c.create_image(ax, ay, image=img, anchor="s")
        for y, row in enumerate(self.sprite()):
            yy = y0 + y * p + (bob if y < 8 else 0)
            x = 0
            while x < len(row):
                ch = row[x]
                if ch == ".":
                    x += 1
                    continue
                n = 1
                while x + n < len(row) and row[x + n] == ch:
                    n += 1
                c.create_rectangle(x0 + x * p, yy, x0 + (x + n) * p, yy + p, fill=pal[ch], width=0)
                x += n

        # Hạt hiệu ứng (tim, sao, Zzz, nốt nhạc, bụi)
        q = max(2, round(2 * self.s))
        vx, vy = self.view_pos()
        ax, ay = self.anchor()
        ox, oy = vx - ax, vy - ay
        back = 1.0 - self.alpha
        for part in self.particles:
            if part["life"] < 4 and part["life"] % 2:  # nhấp nháy rồi tắt
                continue
            pat = PIX["px"] if (part["k"] == "dot" and part["life"] < 4) else PIX[part["k"]]
            px_ = part["x"] - part["vx"] * back
            py_ = part["y"] - (part["vy"] - part["g"]) * back
            self.pix(pat, px_ - ox, py_ - oy, q, part["c"])

        # Dấu cạnh đầu khi không nói: "…" đang nghĩ, "!" khi lỗi (ở trần thì nằm dưới)
        hx, _ = self.cell_point(self.head_col(), 0)
        my = y1 + 8 * self.s if surf == "ceil" else y0 - 6 * self.s
        if not self.bubble and self.mood == "think":
            for i in range(3):
                dy = math.sin((self.t + self.alpha) / 2 + i * 1.2) * 2 * self.s
                self.pix(PIX["dot"], hx - 5 * q + i * 4 * q, my + dy, q, "#b69cf0")
        elif not self.bubble and self.mood == "oops":
            self.pix(PIX["bang"], hx + random.choice((-1, 0, 1)) * q, my - 3 * self.s, q, "#f07178")

        extra = getattr(self.sp, "draw_extra", None)
        if extra:
            extra(self)
        self.place_bubble()
