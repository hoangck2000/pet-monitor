"""Pet Monitor - lưu trữ: cài đặt (settings.json, phiên bản 2, chia nhóm) và trạng thái lâu dài (pet-state.json).

Tất cả nằm trong %APPDATA%\\PetMonitor\\. File hỏng thì dùng mặc định và giữ bản hỏng dưới tên
*.broken-<thời điểm>.json (không xóa). Lần đầu chạy: chép cài đặt mèo cũ (~/.claude/pet-cat-desktop) sang.

Các tính năng gọi opt("toys"), set("toys", ...) bằng khóa phẳng như bản cũ; FLAT ánh xạ khóa phẳng sang
đường dẫn trong nhóm ("fun.toys"). Khóa riêng từng con vật (tên, loài, bộ lông...) nằm trong "pets".
"""
import copy
import json
import os
import sys
import time
from pathlib import Path

APP_NAME = "Pet Monitor"
APP_VERSION = "1.1.0"
HOME_DIR = Path(os.environ.get("APPDATA", Path.home())) / "PetMonitor"
OLD_DIR = Path.home() / ".claude" / "pet-cat-desktop"
SPECIES = ("cat", "dog", "rabbit", "bird", "hamster")
MAX_PETS = 4

DEFAULTS = {
    "version": 2,
    "general": {"language": "vi", "fps": 60, "show_fps": False, "battery_saver": True, "scale": 1.0,
                "autostart": False, "autostart_asked": False, "hide_fullscreen": True, "update_check": True,
                "quiet_typing": True, "quiet_dnd": True, "quiet_hours": False, "quiet_from": "22:00",
                "quiet_to": "07:00", "quiet_mode": "silent",
                "interact": True, "interact_min": 2, "bubble_scale": 0.8, "text_scale": 1.0},
    "pets": [{"id": "p1", "species": "cat", "name": "Mưa", "skin": "orange", "babies": 0, "claude": True,
              "over": {}}],  # over: cài đặt riêng của con này (ghi đè cài đặt chung)
    "behavior": {"climb_walls": True, "climb_windows": True, "throw": True, "cursor_chase": True, "typing": True,
                 "push_windows": False, "push_skip": []},
    "fun": {"idle_chat": True, "effects": True, "toys": True, "seasons": False},  # mũ lễ hội: tự bật nếu thích
    "reminders": {"break_reminder": True, "break_minutes": 50, "notify": True},
    "claude": {"claude_events": True, "claude_sync": True, "claude_title": "Claude"},
    "weather": {"weather": False, "weather_city": ""},
}
# Khóa phẳng (dùng trong code tính năng) -> nhóm
FLAT = {key: group for group, vals in DEFAULTS.items() if isinstance(vals, dict) for key in vals}


def log(msg):
    print(f"[pet-monitor] {msg}", file=sys.stderr)


def read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def write_json(path: Path, data):
    """Ghi nguyên tử: ghi ra file tạm rồi thay thế."""
    path = Path(path)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def keep_broken(path: Path):
    """Đổi tên file hỏng để giữ lại (không xóa)."""
    try:
        path.rename(path.with_name(f"{path.stem}.broken-{time.strftime('%Y%m%d-%H%M%S')}.json"))
    except OSError:
        pass


def migrate_v1(old: dict) -> dict:
    """settings.json phẳng của mèo cũ -> cấu trúc v2. Không bỏ giá trị nào đã biết."""
    new = copy.deepcopy(DEFAULTS)
    for key, value in old.items():
        if key in FLAT:
            new[FLAT[key]][key] = value
    pet = new["pets"][0]
    if isinstance(old.get("skin"), str):
        pet["skin"] = old["skin"]
    if old.get("kittens") is True:
        pet["babies"] = 1
    return new


def merge(defaults, data):
    """Trộn dữ liệu đọc được vào mặc định: giữ khóa lạ, bỏ giá trị sai kiểu."""
    out = copy.deepcopy(defaults)
    for k, v in data.items():
        d = defaults.get(k)
        if isinstance(d, dict) and isinstance(v, dict):
            out[k] = merge(d, v)
        elif d is None or type(v) is type(d) or (isinstance(d, (int, float)) and isinstance(v, (int, float))
                                                  and not isinstance(v, bool) and not isinstance(d, bool)):
            out[k] = v
    return out


def clean_pets(pets):
    good = []
    for i, p in enumerate(pets if isinstance(pets, list) else []):
        if not isinstance(p, dict):
            continue
        q = merge(DEFAULTS["pets"][0], p)
        q["claude"] = False
        if q["species"] not in SPECIES:
            q["species"] = "cat"
        q["babies"] = max(0, min(2, int(q["babies"])))
        q["over"] = {k: v for k, v in q.get("over", {}).items() if isinstance(v, bool)}
        try:  # bộ lông phải thuộc loài này (đổi loài bằng tay trong settings.json)
            import species
            skins = species.get(q["species"]).SKINS
            if q["skin"] not in skins:
                q["skin"] = next(iter(skins))
        except Exception:
            pass
        q["id"] = q.get("id") or f"p{i + 1}"
        good.append(q)
    good = good[:MAX_PETS] or copy.deepcopy(DEFAULTS["pets"])
    good[0]["claude"] = True  # con đầu tiên nối với Claude
    return good


class Settings:
    def __init__(self, path: Path = None, extra_defaults=None):
        self.path = Path(path or HOME_DIR / "settings.json")
        self.defaults = copy.deepcopy(DEFAULTS)
        for k, v in (extra_defaults or {}).items():  # tính năng thêm (addons) chưa có nhóm: cho vào "fun"
            if k not in FLAT:
                self.defaults["fun"][k] = v
                FLAT[k] = "fun"
        self.values = copy.deepcopy(self.defaults)
        self.mtime = None
        self.broken = False
        self.fresh = False      # chưa từng có settings.json (cài mới)
        self.migrated = False   # có chép cài đặt từ mèo desktop cũ
        self.listeners = []
        self.load()
        if not self.path.exists():
            self.save()

    def load(self):
        try:
            self.mtime = self.path.stat().st_mtime
        except OSError:
            self.mtime = None
            self.fresh = True
            self.values = self.first_run()
            return
        data = read_json(self.path)
        if not isinstance(data, dict):
            log(f"{self.path.name} không đọc được, dùng mặc định")
            self.values, self.broken = copy.deepcopy(self.defaults), True
            return
        if data.get("version") != 2:  # file kiểu cũ (phẳng)
            keep = self.path.with_name("settings.v1-backup.json")
            try:
                write_json(keep, data)
            except OSError:
                pass
            data = migrate_v1(data)
        self.broken = False
        self.values = merge(self.defaults, data)
        self.values["pets"] = clean_pets(data.get("pets", self.values["pets"]))

    def first_run(self):
        """Chưa có settings.json: lấy cài đặt mèo cũ nếu có."""
        old = read_json(OLD_DIR / "settings.json")
        if isinstance(old, dict):
            log("chép cài đặt từ mèo desktop cũ")
            self.migrated = True
            vals = merge(self.defaults, migrate_v1(old))
            vals["pets"] = clean_pets(vals["pets"])
            return vals
        return copy.deepcopy(self.defaults)

    def changed_on_disk(self):
        try:
            m = self.path.stat().st_mtime
        except OSError:
            m = None
        if m == self.mtime:
            return False
        self.load()
        self.notify()
        return True

    # --- khóa phẳng (dùng trong tính năng) hoặc "nhóm.khóa" ---
    def where(self, key):
        if "." in key:
            g, k = key.split(".", 1)
            return g, k
        return FLAT.get(key), key

    def get(self, key):
        g, k = self.where(key)
        if g is None:
            return self.values.get(k, self.defaults.get(k))
        return self.values.get(g, {}).get(k, self.defaults.get(g, {}).get(k))

    def set(self, key, value):
        g, k = self.where(key)
        if g is None:
            self.values[k] = value
        else:
            self.values.setdefault(g, {})[k] = value
        self.save()
        self.notify()

    def set_pets(self, pets):
        self.values["pets"] = clean_pets(pets)
        self.save()
        self.notify()

    def reset_group(self, group):
        self.values[group] = copy.deepcopy(self.defaults[group])
        self.save()
        self.notify()

    def notify(self):
        for fn in list(self.listeners):
            try:
                fn()
            except Exception as e:
                log(f"listener lỗi: {e!r}")

    def save(self):
        if self.broken and self.path.exists():
            keep_broken(self.path)
            self.broken = False
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            write_json(self.path, self.values)
            self.mtime = self.path.stat().st_mtime
        except OSError as e:
            log(f"không ghi được {self.path.name}: {e}")


class PetState:
    """Số liệu nhỏ lâu dài. Lưu mỗi 30 giây (khi có đổi) và lúc thoát."""

    def __init__(self, path: Path = None):
        self.path = Path(path or HOME_DIR / "pet-state.json")
        self.dirty = False
        if not self.path.exists() and (OLD_DIR / "pet-state.json").exists():
            data = read_json(OLD_DIR / "pet-state.json") or {}
        else:
            data = read_json(self.path) if self.path.exists() else {}
        if not isinstance(data, dict):
            log(f"{self.path.name} hỏng, giữ lại bản cũ và bắt đầu mới")
            keep_broken(self.path)
            data = {}
        self.data = {"version": 1, "stats": {}, "createdAt": time.time(), **data}
        self.session_start = time.time()

    def bump(self, key, n=1):
        stats = self.data.setdefault("stats", {})
        stats[key] = int(stats.get(key, 0)) + n
        self.dirty = True

    def save(self, force=False):
        now = time.time()
        self.bump("seconds_alive", int(now - self.session_start))
        self.session_start = now
        if not (self.dirty or force):
            return
        self.data["savedAt"] = now
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            write_json(self.path, self.data)
            self.dirty = False
        except OSError as e:
            log(f"không ghi được {self.path.name}: {e}")
