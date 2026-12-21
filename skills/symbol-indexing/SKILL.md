---
name: symbol-indexing
description: Tra cứu, tạo và đồng bộ index Flutter/Dart và Android Kotlin/Java bằng công cụ V5 trên kho V4. Dùng khi cần truy vết symbol, state, callback, API, điều hướng hoặc cầu nối giữa Flutter và native.
---

# Tra cứu và đồng bộ V5

## Chọn nền tảng theo phạm vi

Xác định stack một lần từ manifest, cấu hình module và source set. Dùng đường dẫn và luồng đang xét để chọn phần cần đọc. Ưu tiên wrapper dự án. Các đường dẫn dưới đây tính từ thư mục skill này.

| Dấu hiệu | PLATFORM | Hướng dẫn và wrapper mặc định |
| --- | --- | --- |
| Mã Dart trong package Flutter, có pubspec.yaml và Flutter SDK | `flutter` | [Flutter/Dart](references/flutter.md) · [flutter.py](platforms/flutter.py) |
| Kotlin hoặc Java thuộc source set của module Android trong Gradle | `android` | [Android native](references/android.md) · [android.py](platforms/android.py) |
| MethodChannel, EventChannel, PlatformView hoặc phụ thuộc đã truy vết qua hai nền tảng | `flutter` và `android` | Đọc cả hai hướng dẫn, đối chiếu hai đầu và chạy riêng từng nền tảng. |

Sự hiện diện của thư mục android trong dự án Flutter chưa đủ để mở cả hai index. Với câu hỏi không chỉ rõ tệp, tìm chủ sở hữu tính năng qua manifest và route đã khai báo trước khi mở rộng phạm vi. Khi tạo lại toàn dự án, kiểm tra tất cả nền tảng trong phạm vi yêu cầu. Giữ nguyên source set và loại trừ của từng dự án.

V5 dùng manifest, route và shard V4. `ROOT` là thư mục gốc dự án. Giữ hỗ trợ `ios` khi dự án đã có manifest và wrapper tương ứng. Các lệnh lookup và sync nằm trong thư mục `scripts`. Các wrapper đường dẫn cũ chỉ chuyển tiếp cho dự án hiện có.

## Chọn cách cập nhật

- Khi bản ghi đang dùng khớp V4, dùng lookup và sync V5 cho thay đổi hằng ngày. Không dựng lại cả kho khi chỉ một tệp bị lệch.
- Khi tạo mới hoặc người dùng yêu cầu thay index cũ, làm theo [quy trình dựng và đối chiếu](references/rebuild.md). Không chạy init vào kho cũ để chuyển schema. Nếu chỉ được yêu cầu tra cứu, dùng công cụ tương thích với schema hiện có.
- Với dự án hỗn hợp, kiểm tra từng nền tảng độc lập. Chỉ một tiến trình được ghi vào cùng manifest.

## Tạo index mới hoặc chuẩn hóa index V4

Khi tạo index, chạy `init`, nạp các lô record bằng `upsert`, rồi chạy `finish-bootstrap` sau lô cuối. Bước cuối kiểm tra độ phủ và chuẩn hóa các bản sao cấu hình đủ bằng chứng trên toàn bộ kho. Khi viết record, giữ giá trị cấu hình ở khai báo trong source và dùng tên symbol (kèm khóa map nếu có) trong mô tả hành vi.

Với kho V4 đang dùng, chạy `normalize` trên từng nền tảng để xem trước. Thêm `--apply` để ghi các thay đổi đủ bằng chứng. Ví dụ với wrapper dự án:

```text
python .ai/tools/index_project.py flutter normalize
python .ai/tools/index_project.py flutter normalize --apply
```

Nếu dùng wrapper đi kèm skill, cú pháp là `python platforms/flutter.py ROOT normalize --apply` hoặc `python platforms/android.py ROOT normalize --apply`. Lệnh rà trực tiếp dữ liệu hiện có, kể cả khi Git sạch. Bộ nhận diện tự động tập trung vào ID quảng cáo AdMob. Xem `reviews` để biết các tham chiếu cần đối chiếu, kể cả sau khi phần đủ bằng chứng đã ghi thành công.

## Hỏi về code

```text
python lookup_v5.py ROOT PLATFORM --qualified-name NAME --brief --max-bytes 4096
python lookup_v5.py ROOT PLATFORM --symbol-id ID --compact --record --excerpt 4
```

[Lookup](scripts/lookup_v5.py) cũng nhận `--source PATH` hoặc `--symbol-id ID`. Kết quả cho biết từng tệp `current`, `stale`, `missing` hoặc `unknown`. Với overload, dùng `--offset` và `--limit`. Khi tệp cũ hoặc symbol chưa được lập chỉ mục, đối chiếu khai báo hiện tại và chỉ ra phần chưa xác minh. Hash khớp xác nhận phiên bản source. Để xác minh quan hệ, kiểm tra chỗ gọi trực tiếp, nơi đăng ký listener, nơi dispatch và handler. Với bridge, lần theo channel/method và kết quả ở cả hai đầu.

Chọn một lệnh theo mục tiêu. `--brief` vẫn kiểm tra hash nhưng ẩn chuỗi hash và không dùng cùng `--record`. `--compact` giữ nguyên các trường. `--max-bytes` giới hạn JSON theo byte, trừ ký tự xuống dòng cuối. Khi cần xem tiếp, truyền `next_offset` vào `--offset` với cùng truy vấn và phiên bản index. Trạng thái chỉ áp dụng cho trang đã trả về. Nếu một bản ghi vượt giới hạn, tăng giới hạn hoặc giảm chi tiết.

## Chọn test hồi quy

Khi chưa rõ test nào liên quan, chạy [select_tests.py](scripts/select_tests.py) từ thư mục scripts với đường dẫn ROOT tuyệt đối và các tệp tính từ ROOT.

```text
python -B select_tests.py ROOT lib/feature.dart
python -B select_tests.py ROOT --base-ref REV --depth 2 --limit 12
```

Danh sách tệp chỉ định thay thế phạm vi Git. Nếu bỏ danh sách, công cụ xét thay đổi cục bộ kể cả tệp mới và bổ sung diff từ REV khi có. Dùng ROOT của từng package Dart. Truyền cả tên cũ và mới khi đổi tên, cả caller và handler khi sửa bridge.

Đọc `chain` từ test tới nguồn và kiểm tra assertion, module, variant. Tách `dart`, `jvm` khỏi `integration`, `device` khi chọn lệnh chạy. Công cụ chỉ đề xuất theo import, export, part và kiểu cùng package. Kiểm tra thủ công source set riêng, callback động và channel. Rà `unmatched` và các bộ đếm `omitted_*` trước khi kết luận về phạm vi. Chỉ báo test đạt sau khi runner thực thi đúng ca.

## Sau khi sửa code

Chọn mức theo ảnh hưởng thực tế của từng thay đổi. Nếu một tệp có nhiều loại thay đổi, dùng mức cao nhất cần thiết.

| Mức | Phạm vi | Xử lý |
| --- | --- | --- |
| L0 | Ngoài phạm vi index và không đổi tham chiếu | Bỏ qua index không liên quan. Kiểm tra riêng bản ghi asset, cấu hình hoặc feature nếu có. |
| L1 | Dời dòng, format, comment hoặc cấu hình thuần mà V5 xác minh được | Xem trước theo nhóm. Để công cụ cập nhật hash, range và metadata liên quan. Chuyển sang L2 nếu có nghi vấn. |
| L2 | Thân hàm, UI, state, API, callback, bridge hoặc thay đổi chưa xác minh | Đối chiếu diff, khai báo, caller và luồng bị ảnh hưởng. Rà record đầy đủ của từng source trước khi upsert theo nhóm. |
| L3 | Thêm, xóa, đổi tên, di chuyển file hoặc thay đổi package, module, phạm vi index | Bao gồm đường dẫn cũ và mới. Rà liên kết, route, độ phủ và chạy validation theo phạm vi sau khi ghi. |

Trong phiên, dùng lại kết quả tra cứu khi đúng dự án, nền tảng, phạm vi, generation và hash nguồn liên quan. Khi có chỉnh sửa chưa đồng bộ, đọc source hiện tại cho phần bị ảnh hưởng. Làm mới dữ liệu phụ thuộc khi đổi nhánh, đổi cấu hình, có người khác ghi hoặc không chắc phiên bản.

Gom các đường dẫn của tác vụ sau khi format, tách theo nền tảng và wrapper. Xem trước một lần cho mỗi nhóm ổn định. Ví dụ với hai tệp cùng phạm vi, thay PATH_A và PATH_B bằng đường dẫn tương đối từ ROOT.

```text
python sync_v5.py ROOT PLATFORM PATH_A PATH_B
python sync_v5.py ROOT PLATFORM PATH_A PATH_B --apply
```

Chỉ chạy dòng thứ hai khi kết quả là `ready` và đầu vào vẫn khớp. Với `unchanged`, bỏ qua ghi. Với trạng thái `review`, cả nhóm chưa được ghi. Dùng `reviews[].impact` để mở đúng đoạn và rà khai báo liên quan trước khi đọc diff rộng hơn. Xử lý các mục cần thiết rồi kiểm tra cả phần còn lại của nhóm. Không lặp lại cùng lệnh khi chưa xử lý nguyên nhân. Khi có thay đổi tiếp theo, chỉ đồng bộ lại phần bị ảnh hưởng. Giữ một tiến trình ghi cho mỗi kho dùng chung manifest.

Khi toàn bộ thay đổi trong phạm vi Git đều thuộc tác vụ, có thể bỏ danh sách đường dẫn. Vẫn xem trước bằng cách bỏ `--apply`.

```text
python sync_v5.py ROOT PLATFORM --apply
```

[Sync](scripts/sync_v5.py) tìm thay đổi staged, unstaged và untracked trong scope, rồi ghi một giao dịch cho cả nhóm đã xác minh. Bỏ `--apply` để xem trước. Truyền một hoặc nhiều đường dẫn ngay sau platform để giới hạn phạm vi khi có người cùng sửa. Dùng `--base-ref REV` để tính thêm thay đổi so với một commit, chẳng hạn sau khi chuyển nhánh. Một working tree sạch có thể vẫn có index của nhánh cũ; dùng lookup có kiểm hash, base ref phù hợp hoặc audit khi cần.

- **Giá trị cấu hình.** Chỉ dùng `--config-literal` khi đã biết đó là giá trị cấu hình thuần. V5 kiểm tra phiên bản Git gốc và các bản sao metadata có thể quy về đúng khai báo. ID dùng chung hoặc ngữ cảnh mơ hồ có thể cần rà thủ công. Ở record mô tả hành vi, ưu tiên tham chiếu tới symbol sở hữu giá trị.
- **Dời dòng.** Khi xác minh được thứ tự dòng code và các khai báo, V5 có thể tính lại range cho thay đổi dòng trống, thụt lề và một số comment đứng riêng. Nội dung multiline hoặc thay đổi có ý nghĩa chưa xác định sẽ cần rà.
- **Kết quả.** Mã 0 trả báo cáo `ready`, `applied` hoặc `unchanged`. Mã 2 trả danh sách `reviews`; cả nhóm chờ xử lý. Mã 1 báo lỗi lệnh hoặc kho dữ liệu. Sync kiểm generation trước khi ghi và xác minh hash nguồn sau upsert. Wrapper mặc định của dự án là `.ai/tools/index_project.py`; dùng `--wrapper PATH` nếu dự án có wrapper tương thích ở vị trí khác. Flutter/Android có thể dùng wrapper skill với scope mặc định.

## Khi cần rà hoặc audit

Khi `reviews[].impact` tìm được bản Git khớp hash trong index, dùng khoảng dòng cũ và mới để mở đúng phần diff. Danh sách symbol và caller là gợi ý từ phiên bản đã index. Kiểm tra lại từng quan hệ với source hiện tại. Trạng thái `unknown` cho biết chưa có baseline xác minh được.

Với file mới, thay đổi thân hàm, xóa/đổi tên hoặc sửa bridge, mở những khai báo và caller thực sự bị ảnh hưởng. [Helper một source](scripts/prepare_source_update.py) có thể xuất record gốc để rà. Mỗi source trong envelope thay thế toàn bộ architecture và symbol của tệp đó. Cập nhật các liên kết cũ/mới và named record liên quan; dùng wrapper của dự án để upsert envelope đã rà. Với cập nhật chuẩn bị thủ công, dùng `source_hash` của phiên bản đã đọc và `expected_generation` của manifest lúc chuẩn bị.

Sau thay đổi cấu trúc, kiểm route cũ/mới và chạy full validation theo scope. Khi audit, so cây source với route và hash, rồi lấy mẫu quan hệ với code. Báo riêng lỗi đã tồn tại ở module khác. [Schema, giới hạn và cơ chế ghi giao dịch](references/sharding-policy.md)
