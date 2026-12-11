# Test "không làm phiền": ẩn theo từng màn hình, im lặng khi gõ, theo Windows / theo giờ.
# Thư mục dữ liệu tạm; không đụng cài đặt thật.
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pet_monitor"))
tmp = Path(tempfile.mkdtemp())
import store
store.HOME_DIR = tmp; store.OLD_DIR = tmp / "old"
import quiet
quiet.last_input = lambda: 0  # không coi là đang gõ dù máy (CI) báo thao tác
REAL_DND = quiet.windows_dnd
quiet.windows_dnd = lambda: False  # máy (CI) có thể đang ở chế độ yên lặng của Windows
import applog
applog.LOG_DIR = tmp
import autostart, claude_link, stage as stage_mod, updates, fullscreen, quiet
claude_link.LINK_FILE = tmp / "link.txt"; stage_mod.CONTROL_FILE = tmp / "control.json"; updates.STATE = tmp / "u.json"
autostart.sync = lambda enabled, dry_run=False: []
import settings_ui
settings_ui.ask_autostart = lambda st, answer: answer(False)
n = [0, 0]


def ok(c, m):
    n[0 if c else 1] += 1
    print(("ĐẠT  " if c else "LỖI  ") + m)


# ---- hàm thuần
ok(quiet.parse_hm("7:05", 0) == 425 and quiet.parse_hm("25:00", -1) == -1 and quiet.parse_hm("abc", -1) == -1,
   "parse_hm: 7:05 -> 425, giờ sai -> mặc định")
ok(quiet.in_hours(23 * 60, 22 * 60, 7 * 60) and quiet.in_hours(6 * 60, 22 * 60, 7 * 60)
   and not quiet.in_hours(12 * 60, 22 * 60, 7 * 60) and quiet.in_hours(13 * 60, 12 * 60, 14 * 60),
   "in_hours: 22:00->07:00 qua nửa đêm, 12:00->14:00 trong ngày")
ok(isinstance(REAL_DND(), bool), f"đọc được trạng thái Không làm phiền của Windows ({REAL_DND()})")

st = stage_mod.Stage(tmp / "claude")
S = st.settings
S.set("general.update_check", False)
S.set_pets([{"id": "a", "species": "cat", "name": "Mưa"}, {"id": "b", "species": "dog", "name": "Cún"}])
st.root.update()
a, b = st.pets
fullscreen_orig = fullscreen.fullscreen_monitor

# ---- 1) ẩn theo từng màn hình
left, top, right, bottom = st.pets[0].area
mid = (left + right) // 2
a.fx, a.fy, a.place = float(left + 200), float(bottom), "floor"
b.fx, b.fy, b.place = float(right - 200), float(bottom), "floor"
fullscreen.fullscreen_monitor = lambda: (mid, top, right + 10, bottom + 100)  # "màn hình" chỉ chứa con b
st.update_visibility(); st.root.update()
ok(b.suppressed and not b.root.winfo_viewable() and not a.suppressed and a.root.winfo_viewable(),
   "toàn màn hình ở một màn hình: chỉ con ở màn hình đó ẩn, con kia vẫn hiện")
b.fx = float(left + 400)  # con b đi sang màn hình còn lại
st.update_visibility(); st.root.update()
ok(not b.suppressed and b.root.winfo_viewable(), "con đi sang màn hình khác: hiện lại")
fullscreen.fullscreen_monitor = lambda: None
st.update_visibility()

# ---- 2) im lặng khi gõ
q = st.quiet
a.say("câu vu vơ", 200)
ok(a.bubble == "câu vu vơ", "bình thường: nói được")
q.typing_until = time.time() + 4
for _ in range(2):
    st.logic()
ok(a.bubble_until <= a.t + 8, "bắt đầu gõ: bong bóng vu vơ tắt sớm")
a.bubble = ""
a.say("câu vu vơ 2", 100)
ok(a.bubble == "", "đang gõ: câu vu vơ bị bỏ qua")
a.say("lỗi quan trọng", 100, important=True)
ok(a.bubble == "lỗi quan trọng", "đang gõ: câu quan trọng vẫn nói")
a.say("được vuốt ve", 30, kind="pet")
ok(a.bubble == "được vuốt ve", "đang gõ: vuốt ve vẫn được đáp lại")
S.set("general.quiet_typing", False)
a.bubble = ""; a.say("tắt tùy chọn", 30)
ok(a.bubble == "tắt tùy chọn", "tắt 'Im lặng khi gõ': nói bình thường dù đang gõ")
q.typing_until = 0

# ---- 3) giờ yên lặng
now = time.localtime()
start = f"{(now.tm_hour + 23) % 24:02d}:00"; end = f"{(now.tm_hour + 1) % 24:02d}:00"  # khoảng chứa giờ hiện tại
S.set("general.quiet_hours", True); S.set("general.quiet_from", start); S.set("general.quiet_to", end)
S.set("general.quiet_mode", "silent")
q.refresh(); st.update_visibility(); st.root.update()
ok(q.level == "silent" and q.reason == "hours", f"giờ yên lặng {start}-{end}: chế độ im lặng")
a.bubble = ""; a.say("vu vơ", 30)
ok(a.bubble == "" and a.root.winfo_viewable(), "im lặng: không nói nhưng vẫn hiện")
import features.break_reminder as br
pet_rest = getattr(a, "rest", None)
if pet_rest is not None:
    pet_rest.update(worked=10**6, next_at=None, reminded=0, snooze_until=0, away=False)
    br.idle_seconds = lambda: 1.0
    br.update(a)
    ok(pet_rest["reminded"] == 0 and pet_rest["next_at"] is not None, "im lặng: nhắc nghỉ được hoãn")
S.set("general.quiet_mode", "hide")
q.refresh(); st.update_visibility(); st.root.update()
ok(q.level == "hide" and not any(p.root.winfo_viewable() for p in st.pets), "chế độ Ẩn hẳn: cả đàn ẩn")
ok(st.target_fps() == 5, "đang ẩn hết: chạy 5 FPS")
S.set("general.quiet_hours", False)
q.refresh(); st.update_visibility(); st.root.update()
ok(q.level is None and all(p.root.winfo_viewable() for p in st.pets), "hết giờ yên lặng: hiện lại, nói lại")

# ---- 4) theo Windows (giả lập Windows đang Không làm phiền)
quiet.windows_dnd = lambda: True
S.set("general.quiet_mode", "silent")
q.refresh()
ok(q.level == "silent" and q.reason == "dnd", "Windows Không làm phiền: im lặng")
S.set("general.quiet_dnd", False); q.refresh()
ok(q.level is None, "tắt 'Theo Windows': bỏ qua trạng thái Windows")

# ---- 5) Cài đặt: thẻ Không làm phiền, ô giờ
st.open_settings(); sw = st.settings_win; sw.show_page("general"); st.root.update()


def walk(w, out):
    for c in w.winfo_children():
        out.append(c)
        walk(c, out)
    return out
entries = [w for w in walk(sw.content, []) if w.winfo_class() == "Entry"]
e_from = next(e for e in entries if e.get() == S.get("general.quiet_from"))
e_from.focus_force(); st.root.update()
e_from.delete(0, "end"); e_from.insert(0, "21:5"); e_from.event_generate("<Return>"); st.root.update()
ok(S.get("general.quiet_from") == "21:05" and e_from.get() == "21:05", "ô giờ: gõ 21:5 -> lưu 21:05")
e_from.delete(0, "end"); e_from.insert(0, "99:99"); e_from.event_generate("<Return>"); st.root.update()
ok(S.get("general.quiet_from") == "21:05" and e_from.get() == "21:05", "ô giờ: giờ sai -> giữ giá trị cũ")
sw.close()
fullscreen.fullscreen_monitor = fullscreen_orig
print(f"--- {n[0]} đạt, {n[1]} lỗi")
EXIT = 1 if n[1] else 0
st.quit()
sys.exit(EXIT)
