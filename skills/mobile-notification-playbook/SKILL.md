---
name: mobile-notification-playbook
description: Triển khai hoặc điều chỉnh thông báo giữ chân trên app Android và Flutter, gồm kịch bản N1–N8, quy tắc gửi, quyền thông báo, deeplink, Firebase Remote Config, bản dịch theo sự kiện và tracking.
---

# Mobile Notification Playbook

Dùng kịch bản trong skill làm cấu hình gốc có thể điều chỉnh theo app đích. Với yêu cầu chỉ tạo nội dung hoặc mẫu Firebase, giữ phạm vi ở cấu hình. Với yêu cầu triển khai, nối sự kiện thật của app vào các thông báo phù hợp.

1. Xác định nền tảng, nguồn trạng thái đăng nhập và VIP, vòng đời app, luồng xử lý nền, màn đích và định dạng Remote Config đã có. Chỉ nối các kịch bản có trigger và màn đích thật. Để N6 tạm tắt đến khi có nhóm tính năng và lịch content rõ ràng.
2. Đọc kịch bản liên quan và các quy tắc chung áp dụng trong [kịch bản và quy tắc gửi](references/scenarios.md) để quyết định điều kiện, thời điểm, màn đích, quyền và tracking. Lấy thông báo gửi theo giờ địa phương của thiết bị. Giữ ID kịch bản ổn định khi đổi nội dung hoặc ngôn ngữ.
3. Đọc mục cần dùng trong [hợp đồng cấu hình](references/remote-config.md) khi làm việc với Firebase, bản dịch hoặc hình ảnh chiến dịch. Dùng các mẫu JSON trong thư mục assets khi người dùng cần giá trị có thể dán trực tiếp. Dùng route nội bộ của app đích và dựng màn hình từ ID kết quả thật.
4. Thực hiện các kiểm tra tập trung vào phần vừa đổi. Với logic lịch hẹn, dùng đồng hồ kiểm soát được và xác nhận giới hạn, hoãn lịch, hủy, ưu tiên. Với quyền hoặc deeplink, phân biệt kết quả test logic với thao tác đã quan sát trên thiết bị.

Giữ lựa chọn từ chối của người dùng. Dùng môi trường thử nghiệm cho kiểm tra gửi. Chỉ gửi thật hoặc xuất bản Remote Config khi được phép và đã xác định đúng dự án, môi trường và đối tượng.

Trên Android native, có thể dùng WorkManager và một hàng đợi bền vững để xử lý thông báo local. Trên Flutter, dùng scheduler phù hợp hoặc nối với Android qua cơ chế native hiện có. Xác minh riêng nền tảng nào cần hỗ trợ chạy nền, quyền và định tuyến. Nếu app nguồn là ToonAI, dùng kịch bản tại thời điểm tạo skill trong các tài liệu đính kèm. Khi người dùng yêu cầu cập nhật theo một bản khác, đối chiếu code bản đó trước.
