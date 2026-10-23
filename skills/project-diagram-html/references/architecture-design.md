# Kiến trúc tổng thể cho lập trình viên

Dùng `assets/architecture.html` cho sơ đồ cấu trúc kỹ thuật: boundary → lớp/thành phần thật → quan hệ có hướng. Hiển thị sơ đồ node-edge đầu tiên, không thay bằng trang kể chuyện, danh sách thẻ hay trình duyệt index.

## Tác giả quyết định topology và hình học

Đọc V4 để tìm lớp, thành phần và quan hệ thật. Đặt tên class chính xác trong `label` hoặc `members`; giải thích ngắn ở panel khi chọn. Không dựng cạnh bằng thứ tự tên file, sự giống tên hoặc nhóm màu. Mỗi cạnh cần nguồn hoặc giới hạn suy luận rõ ràng.

Payload `project-architecture-view-v1` khai báo `canvas`, `groups`, `nodes`, `edges`, `notes`, `warnings`. Tác giả bố trí tọa độ để cạnh không cắt node hoặc che nhãn. Renderer giữ nguyên thứ tự và hình học đã viết; không tự sort hay phân trang. Dùng đường gấp khúc vuông góc với `points` và đặt `label_x`, `label_y` tại khoảng trống. Khi thiếu points, renderer chỉ có fallback đường thẳng nối tâm; không dùng fallback đó cho bản bàn giao chính.

Node rộng khoảng 270–330 đơn vị, tên lớp 14px monospace; thành phần 12px, cách dòng 18px. Tính chiều cao đủ cho toàn bộ tên và member; không để chữ vượt hình chữ nhật. Boundary có nhãn trên và khoảng trống tối thiểu 38px trước node. Node chứa tên/class/member ngắn; mô tả dài và nguồn xuất hiện ở panel thông tin tương tác.

## Ngữ nghĩa quan hệ

| Loại | Hình thức | Hướng |
|---|---|---|
| dependency | Liền, mũi tên mở | Bên phụ thuộc → bên được dùng |
| call | Liền, mũi tên mở | Caller → callee |
| observe | Đứt, mũi tên mở | Bên quan sát → nguồn được quan sát |
| inheritance | Liền, tam giác rỗng | Lớp con → lớp cha/interface |
| inject | Chấm, mũi tên mở | Bên cung cấp/binding → đối tượng nhận |
| data | Đứt, mũi tên mở | Bên gửi dữ liệu → bên nhận |
| navigation | Đứt, mũi tên mở | Route nguồn → đích |

Kiểu nét không thay thế nhãn loại và nhãn nghiệp vụ cụ thể. `label` cần nói rõ quan hệ; `description` giải thích thêm trong panel. Không dùng inheritance cho lời gọi hoặc ownership. Giữ notes chỉ rõ chiều observe/inject nếu dự án dùng quy ước khác.

## Màu và giao diện

Theme tối mặc định nền `#0b1220`, panel `#121e30`, chữ `#eff5ff`. Theme sáng nền `#f5f7fb`, panel trắng, chữ `#17283e`. Role UI xanh dương, state tím, service cam, repository xanh ngọc, database vàng, bridge hồng; model/other xanh xám. Biên nhóm nét đứt, màu nhẹ. Không phụ thuộc màu để hiểu quan hệ.

Workspace chiếm toàn viewport, không tạo thanh cuộn dọc của trang. Header gọn có title/subtitle; thanh công cụ có fit toàn sơ đồ, zoom, focus module, điều khiển chuyển động và xuất SVG. Camera giữ nguyên tọa độ/hình học tác giả: fit toàn canvas lúc mở, kéo nền để pan hai chiều, cuộn để zoom quanh con trỏ, nhấp đúp node để focus. Nút module đưa camera tới boundary tương ứng. Khi sơ đồ lớn hoặc màn hình nhỏ, người đọc zoom/focus để đọc tên lớp.

Hover node/cạnh mở panel thông tin gần con trỏ, giới hạn trong viewport. Click ghim panel để đọc hoặc mở nguồn ngay bên trong; Escape hoặc nút đóng ẩn panel. Notes mở trong popup riêng. Node và cạnh có focus bàn phím, Enter/Space chọn. Chọn node làm nổi quan hệ trực tiếp; chọn cạnh làm nổi hai đầu. Không dành cột cố định hoặc panel dưới trang làm hẹp vùng sơ đồ.

Nút `hover-toggle` “Thông tin khi rê: bật/tắt” mặc định bật. Khi tắt, rê hoặc focus không tự mở panel; click vẫn chọn node/cạnh và mở thông tin để ghim. Tắt hover đóng panel chưa ghim và bỏ selection tạm; panel đã ghim được giữ. Đổi module hoặc fit không đặt lại lựa chọn bật/tắt này.

Khi chọn module, Tất cả, fit hoặc bắt đầu kéo nền, phải bỏ selection và panel đã ghim trước khi đổi camera. Không giữ trạng thái `.dim` của node ở vị trí cũ khiến vùng mới trông như chưa vẽ. Zoom hoặc focus một node cụ thể vẫn giữ ngữ cảnh lựa chọn phù hợp.

## Chuyển động có ý nghĩa

Hiệu ứng mở đầu chỉ pulse viền node, có thể lệch thời điểm nhẹ giữa các node. Không animate opacity từ 0 hoặc transform của group boundary/node/edge: toàn sơ đồ phải luôn nhìn thấy và giữ nguyên tọa độ SVG khi camera đổi. Node được focus có glow, panel có chuyển tiếp nhẹ. Flow là lớp phủ riêng có hướng, chỉ áp dụng cho `call`, `observe`, `data`, `navigation`. Không hoạt họa inheritance, inject hay dependency như một luồng thực thi. Hướng chuyển động theo quan hệ đã khai báo; observe vẫn là bên quan sát → nguồn được quan sát theo quy ước bảng trên. Chuyển động không xác nhận thời gian, thứ tự chạy hay runtime trace.

Có nút bật/tắt và phát lại. Tạm dừng khi tab bị ẩn. Với `prefers-reduced-motion`, mặc định tắt chuyển động; người dùng có thể chủ động bật lại qua nút. Không đổi hình học, che tên lớp hoặc thay đổi nguồn chứng cứ để phục vụ animation.

## Nhúng và kiểm tra

Escape `<` trong JSON nhúng để dữ liệu không đóng script. Renderer dùng SVG DOM/textContent, không foreignObject, thư viện mạng hay innerHTML. SVG export là ảnh tĩnh đầy đủ canvas gốc, mang màu hiện tại và loại bỏ lớp phủ chuyển động; camera/hover không cắt bản xuất.

Khi nhúng trong iframe có thể ẩn/hiện, parent gửi `{type:'diagram-visible'}` sau load hoặc khi mở tab, kèm `hoverDetails` boolean nếu muốn đồng bộ tùy chọn hover. Template chỉ nhận sự kiện từ `parent`, đợi hai `requestAnimationFrame` rồi áp dụng tùy chọn, bỏ selection và fit lại theo viewport đã hiện. Không dựa riêng vào `document.hidden` để nhận biết iframe vừa được mở. Không lưu tùy chọn vào localStorage.

API thử nghiệm: `window.projectArchitecture.{data,getState,select,fit,zoom}`. `getState()` có `selected`, `scale`, `motion`, `motionPaused`, `camera`, `infoVisible`, `pinned`, `hovered`, `hoverDetails`. Helper `architectureWorkspace.setHoverDetails(bool)` điều khiển cùng tùy chọn với nút hover.

Kiểm tra tọa độ canvas/boundary/node, nhãn cạnh và đường đi trước render. Mở HTML trong trình duyệt: kiểm tra fit toàn sơ đồ, tên lớp/cạnh, pan hai chiều, zoom quanh con trỏ, focus node/module, hover/ghim/đóng panel, mở nguồn, popup notes và theme. Ghim node ở module này rồi chuyển module khác, Tất cả, fit và kéo nền: vùng mới phải rõ ngay, không cần click node để hiện. Với iframe, thử mở lần đầu và ẩn/hiện lại qua `diagram-visible`. Kiểm tra bật/tắt/phát lại animation, pause ở tab ẩn và mặc định reduced-motion. Mở bản SVG xuất để xác nhận đủ canvas và không còn flow overlay. Kiểm tra JavaScript bằng Node không thay thế review hình học.
