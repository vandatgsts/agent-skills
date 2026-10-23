# Thiết kế sơ đồ để người đọc hiểu dự án

Đọc khi tạo nội dung hoặc chỉnh giao diện HTML. Mặc định dùng `assets/overview.html`: trang giải thích cách dự án vận hành. V4 là nguồn kiểm chứng nội bộ để tác giả tra cứu; giao diện mở đầu bằng mục đích và hành vi sản phẩm.

## Cấu trúc kể chuyện

1. Nêu dự án giải quyết việc gì và đọc xong sẽ hiểu điều gì. Đặt tên phần theo chức năng nghiệp vụ, tránh lấy tên class làm tiêu đề.
2. Theo dõi một hành trình tiêu biểu để hình thành bức tranh cụ thể, rồi giới thiệu các phần chính. Mỗi thẻ trả lời nhiệm vụ, lý do cần có và ví dụ thực tế. Chọn thẻ để mở panel giải thích.
3. Các quan hệ có hướng ghi rõ bên gửi, hành động, bên nhận. Bản đồ hệ thống không phải chuỗi bước; không tạo thứ tự thực thi chỉ vì các thẻ đứng cạnh nhau.
4. Mỗi lần trình bày một hành trình người dùng. Các bước có số thứ tự, mô tả tác động và kết quả cuối. Các nút chuyển hành trình nằm trước sơ đồ bước.
5. Hướng dẫn thay đổi bắt đầu bằng câu hỏi “Muốn sửa X thì xem đâu?”. Trả lời bằng chức năng cần hiểu trước rồi mới cung cấp chứng cứ mã nguồn.
6. Phạm vi, giới hạn suy luận, kỹ thuật hỗ trợ và cảnh báo nằm cuối trang. Đường dẫn và tên symbol chỉ xuất hiện trong `<details>` đóng sẵn.

Không dẫn đầu bằng thống kê index, hash, thanh lọc kỹ thuật hoặc danh sách symbol. Không mặc định ưu tiên quảng cáo, billing hay hạ tầng chỉ vì chúng có nhiều symbol. Chọn hành trình theo giá trị người dùng và mục tiêu câu hỏi. `assets/viewer.html` là công cụ khám phá kỹ thuật tùy chọn.

## Màu và typography

Theme tối mặc định: nền `#0b1220`, panel `#121e30`, chữ `#eff5ff`. Theme sáng: nền `#f5f7fb`, panel trắng, chữ `#17283e`. Font hệ thống, không tải tài nguyên mạng.

| Vai trò | Tối | Sáng |
|---|---|---|
| UI | `#83b9ff` | `#185bb3` |
| State / ViewModel | `#c5a6ff` | `#7442ad` |
| Service | `#ffbd8a` | `#a45316` |
| Repository | `#76dccd` | `#087469` |
| Database | `#f3db85` | `#806500` |
| Bridge | `#f9a9cd` | `#a33069` |
| Model | `#b0c8e5` | `#476482` |
| Khác | `#bac8dc` | `#586778` |

Màu chỉ gợi ý vai trò qua viền thẻ. Ý nghĩa phải đọc được từ tiêu đề, mô tả và nhãn quan hệ. Body 16px, nội dung thẻ tối thiểu 15px, tiêu đề trang 30–50px, tiêu đề mục 24–26px. Nguồn dùng monospace nhỏ hơn trong phần tham khảo.

## Bố cục và thao tác

Trang cuộn tự nhiên, rộng tối đa 1190px. Thẻ hai cột kèm panel chi tiết; dưới 900px panel xuống dưới; dưới 580px thẻ và bước thành một cột. Quan hệ hệ thống là hàng mũi tên có nhãn, giữ hướng `from → to`; không suy ra nối tiếp. Hành trình là danh sách bước có số; mũi tên nối các bước của hành trình đang chọn.

Nút theme trên đầu trang. Thẻ và nút là HTML có focus bàn phím; trạng thái chọn dùng `aria-pressed`. Panel dùng `aria-live="polite"`. Chuyển động chỉ đổi màu ngắn và tắt theo `prefers-reduced-motion`. Không yêu cầu pan/zoom để đọc mặc định.

## Căn cứ, giới hạn và an toàn

Giữ nguồn cho component, quan hệ, hành trình và hướng dẫn thay đổi. Nguồn nằm trong `<details>` đóng sẵn; có path, dòng và nhãn nếu có. Nội dung suy luận phải được giới hạn và giải thích gần mục phạm vi. Nguồn stale có nhắc ngắn ở component và giải thích đầy đủ cuối trang.

Nhúng JSON đã escape `<` vào `script#diagram-data`. Renderer chỉ dùng `textContent` và DOM API. Không có CDN, thư viện, font mạng hay tracking. API thử nghiệm: `window.projectOverview.{data,getState,select,setJourney}`.
