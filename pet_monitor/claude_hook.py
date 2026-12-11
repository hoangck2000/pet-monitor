"""Nối Pet Monitor với Claude Code qua hooks chuẩn (không cần mod pet-cat).

Claude Code gọi `PetMonitor.exe --claude-hook` (hoặc `pythonw PetMonitor.pyw --claude-hook`) ở các sự kiện:
UserPromptSubmit, PostToolUse, PostToolUseFailure, Notification, Stop, SessionEnd; JSON của sự kiện đi qua stdin.
Hook ghi <data>/desktop-state.json (đúng dạng mod pet-cat ghi) để con chính đổi tâm trạng / phản ứng:
  - gửi câu hỏi -> think; đọc / tìm file -> read; sửa file -> type; chạy lệnh -> run; lỗi -> oops; xong -> happy
  - sự kiện: tests_pass / build_fail (đoán từ lệnh và kết quả), commit (git commit), ask (Claude chờ bạn),
    long_task (một lượt làm quá 10 phút)
Hook luôn thoát nhanh, không in gì, không bao giờ làm hỏng lượt của Claude (lỗi thì bỏ qua).

Cài / gỡ:  PetMonitor.exe --setup-claude-hook [--remove] [--dry-run]
  sửa ~/.claude/settings.json (chép bản cũ thành settings.json.bak-<giờ> trước khi ghi).
"""
import json
import os
import re
import sys
import time
from pathlib import Path

from store import HOME_DIR, read_json, write_json

EVENTS = ("UserPromptSubmit", "PostToolUse", "PostToolUseFailure", "Notification", "Stop", "SessionEnd")
MARK = "--claude-hook"
SETTINGS = Path.home() / ".claude" / "settings.json"
TOOL_MOOD = {"Read": "read", "Grep": "read", "Glob": "read", "WebFetch": "read", "WebSearch": "read",
             "Edit": "type", "MultiEdit": "type", "Write": "type", "NotebookEdit": "type", "Bash": "run",
             "PowerShell": "run"}
TEST_CMD = re.compile(r"\b(pytest|unittest|jest|vitest|mocha|npm (run )?test|yarn test|pnpm test|go test|cargo test|"
                      r"dotnet test|mvn test|gradle\w* test|phpunit|rspec|ctest)\b", re.I)
BUILD_CMD = re.compile(r"\b(npm run build|yarn build|pnpm build|tsc\b|cargo build|go build|dotnet build|make\b|"
                       r"gradle\w* (build|assemble)|mvn (package|compile|install)|pyinstaller|build\.ps1|msbuild)", re.I)
FAILED = re.compile(r"\b\d+ (failed|failing|errors?)\b|\bFAILED\b|\bFAIL\b|error(\[| TS\d|:)|BUILD FAILURE|"
                    r"Traceback \(most recent call last\)", re.I)
PASSED = re.compile(r"\b\d+ (passed|passing)\b|\bOK\b|All tests passed|BUILD SUCCESS|tests? passed", re.I)


def data_dir():
    """Thư mục app đang đọc: theo link.txt nếu có, không thì %APPDATA%\\PetMonitor."""
    link = HOME_DIR / "link.txt"
    try:
        d = Path(link.read_text(encoding="utf-8-sig").strip())
        if d.exists():
            return d
    except OSError:
        pass
    return HOME_DIR


def read_stdin():
    """Đọc stdin cả khi chạy bằng exe không có console (sys.stdin là None)."""
    if sys.stdin is not None:
        try:
            return sys.stdin.read()
        except (OSError, ValueError):
            pass
    try:
        import msvcrt  # noqa: F401
        with os.fdopen(0, "rb", closefd=False) as f:
            return f.read().decode("utf-8", "replace")
    except Exception:
        pass
    import ctypes
    k32 = ctypes.windll.kernel32
    h = k32.GetStdHandle(-10)
    out, buf, n = b"", ctypes.create_string_buffer(65536), ctypes.c_ulong(0)
    while h and k32.ReadFile(h, buf, 65536, ctypes.byref(n), None) and n.value:
        out += buf.raw[:n.value]
    return out.decode("utf-8", "replace")


def text_of(resp):
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        return "\n".join(str(resp.get(k, "")) for k in ("stdout", "stderr", "output", "error", "content"))
    return str(resp or "")


def exit_code(resp):
    if isinstance(resp, dict):
        for k in ("exit_code", "exitCode", "returncode", "code"):
            if isinstance(resp.get(k), int):
                return resp[k]
        if resp.get("interrupted") or resp.get("is_error"):
            return 1
    return None


def classify(ev):
    """(mood, event) từ một sự kiện hook; None khi không đổi gì."""
    name = ev.get("hook_event_name", "")
    tool = ev.get("tool_name", "")
    if name == "UserPromptSubmit":
        return "think", None
    if name == "Notification":
        return "think", "ask"
    if name == "Stop":
        return "happy", None
    if name == "SessionEnd":
        return "idle", None
    if name == "PostToolUseFailure":
        return "oops", None
    if name != "PostToolUse":
        return None, None
    mood = TOOL_MOOD.get(tool, "think")
    if tool not in ("Bash", "PowerShell"):
        return mood, None
    cmd = str((ev.get("tool_input") or {}).get("command", ""))
    resp = ev.get("tool_response")
    out, code = text_of(resp), exit_code(resp)
    bad = code not in (None, 0) or bool(FAILED.search(out))
    if re.search(r"\bgit\s+commit\b", cmd) and not bad:
        return "happy", "commit"
    if TEST_CMD.search(cmd):
        if bad:
            return "oops", "build_fail"
        if code == 0 or PASSED.search(out):
            return "happy", "tests_pass"
    if BUILD_CMD.search(cmd) and bad:
        return "oops", "build_fail"
    return ("oops" if code not in (None, 0) else mood), None


def handle(raw, now_ms=None):
    """Xử lý một sự kiện; trả về trạng thái đã ghi (để test)."""
    try:
        ev = json.loads(raw or "{}")
    except ValueError:
        return None
    if not isinstance(ev, dict):
        return None
    mood, event = classify(ev)
    if mood is None:
        return None
    now = now_ms or time.time() * 1000
    d = data_dir()
    path = d / "desktop-state.json"
    st = read_json(path)
    st = st if isinstance(st, dict) else {}
    if ev.get("hook_event_name") == "UserPromptSubmit":
        st["turnStart"], st["longSent"] = now, False
    elif mood in ("read", "type", "run", "think") and st.get("turnStart") and not st.get("longSent") \
            and now - float(st["turnStart"]) > 10 * 60_000:
        event, st["longSent"] = event or "long_task", True
    st["mood"], st["updatedAt"], st["source"] = mood, now, "claude-hook"
    st.pop("quit", None)
    if event:
        st["event"] = {"id": now, "type": event}
    d.mkdir(parents=True, exist_ok=True)
    write_json(path, st)
    return st


def run():
    try:
        handle(read_stdin())
    except Exception:
        pass  # không bao giờ chặn Claude


# ---------- cài / gỡ trong ~/.claude/settings.json ----------
def command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" {MARK}'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    entry = Path(__file__).resolve().parents[1] / "PetMonitor.pyw"
    return f'"{pyw if pyw.exists() else sys.executable}" "{entry}" {MARK}'


def is_ours(h):
    return isinstance(h, dict) and MARK in str(h.get("command", ""))


def setup(remove=False, dry_run=False, path=SETTINGS):
    """Thêm (hoặc gỡ) hook của Pet Monitor. Trả về danh sách việc đã / sẽ làm."""
    cfg = read_json(path) if path.exists() else {}
    if not isinstance(cfg, dict):
        return [("lỗi", f"{path} không phải JSON hợp lệ, không sửa")]
    hooks = cfg.setdefault("hooks", {})
    steps = []
    for name in EVENTS:
        groups = hooks.get(name) if isinstance(hooks.get(name), list) else []
        kept = []
        for g in groups:  # bỏ hook cũ của mình (đường dẫn exe có thể đã đổi)
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                inner = [h for h in g["hooks"] if not is_ours(h)]
                if inner:
                    kept.append({**g, "hooks": inner})
            else:
                kept.append(g)
        if len(kept) != len(groups) or any(isinstance(g, dict) and any(is_ours(h) for h in g.get("hooks", []))
                                           for g in groups):
            steps.append(("gỡ", name))
        if not remove:
            entry = {"hooks": [{"type": "command", "command": command(), "timeout": 5}]}
            if name in ("PostToolUse", "PostToolUseFailure"):
                entry["matcher"] = "*"
            kept.append(entry)
            steps.append(("thêm", name))
        if kept:
            hooks[name] = kept
        else:
            hooks.pop(name, None)
    if not hooks:
        cfg.pop("hooks", None)
    if dry_run:
        return steps
    if path.exists():
        bak = path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
        bak.write_bytes(path.read_bytes())
        steps.append(("sao lưu", str(bak)))
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, cfg)
    return steps


def installed(path=SETTINGS):
    cfg = read_json(path) if path.exists() else None
    hooks = cfg.get("hooks", {}) if isinstance(cfg, dict) else {}
    return any(is_ours(h) for groups in hooks.values() if isinstance(groups, list)
               for g in groups if isinstance(g, dict) for h in g.get("hooks", []) or [])
