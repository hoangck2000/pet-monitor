# Changelog

Mọi thay đổi đáng kể của Pet Monitor. Định dạng theo [Keep a Changelog](https://keepachangelog.com/),
phiên bản theo [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.2.0] - 2026-12-11

### Thêm
- Bộ cài `PetMonitor-<version>-setup.exe` (Inno Setup): cài cho riêng bạn, không cần quyền admin, gỡ được ở
  Settings > Apps; khi gỡ hỏi có xóa cài đặt / dữ liệu không (mặc định giữ). Release kèm `SHA256SUMS.txt`.
- Nối với Claude Code bằng hook chuẩn (Cài đặt > Claude > **Cài hook**, hoặc `PetMonitor.exe --setup-claude-hook`),
  không cần mod `pet-cat`.
- Báo khi có bản mới (hỏi GitHub mỗi ngày một lần, tắt được); menu khay có mục tải bản mới.
- Nhiều màn hình: con vật sống trên màn hình nó đang đứng, đi sang được màn hình kề bên.
- Cài đặt riêng từng con (leo cửa sổ, đuổi con trỏ, gõ phím, đẩy cửa sổ, nói vu vơ, hiệu ứng).
- Đổi thứ tự con vật (↑ ↓) và chọn con chính nối với Claude (**Đặt làm con chính**).
- Tự ẩn khi có app toàn màn hình (game, video, trình chiếu), chỉ ở màn hình có app đó.
- Không làm phiền (Cài đặt > Chung): im lặng khi bạn đang gõ (câu quan trọng vẫn báo), theo chế độ Không làm
  phiền / trình chiếu của Windows, và giờ yên lặng hằng ngày; chọn Im lặng (vẫn đi lại, hoãn nhắc nghỉ) hoặc Ẩn hẳn.
- Nhật ký lỗi `%APPDATA%\PetMonitor\logs\pet-monitor.log`; tính năng lỗi thì con chính báo và tự tắt.
- Hộp thoại chào mừng hỏi có tự chạy cùng Windows không (cài mới mặc định tắt).
- Điều khiển cửa sổ Cài đặt bằng bàn phím: Tab, Enter / Space, phím mũi tên, Esc để đóng.
- Khôi phục mặc định hỏi lại trước và có **Hoàn tác**.
- Bộ test trong `tests/`, chạy trên GitHub Actions trước mỗi lần build.

### Đổi
- Công tắc và thanh trượt vẽ mịn (khử răng cưa) thay cho hình Tk răng cưa.
- Hộp thoại Đặt tên, chọn cửa sổ Claude, nhập thành phố dùng giao diện mới thay cho hộp thoại Tk xám.
- Chữ gợi ý trong Cài đặt to và đậm hơn.
- Đổi ngôn ngữ thì tên mặc định đổi theo (Mưa ↔ Misty); tên tự đặt giữ nguyên.
- Mũ lễ hội mặc định tắt với bản cài mới.
- Nền tối: bóng dưới chân thành quầng sáng nhạt để còn thấy.
- Hiệu năng: chỉ vẽ lại con vật khi hình đổi; khi ẩn hết thì chạy 5 FPS; chỉ xin hẹn giờ 1 ms khi cắm sạc.

### Sửa
- Ô số con non bị cắt mất nút "+" ở các dòng có nút Bỏ.
- Bộ lông không thuộc loài (sửa tay `settings.json`) hiện tên lạ.

## [1.1.0] - 2026-12-11

### Thêm
- Bóng đổ cho bong bóng thoại, chữ và con vật; hiệu ứng cho mọi loài.
- Tên mặc định theo loài, đổi tên từ menu; số phút nhắc nghỉ nhập tự do (5–240).
- Cửa sổ Cài đặt thiết kế lại, có icon; README tiếng Anh.

### Sửa
- Đuôi bong bóng đúng hướng khi leo tường / bò trần.
- Không để file thừa trong thư mục Startup (hết hộp thoại "Open with" lúc bật máy).

## [1.0.0] - 2026-12-11

- Bản đầu tiên: 5 loài, tối đa 4 con, chơi với nhau, nhắc nghỉ, thời tiết, nối Claude Code qua mod `pet-cat`,
  icon khay hệ thống, tiếng Việt / English.

[Unreleased]: https://github.com/hoangck2000/pet-monitor/compare/v1.2.0...HEAD
[1.2.0]: https://github.com/hoangck2000/pet-monitor/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/hoangck2000/pet-monitor/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/hoangck2000/pet-monitor/releases/tag/v1.0.0
