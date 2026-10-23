# Ánh xạ index V4 sang sơ đồ

`scripts/v4_graph.py` chỉ đọc dữ liệu; không sửa index hay nguồn. Hàm `build_graph(Path(project_root), platform='all')` trả mô hình `project-diagram-v1`; lỗi dữ liệu phát sinh `GraphError` có hướng xử lý. Không tạo index tổng trung gian. Mỗi shard được đọc riêng, chỉ giữ dữ liệu cần cho graph, route tra cứu và quan hệ chờ phân giải.

## Điểm vào và quyền sở hữu

- Android: `.ai/indexes/codeindex_android.json` và `.ai/indexes/symbols/android_symbols.json`.
- Flutter: `.ai/indexes/codeindex_flutter.json` và `.ai/indexes/symbols/flutter_symbols.json`.
- Chỉ hỗ trợ manifest `code-index-manifest-v4` / `code-symbol-manifest-v4`, version 4, generation/platform và layout khớp nhau. Các đường dẫn shard/route lấy từ `layout`, không đoán theo tên thư mục.
- Source route `code-source-route-shard-v4` là nguồn quyền sở hữu: đường dẫn nguồn, SHA-256, architecture shard, các symbol shard và symbol ID thuộc nguồn.
- Architecture shard `code-architecture-shard-v4` phải chứa đúng một file trùng source route. Symbol shard `code-symbol-shard-v4` phải có source, platform, ID/shard_ref khớp quyền sở hữu.
- Kiểm tra symbol route `code-symbol-route-shard-v4` và qualified route `code-qualified-route-shard-v4` đối chiếu với các symbol đã đọc. Giữ tất cả ứng viên qualified name cho overload; không đoán từ tên ngắn.
- Named shard dùng `code-feature-shard-v4`, `code-flow-shard-v4`, `code-bridge-shard-v4`. Thư mục named record có thể vắng khi count bằng 0.
- Đọc lại hash manifest khi hoàn tất để phát hiện một lần cập nhật index chạy đồng thời. Nếu thay đổi, dừng và yêu cầu thử lại sau khi indexing xong.

## Node, phân nhóm và bằng chứng

| Dữ liệu V4 | Mô hình xuất |
|---|---|
| module + feature của architecture | Feature nhóm tổng hợp; ID gồm platform/module/feature |
| architecture `files[0]` | File node; parent là feature; path nguồn giữ nguyên tương đối |
| symbol | Symbol node; parent là file; ID gồm platform và `symbol_id` |
| named feature | Metadata gắn lên feature chứa entry_symbol; nếu không phân giải được thì giữ thành feature metadata riêng |
| named bridge | Feature metadata riêng, giữ nguyên endpoint và thông tin channel |
| source path + symbol line range | Bằng chứng nguồn; không chép nội dung nguồn vào graph |
| shard path | Bằng chứng index, không tự tạo số dòng JSON |

`role` là **heuristic trình bày** dựa trên tên ngữ nghĩa, loại, signature, layer/concern: bridge → repository → database → state → service → model → UI → other. Nó không chứng minh vai trò runtime và không tạo cạnh. Feature nhóm tổng hợp có thể khác số named feature trong manifest; `stats.feature_count` là số feature node thực tế, `project.platforms[].counts.feature_count` là số named feature index.

## Quan hệ

- `calls`: cạnh call; `called_by`: đảo hướng để giữ caller → callee.
- `reads_state` / `writes_state`: cạnh read/write từ symbol tới symbol state.
- `related_symbols`, `related_files`: cạnh related chỉ khi đích phân giải chính xác.
- `navigation` / `navigation_actions`: cạnh navigation khi có qualified reference hoặc symbol ID đích. Route/prose không được chuyển thành symbol giả.
- `callbacks` / `events`: cạnh event; `returns`: cạnh return, chỉ nếu index có trường và đích phân giải được.
- Reference dict có `kind` explicit async/event/return/navigation/bridge có thể chỉ định loại cạnh tương ứng. Không đổi mọi call thành async chỉ vì caller là suspend/async.
- Import/export chỉ tạo cạnh file → file nếu qualified route phân giải chính xác tới symbol nội bộ; wildcard/SDK/external không được suy đoán.
- Reference dạng chuỗi tra chính xác qualified name trên cùng platform. Reference dict nhận `qualified_name` hoặc `symbol_id`, có thể kèm platform rõ ràng; mọi overload đều được giữ và cạnh có `ambiguous: true`.
- Named bridge chỉ tạo cạnh cross-platform từ hai endpoint dict `from`/`to` có platform explicit và reference hợp lệ. Những hình thức khác được giữ trong metadata để đọc, không đoán endpoint.
- Named feature/flow có `route` và `entry_symbol` cung cấp bảng tra route chính xác theo platform. Action có `destination` chỉ tạo cạnh navigation tới entry symbol đã khai báo của route đích. Chỉ chuẩn hóa tiền tố resource ID `@id/` và `@+id/`; không áp dụng chuẩn hóa này cho qualified name. Nếu route có nhiều ứng viên, giữ tất cả cạnh và đánh dấu ambiguous. ID action giữ ở nhãn; `pop_up_to` là metadata thao tác back stack, không được biến thành đích navigation.
- `evidence_file` của named record được kiểm tra đường dẫn rồi thêm vào bằng chứng của flow/cạnh; không đọc nội dung file đó. Cạnh navigation giữ cả bằng chứng shard khai báo action và file nguồn bằng chứng index.
- Gộp cạnh trùng from/to/kind/label theo ID ổn định, giữ bằng chứng hợp nhất; `count` là số phát biểu index đóng góp, không phải số lần gọi runtime. `called_by` và `calls` có thể cùng đóng góp một cạnh.
- `unresolved_calls` giữ trong details, tổng hợp count/cảnh báo. Không tạo external node. Trường tham chiếu có shape không hỗ trợ được cảnh báo.

## Flow và độ mới

Named flow giữ thứ tự và nguyên văn từng bước. Bước prose hiển thị nhãn; chỉ gắn symbol khi toàn bộ reference khớp qualified route. Bước dict hỗ trợ `symbols`, `symbol`, `qualified_name`, `symbol_id` và label/description/name; reference trực tiếp giữ nguyên dict để bảo toàn platform explicit. Không phân tích mũi tên trong prose để phát minh cạnh. Flow chỉ chứa các action điều hướng được giữ `steps: []`, hiển thị actions trong metadata cùng ghi chú “Các lựa chọn điều hướng; không phải chuỗi liên tiếp”; không giả lập chuỗi bước cho các nhánh độc lập.

SHA-256 được tính theo từng block byte nguồn, không nạp nội dung nguồn vào graph. Nguồn thiếu/hash khác tạo cảnh báo và đánh dấu stale cho file, symbol và nhóm feature chứa nguồn. Đây là thông tin trung thực về snapshot; reader không sửa index. `stale_source_count` là số source route bị stale. Cảnh báo gộp theo loại và giữ tối đa năm ví dụ để không tràn trang.

Mọi đường dẫn index, shard và nguồn đều phải nằm trong project root sau khi resolve symlink. Cấm đường dẫn tuyệt đối, drive ngoài root và traversal thoát root. Evidence chỉ xuất đường dẫn tương đối. Không đọc file ngoài root. Reader kiểm tra cấu trúc và quyền sở hữu dùng cho export; không thay thế full validator V4 (scope coverage, orphan shard, toàn bộ line range so với nội dung nguồn).
