"""Nối với mod pet-cat trong Claude qua file (giống mèo desktop cũ):
- đọc <data>/desktop-state.json: tâm trạng, câu nói, sự kiện (build_fail, tests_pass, ask, long_task, commit), lệnh quit;
- ghi <data>/desktop-events.json: số lần vuốt ve / cho ăn / chơi / nhảy vào Claude, bộ lông.
Thư mục <data> nhớ trong %APPDATA%\\PetMonitor\\link.txt (mod truyền khi mở app).
"""
import time
from pathlib import Path

from store import HOME_DIR, read_json, write_json

LINK_FILE = HOME_DIR / "link.txt"
DEFAULT_DATA = Path.home() / ".claude" / "plugins" / "data" / "pet-cat-inline"


def resolve_data_dir(args):
    HOME_DIR.mkdir(parents=True, exist_ok=True)
    paths = [a for a in args if not a.startswith("--")]
    if paths:
        d = Path(paths[0])
        d.mkdir(parents=True, exist_ok=True)
        LINK_FILE.write_text(str(d), encoding="utf-8")
        return d
    for f in (LINK_FILE, Path.home() / ".claude" / "pet-cat-desktop" / "link.txt"):
        if f.exists():
            d = Path(f.read_text(encoding="utf-8-sig").strip())
            if d.exists():
                return d
    return DEFAULT_DATA if DEFAULT_DATA.exists() else HOME_DIR


class ClaudeLink:
    def __init__(self, stage, data_dir):
        self.stage = stage
        self.started_ms = time.time() * 1000
        self.set_dir(Path(data_dir))

    def set_dir(self, d):
        self.data_dir = d
        self.state_file = d / "desktop-state.json"
        self.events_file = d / "desktop-events.json"
        self.state_mtime = 0.0
        self.events = read_json(self.events_file) or {"pets": 0, "feeds": 0}
        try:
            self.link_mtime = LINK_FILE.stat().st_mtime
        except OSError:
            self.link_mtime = 0.0

    def check_link(self):
        try:
            mtime = LINK_FILE.stat().st_mtime
        except OSError:
            return
        if mtime == self.link_mtime:
            return
        self.link_mtime = mtime
        try:
            d = Path(LINK_FILE.read_text(encoding="utf-8-sig").strip())
        except OSError:
            return
        if d.exists() and d != self.data_dir:
            self.set_dir(d)

    def bump(self, key, value=None):
        self.events = read_json(self.events_file) or self.events
        self.events[key] = value if value is not None else int(self.events.get(key, 0)) + 1
        try:
            write_json(self.events_file, self.events)
        except OSError:
            pass

    def poll(self, pet):
        """Gọi mỗi giây cho con chính."""
        self.check_link()
        try:
            mtime = self.state_file.stat().st_mtime
        except OSError:
            return
        if mtime == self.state_mtime:
            self.check_stale(pet)
            return
        self.state_mtime = mtime
        st = read_json(self.state_file)
        if not isinstance(st, dict):
            return
        updated = float(st.get("updatedAt", 0))
        if st.get("quit") and updated > self.started_ms:
            self.stage.quit()
            return
        pet.mood = str(st.get("mood", "idle"))
        pet.updated = updated
        ev = st.get("event")
        if isinstance(ev, dict) and ev.get("id") != getattr(pet, "event_id", None):
            fresh = time.time() * 1000 - float(ev.get("id", 0)) < 60_000
            pet.event_id = ev.get("id")
            if fresh:
                pet.claude_event = str(ev.get("type"))
        say_id = st.get("sayId")
        if say_id != pet.say_id:
            first = pet.say_id is None
            pet.say_id = say_id
            if st.get("say") and not first:
                pet.say(str(st["say"]).replace(str(st.get("name", "")), pet.name) if st.get("name") else str(st["say"]))
        self.check_stale(pet)

    def check_stale(self, pet):
        if time.time() * 1000 - getattr(pet, "updated", 0) > 15 * 60_000:
            pet.mood = "idle"
