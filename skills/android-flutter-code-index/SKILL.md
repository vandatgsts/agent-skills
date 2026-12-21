---
name: flutter-code-indexing
description: Tra cứu và cập nhật symbol Flutter/Dart trong index qua workflow V5 khi cần lần theo state, điều hướng, callback hoặc đầu Flutter của platform channel.
---

# Flutter/Dart V5

Dùng workflow chung để chọn phạm vi tra cứu, cập nhật hoặc audit. Ưu tiên wrapper dự án để giữ đúng phạm vi source Dart và quy tắc loại mã sinh. Khi dự án dùng cấu hình mặc định, dùng wrapper Flutter đi kèm. [Workflow chung](../symbol-indexing/SKILL.md) · [Wrapper Flutter](scripts/index_flutter_v4.py)

Khi dựng lại, [đối chiếu index tạm với source thật](../symbol-indexing/references/rebuild.md) bằng `validate --source-root` trước khi thay index đang dùng.

## Khi đọc hoặc cập nhật symbol Dart

- Với `part` và extension, lưu khai báo ở tệp chứa implementation và liên kết với library sở hữu. Giữ tên owner để phân biệt các method cùng tên.
- Khi lần theo giao diện, tìm nơi sở hữu state và sự kiện làm thay đổi nó. Chuyển trang có thể qua Navigator, thay tab, thay nhánh widget hoặc cập nhật PageView. Ghi đường dẫn tương ứng với code đang chạy.
- Với callback, ghi riêng nơi đăng ký, nơi dispatch và handler cập nhật state. Ví dụ, widget gắn listener và SDK gửi impression là hai bước khác nhau. Nếu SDK chỉ công khai hợp đồng callback, đánh dấu phần dispatch thuộc SDK. Chỉ kết luận callback đã đến thiết bị khi có bằng chứng runtime.
- Với route, key hoặc cấu hình dùng chung, tra giá trị tại symbol khai báo và theo tiếp tới nơi sử dụng. Flow giữ tham chiếu đến symbol để những lần đổi giá trị chỉ cần sửa tại nguồn sở hữu.
- Với MethodChannel hoặc EventChannel, đối chiếu tên channel, method hoặc event, tham số, và nơi nhận kết quả. Mở index native khi câu hỏi cần bằng chứng phía bên kia cầu nối.
- Với luồng chọn ảnh trên Android, kiểm tra cấu hình plugin trước lần gọi picker đầu tiên, tách quyền camera và thử huỷ rồi chọn lại. Theo checklist quyền media trong AGENTS.md khi thay quyền hoặc chuẩn bị phát hành.
