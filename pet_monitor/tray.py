"""Icon ở khay hệ thống (pystray): Hiện / Ẩn, Tạm dừng 30 phút, Cài đặt…, Thoát.

pystray chạy luồng riêng; lệnh bấm được đẩy vào hàng đợi, Stage đọc trong luồng Tk (tkinter không an toàn đa luồng).
Không có pystray (chạy bằng python thường chưa cài) thì app vẫn chạy, chỉ không có icon khay.
"""
import queue
import time

import i18n
from i18n import ui


def pet_icon(size=64, species_key="cat", pal=None, bg=True):
    """Vẽ con vật pixel (khung đứng yên) thành ảnh vuông, dùng cho icon khay và icon .exe."""
    from PIL import Image, ImageDraw

    import species
    sp = species.get(species_key)

    class Dummy:  # đủ thuộc tính để species.rows() chọn khung ngồi
        act, place, mood, step, t, sub, hover, lift = "sit", "floor", "idle", 0, 0, 0, 0, 0
        dir = 1
        def sitting_pose(self, acts): return True
        def excited(self): return False
        def eyes_closed(self): return False
    d = Dummy()
    d.sp = sp
    rows = list(sp.rows(d))
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    pal = {**sp.PAL, **(pal or {})}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row[:16]):
            col = pal.get(ch)
            if ch != "." and col:
                px[x, y + 4] = tuple(int(col[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
    big = img.resize((size, size), Image.NEAREST)
    if not bg:
        return big
    back = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(back).rounded_rectangle([0, 0, size - 1, size - 1], size // 5, fill=(246, 238, 226, 255))
    back.alpha_composite(big)
    return back


class Tray:
    def __init__(self, stage):
        self.stage = stage
        self.cmds = queue.Queue()
        self.icon = None
        try:
            import pystray
        except ImportError:
            return
        self.pystray = pystray
        self.icon = pystray.Icon("PetMonitor", pet_icon(64, stage.pets[0].sp.KEY if stage.pets else "cat"),
                                 "Pet Monitor", menu=self.menu())
        self.icon.run_detached()

    def menu(self):
        M, I = self.pystray.Menu, self.pystray.MenuItem
        put = self.cmds.put
        up = getattr(getattr(self.stage, "updater", None), "available", None)
        extra = [I(ui("tray_update").replace("{v}", up), lambda: put("update")), M.SEPARATOR] if up else []
        return M(*extra, I(ui("tray_settings"), lambda: put("settings"), default=True),
                 I(ui("tray_show"), lambda: put("toggle")),
                 I(ui("tray_pause"), lambda: put("pause")),
                 M.SEPARATOR,
                 I(ui("tray_quit"), lambda: put("quit")))

    def relabel(self):
        if self.icon is not None:
            self.icon.menu = self.menu()
            self.icon.update_menu()

    def poll(self):
        """Gọi từ luồng Tk."""
        while True:
            try:
                cmd = self.cmds.get_nowait()
            except queue.Empty:
                return
            st = self.stage
            if cmd == "settings":
                st.open_settings()
            elif cmd == "toggle":
                hidden = all(p.hidden_until > time.time() for p in st.pets)
                st.hide_all(0 if hidden else 10 * 365 * 86400)
            elif cmd == "update":
                st.updater.open_page()
            elif cmd == "pause":
                st.hide_all(1800)
            elif cmd == "quit":
                st.quit()
                return

    def stop(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
            self.icon = None
