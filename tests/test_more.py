# Test đợt sửa thứ hai: hook Claude, cập nhật, cài đặt riêng từng con, đổi thứ tự / con chính, tên theo ngôn ngữ,
# hộp thoại mới, bàn phím, khôi phục + hoàn tác, nhiều màn hình, vẽ ít hơn, nền tối.
# Mọi thứ trong thư mục tạm; không đụng ~/.claude/settings.json thật.
import json
import subprocess
import sys
import tempfile
import time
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
applog.LOG_DIR = tmp / "logs"; applog.LOG_FILE = applog.LOG_DIR / "x.log"
import autostart, claude_link, stage as stage_mod, claude_hook, updates
claude_link.LINK_FILE = tmp / "link.txt"; stage_mod.CONTROL_FILE = tmp / "control.json"
claude_hook.HOME_DIR = tmp; claude_hook.SETTINGS = tmp / "claude-settings.json"
updates.STATE = tmp / "update.json"
autostart.sync = lambda enabled, dry_run=False: []
import settings_ui
settings_ui.ask_autostart = lambda st, answer: answer(False)
n = [0, 0]


def ok(c, m):
    n[0 if c else 1] += 1
    print(("ĐẠT  " if c else "LỖI  ") + m)


# ---- hook Claude (không cần app chạy)
def ev(name, **kw):
    return json.dumps({"hook_event_name": name, **kw})
st = claude_hook.handle(ev("UserPromptSubmit", prompt="hi"))
ok(st["mood"] == "think" and (tmp / "desktop-state.json").exists(), "hook: gửi câu hỏi -> think, ghi desktop-state.json")
st = claude_hook.handle(ev("PostToolUse", tool_name="Edit", tool_input={"file_path": "a"}))
ok(st["mood"] == "type", "hook: Edit -> type")
st = claude_hook.handle(ev("PostToolUse", tool_name="Bash", tool_input={"command": "pytest -q"},
                           tool_response={"stdout": "12 passed in 0.3s", "stderr": ""}))
ok(st["event"]["type"] == "tests_pass", "hook: pytest 12 passed -> tests_pass")
st = claude_hook.handle(ev("PostToolUse", tool_name="Bash", tool_input={"command": "npm test"},
                           tool_response={"stdout": "Tests: 2 failed, 5 passed", "stderr": ""}))
ok(st["event"]["type"] == "build_fail" and st["mood"] == "oops", "hook: npm test 2 failed -> build_fail")
st = claude_hook.handle(ev("PostToolUse", tool_name="Bash", tool_input={"command": "git commit -m x"},
                           tool_response={"stdout": "[main abc] x", "stderr": ""}))
ok(st["event"]["type"] == "commit", "hook: git commit -> commit")
st = claude_hook.handle(ev("Notification", message="Claude needs your permission"))
ok(st["event"]["type"] == "ask", "hook: Notification -> ask")
t0 = time.time() * 1000
claude_hook.handle(ev("UserPromptSubmit"), now_ms=t0)
st = claude_hook.handle(ev("PostToolUse", tool_name="Read"), now_ms=t0 + 11 * 60_000)
ok(st["event"]["type"] == "long_task", "hook: lượt làm > 10 phút -> long_task (một lần)")
st = claude_hook.handle(ev("PostToolUse", tool_name="Read"), now_ms=t0 + 12 * 60_000)
ok(st["event"]["type"] == "long_task" and st["event"]["id"] == t0 + 11 * 60_000, "hook: long_task không lặp lại")
ok(claude_hook.handle("không phải json") is None, "hook: dữ liệu hỏng -> bỏ qua, không lỗi")
# cài / gỡ trong settings.json tạm, giữ hook có sẵn của người dùng
cs = claude_hook.SETTINGS
cs.write_text(json.dumps({"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}),
              "utf-8")
dry = claude_hook.setup(dry_run=True, path=cs)
ok(json.loads(cs.read_text("utf-8"))["hooks"]["Stop"][0]["hooks"][0]["command"] == "echo mine" and dry,
   "setup --dry-run: chỉ liệt kê, không sửa file")
steps = claude_hook.setup(path=cs)
cfg = json.loads(cs.read_text("utf-8"))
stop_cmds = [h["command"] for g in cfg["hooks"]["Stop"] for h in g["hooks"]]
ok("echo mine" in stop_cmds and any("--claude-hook" in c for c in stop_cmds) and cfg["model"] == "x"
   and claude_hook.installed(cs) and any(s[0] == "sao lưu" for s in steps), "setup: thêm hook, giữ hook cũ + cài đặt khác, có sao lưu")
claude_hook.setup(path=cs)
cfg = json.loads(cs.read_text("utf-8"))
ok(sum("--claude-hook" in h["command"] for g in cfg["hooks"]["Stop"] for h in g["hooks"]) == 1, "setup lần 2: không bị trùng")
claude_hook.setup(remove=True, path=cs)
cfg = json.loads(cs.read_text("utf-8"))
ok(not claude_hook.installed(cs) and cfg["hooks"]["Stop"][0]["hooks"][0]["command"] == "echo mine",
   "setup --remove: gỡ hook của mình, giữ hook của người dùng")
# exe/pyw thật đọc stdin
r = subprocess.run([sys.executable, str(ROOT / "PetMonitor.pyw"), "--claude-hook"], input=ev("Stop").encode(),
                   env={**__import__("os").environ, "APPDATA": str(tmp / "appdata")}, timeout=30)
ok(r.returncode == 0 and json.loads((tmp / "appdata" / "PetMonitor" / "desktop-state.json").read_text("utf-8"))["mood"] == "happy",
   "PetMonitor.pyw --claude-hook đọc stdin, ghi trạng thái")

# ---- cập nhật
ok(updates.newer("1.2.0", "1.1.0") and not updates.newer("1.1.0", "1.1.0") and updates.newer("v1.10.0", "1.9.0"),
   "so sánh phiên bản")

# ---- app
st = stage_mod.Stage(tmp / "claude")
st.settings.set_pets([{"id": "a", "species": "cat", "name": "Mưa"}, {"id": "b", "species": "dog", "name": "Bin Bin"}])
st.root.update()
st.updater.state = {"latest": "9.9.9", "url": "https://example.invalid"}
st.updater.announce()
ok("9.9.9" in st.pets[0].bubble, "có bản mới: con chính báo")
# cài đặt riêng
pets = st.settings.values["pets"]
pets[1]["over"] = {"climb_windows": False, "idle_chat": False}
st.settings.set_pets(pets); st.root.update()
dog = next(p for p in st.pets if p.cfg["id"] == "b"); cat = next(p for p in st.pets if p.cfg["id"] == "a")
ok(dog.opt("climb_windows") is False and cat.opt("climb_windows") is True, "cài đặt riêng: chó không leo cửa sổ, mèo vẫn leo")
# đổi ngôn ngữ -> tên mặc định
st.settings.set("general.language", "en")
for _ in range(5):
    st.root.update(); time.sleep(0.05)
names = [p["name"] for p in st.settings.values["pets"]]
ok(names[0] == "Misty" and names[1] == "Bin Bin", f"đổi sang English: tên mặc định đổi, tên tự đặt giữ ({names})")
st.settings.set("general.language", "vi")
for _ in range(5):
    st.root.update(); time.sleep(0.05)
ok(st.settings.values["pets"][0]["name"] == "Mưa", "đổi lại tiếng Việt: Misty -> Mưa")
# Cài đặt: trang Thú cưng
st.open_settings(); sw = st.settings_win; sw.show_page("pets"); st.root.update()


def find(w, text):
    out = []
    for c in w.winfo_children():
        try:
            if text in str(c.cget("text")):
                out.append(c)
        except Exception:
            pass
        out += find(c, text)
    return out
mk = find(sw.content, "Đặt làm con chính")
ok(len(mk) == 1, "con thứ 2 có nút Đặt làm con chính")
mk[0].event_generate("<Button-1>"); st.root.update()
ok(st.settings.values["pets"][0]["id"] == "b" and st.settings.values["pets"][0]["claude"], "Đặt làm con chính: chó lên đầu, nối Claude")
ok(st.pets[0].cfg["id"] == "b" or any(p.is_main and p.cfg["id"] == "b" for p in st.pets), "app: chó thành con chính")
own = find(sw.content, "Tùy chỉnh riêng")
own[0].event_generate("<Button-1>"); st.root.update()
ok(find(sw.content, "Theo chung"), "mở Tùy chỉnh riêng: có lựa chọn Theo chung / Bật / Tắt")
# bàn phím: Tab đi qua các điều khiển tự vẽ
sw.show_page("general"); st.root.update()
sw.win.focus_force(); st.root.update()
seen = set()
w = sw.win
for _ in range(40):
    w = w.tk_focusNext()
    if w is None:
        break
    seen.add(type(w).__name__)
ok({"Toggle", "Segmented", "Slider", "Button"} <= seen, f"Tab tới được: {sorted(seen)}")
seg = next(x for x in find(sw.content, "") if isinstance(x, settings_ui.Segmented)) if False else None
fps_before = st.settings.get("general.fps")
segs = []
def walk(x):
    for c in x.winfo_children():
        if isinstance(c, settings_ui.Segmented):
            segs.append(c)
        walk(c)
walk(sw.content)
fps_seg = next(s for s in segs if 60 in s.items)
fps_seg.focus_set(); fps_seg.event_generate("<Left>"); st.root.update()
ok(st.settings.get("general.fps") == 45, "phím ← trên ô FPS: 60 -> 45")
# khôi phục: có hỏi, có hoàn tác
import dialogs
asked = []
dialogs.confirm = lambda *a, **k: asked.append(a) or True
sw.reset_page(); st.root.update()
ok(asked and st.settings.get("general.fps") == 60, "Khôi phục mặc định: hỏi trước, rồi về mặc định")
undo = find(sw.win, "Hoàn tác")
undo[0].event_generate("<Button-1>"); st.root.update()
ok(st.settings.get("general.fps") == 45, "Hoàn tác: về lại 45")
# hộp thoại nhập chữ thật (gõ rồi Enter)
st.root.after(400, lambda: (st.root.focus_get().delete(0, "end"), st.root.focus_get().insert(0, "Bông"),
                            st.root.focus_get().event_generate("<Return>")))
got = dialogs.ask_text(st.root, "Đặt tên", "Tên mới:", "Mưa")
ok(got == "Bông", f"hộp thoại nhập tên mới: gõ + Enter -> {got!r}")
st.root.after(300, lambda: st.root.focus_get().event_generate("<Escape>"))
ok(dialogs.ask_text(st.root, "x", "y", "z") is None, "hộp thoại: Esc = hủy")
sw.close()
# nhiều màn hình (giả lập 2 màn hình cạnh nhau)
import core
core._monitors.update(at=time.monotonic() + 10**6, list=[(0, 0, 1920, 1040), (1920, 0, 3200, 984)])
ok(core.area_at(2500, 500) == (1920, 0, 3200, 984) and core.area_at(-50, 500) == (0, 0, 1920, 1040),
   "area_at: đúng màn hình theo vị trí")
ok(core.neighbor((0, 0, 1920, 1040), 1) == (1920, 0, 3200, 984) and core.neighbor((0, 0, 1920, 1040), -1) is None,
   "neighbor: tìm màn hình kề phải")
core._monitors.update(at=0, list=[])
# vẽ ít hơn: giữa hai nhịp logic không vẽ lại
p = st.pets[0]
p.particles.clear(); p.mood = "idle"
calls = []
orig = p.draw
p.draw = lambda: calls.append(1) or orig()
p.drawn_t = None
for _ in range(6):
    p.frame(0.5)
ok(len(calls) == 1, f"6 khung cùng một nhịp logic: vẽ {len(calls)} lần")
del p.draw
import draw
ok(isinstance(draw.backdrop_dark(100, 500, 30), bool), "đo nền tối chạy được")
print(f"--- {n[0]} đạt, {n[1]} lỗi")
EXIT = 1 if n[1] else 0
st.quit()
sys.exit(EXIT)
