---
name: android-kotlin-native-indexing
description: Tra cứu và cập nhật symbol Android Kotlin/Java trong index qua workflow V5 khi lần theo lifecycle, coroutine, callback SDK hoặc đầu Android của platform channel.
---

# Android Kotlin/Java V5

Dùng workflow chung để chọn phạm vi tra cứu, cập nhật hoặc audit. Ưu tiên wrapper dự án để giữ đúng module, source set và quy tắc loại mã sinh. Khi dự án dùng cấu hình mặc định, dùng wrapper Android đi kèm. [Workflow chung](../symbol-indexing/SKILL.md) · [Wrapper Android](scripts/index_android_v4.py)

Khi dựng lại, [đối chiếu index tạm với source thật](../symbol-indexing/references/rebuild.md) bằng `validate --source-root` trước khi thay index đang dùng.

## Khi đọc hoặc cập nhật symbol Android

- Dùng package, class/object sở hữu và chữ ký để phân biệt overload, companion object và extension. Xác minh source set của implementation khi một symbol có nhiều biến thể.
- Với Activity, Fragment, Service hoặc Worker, liên kết lifecycle entry point tới công việc nó khởi chạy và nơi hủy hoặc giải phóng tài nguyên. Lưu caller do framework dispatch ở phần mô tả luồng nếu source dự án chỉ chứa override.
- Với coroutine và Flow, theo nơi launch/collect, state đọc/ghi và vòng đời collection. Ghi dispatcher hoặc thay đổi thread khi có bằng chứng từ source hoặc hợp đồng API.
- Với listener ads, billing hoặc Firebase, ghi nơi gắn listener, callback SDK và nơi handler chuyển tiếp kết quả. Phân biệt đăng ký thành công với việc sự kiện đã đến thiết bị; cần trace runtime cho kết luận sau.
- Với MethodChannel hoặc EventChannel, tra tên channel, nhánh xử lý, đối số, native target và đường trả result/error hoặc event. Mở index Flutter khi cần xác nhận caller hay state phía Dart.
- Khi thay quyền ảnh hoặc video, kiểm tra manifest đã gộp theo variant và nguồn khai báo trong merger report. Đối chiếu quyền đóng gói theo checklist quyền media trong AGENTS.md. Phân biệt Photo Picker, picker tài liệu dự phòng và quyền camera.
