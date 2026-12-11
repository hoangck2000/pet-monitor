# Pet Monitor: thú cưng pixel (mèo, chó, thỏ, chim, hamster) đi lại trên màn hình Windows, nối với Claude.
# Chạy:  pythonw PetMonitor.pyw [thư_mục_dữ_liệu_Claude]   (mở app; đang chạy rồi thì mở cửa sổ Cài đặt)
#        python  PetMonitor.pyw --check                     (kiểm tra môi trường, không mở cửa sổ)
#        pythonw PetMonitor.pyw --settings                  (mở cửa sổ Cài đặt của app đang chạy)
#        pythonw PetMonitor.pyw --quit                      (tắt app đang chạy)
#        python  PetMonitor.pyw --autostart-dry-run         (xem việc sẽ làm với shortcut Startup, không làm gì)
#        python  PetMonitor.pyw --setup-claude-hook [--remove] [--dry-run]   (nối / gỡ hook Claude Code)
# Dữ liệu: %APPDATA%\PetMonitor\ (settings.json, pet-state.json, link.txt, control.json).
import ctypes
import sys
import time
from pathlib import Path

HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
sys.path.insert(0, str(HERE / "pet_monitor"))

from store import HOME_DIR, OLD_DIR, read_json, write_json  # noqa: E402

MUTEX = "Local\\PetMonitor"
OLD_MUTEX = "Local\\ClaudePetCatDesktop"
kernel32 = ctypes.windll.kernel32


def running(name=MUTEX):
    h = kernel32.OpenMutexW(0x00100000, False, name)
    if h:
        kernel32.CloseHandle(h)
    return bool(h)


def send(cmd, control=HOME_DIR / "control.json"):
    control.parent.mkdir(parents=True, exist_ok=True)
    write_json(control, {"cmd": cmd, "at": time.time() * 1000})


def stop_old_cat():
    """Mèo desktop cũ đang chạy: nhờ nó tự thoát (một lúc chỉ một app thú cưng)."""
    if running(OLD_MUTEX):
        send("quit", OLD_DIR / "control.json")
        for _ in range(50):
            if not running(OLD_MUTEX):
                break
            time.sleep(0.1)


def remember_location():
    """Ghi cách chạy app vào app.json để mod Claude (/pet desktop) mở đúng Pet Monitor."""
    if getattr(sys, "frozen", False):
        cmd = [sys.executable]
    else:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        cmd = [str(pyw if pyw.exists() else sys.executable), str(Path(__file__).resolve())]
    HOME_DIR.mkdir(parents=True, exist_ok=True)
    write_json(HOME_DIR / "app.json", {"cmd": cmd, "at": time.time() * 1000})


def main():
    args = sys.argv[1:]
    if "--claude-hook" in args:  # Claude Code gọi ở mỗi sự kiện: ghi trạng thái rồi thoát ngay
        import claude_hook
        claude_hook.run()
        return
    if "--setup-claude-hook" in args:  # thêm / gỡ hook trong ~/.claude/settings.json
        import claude_hook
        for step in claude_hook.setup(remove="--remove" in args, dry_run="--dry-run" in args):
            print(*step)
        return
    if "--check" in args:
        import claude_link
        import features
        import species
        from store import Settings
        print("home:", HOME_DIR)
        print("claude data:", claude_link.resolve_data_dir([]))
        print("species:", [s.KEY for s in species.all_species()])
        print("features:", [f.KEY for f in features.load()])
        print("settings ok:", isinstance(Settings().values, dict))
        return
    if "--autostart-dry-run" in args:
        import autostart
        for step in autostart.sync(True, dry_run=True):
            print(*step)
        return
    if "--quit" in args:
        send("quit")
        return
    if "--uninstall-cleanup" in args:  # bộ cài gọi khi gỡ: bỏ shortcut tự chạy (chuyển vào thư mục sao lưu)
        import autostart
        autostart.sync(False)
        return
    if running():  # đã chạy: mở Cài đặt (hoặc lệnh khác)
        send("open_settings" if "--settings" in args or not [a for a in args if not a.startswith("--")] else "show")
        if [a for a in args if not a.startswith("--")]:
            import claude_link
            claude_link.resolve_data_dir(args)  # ghi link.txt cho app đang chạy đọc
        return
    kernel32.CreateMutexW(None, False, MUTEX)
    import applog
    applog.setup()  # từ đây mọi lỗi ghi vào %APPDATA%\\PetMonitor\\logs\\pet-monitor.log
    # taskbar nhóm cửa sổ theo app này (icon Pet Monitor), không theo python.exe
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PetMonitor.App")
    remember_location()
    stop_old_cat()
    import claude_link
    from stage import Stage
    data = claude_link.resolve_data_dir(args)
    stage = Stage(data)
    if "--settings" in args:
        stage.open_settings()
    stage.run()


if __name__ == "__main__":
    main()
