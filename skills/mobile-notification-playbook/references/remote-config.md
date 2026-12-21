# Firebase Remote Config và nội dung đa ngôn ngữ

## Tham số

| Tham số | Kiểu | Công dụng |
|---|---|---|
| `notification_configs` | String chứa JSON hợp lệ | Cấu hình nội dung mặc định, bản dịch và chiến dịch. Dán trực tiếp JSON làm giá trị parameter. |
| `noti_n1_enable` đến `noti_n8_enable` | Boolean | Điều khiển bật/tắt từng kịch bản khi cần. Giữ mặc định trong app phù hợp với trigger có thật. |
| `noti_<copy_id>_id` | String, tùy chọn | Ghi đè ID nội dung dùng cho tracking. Ví dụ `noti_n3_xmas_1_id`. |

ToonAI đọc thêm tham số cũ `noti_campaign` khi `notification_configs` rỗng. App mới có thể dùng một tham số chính. Thay đổi Firebase có hiệu lực sau khi app **fetch và activate** theo cơ chế của app đích. Khi gửi, đọc cấu hình đang active và kiểm tra điều kiện lại. Khi lỗi mạng, JSON lỗi hoặc thiếu bản dịch thì lấy bản đi kèm app.

## Nội dung mặc định và chiến dịch

- Gói JSON mặc định đi kèm app có `defaults`, `translations` và, nếu cần, `actions`. `defaults` ánh xạ `N1` đến `N8` sang một ID hoặc danh sách ID. Riêng N5 ánh xạ theo các mốc `expired_without_renewal`, `expiring` và `expired`.
- `translations[locale][copy_id]` chứa `title` và `description`. Giới hạn tiêu đề **30 ký tự** và mô tả **100 ký tự**. Giữ ID nội dung ổn định giữa các ngôn ngữ. Dùng ngôn ngữ người dùng chọn trong app hoặc ngôn ngữ hệ thống, rồi lần lượt thử thẻ ngôn ngữ đầy đủ, mã ngôn ngữ cơ sở và tiếng Anh. Trong cùng một locale, ưu tiên online rồi tới bản đi kèm app.
- `actions[locale]` có thể chứa `try_now`, `later` và `review_plan`. Chỉ hiện nhãn khi app có hành động tương ứng. ToonAI dùng Try now và Later cho N3/N6/N7, Review plan cho N5.
- Chiến dịch dùng `id`, `start_date`, `end_date`, `visual` và `content`. Hai mốc ngày `YYYY-MM-DD` tính cả ngày đầu và ngày cuối theo lịch máy. `content` ánh xạ ID thông báo sang danh sách ID nội dung riêng của sự kiện. Gửi kèm `translations` cho các ID mới của sự kiện. Ngoài thời gian chiến dịch hoặc khi thiếu nội dung áp dụng được, lấy default.
- Khi người dùng chỉ muốn đưa phần có thể thay đổi theo sự kiện lên Firebase, giữ default và nội dung chức năng trong app. Chỉ đưa các trường chiến dịch, nội dung sự kiện và bản dịch liên quan vào giá trị online. Có thể thay JSON bằng `{"id":"default"}` để chủ động ngưng chiến dịch và dùng mặc định. Cách này cũng phù hợp nếu app có chiến dịch dự phòng cùng ngày trong gói local.
- ToonAI chỉ đổi nội dung chiến dịch cho N3/N6/N7. N6 vẫn cần trigger riêng. Các thông báo chức năng giữ nội dung mặc định và route như cũ. Ví dụ Giáng sinh của ToonAI chạy **01–31/12/2026**. Các sự kiện khác thay ID, khoảng ngày, nội dung và visual.

## Hình ảnh và khóa màn hình

Với mẫu của ToonAI, N3/N6/N7 dùng thumbnail tròn và banner BigPicture khoảng 2:1. Giá trị `visual` nên trỏ đến một bộ ảnh mà app đích hỗ trợ, có hình mặc định nếu không nhận ra tên bộ ảnh. Một app có thể chọn mức hiển thị công khai cho thông báo quảng bá trên màn hình khóa sau khi cân nhắc quyền riêng tư. Android và thiết lập kênh của người dùng quyết định phần nội dung hiển thị thực tế. N5 dùng BigText và các thông báo chức năng có thể dùng layout hệ thống.

## Mẫu dán trực tiếp

- [Mẫu chiến dịch Giáng sinh](../assets/christmas-campaign.json) chỉ chứa nội dung thay đổi theo sự kiện. Thay copy và tên visual phù hợp với app đích.
- [Mẫu quay về mặc định](../assets/default-campaign.json) dùng với app đã có phần default trong gói local.

Trước bàn giao, kiểm tra JSON parse được, đủ bản dịch cho ID mới, mốc ngày hợp lệ, có fallback khi thiếu dữ liệu và campaign vẫn giữ nguyên route nghiệp vụ.
