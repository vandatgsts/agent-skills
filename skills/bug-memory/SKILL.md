---
name: bug-memory-tracking
description: Tra cứu lỗi trước khi chẩn đoán, sửa crash hoặc hồi quy. Cập nhật hồ sơ theo bằng chứng, kiểm tra đồng bộ và tổng hợp lịch sử theo module.
---

# Theo dõi lỗi

## Tra cứu trước khi sửa

Dùng [công cụ chỉ đọc](scripts/bugs.py) từ thư mục gốc dự án. Trong PowerShell, gán đường dẫn một lần. Chọn lệnh theo mục tiêu, không chạy hết danh sách.

```powershell
$bugs = Join-Path $HOME '.codex/skills/bug-memory/scripts/bugs.py'
python -B $bugs . search "từ khóa triệu chứng hoặc symbol"
python -B $bugs . search --id BUG-0007
python -B $bugs . search "callback" --feature ads --verified --limit 3
python -B $bugs . check --id BUG-0007
python -B $bugs . check
python -B $bugs . stats
```

- `search` đọc hai mục lục, xếp hạng theo từ khóa rồi đối chiếu shard của nhóm khớp nhất và nhóm VERIFIED. Mỗi nhóm mặc định 3 kết quả. Bỏ qua ứng viên mâu thuẫn và xem mục errors. Truy vấn mã trực tiếp để tìm đúng lỗi. Dùng `--id` để tìm lỗi tương tự, loại chính nó. Khi thiếu dữ kiện trong mục lục, thử `--feature ... --deep` để tìm thêm triệu chứng và tên file trong phạm vi đó. Chỉ mở rộng toàn kho khi có lý do.
- Đọc đoạn liên quan trong hồ sơ khớp, kể cả cách sửa đã thất bại. Điểm tương đồng chỉ hỗ trợ tìm kiếm. `evidence` báo có dữ liệu kiểm chứng. Xác nhận nguyên nhân, phiên bản source, hành vi và kết quả thực tế trước khi áp dụng. Không tự gộp hoặc nâng trạng thái.
- Nếu thiếu Python, dùng hai mục lục và shard liên quan trực tiếp. Nếu dự án chưa có kho, chỉ khởi tạo khi cần ghi lỗi thực. Giữ cấu trúc, ID và lịch sử cũ. Không tự chuyển đổi định dạng. Gặp lỗi đọc hoặc schema lạ thì kiểm tra nguyên nhân trước khi ghi.
- Dùng `~/.codex/GLOBAL_BUG_PATTERNS.md` cho quy tắc phòng ngừa liên dự án. Mở phần khớp theo mã và dòng từ kết quả. Chỉ bổ sung quy tắc tổng quát đã kiểm chứng, không trùng, được phép chia sẻ. Không sao chép dữ liệu dự án vào kho chung.

## Ghi thay đổi

1. Đối chiếu hồ sơ hiện có trước khi cấp ID. Với lỗi mới, dùng `OPEN` hoặc `INVESTIGATING`. Với tái phát đã xác nhận, dùng `REGRESSION`, ghi ngày, liên kết ID và giữ bằng chứng lần trước. Chỉ dùng `WONT_FIX` khi có quyết định kèm lý do.
2. Với V2, lưu chi tiết ở `.ai/bugs/<feature>/BUG-<id>.json`. Dùng tên feature kebab-case. Ghi tiêu đề, mức độ, triệu chứng, bước tái hiện, log đã lọc, tệp và symbol. Giữ giả thuyết trong ghi chú có ngày. Chỉ điền nguyên nhân đã xác nhận vào `root_cause`. Ghi cách sửa, tệp đã sửa, bước và kết quả kiểm chứng, rủi ro hồi quy và lỗi liên quan. Không lưu bí mật hay dữ liệu cá nhân.
3. Dùng `FIXED` khi đã triển khai cách sửa có căn cứ nhưng còn thiếu kiểm chứng. Dùng `VERIFIED` khi các kiểm tra đã xác định đạt, phân biệt test giả lập với bằng chứng trên thiết bị. Giữ trạng thái điều tra khi chưa rõ nguyên nhân.
4. Cập nhật tóm tắt ở `.ai/bugs/bugindex.json` và `.ai/bugs/BUG_INDEX.md` cùng hồ sơ. Duy trì liên kết shard, symbol và `global_pattern` khi có. Xem [mẫu V2](references/records.md) nếu cần. Không ghi toàn bộ chi tiết vào manifest.
5. Sau khi ghi, chạy `check --id` cho một lỗi hoặc `check` một lần cho cả lô, đổi đường dẫn hoặc kiểm toán. Mã 0 không phát hiện sai lệch bắt buộc trong phạm vi kiểm tra, vẫn đọc warnings. Mã 2 có sai lệch, mã 1 gặp lỗi đầu vào hoặc đọc file. Sửa phần liên quan dựa trên bằng chứng. Không ghi đè dữ liệu khác để làm kiểm tra đạt.

## Khi người dùng yêu cầu tổng hợp

`stats` đếm trạng thái hiện tại theo feature từ manifest. `REGRESSION` là số hồ sơ đang ở trạng thái này, không phản ánh tổng số lần lỗi tái phát trong lịch sử. Dẫn mã lỗi, phạm vi và khoảng trống kiểm chứng khi có liên quan.
