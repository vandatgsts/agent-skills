# Viết sơ đồ để người dùng hiểu project

Index là tài liệu nội bộ để agent tìm bằng chứng. Trang HTML là lời giải thích có chọn lọc cho người sở hữu project. Đổi tên các node kỹ thuật sang tiếng Việt vẫn chưa đủ: phải tổ chức lại theo mục đích, trách nhiệm, phối hợp và kết quả mà người dùng nhận được.

## Nội dung cần quyết định trước khi vẽ

- **Mục đích:** project giải quyết việc gì? Người dùng thực hiện được những thao tác nào?
- **Các phần chính:** mỗi phần chịu trách nhiệm gì, vì sao cần có nó? Nhiều file có thể cùng thực hiện một trách nhiệm.
- **Sự phối hợp:** phần nào đưa dữ liệu/lệnh/kết quả cho phần nào? Quan hệ khái niệm có thể bao gồm nhiều lời gọi; đừng gọi nó là lời gọi trực tiếp nếu chưa chứng minh được.
- **Một hành động cụ thể:** người dùng bắt đầu ở đâu, phần nào xử lý, dữ liệu đổi thế nào, kết quả nhìn/nghe/lưu được là gì?
- **Hướng sửa đổi:** nếu muốn đổi giao diện, cách xử lý hoặc nơi lưu, bắt đầu ở trách nhiệm nào? Giải thích ảnh hưởng trước, đường dẫn nguồn sau.

Không lấy thứ tự chữ cái trong index làm thứ tự kể chuyện. Không dùng tổng số file/symbol, biểu đồ package hoặc thư viện phụ làm nội dung mở đầu. Tránh bắt người đọc biết Android/Flutter trước khi hiểu chức năng app.

## Input `project-story-v1`

Viết JSON UTF-8, dùng các trường sau. Nội dung trong ngoặc vuông dưới đây mô tả kiểu, không phải giá trị mẫu để giữ lại.

```text
schema: "project-story-v1"
title, summary, reader_goal, scope: string
components: [{id, title, role, description, why_it_matters?, example?, refs}]
relationships: [{from: componentId, to: componentId, label, description?, refs}]
journeys: [{id, title, purpose, outcome, refs,
           steps: [{component: componentId, title, description, refs}]}]
change_guide: [{question, component: componentId, explanation, refs}]
supporting: [{title, description, refs}]
boundaries: [string]
```

`role` là một trong `ui`, `state`, `service`, `repository`, `database`, `bridge`, `model`, `other`. Nó chỉ chọn màu. `components` và `journeys` phải có ID duy nhất; mọi quan hệ/bước/hướng sửa tham chiếu đúng component. Không có mục tiêu số lượng node cứng: giữ tổng quan đủ nhỏ để đọc được và tách phần chi tiết khi cần.

`refs` là mảng không rỗng của một trong hai kiểu:

```json
{"platform": "android_native", "qualified_name": "example.Player.play"}
```

```json
{"platform": "flutter", "file": "lib/player.dart", "start_line": 20, "end_line": 48}
```

Dùng tên chính xác từ qualified routes; không đoán từ tên class. Với project một nền tảng có thể bỏ `platform`; mixed project phải chỉ rõ. File phải có thật và nằm trong project. Số dòng tùy chọn nhưng phải hợp lệ. Tham chiếu cả hai đầu khi giải thích sự phối hợp. Mỗi step nói một việc; các nhánh thay thế dùng journey riêng hoặc mô tả điều kiện rõ ràng.

Script đối chiếu `refs` với snapshot V4, chuyển thành chứng cứ đường dẫn/dòng và đánh dấu phần dùng nguồn cũ. Script **không kiểm chứng ngữ nghĩa** của câu viết: agent phải đọc bằng chứng để xác nhận lời giải thích. Không coi “qualified name tồn tại” là “nó chứng minh mọi điều mình viết”.

## Tự duyệt trước khi xuất

Đọc riêng title, summary, tên các phần và một journey, không mở file tham chiếu. Người dùng có thể diễn tả app làm gì và các phần phối hợp thế nào không? Nếu vẫn chỉ thấy các hộp tên kỹ thuật, viết lại phần giải thích trước khi sửa màu hoặc thêm tương tác.

Chứng cứ, phạm vi, nguồn cũ và nền tảng kỹ thuật nằm trong phần chi tiết. Không giấu hạn chế có thể làm người đọc hiểu sai kết luận chính, nhưng cũng không đưa cảnh báo hash hoặc JSON lên trước nội dung project.
