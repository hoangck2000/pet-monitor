# Kiểm tra Pet Monitor không đụng dữ liệu thật: HOME tạm, không tạo shortcut
import json, random, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]  # thư mục repo
OUT = Path(tempfile.mkdtemp())  # ảnh chụp khi test (thư mục tạm)
sys.argv = sys.argv[:1]
CI = bool(__import__("os").environ.get("CI"))  # GitHub Actions: bỏ qua phép đo thời gian / cửa sổ nền trước
sys.path.insert(0, str(ROOT / "pet_monitor"))
tmp = Path(tempfile.mkdtemp())
import store
store.HOME_DIR = tmp; store.OLD_DIR = tmp / "old"
import quiet
quiet.last_input = lambda: 0  # không coi là đang gõ dù máy (CI) báo thao tác
quiet.windows_dnd = lambda: False  # máy (CI) có thể đang ở chế độ yên lặng của Windows
import claude_link, autostart, stage as stage_mod
claude_link.LINK_FILE = tmp / "link.txt"; stage_mod.CONTROL_FILE = tmp / "control.json"
autostart.sync = lambda enabled, dry_run=False: []
import features.break_reminder as br; br.idle_seconds = lambda: 1.0
import i18n, species
ok_n = [0, 0]
def ok(c, m):
    ok_n[0 if c else 1] += 1; print(("ĐẠT  " if c else "LỖI  ") + m)
random.seed(7)
# settings v1 cũ -> v2
(tmp / "old").mkdir()
(tmp / "old" / "settings.json").write_text(json.dumps({"climb_walls": False, "toys": True, "skin": "black", "kittens": True, "break_minutes": 90}), "utf-8")
st = stage_mod.Stage(tmp / "claude")
S = st.settings
ok(S.get("climb_walls") is False and S.get("break_minutes") == 90 and S.values["pets"][0]["skin"] == "black"
   and S.values["pets"][0]["babies"] == 1, "chép cài đặt mèo cũ sang v2 (leo tường tắt, 90 phút, mèo đen, 1 mèo con)")
ok(S.values["version"] == 2 and "general" in json.loads((tmp / "settings.json").read_text("utf-8")), "settings.json mới chia nhóm, version 2")
S.set("climb_walls", True)
# thêm 4 loài
for k in ("dog", "rabbit", "bird"):
    st.add_pet(k)
ok([p.sp.KEY for p in st.pets] == ["cat", "dog", "rabbit", "bird"], "thêm chó, thỏ, chim: 4 con trên màn hình")
st.add_pet("hamster"); ok(len(st.pets) == 4, "tối đa 4 con")
pets = S.values["pets"]; pets[3]["species"] = "hamster"; S.set_pets(pets)
ok(st.pets[3].sp.KEY == "hamster", "đổi loài con thứ 4 thành hamster (tạo lại tại chỗ)")
hs = st.pets[3]
for i in range(300): st.logic()
ok(hs in st.pets, "hamster chạy 300 nhịp không lỗi")
pets = S.values["pets"]; pets[3]["species"] = "bird"; S.set_pets(pets)
st.spread_out()
# chạy 3000 nhịp logic
left, top, right, bottom = st.pets[0].area
out = 0; places = {}
for i in range(3000):
    st.logic()
    for p in st.pets:
        places.setdefault(p.sp.KEY, set()).add(p.place)
        if not (left - 5 <= p.fx <= right + 5 and top - 5 <= p.fy <= bottom + 5):
            out += 1
ok(out == 0, f"3000 nhịp, 4 con: luôn trong màn hình (lần ra ngoài: {out})")
ok("fly" in places["bird"], f"chim có bay ({sorted(places['bird'])})")
ok(not ({"wallR", "wallL", "ceil", "winL", "winR"} & places["dog"]), f"chó không leo tường ({sorted(places['dog'])})")
soc = {k: v for k, v in st.state.data["stats"].items() if k.startswith("social_")}
ok(sum(soc.values()) > 0, f"các con chơi với nhau: {soc}")
# ít hơn ngưỡng: không tương tác
S.set("general.interact_min", 4); pets = S.values["pets"][:3]; S.set_pets(pets); n0 = sum(v for k, v in st.state.data["stats"].items() if k.startswith("social_"))
for i in range(1500): st.logic()
n1 = sum(v for k, v in st.state.data["stats"].items() if k.startswith("social_"))
ok(n1 == n0, "3 con, ngưỡng 4: không tương tác")
S.set("general.interact_min", 2)
# thói quen riêng
acts = {}
for i in range(4000):
    st.logic()
    for p in st.pets: acts.setdefault(p.sp.KEY, set()).add(p.act)
ok({"dig", "sniff"} & acts["dog"], f"chó có đào / đánh hơi: {sorted(acts['dog'] & {'dig','sniff','wag','bark'})}")
ok({"hopwalk", "binky", "nibble", "alert"} & acts["rabbit"], f"thỏ: {sorted(acts['rabbit'] & {'hopwalk','binky','nibble','alert','thump'})}")
# hiệu ứng cho mọi con (không chỉ con chính)
seen = {p.sp.KEY: 0 for p in st.pets[1:]}
st.pets[0].mood = "happy"; st.pets[0].updated = time.time() * 1000
for i in range(300):
    st.logic()
    for p in st.pets[1:]:
        seen[p.sp.KEY] += len(p.particles)
st.pets[0].mood = "idle"
ok(all(v > 0 for v in seen.values()), f"các con phụ có hiệu ứng: {seen}")
# lời thoại theo loài và ngôn ngữ
d = st.pets[1]; d.say(d.line("pet")); vi_line = d.bubble
S.set("general.language", "en"); d.say(d.line("pet")); en_line = d.bubble
ok(any(w in en_line for w in ("Woof", "Belly", "Love", "wags")), f"đổi sang English: chó nói \"{en_line}\" (trước: \"{vi_line}\")")
m = st.pets[0].menu; labels = [m.entrycget(i, "label") for i in range(m.index("end") + 1) if m.type(i) not in ("separator",)]
ok("Pet" in labels and "Settings" in labels and "Quit" in labels, f"menu sang tiếng Anh: {labels[:6]}…")
st.pets[0].say("Sau 50 phút"); ok(st.pets[0].bubble == "After 50 min", "dịch câu có số (mẫu)")
# cửa sổ Cài đặt
st.open_settings(); w = st.settings_win; st.root.update()
ok(len(w.nav) == 6 and w.nav_text("general") == "General", "cửa sổ Cài đặt: 6 mục, tiếng Anh")
S.set("general.language", "vi"); st.root.update()
ok(st.settings_win.nav_text("pets") == "Thú cưng", "đổi về tiếng Việt: cửa sổ Cài đặt dựng lại")
# tên mặc định, đổi tên
names = [p["name"] for p in S.values["pets"]]
ok(all(not species.is_species_word(n) for n in names) and len(set(names)) == len(names), f"tên mặc định riêng, không trùng: {names}")
st.rename_pet(st.pets[1], "  Ki  ")
ok(st.pets[1].name == "Ki" and S.values["pets"][1]["name"] == "Ki", "đổi tên con thứ 2 thành Ki (cập nhật ngay)")
# bubble khi leo tường phải / trái / trần: mũi đuôi gần đầu con vật
c = st.pets[0]; L, T, R, B = c.area
for place, fx, fy in (("wallR", R, B - 300), ("wallL", L, B - 300), ("ceil", (L + R) / 2, T), ("floor", R - 20, B)):
    c.place, c.fx, c.fy = place, float(fx), float(fy); c.prev = (c.fx, c.fy); c.alpha = 1.0
    c.say("Leo tường vui ghê nè!", 100); c.bubble_start = c.t - 10
    c.place_window(); c.place_bubble()
    x0, y0, x1, y1 = c.bubble_rect
    vx, vy = c.view_pos(); ax, ay = c.anchor(); hx, hy = c.cell_point(c.head_col(), 0); hx, hy = vx - ax + hx, vy - ay + hy
    near = min(abs(hx - x0), abs(hx - x1)) < 60 * c.s and (abs(hy - y1) < 50 * c.s or abs(hy - y0) < 50 * c.s)
    ok(near and x0 >= L and x1 <= R, f"bubble khi ở {place}: sát đầu con vật, trong màn hình ({round(x0)}-{round(x1)}, đầu {round(hx)},{round(hy)})")
c.place = "floor"; c.fy = float(B)
# cỡ bubble và chữ
import bubbles
b0 = bubbles.render("Thử cỡ chữ nha", "cat", 1.0, text_scale=1.0)[0]
b1 = bubbles.render("Thử cỡ chữ nha", "cat", 1.0, text_scale=1.3)[0]
b2 = bubbles.render("Thử cỡ chữ nha", "cat", 0.6, text_scale=1.0)[0]
ok(b1.width > b0.width and b1.height >= b0.height and b2.width < b0.width, f"cỡ chữ/bubble đổi kích thước: {b0.size} -> chữ 130% {b1.size}, bubble 60% {b2.size}")
S.set("general.text_scale", 1.2); ok(json.loads((tmp / "settings.json").read_text("utf-8"))["general"]["text_scale"] == 1.2, "lưu cỡ chữ vào settings.json")
# FPS thật
S.set("general.fps", 60); S.set("general.show_fps", True)
for p in st.pets: p.say(p.line("idle"), 200)
t_end = time.perf_counter() + 4
def stop():
    st.root.quit()
st.root.after(4000, stop); st.root.mainloop()
ok(CI or st.fps_value >= 50, f"60 FPS mục tiêu: đo được {st.fps_value:.0f} fps, vẽ 4 con {st.draw_ms:.2f} ms/khung")
ok(st.draw_ms < 8, "vẽ 4 con dưới 8 ms mỗi khung")
# ảnh
from PIL import ImageGrab
for p in st.pets:
    p.fx = left + 250 + st.pets.index(p) * 260; p.prev = (p.fx, p.fy); p.place = "floor"; p.fy = float(bottom); p.act, p.until = "sit", p.t + 50
    p.say(p.line("idle"), 100)
st.root.after(1500, st.root.quit); st.root.mainloop()
for p in st.pets:
    print("  ", p.sp.KEY, p.place, p.act, round(p.fx), round(p.fy), "hidden", p.hidden_until, getattr(p, "hidden_in_claude", False), p.root.winfo_viewable(), p.root.winfo_rootx(), p.root.winfo_rooty())
ImageGrab.grab(bbox=(left, bottom - 330, left + 1400, bottom), all_screens=True).save(OUT / "pm_pets.png")
sw = st.settings_win; w = sw.win
w.attributes("-topmost", True); w.lift()
for key in ("general", "pets", "behavior", "fun", "reminders", "claude"):
    sw.show_page(key); st.root.update(); time.sleep(0.4); st.root.update()
    ImageGrab.grab(bbox=(w.winfo_rootx(), w.winfo_rooty(), w.winfo_rootx() + w.winfo_width(), w.winfo_rooty() + w.winfo_height()), all_screens=True).save(OUT / f"set_{key}.png")
sw.show_page("reminders"); st.root.update()
import settings_ui
nb = [w for w in sw.content.winfo_children()[0].winfo_children() for w in w.winfo_children() for w in w.winfo_children() if isinstance(w, settings_ui.NumberBox)][0]
nb.var.set("37"); nb.commit(); ok(S.get("reminders.break_minutes") == 37, "gõ 37 phút nhắc nghỉ: lưu đúng")
nb.var.set("999"); nb.commit(); ok(S.get("reminders.break_minutes") == 240, "gõ 999: giới hạn 240")
nb.bump(-1); ok(S.get("reminders.break_minutes") == 235, "bấm −: 235")
w.attributes("-topmost", True); w.lift(); st.root.update(); time.sleep(0.3); st.root.update()
ImageGrab.grab(bbox=(w.winfo_rootx(), w.winfo_rooty(), w.winfo_rootx() + w.winfo_width(), w.winfo_rooty() + w.winfo_height()), all_screens=True).save(OUT / "set_reminders.png")
# thao tác: công tắc, nút chọn
sw.show_page("behavior"); st.root.update()
import settings_ui
tg = [x for x in sw.content.winfo_children()[0].winfo_children() for x in x.winfo_children() for x in x.winfo_children() if isinstance(x, settings_ui.Toggle)]
before = S.get("behavior.climb_walls"); tg[0].flip(); ok(S.get("behavior.climb_walls") == (not before), f"bấm công tắc đổi cài đặt ({len(tg)} công tắc)")
print(f"--- {ok_n[0]} đạt, {ok_n[1]} lỗi")
EXIT = 1 if ok_n[1] else 0
st.quit()
sys.exit(EXIT)
