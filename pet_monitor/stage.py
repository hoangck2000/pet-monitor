"""Stage: vòng lặp chung cho mọi con vật.

- Logic 10 nhịp/giây (vật lý giữ nguyên như mèo cũ). Vẽ theo FPS chọn trong Cài đặt (15-60), hẹn khung theo
  perf_counter để đều nhịp; bật 60 FPS thì xin Windows độ phân giải hẹn giờ 1 ms (timeBeginPeriod).
- Chạy pin + "giảm FPS khi chạy pin": tối đa 30 FPS.
- "Hiện số FPS": ô nhỏ góc trên trái vùng làm việc, dạng "58 fps · 2.1 ms".
- Lệnh từ ngoài qua control.json: quit, open_settings, show.
"""
import copy
import ctypes
import random
import sys
import time
import tkinter as tk
from ctypes import wintypes

import applog
import autostart
import features
import i18n
import species
from bubbles import LayeredWindow, font
from claude_link import ClaudeLink
from core import dpi_scale, work_area
import fullscreen
from quiet import Quiet
from interact import Interactions
from pet import Pet
from tray import Tray
from updates import Updater
from store import HOME_DIR, MAX_PETS, PetState, Settings, read_json

CONTROL_FILE = HOME_DIR / "control.json"
LOGIC_DT = 0.1
winmm = ctypes.windll.winmm


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", wintypes.BYTE), ("BatteryFlag", wintypes.BYTE), ("BatteryLifePercent", wintypes.BYTE),
                ("SystemStatusFlag", wintypes.BYTE), ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


def on_battery():
    st = SYSTEM_POWER_STATUS()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
        return False
    return (st.ACLineStatus & 0xFF) == 0


class Stage:
    def __init__(self, data_dir, greet=None):
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("Pet Monitor")
        self.s = dpi_scale(self.root)
        self.set_app_icon()
        self.root.report_callback_exception = lambda t, e, tb: applog._write("callback Tk", t, e, tb)
        self.reported = set()
        self.suppressed = False  # có con đang ẩn vì toàn màn hình / không làm phiền
        self.features = features.load()
        extra = {f.KEY: getattr(f, "DEFAULT", True) for f in self.features}
        self.settings = Settings(extra_defaults=extra)
        self.quiet = Quiet(self.settings)
        i18n.set_lang(self.settings.get("general.language"))
        self.state = PetState()
        self.name_pets()
        self.claude = ClaudeLink(self, data_dir)
        self.toys = []
        self.ticks = 0
        self.pets = []
        for i, cfg in enumerate(self.settings.values["pets"]):
            self.pets.append(Pet(self, cfg, greet if i == 0 else None))
        self.spread_out()
        self.social = Interactions(self)
        self.settings.listeners.append(self.apply_settings)
        self.applied = copy.deepcopy(self.settings.values)
        self.settings_win = None
        self.control_at = time.time() * 1000
        self.save_at = time.time()
        self.fps_win = None
        self.fps_count, self.fps_t0, self.fps_value, self.draw_ms = 0, time.perf_counter(), 0.0, 0.0
        self.battery, self.battery_check = False, 0.0
        self.hires = False
        self.paused_until = 0.0
        self.set_timer_resolution()
        now = time.perf_counter()
        self.last_logic, self.next_frame = now, now
        self.check_autostart()
        self.updater = Updater(self)
        self.tray = Tray(self)
        self.root.after(10, self.loop)

    def set_app_icon(self):
        """Icon Pet Monitor cho mọi cửa sổ của app (Cài đặt, hộp thoại)."""
        try:
            from PIL import ImageTk
            from tray import pet_icon
            self.app_icons = [ImageTk.PhotoImage(pet_icon(n), master=self.root) for n in (16, 32, 48, 64)]
            self.root.iconphoto(True, *self.app_icons)
        except Exception as e:
            print(f"[pet-monitor] icon: {e!r}", file=sys.stderr)

    def name_pets(self):
        """Con nào chưa có tên riêng (trống hoặc chỉ là tên loài) thì đặt tên mặc định của loài."""
        pets = copy.deepcopy(self.settings.values["pets"])
        changed = False
        for p in pets:
            if not p.get("name") or species.is_species_word(p["name"]):
                p["name"] = species.default_name(p["species"], i18n.lang, [q["name"] for q in pets])
                changed = True
        if changed:
            self.settings.set_pets(pets)

    def rename_pet(self, pet, name):
        name = (name or "").strip()[:24]
        if not name:
            return
        pets = copy.deepcopy(self.settings.values["pets"])
        for p in pets:
            if p["id"] == pet.cfg["id"]:
                p["name"] = name
        self.settings.set_pets(pets)

    # ---------- Vòng lặp ----------
    def target_fps(self):
        if self.pets and all(getattr(p, "suppressed", False) or (p.hidden_until and time.time() < p.hidden_until)
                             for p in self.pets):
            return 5  # đang ẩn hết: chỉ cần thức dậy kiểm tra
        fps = int(self.settings.get("general.fps") or 30)
        fps = max(15, min(60, fps))
        if self.battery and self.settings.get("general.battery_saver"):
            fps = min(fps, 30)
        return fps

    def set_timer_resolution(self):
        # Hẹn giờ 1 ms giúp 60 FPS đều nhưng làm cả máy hao pin hơn: chỉ bật khi cắm sạc.
        want = self.target_fps() > 30 and not self.battery
        if want and not self.hires:
            winmm.timeBeginPeriod(1)
            self.hires = True
        elif not want and self.hires:
            winmm.timeEndPeriod(1)
            self.hires = False

    def loop(self):
        try:
            now = time.perf_counter()
            catch_up = 0
            while now - self.last_logic >= LOGIC_DT and catch_up < 3:
                self.last_logic += LOGIC_DT
                catch_up += 1
                self.logic()
            if now - self.last_logic >= LOGIC_DT:  # máy đơ lâu: bỏ qua, không chạy dồn
                self.last_logic = now
            alpha = min(1.0, (now - self.last_logic) / LOGIC_DT)
            t0 = time.perf_counter()
            for p in list(self.pets):
                p.frame(alpha)
            self.draw_ms = self.draw_ms * 0.9 + (time.perf_counter() - t0) * 1000 * 0.1
            self.count_fps()
        except Exception:
            if not self.alive():
                return  # đã thoát
            applog.exception("vòng lặp")  # ghi log rồi chạy tiếp, không để app đứng hình
        dt = 1.0 / self.target_fps()
        self.next_frame += dt
        now = time.perf_counter()
        if self.next_frame < now - dt:  # trễ quá: bắt nhịp lại
            self.next_frame = now + dt
        delay = max(1, int(round((self.next_frame - now) * 1000)))
        self.root.after(delay, self.loop)

    def logic(self):
        self.ticks += 1
        for p in list(self.pets):
            p.logic()
        self.social.update()
        self.tray.poll()
        if self.ticks % 50 == 0:
            self.updater.poll()
        if self.ticks % 5 == 0:
            self.check_control()
        if self.ticks % 10 == 0:
            self.settings.changed_on_disk()
            if time.time() - self.save_at >= 30:
                self.save_at = time.time()
                self.state.save()
        self.quiet.tick(self.ticks)
        if self.quiet.typing:  # bạn đang gõ: bong bóng nói vu vơ tắt sớm
            for p in self.pets:
                if p.bubble and not p.bubble_important and p.bubble_until > p.t + 8:
                    p.bubble_until = p.t + 8
        if self.ticks % 10 == 0:
            self.set_timer_resolution()  # theo trạng thái ẩn / pin hiện tại
            self.update_visibility()
        if self.ticks % 100 == 0:
            was = self.battery
            self.battery = on_battery()
            if was != self.battery:
                self.set_timer_resolution()

    def count_fps(self):
        self.fps_count += 1
        now = time.perf_counter()
        if now - self.fps_t0 >= 1.0:
            self.fps_value = self.fps_count / (now - self.fps_t0)
            self.fps_count, self.fps_t0 = 0, now
            self.show_fps()

    def show_fps(self):
        if not self.settings.get("general.show_fps"):
            if self.fps_win:
                self.fps_win.hide()
            return
        from PIL import Image, ImageDraw
        if self.fps_win is None:
            self.fps_win = LayeredWindow(self.root)
        text = f"{self.fps_value:.0f} fps · {self.draw_ms:.1f} ms · {len(self.pets)} pet"
        f = font(round(12 * self.s))
        w = int(f.getlength(text) + 16 * self.s)
        h = int(22 * self.s)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=(20, 22, 30, 200), outline=(122, 162, 247, 255))
        d.text((w / 2, h / 2), text, font=f, fill=(234, 240, 255, 255), anchor="mm")
        left, top, _, _ = work_area()
        self.fps_win.show(img, left + 8, top + 8)

    # ---------- Lệnh từ ngoài ----------
    def check_control(self):
        c = read_json(CONTROL_FILE)
        if isinstance(c, dict) and float(c.get("at", 0)) > self.control_at:
            self.control_at = float(c["at"])
            cmd = c.get("cmd")
            if cmd == "quit":
                self.quit()
            elif cmd == "open_settings":
                self.open_settings()
            elif cmd == "show":
                self.hide_all(0)

    # ---------- Con vật ----------
    def spread_out(self):
        left, _, right, bottom = work_area()
        n = len(self.pets)
        for i, p in enumerate(self.pets):
            if n > 1:
                p.fx = left + (right - left) * (i + 1) / (n + 1) + random.uniform(-60, 60)
                p.prev = (p.fx, p.fy)

    def add_pet(self, key):
        pets = copy.deepcopy(self.settings.values["pets"])
        if len(pets) >= MAX_PETS:
            self.pets[0].say("Tối đa 4 con thôi nha" if i18n.lang == "vi" else "Up to 4 pets", 30, important=True)
            return
        sp = species.get(key)
        used = {p["id"] for p in pets}
        nid = next(f"p{i}" for i in range(1, 99) if f"p{i}" not in used)
        name = species.default_name(key, i18n.lang, [p["name"] for p in pets])
        pets.append({"id": nid, "species": key, "name": name,
                     "skin": next(iter(sp.SKINS)), "babies": 0, "claude": False})
        self.settings.set_pets(pets)

    def remove_pet(self, pet):
        if len(self.pets) <= 1:
            return
        pets = [c for c in self.settings.values["pets"] if c["id"] != pet.cfg["id"]]
        self.settings.set_pets(pets)

    def apply_settings(self):
        """Cài đặt đổi (cửa sổ Cài đặt, menu, hoặc sửa tay settings.json): áp dụng ngay."""
        old, new = self.applied, self.settings.values
        self.applied = copy.deepcopy(new)
        lang_changed = old["general"].get("language") != new["general"].get("language")
        if lang_changed:
            i18n.set_lang(new["general"]["language"])
            self.root.after(0, lambda: self.translate_names(old["general"].get("language"), new["general"]["language"]))
        if old["general"].get("autostart") != new["general"].get("autostart"):
            autostart.sync(new["general"].get("autostart"))
            if not new["general"].get("autostart_asked"):  # đã tự chọn trong Cài đặt: khỏi hỏi nữa
                self.settings.set("general.autostart_asked", True)
        if old["general"].get("fps") != new["general"].get("fps"):
            self.set_timer_resolution()
        rebuild_all = old["general"].get("scale") != new["general"].get("scale")
        by_id = {p.cfg["id"]: p for p in self.pets}
        keep = []
        for i, cfg in enumerate(new["pets"]):
            p = by_id.pop(cfg["id"], None)
            if p is not None and (p.cfg["species"] != cfg["species"] or p.is_main != bool(cfg.get("claude")) or rebuild_all):
                fx, fy, place = p.fx, p.fy, p.place
                p.destroy()
                p = Pet(self, cfg)
                if place in ("floor", "ledge"):
                    p.fx, p.prev = fx, (fx, p.fy)
            elif p is None:
                p = Pet(self, cfg)
            else:
                p.update_cfg(cfg)
            keep.append(p)
        for p in by_id.values():
            p.destroy()
        self.pets = keep
        if lang_changed:
            for p in self.pets:
                p.relabel()
            self.tray.relabel()
        ids_changed = [(c["id"], c["species"]) for c in old["pets"]] != [(c["id"], c["species"]) for c in new["pets"]]
        if self.settings_win is not None and (lang_changed or ids_changed):
            self.settings_win.refresh()
        if not self.settings.get("general.show_fps") and self.fps_win:
            self.fps_win.hide()

    def open_settings(self):
        import settings_ui
        if self.settings_win is not None and self.settings_win.alive():
            self.settings_win.focus()
            return
        self.settings_win = settings_ui.SettingsWindow(self)

    def hide_all(self, seconds):
        for p in self.pets:
            if seconds:
                p.hide_for(seconds)
            else:
                p.hidden_until = time.time() - 1
        for t in self.toys:
            try:
                t.win.withdraw() if seconds else t.win.deiconify()
            except tk.TclError:
                pass

    def translate_names(self, old_lang, new_lang):
        """Đổi ngôn ngữ: con nào còn tên mặc định (Mưa) thì đổi sang tên mặc định cùng vị trí (Misty)."""
        pets = copy.deepcopy(self.settings.values["pets"])
        changed = False
        for p in pets:
            names = getattr(species.get(p["species"]), "PET_NAMES", {})
            src, dst = names.get(old_lang) or [], names.get(new_lang) or []
            folded = [n.casefold() for n in src]
            if p["name"].casefold() in folded:
                i = folded.index(p["name"].casefold())
                used = {q["name"].casefold() for q in pets if q is not p}
                if i < len(dst) and dst[i].casefold() not in used:
                    p["name"], changed = dst[i], True
        if changed:
            self.settings.set_pets(pets)

    def check_autostart(self):
        """Tự chạy cùng Windows: chỉ bật khi người dùng đồng ý.
        - Đã có settings từ bản trước: giữ lựa chọn cũ, không hỏi.
        - Chuyển từ mèo desktop cũ (đã có shortcut tự chạy): coi như đồng ý.
        - Cài mới: hỏi một lần (hộp thoại chào mừng)."""
        st = self.settings
        if not st.get("general.autostart_asked"):
            if not st.fresh:
                st.set("general.autostart_asked", True)
            elif st.migrated or autostart.OLD.exists():
                st.values["general"]["autostart"] = True
                st.set("general.autostart_asked", True)
            else:
                self.root.after(1500, self.ask_autostart)
                return
        autostart.sync(st.get("general.autostart"))

    def ask_autostart(self):
        if self.settings.get("general.autostart_asked"):
            return  # đã chọn trong Cài đặt trước khi hộp thoại kịp hiện
        import settings_ui
        settings_ui.ask_autostart(self, self.answer_autostart)

    def answer_autostart(self, yes):
        self.settings.values["general"]["autostart"] = bool(yes)
        self.settings.set("general.autostart_asked", True)
        autostart.sync(bool(yes))

    def update_visibility(self):
        """Mỗi giây: con nào phải ẩn? - đang ở màn hình có app toàn màn hình (chỉ màn hình đó),
        - hoặc chế độ Không làm phiền kiểu "ẩn hẳn". Đồ chơi và ô FPS theo màn hình chứa chúng."""
        mon = fullscreen.fullscreen_monitor() if self.settings.get("general.hide_fullscreen") else None
        hide_all = self.quiet.level == "hide"

        def covered(x, y):
            return hide_all or (mon is not None and mon[0] <= x < mon[2] and mon[1] <= y < mon[3])
        for p in self.pets:
            self.set_pet_hidden(p, covered(p.fx, p.fy - 4))
        for t in self.toys:
            flag = covered(t.x, t.y)
            if getattr(t, "suppressed", False) != flag:
                t.suppressed = flag
                try:
                    t.win.withdraw() if flag else t.win.deiconify()
                except tk.TclError:
                    pass
        if self.fps_win and covered(*work_area()[:2]):
            self.fps_win.hide()
        was = self.suppressed
        self.suppressed = any(p.suppressed for p in self.pets)
        if was != self.suppressed:
            self.set_timer_resolution()

    def set_suppressed(self, flag):
        """Ẩn / hiện mọi con cùng lúc (giữ cho mã cũ / test)."""
        for p in self.pets:
            self.set_pet_hidden(p, flag)
        self.suppressed = flag
        self.set_timer_resolution()

    def set_pet_hidden(self, p, flag):
        if getattr(p, "suppressed", False) == flag:
            return
        p.suppressed = flag
        now = time.time()
        user_hidden = (p.hidden_until and now < p.hidden_until) or getattr(p, "hidden_in_claude", False)
        for w in [p.root] + [b.win for b in p.babies]:
            try:
                if flag:
                    w.withdraw()
                elif not user_hidden:
                    w.deiconify()
            except tk.TclError:
                pass
        if flag:
            p.bubble_win.hide()

    def alive(self):
        try:
            return bool(self.root.winfo_exists())
        except tk.TclError:
            return False

    def feature_failed(self, feature):
        """Một tính năng lỗi và đã tắt: báo một lần (con chính nói), chi tiết ở nhật ký lỗi."""
        if feature.KEY in self.reported or not self.pets:
            return
        self.reported.add(feature.KEY)
        name = i18n.tr(getattr(feature, "LABEL", feature.KEY))
        self.pets[0].say(i18n.tr("Tính năng \"{f}\" bị lỗi nên đã tắt. Xem Cài đặt > Nhật ký lỗi.").replace("{f}", name), 90,
                          important=True)

    def quit(self):
        self.state.save(force=True)
        self.tray.stop()
        if self.hires:
            winmm.timeEndPeriod(1)
            self.hires = False
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def run(self):
        self.root.mainloop()
