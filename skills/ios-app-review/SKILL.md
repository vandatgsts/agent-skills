---
name: ios-app-review
description: Kiểm tra chính sách App Store cho iOS/iPadOS trước khi submit, rà soát Apple rejection, ATT/GDPR/UMP, App Privacy, IAP, subscription hoặc cập nhật checklist theo App Review Guidelines. Dùng cho cả native và Flutter iOS. Bỏ qua sửa UI thông thường và đánh giá Google Play riêng.
---

# Kiểm tra App Review cho iOS

Đọc [checklist iOS](references/checklist-ios.md). Trả lời bằng tiếng Việt. Phân biệt quy định Apple, nghĩa vụ pháp lý cần xác minh và phép thử khuyến nghị.

1. Xác định build, tính năng, storefront, kênh phân phối, ngày gửi và SDK từ bằng chứng sẵn có. Ghi rõ điều chưa biết. Khi người dùng chỉ hỏi một lỗi, tập trung vào điều khoản liên quan và ca kiểm thử tương ứng. Khi đánh giá toàn bộ, đi qua từng nhóm và ghi lý do bỏ qua.
2. Đọc trực tiếp [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) và nguồn Apple liên kết trong checklist cho phạm vi đang xét. So ngày cập nhật, ngày hiệu lực và ngoại lệ từng vùng. Nếu không truy cập được, nêu ngày bản tham chiếu và không xác nhận tính hiện hành.
3. Khi kiểm tra app, dùng index và symbol map hiện có trước khi đọc mã. Đối chiếu Info.plist, entitlements, PrivacyInfo.xcprivacy, dependency lock, luồng khởi tạo SDK, backend, binary và App Store Connect theo quyền truy cập. Với Flutter, lần theo cả plugin và native iOS. Không suy ra hành vi runtime hoặc cấu hình Connect từ mã nguồn.
4. Khi rà ATT, kiểm tra riêng câu chữ, trạng thái quyền hệ thống, mục đích CMP và hành vi SDK. Với quảng cáo kiểm thêm 2.5.18 và 3.2.2. Với tài khoản kiểm đồng thời 4.8 và 5.1.1(v). Với paywall kiểm cả 2.3 và 3.1 theo storefront.
5. Báo lỗi có bằng chứng trước, sau đó phần chưa xác minh, đã đạt và không áp dụng. Với từng lỗi ghi mã và link Apple, vị trí, thao tác tái hiện, thực tế, kỳ vọng và cách kiểm lại. Không khẳng định chắc chắn Apple sẽ duyệt. Không chỉnh app, gửi bản hoặc trả lời reviewer chỉ vì được yêu cầu đánh giá.

## Cập nhật checklist khi được yêu cầu

So toàn bộ mã mục, các khoản chữ cái và số La Mã, nội dung đổi trong mã cũ, phần trước và sau khi gửi, ngày cập nhật và các trang bổ trợ với bản đang lưu. Kiểm cả nội dung không đổi mã. Ghi riêng mục bỏ trống, mục chỉ áp dụng nền tảng khác, điều kiện theo vùng và mốc tương lai. Cập nhật phép thử, liên kết và ngày nguồn khi đã xác minh. Kiểm tra mỗi mã còn gắn đúng anchor, không thiếu hoặc trùng và báo phần chưa đối chiếu. Giữ báo cáo từng app riêng khỏi checklist dùng chung.
