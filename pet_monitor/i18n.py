"""Ngôn ngữ: tiếng Việt (gốc trong code) và tiếng Anh.

tr(text) dịch một câu tiếng Việt sang ngôn ngữ đang chọn: tra đúng câu, không có thì thử các mẫu có số
(ví dụ "Sau 50 phút"). Câu không có bản dịch thì giữ nguyên. Lời thoại riêng từng loài nằm trong species/.
"""
import re

LANGS = {"vi": "Tiếng Việt", "en": "English"}
lang = "vi"


def set_lang(code):
    global lang
    lang = code if code in LANGS else "vi"


EN = {
    # Menu chuột phải
    "Vuốt ve": "Pet", "Cho ăn": "Feed", "Đi ngủ": "Nap", "Thoát": "Quit", "Cài đặt": "Settings",
    "Ẩn 10 phút": "Hide for 10 min", "Thêm con vật": "Add a pet", "Bỏ con này": "Remove this pet",
    "Thả cuộn len": "Drop a yarn ball", "Thả chuột đồ chơi": "Drop a toy mouse", "Thả bóng": "Drop a ball",
    "Cất đồ chơi": "Put toys away", "Đồ chơi": "Toys", "Hẹn giờ": "Timer", "Hủy hẹn giờ": "Cancel timer",
    "Nhắc nghỉ": "Break reminder", "Tắt": "Off", "Thời tiết: đặt thành phố…": "Weather: set city…",
    "Chọn cửa sổ Claude…": "Pick Claude window…",
    # Nhãn tính năng
    "Nhắc nghỉ ngơi": "Break reminder", "Phản ứng với Claude": "React to Claude", "Nhảy vào cửa sổ Claude": "Jump into Claude",
    "Đuổi con trỏ": "Chase the cursor", "Báo pin và hẹn giờ": "Battery and timer", "Đẩy cửa sổ": "Push windows",
    "Mũ theo giờ và mùa": "Seasonal hats", "Gõ phím theo bạn": "Type along",
    # Nhắc nghỉ
    "Ừ, 10 phút nữa {name} nhắc lại nha": "OK, {name} will remind you in 10 min",
    "Giỏi lắm! Nghỉ ngơi xong rồi, làm tiếp nào~": "Well done! Rested up, back to work~",
    "Nghỉ 5 phút nha!": "Take a 5 min break!", "bấm vào đây để hoãn 10 phút": "click here to snooze 10 min",
    # Claude
    "Cửa sổ Claude": "Claude window", "Từ khóa trong tiêu đề cửa sổ Claude:": "Keyword in the Claude window title:",
    "Về rồi nè! Trong đó vui ghê": "I'm back! That was fun", "Nhảy ra nè~": "Hopping out~",
    "Chơi trong Claude xong rồi!": "Done playing in Claude!", "Ơ, Claude kìa! Cho vào chơi với~": "Ooh, Claude! Let me in~",
    # Đuổi con trỏ
    "Á! Gì vậy!": "Eek! What's that!", "Hoảng quá!": "So scary!", "Đừng lắc nữa mà!": "Stop shaking!",
    "Rình… rình…": "Stalking… stalking…", "Bắt được con trỏ nè!": "Got the cursor!", "Đứng yên đó!": "Hold still!",
    # Hẹn giờ, pin
    "Ừ, tắt chuông rồi~": "OK, bell off~",
    # Đẩy cửa sổ
    "Hự… đẩy nè!": "Hnng… push!", "Dịch qua chút coi~": "Scoot over a bit~", "Cửa sổ này nằm sai chỗ rồi": "This window is in the wrong spot",
    # Thời tiết
    "Thời tiết": "Weather", "Thành phố của bạn (vd: Hà Nội, Đà Nẵng):": "Your city (e.g. London, Hanoi):",
    # Đồ chơi
    "Ồ! Đồ chơi kìa!": "Ooh! A toy!", "Chuột! Chuột!": "Mouse! Mouse!", "Chơi mệt rồi… ngủ chút": "All played out… nap time",
    "Hết hứng rồi, nằm đây thôi": "Bored now, just lying here", "Bắt được rồi!": "Caught it!", "Đá nè!": "Kick!",
    "Hehe~": "Hehe~", "Bóng! Bóng!": "Ball! Ball!", "Tha về cho bạn nè!": "Brought it back for you!",
    # Lời chào
    "Khuya rồi đó, ngủ sớm nha": "It's late, get some sleep", "Chào buổi sáng! {name} đây~": "Good morning! {name} here~",
    "Ăn trưa chưa đó?": "Had lunch yet?", "Chiều rồi, cố lên!": "Afternoon already, keep going!",
    "Tối rồi, {name} ở đây với bạn": "Evening now, {name} is here with you", "Đã cập nhật bản mới~": "Updated to the new version~",
    # Tương tác
    "{name} ơi, chơi đuổi bắt không?": "{name}, wanna play tag?", "Đuổi theo nè!": "Catch me!",
    "Ngủ chung cho ấm~": "Napping together~", "Chào bạn mới!": "Hi new friend!",
    "Cỡ thế này được chưa?": "Is this size OK?",
    "Số phút khác…": "Other minutes…",
    "Có Pet Monitor {v} mới! Bấm icon ở khay để tải.": "Pet Monitor {v} is out! Click the tray icon to get it.",
    "Đặt tên": "Rename", "Tên mới:": "New name:", "Cửa sổ Claude": "Claude window",
    "Từ khóa trong tiêu đề cửa sổ Claude:": "A word in the Claude window title:", "Thời tiết": "Weather",
    "Thành phố của bạn (vd: Hà Nội, Đà Nẵng):": "Your city (e.g. London, Hanoi):",
    "Tính năng \"{f}\" bị lỗi nên đã tắt. Xem Cài đặt > Nhật ký lỗi.": "\"{f}\" hit an error and was turned off. See Settings > Error log.", "Đặt tên…": "Rename…", "Đặt tên": "Rename", "Tên mới:": "New name:",
    "Từ giờ gọi mình là {name} nha!": "Call me {name} from now on!",
}
PATTERNS = [
    (r"^Sau (\d+) phút$", "After {0} min"),
    (r"^(\d+) phút$", "{0} min"),
    (r"^(\d+) phút \(Pomodoro\)$", "{0} min (Pomodoro)"),
    (r"^Hẹn (\d+) phút nha, (.+) canh giờ cho!$", "Timer set for {0} min, {1} is keeping watch!"),
    (r"^Reng reng! Hết (\d+) phút rồi!$", "Ring ring! {0} min are up!"),
    (r"^Pin còn (\d+)% thôi, cắm sạc đi nè!$", "Only {0}% battery left, plug in!"),
]
_compiled = [(re.compile(p), t) for p, t in PATTERNS]


def tr(text):
    if lang == "vi" or not text:
        return text
    hit = EN.get(text)
    if hit is not None:
        return hit
    for rx, tmpl in _compiled:
        m = rx.match(text)
        if m:
            return tmpl.format(*m.groups())
    return text


# --- Chữ của cửa sổ Cài đặt và khay hệ thống ---
UI = {
    "vi": {
        "title": "Pet Monitor - Cài đặt", "general": "Chung", "pets": "Thú cưng", "behavior": "Hành vi", "fun": "Vui chơi",
        "reminders": "Nhắc nhở", "claude": "Claude và thời tiết", "language": "Ngôn ngữ", "fps": "Khung hình mỗi giây (FPS)",
        "show_fps": "Hiện số FPS", "battery_saver": "Chạy pin thì giảm còn 30 FPS", "autostart": "Tự chạy cùng Windows",
        "interact": "Các con vật chơi với nhau", "interact_min": "Khi có ít nhất (con)", "scale": "Kích thước", "bubble_scale": "Cỡ bong bóng thoại", "text_scale": "Cỡ chữ trong bong bóng",
        "species": "Loài", "name": "Tên", "skin": "Bộ lông", "babies": "Con non", "remove": "Bỏ", "add": "Thêm con vật",
        "max_pets": "Tối đa 4 con", "main_pet": "nối với Claude",
        "climb_walls": "Leo tường và trần (mèo)", "climb_windows": "Nhảy lên / leo mép cửa sổ", "throw": "Cho ném",
        "cursor_chase": "Đuổi con trỏ", "typing": "Gõ phím theo bạn", "push_windows": "Đẩy cửa sổ (có thể gây phiền)",
        "idle_chat": "Nói vu vơ", "effects": "Hiệu ứng (tim, sao, bụi)", "toys": "Đồ chơi", "seasons": "Mũ theo giờ và mùa",
        "break_reminder": "Nhắc nghỉ ngơi", "break_minutes": "Nhắc sau (phút)", "notify": "Báo pin yếu và hẹn giờ",
        "claude_events": "Phản ứng với việc Claude làm", "claude_sync": "Nhảy vào cửa sổ Claude",
        "claude_title": "Từ khóa tên cửa sổ Claude", "weather": "Thời tiết (cần mạng, Open-Meteo)", "weather_city": "Thành phố",
        "reset": "Khôi phục mặc định", "close": "Đóng", "saved": "Đã lưu", "version": "Phiên bản",
        "tray_show": "Hiện / Ẩn", "tray_pause": "Tạm dừng 30 phút", "tray_settings": "Cài đặt…", "tray_quit": "Thoát", "tray_update": "Tải bản {v} mới…",
    "update_check": "Báo khi có bản mới", "h_update_check": "Mỗi ngày hỏi GitHub một lần, không gửi thông tin gì của bạn",
    },
    "en": {
        "title": "Pet Monitor - Settings", "general": "General", "pets": "Pets", "behavior": "Behavior", "fun": "Fun",
        "reminders": "Reminders", "claude": "Claude & weather", "language": "Language", "fps": "Frames per second (FPS)",
        "show_fps": "Show FPS counter", "battery_saver": "Drop to 30 FPS on battery", "autostart": "Start with Windows",
        "interact": "Pets play with each other", "interact_min": "When there are at least (pets)", "scale": "Size", "bubble_scale": "Speech bubble size", "text_scale": "Bubble text size",
        "species": "Species", "name": "Name", "skin": "Coat", "babies": "Babies", "remove": "Remove", "add": "Add a pet",
        "max_pets": "Up to 4 pets", "main_pet": "linked to Claude",
        "climb_walls": "Climb walls and ceiling (cat)", "climb_windows": "Jump onto / climb window edges", "throw": "Allow throwing",
        "cursor_chase": "Chase the cursor", "typing": "Type along with you", "push_windows": "Push windows (can be annoying)",
        "idle_chat": "Idle chatter", "effects": "Effects (hearts, stars, dust)", "toys": "Toys", "seasons": "Seasonal hats",
        "break_reminder": "Break reminder", "break_minutes": "Remind after (min)", "notify": "Low battery and timer",
        "claude_events": "React to what Claude does", "claude_sync": "Jump into the Claude window",
        "claude_title": "Claude window title keyword", "weather": "Weather (needs internet, Open-Meteo)", "weather_city": "City",
        "reset": "Reset to defaults", "close": "Close", "saved": "Saved", "version": "Version",
        "tray_show": "Show / Hide", "tray_pause": "Pause 30 min", "tray_settings": "Settings…", "tray_quit": "Quit", "tray_update": "Get version {v}…",
    "update_check": "Tell me about new versions", "h_update_check": "Asks GitHub once a day; sends nothing about you",
    },
}


def ui(key):
    return UI.get(lang, UI["vi"]).get(key, UI["vi"].get(key, key))


def translate_menu(menu):
    """Dịch nhãn menu (đệ quy) theo ngôn ngữ đang chọn; nhớ nhãn gốc để đổi qua lại được."""
    import tkinter as tk
    orig = getattr(menu, "_orig_labels", {})
    try:
        end = menu.index("end")
    except tk.TclError:
        return
    if end is None:
        return
    for i in range(end + 1):
        kind = menu.type(i)
        if kind in ("separator", "tearoff"):
            continue
        label = menu.entrycget(i, "label")
        base = orig.get(i, label)
        orig[i] = base
        menu.entryconfigure(i, label=tr(base))
        if kind == "cascade":
            sub = menu.nametowidget(menu.entrycget(i, "menu"))
            translate_menu(sub)
    menu._orig_labels = orig


# --- Chữ thêm cho cửa sổ Cài đặt kiểu mới (phụ đề trang, tên thẻ, dòng giải thích dưới mỗi mục) ---
UI["vi"].update({
    "settings_word": "Cài đặt", "data_folder": "Mở thư mục dữ liệu", "error_log": "Nhật ký lỗi",
    "claude_hook": "Nối với Claude Code", "h_claude_hook": "Thêm hook vào ~/.claude/settings.json để con chính phản ứng theo việc Claude làm. Mở lại Claude Code sau khi cài.",
    "hook_add": "Cài hook", "hook_remove": "Gỡ hook", "hook_on": "Đã nối", "hook_added": "Đã cài hook, mở lại Claude Code nhé", "hook_removed": "Đã gỡ hook",
    "ok": "Đồng ý", "cancel": "Hủy", "on": "Bật", "off": "Tắt", "follow_all": "Theo chung",
    "make_main": "Đặt làm con chính", "own_settings": "Tùy chỉnh riêng", "undo": "Hoàn tác",
    "reset_q": "Khôi phục mặc định?", "reset_msg": "Mọi cài đặt trong trang \"{page}\" sẽ về như lúc mới cài. Bạn có thể hoàn tác ngay sau đó.",
    "reset_yes": "Khôi phục", "reset_done": "Đã khôi phục mặc định",
    "sub_general": "Ngôn ngữ, kích thước, hiệu năng và khởi động",
    "sub_pets": "Tối đa 4 con. Bấm vào tên để đổi. Con có dấu ★ nối với Claude",
    "sub_behavior": "Các con vật được phép làm gì trên màn hình",
    "sub_fun": "Lời nói, hiệu ứng và đồ chơi",
    "sub_reminders": "Nhắc bạn nghỉ ngơi, báo pin và hẹn giờ",
    "sub_claude": "Phản ứng theo việc Claude làm, và thời tiết nơi bạn ở",
    "c_quiet": "Không làm phiền", "quiet_typing": "Im lặng khi bạn đang gõ",
    "h_quiet_typing": "Không nói vu vơ lúc bạn gõ phím; câu quan trọng vẫn báo",
    "quiet_dnd": "Theo chế độ Không làm phiền của Windows", "h_quiet_dnd": "Cả khi đang trình chiếu",
    "quiet_hours": "Giờ yên lặng", "h_quiet_hours": "Mỗi ngày, trong khoảng giờ bên dưới",
    "quiet_span": "Khoảng giờ", "h_quiet_span": "Qua nửa đêm được, vd 22:00 đến 07:00", "from": "Từ", "to": "đến",
    "quiet_mode": "Lúc không làm phiền", "h_quiet_mode": "Im lặng: vẫn đi lại, không nói, hoãn nhắc nghỉ",
    "mode_silent": "Im lặng", "mode_hide": "Ẩn hẳn",
    "c_display": "Hiển thị", "c_perf": "Hiệu năng", "c_together": "Chơi cùng nhau", "c_system": "Hệ thống",
    "c_weather": "Thời tiết",
    "language": "Ngôn ngữ", "scale": "Kích thước con vật", "fps": "Số khung hình mỗi giây",
    "h_bubble_scale": "Kéo để xem thử ngay trên con chính", "h_text_scale": "Chỉ đổi chữ, khung tự giãn theo",
    "h_fps": "Cao thì mượt hơn, tốn máy hơn một chút", "h_battery_saver": "Đỡ hao pin laptop",
    "h_show_fps": "Ô nhỏ ở góc trên trái màn hình",
    "h_interact": "Đuổi bắt, đánh hơi, hót, ngủ chung…", "h_autostart": "Mở Pet Monitor khi bật máy",
    "welcome": "Chào mừng đến với Pet Monitor!", "welcome_ask": "Bạn có muốn Pet Monitor tự mở mỗi khi bật máy không?",
    "welcome_hint": "Đổi lại lúc nào cũng được trong Cài đặt > Chung.", "welcome_yes": "Có, tự mở", "welcome_no": "Không, cảm ơn",
    "hide_fullscreen": "Ẩn khi có app toàn màn hình", "h_hide_fullscreen": "Game, video, trình chiếu… thú cưng tự ẩn, thoát ra thì hiện lại",
    "climb_walls": "Leo tường và trần", "h_climb_walls": "Chỉ mèo leo được",
    "climb_windows": "Nhảy lên mép cửa sổ", "h_climb_windows": "Đứng hoặc đậu trên thanh tiêu đề cửa sổ",
    "throw": "Cho cầm ném", "h_throw": "Kéo rồi thả nhanh để ném; ném nhiều quá sẽ dỗi",
    "h_cursor_chase": "Rình và vồ con trỏ chuột khi rảnh", "h_typing": "Ngồi gõ phím khi bạn đang gõ",
    "push_windows": "Đẩy cửa sổ", "h_push_windows": "Thỉnh thoảng đẩy nhẹ cửa sổ. Có thể gây phiền",
    "h_idle_chat": "Thỉnh thoảng nói một câu vu vơ", "h_effects": "Tim, sao, bụi khi vuốt ve, chạy, nhảy",
    "h_toys": "Thả len, bóng, chuột đồ chơi từ menu chuột phải", "h_seasons": "Mũ Noel, Tết, sinh nhật…",
    "h_break_reminder": "Nhắc đứng dậy vươn vai khi bạn ngồi lâu", "break_minutes": "Nhắc sau (phút)",
    "h_notify": "Báo khi pin yếu, chuông khi hết giờ hẹn", "minutes": "phút",
    "h_break_minutes": "Gõ số phút (5–240) hoặc bấm − / +",
    "h_claude_events": "Vui khi test qua, lo khi build lỗi, hỏi khi Claude chờ bạn",
    "h_claude_sync": "Thỉnh thoảng nhảy vào cửa sổ Claude chơi", "h_claude_title": "Để nhận ra cửa sổ Claude",
    "weather": "Thời tiết", "h_weather": "Mưa thì che ô, nóng thì quạt (cần mạng, Open-Meteo)",
    "weather_city": "Thành phố",
})
UI["en"].update({
    "settings_word": "Settings", "data_folder": "Open data folder", "error_log": "Error log",
    "claude_hook": "Connect to Claude Code", "h_claude_hook": "Adds hooks to ~/.claude/settings.json so the main pet reacts to what Claude does. Restart Claude Code afterwards.",
    "hook_add": "Add hooks", "hook_remove": "Remove hooks", "hook_on": "Connected", "hook_added": "Hooks added, restart Claude Code", "hook_removed": "Hooks removed",
    "ok": "OK", "cancel": "Cancel", "on": "On", "off": "Off", "follow_all": "Same as all",
    "make_main": "Make main pet", "own_settings": "Own settings", "undo": "Undo",
    "reset_q": "Restore defaults?", "reset_msg": "Every setting on the \"{page}\" page goes back to how it was after install. You can undo right after.",
    "reset_yes": "Restore", "reset_done": "Defaults restored",
    "sub_general": "Language, size, performance and startup",
    "sub_pets": "Up to 4 pets. Click a name to rename. The ★ pet is linked to Claude",
    "sub_behavior": "What your pets may do on the screen",
    "sub_fun": "Chatter, effects and toys",
    "sub_reminders": "Break reminders, battery alerts and timers",
    "sub_claude": "React to what Claude does, and your local weather",
    "c_quiet": "Do not disturb", "quiet_typing": "Stay quiet while you type",
    "h_quiet_typing": "No idle chatter while you are typing; important messages still show",
    "quiet_dnd": "Follow Windows Do not disturb", "h_quiet_dnd": "Also while presenting",
    "quiet_hours": "Quiet hours", "h_quiet_hours": "Every day, in the time range below",
    "quiet_span": "Time range", "h_quiet_span": "Can cross midnight, e.g. 22:00 to 07:00", "from": "From", "to": "to",
    "quiet_mode": "While not disturbing", "h_quiet_mode": "Silent: pets still roam, say nothing, breaks wait",
    "mode_silent": "Silent", "mode_hide": "Hide",
    "c_display": "Display", "c_perf": "Performance", "c_together": "Playing together", "c_system": "System",
    "c_weather": "Weather",
    "language": "Language", "scale": "Pet size", "fps": "Frames per second",
    "h_bubble_scale": "Drag to preview it on the main pet", "h_text_scale": "Text only, the bubble grows to fit",
    "h_fps": "Higher is smoother, uses a little more CPU", "h_battery_saver": "Saves laptop battery",
    "h_show_fps": "Small badge in the top-left corner",
    "h_interact": "Chasing, sniffing, singing, napping together…", "h_autostart": "Open Pet Monitor when you sign in",
    "welcome": "Welcome to Pet Monitor!", "welcome_ask": "Would you like Pet Monitor to open when you sign in to Windows?",
    "welcome_hint": "You can change this any time in Settings > General.", "welcome_yes": "Yes, open at sign-in", "welcome_no": "No, thanks",
    "hide_fullscreen": "Hide during full-screen apps", "h_hide_fullscreen": "Games, videos, slideshows… pets hide and come back after",
    "climb_walls": "Climb walls and ceiling", "h_climb_walls": "Cats only",
    "climb_windows": "Jump onto window edges", "h_climb_windows": "Stand or perch on window title bars",
    "throw": "Allow throwing", "h_throw": "Drag and release fast to throw; too much and they sulk",
    "h_cursor_chase": "Stalk and pounce on the mouse cursor", "h_typing": "Type along while you type",
    "push_windows": "Push windows", "h_push_windows": "Nudges windows now and then. Can be annoying",
    "h_idle_chat": "Says something random now and then", "h_effects": "Hearts, stars and dust",
    "h_toys": "Drop yarn, balls and toy mice from the right-click menu", "h_seasons": "Christmas, New Year, birthday hats…",
    "h_break_reminder": "Reminds you to stretch after sitting a while", "break_minutes": "Remind after (min)",
    "h_notify": "Low battery alerts and timer bells", "minutes": "min",
    "h_break_minutes": "Type minutes (5–240) or use − / +",
    "h_claude_events": "Cheers when tests pass, worries when builds fail, asks when Claude waits",
    "h_claude_sync": "Sometimes hops into the Claude window to play", "h_claude_title": "Used to find the Claude window",
    "weather": "Weather", "h_weather": "Umbrella in rain, fan in heat (needs internet, Open-Meteo)",
    "weather_city": "City",
})
