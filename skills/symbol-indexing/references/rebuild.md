# Dựng lại index bằng công cụ V5

V5 dùng định dạng lưu trữ V4. Chỉ áp dụng quy trình này cho kho mới hoặc yêu cầu dựng lại rõ ràng.

## Chuẩn bị

1. Xác định nền tảng, module, source set, glob, loại trừ, SDK, wrapper và các thay đổi chưa commit. Ghi nhận phần cần giữ nếu chỉ dựng lại một nền tảng. Giữ nguyên lịch sử lỗi, bằng chứng UI và dữ liệu ngoài phạm vi.
2. Tạo thư mục tạm riêng tư nằm ngoài cây source. Sao chép đúng các tệp thuộc phạm vi, giữ nguyên byte và đường dẫn tương đối, kể cả thay đổi cục bộ. Tránh đưa thông tin đăng nhập hoặc tệp ký vào bản sao. Không dùng liên kết trỏ ra ngoài thư mục.
3. Ưu tiên wrapper dự án khi khớp cấu hình. Với cấu hình mặc định, dùng [platforms/flutter.py](../platforms/flutter.py) hoặc [platforms/android.py](../platforms/android.py) trong cùng skill. Trong ví dụ, WRAPPER là đường dẫn script, STAGE là gốc bản tạm, LIVE là gốc dự án thật và UPDATE là tệp JSON đã rà.

## Dựng và kiểm tra

```text
python -B WRAPPER STAGE init --project-name PROJECT
python -B WRAPPER STAGE upsert --input UPDATE
python -B WRAPPER STAGE finish-bootstrap
python -B WRAPPER STAGE validate --source-root LIVE
```

- Init chỉ tạo khung. Chuẩn bị payload `code-index-update-v4` theo [schema](sharding-policy.md). Đọc generation mới sau mỗi lô, ghi `expected_generation` và SHA-256 của byte nguồn vào `source_hash`. Với mỗi source, cung cấp architecture và toàn bộ symbol. Đối chiếu chữ ký, dòng, owner, caller, callee, state và side effect với source. Chỉ dùng bản cũ làm gợi ý.
- Tạo lại feature, flow, bridge và Markdown theo source hiện tại. Đối chiếu cả hai đầu channel, bao gồm đăng ký, dispatch, callback và xử lý lỗi. Loại liên kết tới symbol đã mất. Chạy upsert cho từng lô rồi finish-bootstrap sau lô cuối.
- Kiểm tra mã thoát và reviews. Xử lý sai lệch trước khi thay thế. Với scope full, validate so cả tập đường dẫn và hash. Với scope hẹp, đối chiếu riêng danh sách dự kiến. Nếu wrapper riêng thiếu --source-root, so đường dẫn và SHA-256 trên LIVE bằng công cụ tương đương.
- Đọc mẫu symbol và flow thực. Hash khớp chỉ xác nhận phiên bản tệp. Tách cảnh báo kích thước khỏi lỗi kiểm tra và báo các liên kết còn suy đoán.

## Thay thế và phục hồi

Dừng ghi song song. Kiểm lại generation của kho đang chạy và source nếu có thay đổi. Giữ bản phục hồi đến khi xác nhận xong. Chỉ thay toàn bộ .ai/indexes khi mọi nền tảng và tệp chung đều nằm trong phạm vi. Với một nền tảng, chỉ thay các tệp và thư mục nó sở hữu. Nếu thay thế thất bại, phục hồi phần đã thay từ bản cũ và giữ nguyên thay đổi của người khác.

Chạy lookup V5 trên LIVE với một symbol đại diện mỗi nền tảng, rồi xem trước sync V5. Kết quả unchanged không thay thế kiểm tra độ phủ. Rà Git diff, báo phạm vi, cảnh báo và xác nhận xử lý các bản tạm theo quyền hiện có. Không đưa bản sao source vào Git.
