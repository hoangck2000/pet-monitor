# Test 3 điểm mới: log lỗi, ẩn khi toàn màn hình, hỏi tự chạy. HOME tạm, không đụng dữ liệu / Startup thật.
import subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]  # thư mục repo
sys.argv = sys.argv[:1]
CI = bool(__import__("os").environ.get("CI"))  # GitHub Actions: bỏ qua phép đo thời gian / cửa sổ nền trước
sys.path.insert(0, str(ROOT / "pet_monitor"))
tmp = Path(tempfile.mkdtemp())
import store
store.HOME_DIR = tmp; store.OLD_DIR = tmp / "old"
import quiet
quiet.last_input = lambda: 0  # không coi là đang gõ dù máy (CI) báo thao tác
quiet.windows_dnd = lambda: False  # máy (CI) có thể đang ở chế độ yên lặng của Windows
import applog
applog.LOG_DIR = tmp / "logs"; applog.LOG_FILE = applog.LOG_DIR / "pet-monitor.log"
import claude_link, autostart, stage as stage_mod
claude_link.LINK_FILE = tmp / "link.txt"; stage_mod.CONTROL_FILE = tmp / "control.json"
synced = []
autostart.sync = lambda enabled, dry_run=False: synced.append(enabled) or []
autostart.OLD = tmp / "none.lnk"
import settings_ui
asked = []
settings_ui.ask_autostart = lambda st, answer: asked.append(answer)
n = [0, 0]
def ok(c, m):
    n[0 if c else 1] += 1; print(("ĐẠT  " if c else "LỖI  ") + m)
applog.setup()
st = stage_mod.Stage(tmp / "claude")
# 1) hỏi tự chạy
ok(st.settings.fresh and not st.settings.get("general.autostart"), "cài mới: tự chạy mặc định TẮT")
st.root.after(1700, st.root.quit); st.root.mainloop()
ok(len(asked) == 1, "cài mới: hiện hộp thoại hỏi tự chạy")
asked[0](True)
ok(st.settings.get("general.autostart") and st.settings.get("general.autostart_asked") and synced[-1] is True, "trả lời Có: bật tự chạy, ghi nhớ đã hỏi")
st2_settings = store.Settings()
ok(not st2_settings.fresh and st2_settings.get("general.autostart_asked"), "lần mở sau: không hỏi lại")
# 2) log lỗi tính năng
import features
f = next(x for x in st.pets[0].features if x.KEY == "typing")
orig = f.update
f.update = lambda cat: 1 / 0
for i in range(3): st.logic()
f.update = orig
sys.stderr.flush()
txt = applog.LOG_FILE.read_text("utf-8")
ok("ZeroDivisionError" in txt and "typing" in txt, "lỗi tính năng ghi vào pet-monitor.log (có traceback)")
ok("bị lỗi nên đã tắt" in st.pets[0].bubble, f"con chính báo: \"{st.pets[0].bubble}\"")
# vòng lặp không chết khi có lỗi lạ
st.pets[0].frame = lambda a: (_ for _ in ()).throw(RuntimeError("thử lỗi vòng lặp"))
t0 = st.fps_count; st.root.after(800, st.root.quit); st.root.mainloop()
del st.pets[0].frame
ok("thử lỗi vòng lặp" in applog.LOG_FILE.read_text("utf-8") and st.alive(), "lỗi trong vòng lặp: ghi log, app vẫn chạy tiếp")
# 3) toàn màn hình: mở một cửa sổ toàn màn hình ở tiến trình khác
if CI:
    print("BỎ QUA  toàn màn hình (CI không có cửa sổ nền trước thật)")
else:
    child = subprocess.Popen([sys.executable, "-c", __import__("textwrap").dedent(r'''
    import tkinter as tk, ctypes
    ctypes.windll.user32.SetProcessDPIAware()
    r = tk.Tk(); r.overrideredirect(True); r.configure(bg="#202028")
    r.geometry(f"{r.winfo_screenwidth()}x{r.winfo_screenheight()}+0+0")
    tk.Label(r, text="Pet Monitor test: full screen (2 s)", fg="white", bg="#202028", font=("Segoe UI", 20)).pack(expand=True)
    r.attributes("-topmost", True); r.after(200, r.focus_force); r.after(2500, r.destroy); r.mainloop()
    ''')])
    __import__('ctypes').windll.user32.AllowSetForegroundWindow(child.pid)  # cho cửa sổ con lên trước
    time.sleep(1.2)
    for i in range(12): st.logic()
    st.root.update()
    vis = [p.root.winfo_viewable() for p in st.pets]
    ok(st.suppressed and not any(vis), f"app khác toàn màn hình: thú cưng ẩn hết (suppressed={st.suppressed})")
    child.wait(); time.sleep(0.5)
    # trả foreground về một cửa sổ thường của chính test
    for i in range(12): st.logic()
    st.root.update()
    ok(not st.suppressed and all(p.root.winfo_viewable() for p in st.pets), "thoát toàn màn hình: hiện lại")
st.settings.set("general.hide_fullscreen", False)
print(f"--- {n[0]} đạt, {n[1]} lỗi")
EXIT = 1 if n[1] else 0
st.quit()
sys.exit(EXIT)
