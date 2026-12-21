# Đối chiếu logic theo từng nhánh

## 1. Kiểm kê từ phía app gốc

1. Ghi phiên bản và dấu nhận diện bản gốc. Lập danh sách module, điểm vào, trạng thái và đích xử lý từ các nguồn độc lập. Ví dụ, đối chiếu route với menu và nơi tạo intent, đối chiếu thao tác lưu với nơi đọc lại dữ liệu. Đánh dấu mục chưa truy được và lý do. Một tài nguyên lẻ chỉ là manh mối.
2. Với từng điểm vào, lần theo nơi đăng ký, nơi phát sự kiện, handler, hàm con và nơi nhận kết quả. Truy ngược từ các điểm ghi dữ liệu, phát thưởng, điều hướng hoặc xuất file để tìm đường gọi khác. Kiểm tra override, overload, lambda, listener, coroutine, luồng sự kiện, bridge và callback SDK khi có. Dừng ở ranh giới có hợp đồng đã xác định hoặc ghi rõ phần chưa biết.
3. Liệt kê điều kiện, nhánh mặc định, nhánh thoát sớm, lỗi, hủy, thử lại, dọn dẹp và tác vụ trì hoãn. Với điều kiện ghép, xét từng vế có thể thay đổi kết quả hoặc ngăn một tác dụng phụ. Tách ca theo hành vi quan sát được, tránh nhân mọi tổ hợp vô nghĩa.
4. Đối chiếu danh sách với app đang chạy. Nếu code và runtime mâu thuẫn, kiểm tra phiên bản, cấu hình, dữ liệu, quyền, điều kiện kích hoạt và khả năng mã giải biên dịch sai. Giữ cả hai bằng chứng tới khi giải thích được khác biệt.

## 2. Ghi hợp đồng trước khi triển khai

Dùng mã ổn định theo chức năng, chẳng hạn `SAVE-03`. Không đổi mã theo số dòng. Ghi thông tin chung một lần cho module. Có thể dùng bảng dưới đây hoặc cấu trúc tương đương trong tài liệu dự án.

| Mã | Điều kiện đầu và thao tác | Kết quả gốc theo thứ tự, kể cả việc không được xảy ra | Căn cứ gốc | Vị trí clone | Ca thử và kết quả hai bên | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| SAVE-03 | Sửa tên, bấm Hủy, mở lại | Đóng hộp thoại, giữ tên cũ, không ghi dữ liệu | Ghi symbol hoặc trace thực tế | Ghi file và symbol | So giá trị lưu và giá trị sau mở lại | Chưa triển khai |

Hàng trên minh họa cách ghi, chỉ dùng nếu đúng hành vi gốc. Với mỗi nhánh, ghi những thông tin có ảnh hưởng đến kết quả:

- **UI và trạng thái** — giá trị ban đầu, nguồn dữ liệu, ai giữ state, thay đổi tạm thời, lúc commit, hủy, Back, đóng/mở lại, xoay hoặc khôi phục tiến trình.
- **Điều kiện và thời gian** — thứ tự ưu tiên, đơn vị, nguồn đồng hồ, điểm bắt đầu, biên bao gồm hay loại trừ, reset, cooldown, số lần thử, hủy timer cũ.
- **Dữ liệu** — ID, schema, mặc định khi thiếu hoặc null, thứ tự, tương thích phiên bản, đọc/ghi/xóa, dữ liệu còn tồn tại sau lỗi và nơi đọc tiếp.
- **Engine** — đầu vào, công thức, hệ tọa độ, đơn vị, độ chính xác, làm tròn, giới hạn, thứ tự biến đổi, nhánh dự phòng. Dùng cùng dữ liệu mẫu tại các bước trung gian và đầu ra. Ghi cơ sở của sai số cho phép.
- **Bất đồng bộ** — ai khởi chạy, ai nhận, thread hoặc queue, luồng thành công/lỗi/hủy, callback muộn hoặc lặp, thay đổi vòng đời, điều hướng và giải phóng tài nguyên.

Gắn nguồn cụ thể như phiên bản, class/hàm và điều kiện, khóa cấu hình, trace hoặc ảnh của đúng trạng thái. Phân biệt quan sát trực tiếp, suy ra từ mã và giả thuyết. Khi một phần bị thiếu, tìm thêm call site, caller, nơi đọc kết quả, tài nguyên hoặc ca chạy phân biệt. Không đưa giả thuyết chưa đủ căn cứ vào bản thật như hành vi đã xác định.

### Đối chiếu theo hàm

Chọn hàm quyết định kết quả nghiệp vụ, chuyển trạng thái, lưu dữ liệu, tính toán, xử lý callback, phân quyền hoặc điều phối quảng cáo. Với mỗi hàm, ghi symbol gốc và caller, đầu vào và mặc định, các điều kiện theo thứ tự, giá trị trả về, lỗi, tác dụng phụ, nơi đọc kết quả, symbol clone và mã ca thử. Gắn vào hàng nhánh hiện có. Không cần chép lại mọi getter hoặc dựng cùng số lượng hàm.

- Nếu một hàm gốc tách thành nhiều hàm clone hoặc ngược lại, chỉ ra nơi giữ từng điều kiện và thứ tự thực thi. Theo đến nơi quyết định thực tế, kể cả native bridge, coroutine, callback lồng nhau và nhánh chạy sau khi đóng màn.
- Với thuật toán, lấy đầu vào mẫu từ phía gốc, ghi đầu ra trung gian và cuối. Kiểm tra ngay dưới, đúng và ngay trên ngưỡng khi hợp lệ. Xác minh đơn vị, hệ tọa độ và thứ tự biến đổi. Nếu chỉ biết kết quả quan sát, ghi phạm vi đã so và phần bên trong chưa biết.
- Với UI, so chuỗi thao tác thực từ chạm, giữ, kéo hoặc hủy tới phản hồi, trạng thái trung gian và đích cuối. Ghi ngưỡng gesture, chiều chuyển cảnh, thời lượng, khả năng ngắt và độ trễ quan sát khi ảnh hưởng trải nghiệm. Tách thời gian chờ dữ liệu khỏi thời lượng animation.

## 3. Chống giản lược khi viết và rà code

- Trước khi viết, chọn ít nhất một ca có thể làm lộ cách triển khai rút gọn cho mỗi quy tắc dễ nhầm. Viết kỳ vọng từ nguồn gốc độc lập với code clone. Dùng fixture hoặc test hiện có khi phù hợp.
- Sau khi viết, chỉ ra đường gọi thực tế từ sự kiện tới tác dụng phụ và kết quả của từng nhánh. Một hàm tồn tại nhưng không được gọi, callback trống, trả thành công cố định, bỏ qua lỗi hoặc chỉ đổi UI đều là thiếu triển khai.
- Khi gộp nhiều nhánh vào một hàm chung, chứng minh từng điều kiện vẫn cho kết quả đúng. Trường hợp cùng UI nhưng khác dữ liệu lưu, timer, tài nguyên hoặc điều hướng cần kiểm tra riêng.
- Rà diff ngược từ từng đoạn code thay đổi về mã nhánh. So với danh sách trước sửa để phát hiện điều kiện bị bỏ, đổi thứ tự, mất callback hoặc rơi mất nhánh ở màn khác. Nếu không còn cần một nhánh, giữ lý do và căn cứ trong bảng.
- Khi đổi tài nguyên, kiểm kê phần giữ, chuyển đổi, thay mới hoặc xóa theo yêu cầu. Kiểm tra liên kết ID, dữ liệu đã lưu và đường dẫn dự phòng. Không dùng hình xem trước để thay thế dữ liệu có thể chỉnh sửa hoặc phát lại.

## 4. Ca kiểm tra phân biệt

Các ví dụ sau giả định đã có bằng chứng cho quy tắc nêu trong từng dòng. Không áp các giá trị này mặc định cho APK khác.

| Quy tắc cần kiểm chứng | Cách làm rút gọn dễ lọt | Ca thử phân biệt |
| --- | --- | --- |
| Hiện lại sau 15 giây kể từ lúc đóng | Chỉ bắt đầu timer khi hiện | Hiện ở giây 0, đóng ở giây 12. Timer cũ không được kích hoạt ở giây 15. Kiểm tra yêu cầu mới ở giây 27 và tách thời điểm hiển thị thực tế khỏi thời điểm gửi yêu cầu. |
| Hủy giữ nguyên dữ liệu đã lưu | Sửa trực tiếp rồi chỉ đóng dialog | Đổi giá trị, hủy, mở lại và đọc kho dữ liệu. So với ca bấm Lưu. |
| Chỉ nhận kết quả của yêu cầu hiện hành | Nhận callback cuối cùng về máy | Khởi chạy A rồi B, trả B trước A. Đối chiếu state, số lần điều hướng và việc giải phóng tài nguyên A. |
| Phát lại theo tổng số điểm | Dùng cùng tỷ lệ cho từng nhóm | Dùng hai nhóm 10 và 90 điểm. Ở 50% phải có 10 và 40 điểm, không phải 5 và 45. Kiểm tra cả đầu, ranh giới nhóm và cuối. |

Riêng native collapse và fake collapse, áp dụng [mặc định lớp phủ sát đáy](ads-orchestration.md#collapse-ẩn-và-refresh) theo yêu cầu người dùng, kể cả khi chưa có ảnh gốc. Tách hai phép kiểm tra độc lập: vị trí lớp phủ và hành vi thu gọn/hiện lại. Timer đúng không chứng minh bố cục đúng. Nếu chỉ xác minh được mặc định trên bản clone, ghi rõ chưa so sánh với bản gốc.

### Chọn ca hồi quy

1. Trước sửa, lấy danh sách ca từng đạt, build và kỳ vọng tương ứng. Nếu chưa có, tái hiện hành vi cần giữ bằng bằng chứng hiện có hoặc ghi chưa có kết quả nền. Chọn ca trước khi thay code để tránh lấy đầu ra mới làm kỳ vọng.
2. Từ diff của symbol, cấu hình, tài nguyên hoặc quyết định, truy ngược caller và xuôi tới state, dữ liệu, callback, route và placement dùng chung. Lấy các ca phụ thuộc trực tiếp hoặc gián tiếp. Ví dụ đổi shell điều hướng cần kiểm tra cả màn có tab, màn không tab và quảng cáo đóng/mở.
3. Giữ kết quả cũ kèm build. Trên bản mới, đánh dấu ca bị ảnh hưởng là cần thử lại. Chạy ca từng lỗi, nhánh đối ứng và ca liên quan từng đạt. Khi hành vi chủ đích đổi, liên kết quyết định trước khi đổi kỳ vọng và kiểm tra các ngoại lệ còn hiệu lực.
4. Ghi từng ca theo mẫu `mã ca | nhánh và quyết định | phụ thuộc | dữ liệu đầu | kỳ vọng | build từng đạt | build mới và kết quả | bằng chứng`. Nếu tái lỗi, liên kết bug và giữ ca phân biệt sau sửa. Không đánh dấu đạt nếu test bị bỏ qua, dùng sai build hoặc còn nhánh bị chặn.

## 5. Kết luận theo bằng chứng

Theo dõi riêng ba chiều cho từng mã:

- Căn cứ gốc gồm đã quan sát, đã truy mã, chưa rõ hoặc mâu thuẫn. Có thể lưu nhiều loại bằng chứng.
- Triển khai gồm chưa làm, một phần, đã nối đủ hoặc khác theo yêu cầu có dẫn chiếu.
- Kiểm tra gồm chưa thử, chỉ thử clone, đối chiếu đạt, sai lệch, bị chặn hoặc cần thử lại. Ghi build, môi trường và kết quả thực tế. Test giả lập callback chỉ chứng minh cách xử lý sự kiện đã cấp.

Tổng hợp theo tập mã duy nhất. Không cộng các nhóm chồng lấn. Ví dụ, trong 12 nhánh đã biết có 10 nhánh đã nối đủ, trong đó 7 đạt đối chiếu, 2 chỉ thử clone và 1 sai lệch. Hai nhánh còn lại chưa triển khai. Nếu còn module chưa khảo sát, báo riêng và không suy rộng tỷ lệ ra toàn app.

Chỉ kết luận tương đương trong phạm vi đã đối chiếu đạt. Khi thiếu thiết bị, bản gốc hoặc dịch vụ thật, chỉ rõ điều gì đã kiểm tra, nhánh bị chặn và bước tiếp theo. Không hạ tiêu chí nghiệm thu để đóng công việc. Khi tiếp tục sau một phiên khác, đọc các mã còn mở và kết quả bị ảnh hưởng bởi thay đổi mới trước.
