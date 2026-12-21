# Kịch bản thông báo

Kịch bản gốc dựa trên ToonAI. Đổi tên tính năng, màn hình và nội dung phù hợp với sản phẩm đang triển khai. Giữ ID nếu cần so sánh số liệu qua các bản.

| ID | Trigger và mốc gửi | Màn đích |
|---|---|---|
| N1 | Công việc tạo ảnh hoặc video hoàn thành khi app ở nền. Gửi khi kết quả đã sẵn sàng, qua quy tắc giờ gửi. | Preview của đúng kết quả. Mở Home nếu kết quả không còn hợp lệ. |
| N2 | Còn một lượt mới sau lần dùng tính năng đủ điều kiện. ToonAI lên lịch ngày hôm sau, cùng giờ đã dùng. Với app khác, nối với thời điểm reset quota thực tế. Bỏ qua với VIP. | Màn dùng tính năng tương ứng. ToonAI dùng Home. |
| N3 | Người dùng mới chưa từng dùng tính năng tạo ảnh hoặc video. Lên lịch 09:00 từ D1 đến D7, theo ngày địa phương. Chuẩn bị 5 biến thể mặc định. Hủy các lịch N3 còn lại khi đã dùng tính năng. | Màn tính năng được giới thiệu. ToonAI dùng Home. |
| N4 | Rời Result khi ảnh chưa lưu. Nhắc sau 1 giờ. Hủy theo đúng ID kết quả khi lưu thành công. | Preview của đúng ảnh chưa lưu. |
| N5 | Gói VIP đang dùng có tự gia hạn tắt. Nhắc trước hạn một ngày, tại mốc hết hạn chưa gia hạn và sau hạn một ngày, theo điều kiện bên dưới. | Premium hoặc màn quản lý gói. ToonAI về Home nếu vẫn là VIP. |
| N6 | Content team chọn nhóm tính năng người dùng đã dùng và lịch gửi. ToonAI có thể chuẩn bị nội dung nhưng chưa có trigger gửi. | Tính năng được giới thiệu nếu đã bật. |
| N7 | Không mở app 3 ngày. Gửi ngày thứ 3 theo khung giờ người dùng thường mở app, có giờ mặc định phù hợp nếu thiếu dữ liệu. | Home. |
| N8 | Rời First Open khi chưa vào Home. Nhắc sau 30 phút và sau 24 giờ theo quy tắc gửi chung. Lưu bước đang dở lúc lên lịch. | Bước First Open hợp lệ đang dở. Mở Home nếu đã hoàn tất. |

## Gửi và hủy

- Giới hạn tối đa **3 thông báo đã đăng thành công trong một ngày địa phương**. Khi nhiều lịch cùng đến hạn, xét theo **N1 > N4 > N5 > N8 > N2 > N7 > N3 > N6**, sau đó theo giờ đến hạn. Khóa dispatch hoặc dùng giao dịch để retry và worker chồng nhau không vượt hạn mức.
- Giờ yên lặng **22:00 đến trước 08:00**. Dời sang mốc 08:00 hợp lệ nếu thông báo vẫn còn ý nghĩa. Kiểm tra lại ngày hết hiệu lực. Với N5 trước hạn, bỏ qua nếu dời lịch làm mất mốc trước hạn. Lưu deadline có thể tái lập lịch khi thiết bị đổi giờ hoặc múi giờ.
- Ngay trước khi gửi, kiểm tra foreground, quyền và kênh thông báo, điều kiện từng kịch bản, VIP cho N2 và enable trong Remote Config. Khi app mở sau trigger, hủy các lịch nhắc cũ. Các lịch subscription có thể được dựng lại từ trạng thái Store sau khi mở app. Lưu dấu vết đã gửi để tránh phát lại một sự kiện.
- Dùng ID nghiệp vụ để chống trùng. N1 và N4 cần ID kết quả. N5 cần event, product ID và kỳ mua. Workers có thể bị hệ điều hành chạy trễ. Dùng thiết lập phù hợp với độ chính xác cần thiết của app đích.

## N5 khi chỉ có Play Billing trên thiết bị

Nếu app có nguồn ngày hết hạn xác thực, ưu tiên nguồn đó. Với phương án client của ToonAI, đọc thời gian mua và trạng thái tự gia hạn từ giao dịch, lấy chu kỳ từ catalog khi ghép đúng được base plan, rồi **ước tính** ngày kết thúc. Bỏ qua trường hợp thiếu chu kỳ đáng tin, gói tạm dừng hoặc đang tự gia hạn. Chu kỳ danh mục và ngày mua chỉ là dữ liệu ước tính, đặc biệt ở môi trường license test có chu kỳ rút ngắn.

| Event | Offset theo ngày địa phương | Kiểm tra lại ở thời điểm gửi |
|---|---|---|
| `n5_expiring` | −1 ngày | Vẫn đúng kỳ mua, gói còn hiệu lực, không bị tạm dừng và tự gia hạn vẫn tắt. |
| `n5_expired_without_renewal` | Tại mốc hết hạn | Đã qua mốc ước tính, gói đó không còn hiệu lực và không có gói VIP khác đang hiệu lực. |
| `n5_expired` | +1 ngày | Cùng điều kiện hết hạn, chỉ gửi trong cửa sổ còn hiệu lực của lịch. |

Phân biệt Store trả danh sách rỗng thành công với lỗi tạm thời. Khi lỗi, retry trong cửa sổ hạn. Hủy thông báo cũ nếu Store báo bật lại gia hạn, đổi kỳ mua hoặc có gói mới làm nội dung không còn đúng.

## Quyền, deeplink và tracking

- Mặc định theo ToonAI hiện tại, trên Android 13+ xin `POST_NOTIFICATIONS` một lần tại Splash sau khi màn đã sẵn sàng, trước khi Splash bắt đầu consent hoặc quảng cáo. Nếu người dùng từ chối hoặc đóng hộp thoại, tiếp tục Startup. Trường hợp đã cấp, đã hỏi hoặc không cần quyền thì tiếp tục ngay. Nếu app khác có chính sách thời điểm riêng, làm theo chính sách đó.
- Khi dựng thông báo, lưu ID kịch bản, ID nội dung, route nội bộ và payload tối thiểu để route được sau cold start. Có thể dùng token gắn với một `PendingIntent` nội bộ. Xác minh payload và chỉ mở màn trong danh sách route hợp lệ. Với app chạy nền, đợi entry tương ứng sẵn sàng. Với cold start, đợi startup xong rồi mới route. N8 có thể nối vào onboarding còn dở.
- Ghi `noti_scheduled` khi đã lưu lịch, `noti_show` khi lệnh đăng thông báo thành công và `noti_click` khi xử lý tap hợp lệ. Cả ba dùng string `noti_id` và `content_id`. Dùng ID nội dung đã thực sự đăng để ghi click. Nút Later đóng thông báo và xóa token, không ghi click. `noti_show` đo lượt đăng của app, còn hệ điều hành quyết định khả năng hiển thị thực tế.
- Đo CTR theo `noti_click / noti_show` theo nội dung, và Retention D1 theo nhóm đã nhận thông báo. Giữ ID tính năng, người dùng và kết quả theo chính sách dữ liệu của app.
