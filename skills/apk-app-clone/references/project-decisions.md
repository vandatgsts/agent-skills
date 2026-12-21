# Ghi nhớ quyết định qua các phiên

## Khi bắt đầu hoặc tiếp tục

1. Đọc quy tắc dự án và yêu cầu hiện tại. Tìm sổ quyết định hoặc tài liệu tương đương trong dự án. Nếu chưa có, dùng các yêu cầu đã xác nhận trong phiên và handoff có nguồn. Không coi hành vi của bản clone hiện tại là quyết định của người dùng.
2. Lọc theo module, nền tảng, route, placement và phụ thuộc dùng chung. Kiểm tra cả quy tắc toàn dự án lẫn ngoại lệ hẹp. Chuyển các mã liên quan vào yêu cầu giao agent.
3. Ưu tiên yêu cầu mới nhất của người dùng trong phạm vi họ thay đổi. Giữ phần không bị thay thế. Khi bằng chứng gốc khác quyết định chủ đích, lưu cả hai để kiểm tra đúng mục tiêu. Nếu có mâu thuẫn thực sự ảnh hưởng sản phẩm mà chưa thể giải quyết, hỏi đúng điểm đó và tiếp tục phần độc lập.

## Khi có quyết định mới

Chỉ ghi điều cần giữ qua nhiều lần sửa, như ngoại lệ so với bản gốc, chính sách quảng cáo, lựa chọn SDK, ràng buộc dữ liệu hoặc thuật toán. Với dự án chưa có nơi lưu, dùng `.ai/decisions/PROJECT_DECISIONS.md` khi phát sinh quyết định bền vững. Tận dụng tài liệu sẵn có cho sửa nhỏ. Agent chính giữ một bản chuẩn. Không lưu khóa, dữ liệu cá nhân hay toàn bộ nội dung hội thoại.

| Mã và ngày | Phạm vi | Quyết định và ngoại lệ | Nguồn xác nhận | Hiệu lực | Mã nhánh và ca bảo vệ |
| --- | --- | --- | --- | --- | --- |
| D-01 · ngày xác nhận | Native collapse, mọi màn | Nổi sát đáy, phủ tab, không đẩy nội dung | Mặc định trong skill, trừ yêu cầu riêng của dự án | Đang áp dụng | ADS-HOME-01, ADS-EDITOR-01 |

Dòng trên chỉ minh họa. Ghi rõ nguồn là yêu cầu người dùng, quy tắc dự án hay mặc định skill. Dự đoán kỹ thuật phải ở danh sách chưa rõ, không chuyển thành quyết định đã duyệt. Không tự sao chép chính sách riêng của dự án khác.

Khi đổi quyết định, thêm mã mới và liên kết mã cũ. Nếu chỉ một màn được miễn trừ, ghi ngoại lệ đúng màn đó và giữ quyết định chung. Đánh dấu các ca phụ thuộc cần thử lại. Ví dụ, cho phép Home ẩn hẳn khi đóng không làm đổi vị trí neo, thời gian refresh hay hành vi của Editor.

## Dùng lại tài liệu

Với dự án lớn, dùng các đường dẫn gợi ý sau khi chưa có tài liệu tương đương. Chỉ tạo mục thực sự có dữ liệu. Có thể dùng các phần của cùng một file. Liên kết theo mã thay vì sao chép kết quả.

| Nội dung | Nơi lưu gợi ý |
| --- | --- |
| Kiểm kê và nhánh | `.ai/apk-analysis/FEATURE_INVENTORY.md`, `.ai/apk-analysis/LOGIC_PARITY.md` |
| Bố cục, chuyển động, thuật toán và tài nguyên | `.ai/apk-analysis/UI_PARITY.md`, `.ai/apk-analysis/ENGINE_ANALYSIS.md`, `.ai/apk-analysis/ASSET_MAPPING.md` |
| Placement và vòng đời quảng cáo | `.ai/apk-analysis/ADS_MATRIX.md` |
| Ca cần giữ và báo cáo theo build | `.ai/validation/REGRESSION_CHECKLIST.md`, `.ai/validation/PARITY_REPORT.md` |

Ở phiên sau, kiểm tra thay đổi của APK gốc, mã clone, cấu hình và quyết định kể từ lần xác minh. Dùng lại bằng chứng cho phần không đổi. Nếu không xác định được phạm vi ảnh hưởng, truy lại phụ thuộc trước khi dùng kết quả cũ.
