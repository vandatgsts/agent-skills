# Điều phối nhiều agent khi clone app

Mục tiêu là rút ngắn thời gian hoàn thành và lượng context main phải đọc. Số agent, tổng token hay số việc chạy song song không phải thước đo thành công. Áp dụng trong phạm vi đã được người dùng giao và giới hạn của môi trường.

## 1. Tách critical path trước khi spawn

Main xác định câu hỏi hoặc quyết định đang chặn bước kế tiếp và tự giữ phần đó. Tách công việc còn lại theo output, dependency và quyền ghi. Chỉ spawn khi có phần độc lập đủ lớn để bù thời gian giao việc/review.

Kế hoạch ngắn có thể đặt ngay trong cập nhật tiến độ hoặc kế hoạch dự án đang có:

| Task | Phụ thuộc đầu vào | Owner | Được ghi | Điều kiện hoàn thành |
| --- | --- | --- | --- | --- |
| Khảo sát luồng chính | APK và phạm vi user | Main | Báo cáo hành vi/kế hoạch chung | Mô tả route/state/contracts có bằng chứng |
| Assets/localization | APK/resource snapshot | Agent A | Manifest và thư mục tài nguyên được giao | Mapping nguồn → asset/locale, unknowns |
| Thuật toán/storage tham chiếu | Symbol/package liên quan | Agent B nếu đủ việc | Báo cáo riêng hoặc chỉ đọc | Call flow/schema/biên có evidence |

Đây là ví dụ; không tạo đủ các vai nếu app không cần. Nếu chỉ có một task phụ hữu ích, main + một agent là đủ. Tôn trọng số slot thực tế. Nếu không có công cụ delegation, làm tuần tự và giữ cùng ranh giới; không dừng task chỉ vì thiếu agent.

## 2. Chia theo giai đoạn và dependency

| Giai đoạn | Có thể chạy song song khi scope tách được | Main giữ |
| --- | --- | --- |
| Điều tra APK | Assets/fonts/locale; logic/model/storage; native APIs/motion theo package riêng | Phạm vi, route/state tổng thể, đối chiếu bằng chứng và unknowns |
| Lập kiến trúc | Agent khảo sát rủi ro hoặc review phương án | Chọn state management theo chức năng, schema, contracts, dependency và file chung |
| Triển khai | Feature/module độc lập; Android và iOS implementations cùng contract đã chốt | Integration points, route composition, bootstrap, dependency changes |
| Kiểm tra | Review/test design cho feature độc lập; phân tích log đã có | Lịch chạy tool có tài nguyên chung, xác nhận bản build/device, kết quả cuối |
| Index/tài liệu | Metadata/envelopes theo nguồn, feature hoặc platform không trùng | Gộp writer transaction, root manifests, source coverage và validation |

Không giao nhiều màn hình cùng lúc trước khi biết model/state/API chung. Main chốt contracts tối thiểu trước, rồi agent triển khai theo contract đó. Quyết định chỉ mới là suy luận phải được ghi nhãn; agent không tự biến nó thành yêu cầu sản phẩm.

## 3. Quyền ghi và tài nguyên độc quyền

- Hai agent không sửa cùng source file, index shard, route shard, bug record hoặc tài nguyên đích. Read-only có thể trùng nhưng tránh bắt nhiều agent đọc lại toàn bộ APK.
- Main giữ `pubspec.yaml`, lockfile, route registry, theme/tokens, bootstrap và root manifests nếu các file này dùng chung trong đợt làm. Agent báo thay đổi cần thiết để main tích hợp.
- Agent có thể sửa một module hoặc platform riêng sau khi file set đã xác định. Package/namespace/channel/method signatures đổi cần main quyết định và thông báo các bên bị ảnh hưởng.
- Runtime inspection dùng một owner cho mỗi device/session/scenario. Không để hai agent cùng tap/navigate/capture trên một app đang chạy.
- Main lên lịch `pub get`, codegen, build và tests dùng chung output/cache trong một checkout. Chỉ chạy đồng thời khi đã cô lập workspace/output và không dùng cùng device; không tự giả định hai lệnh Flutter hoàn toàn độc lập.
- Không tự tạo worktree/branch cho mọi agent. Chỉ cô lập checkout khi có ích; không đổi branch của workspace dùng chung hoặc đè user changes để nhận kết quả agent.

Khi scope va chạm: dừng ghi vùng giao nhau, báo main, chuyển owner hoặc sắp thứ tự. Không chữa xung đột bằng cách cho agent tự sửa file ngoài quyền.

## 4. Chọn model và truyền context

Ưu tiên agent nhanh/chi phí thấp cho task hẹp: tìm symbol, đọc một nhóm decompile, asset inventory, kiểm tra locale, review log hoặc chuẩn bị metadata. Dùng model kế thừa/năng lực cao hơn cho thuật toán, lifecycle/native concurrency, migration hoặc implementation có nhiều ràng buộc.

Chỉ đặt model override khi công cụ và hướng dẫn môi trường cho phép. Không hardcode tên model hoặc số agent từ Draw Music vào mọi môi trường.

Mặc định prompt có đủ ngữ cảnh riêng để agent làm việc; chỉ fork toàn bộ lịch sử khi task phụ thuộc thật sự vào các quyết định trước đó. Chia sẻ đường dẫn và record chính xác thay vì dán nguyên log hoặc toàn bộ symbol index. Dùng lại agent phù hợp cho follow-up để tránh lặp discovery; mở context mới khi ngữ cảnh cũ không còn phù hợp.

## 5. Mẫu giao task

```text
Mục tiêu: <output cụ thể, phạm vi chức năng>
Đầu vào: <APK/report/index/symbol/source cần đọc>
Nhánh được giao: <mã theo bảng nhánh hoặc điểm vào cần khảo sát nếu chưa có mã>
Quyết định đã chốt: <schema, API, state owner hoặc giới hạn offline>
Được ghi: <danh sách file/thư mục chính xác; hoặc READ-ONLY>
Cấm ghi: <shared files, source của agent khác, root manifests/bug index>
Quy tắc/skills: <chỉ các quy tắc và skill liên quan>
Kiểm tra được chạy: <targeted command hoặc không chạy tool>
Không được chạy: <build/codegen/analyzer/device action ngoài scope>
Output: <file đã đổi, symbols, evidence, kiểm tra thực sự đã chạy, unknowns>
Đối chiếu logic: <mã nhánh → căn cứ gốc → symbol clone → kết quả ca thử, nhánh mới phát hiện hoặc còn thiếu>
Nếu bị chặn: báo dependency cụ thể; không tự mở rộng scope.
```

Không giao “clone toàn bộ app” cho nhiều agent cùng lúc. Chọn output kiểm chứng được, ví dụ: asset manifest cho một nhóm resource, controller của một feature, Swift handler cho một contract, hoặc regression test trong một test file được giao.

## 6. Main tiếp tục làm việc và điều chỉnh

Sau khi spawn, main tiếp tục critical path hoặc phần không chồng scope. Chỉ chờ khi kết quả là dependency thật của bước tiếp theo; tránh polling liên tục. Cập nhật người dùng về kết quả/điều chưa rõ, không phát lại mọi trao đổi nội bộ.

Nếu requirement/contract đổi, thông báo ngay cho agent liên quan; hủy hoặc thu hẹp task đã mất giá trị để tránh sinh code thừa. Khi agent bị chặn, main giải quyết blocker hoặc chuyển sang task độc lập; không spawn thêm agent cho cùng blocker. Nếu nhận thấy chi phí phối hợp lớn hơn làm trực tiếp, thu gọn số agent.

## 7. Index V4: một lượt ghi tích hợp

Agent giữ phạm vi nguồn được giao, ghi semantic metadata và exact ranges từ source cuối cùng đã format. Chuẩn bị envelope riêng hoặc báo metadata cho main. Không cho nhiều agent chạy V4 `upsert` vào cùng project: writer còn cập nhật routes, generation, stats và cặp root manifests dù sources khác nhau.

Main review rồi gộp changed sources/feature/flow/bridge records vào một envelope cho từng platform. Upsert là authoritative theo nguồn: bao gồm đủ symbol hiện tại của nguồn, giữ fields/relationships còn đúng và loại metadata cũ của declaration đã xóa. Sau tích hợp, main chạy validation một lần cho platform bị ảnh hưởng, so source-tree coverage nếu có structural changes. Với schema khác, làm theo công cụ/quy tắc của schema đó.

Không chia agent chỉ để mỗi người cập nhật vài dòng index hoặc chạy full validation lặp. Source không đổi và metadata còn đúng thì không rewrite. Kết quả test vào bug/validation report; tránh thêm index generation chỉ để ghi trạng thái kiểm tra.

## 8. Nhận kết quả và review

### Rà soát độc lập

Với module phức tạp hoặc có rủi ro mất dữ liệu, sai thuật toán, sai thưởng, bất đồng bộ hoặc vòng đời Ads, giao một lượt rà chỉ đọc cho agent khác người triển khai khi được phép và có công cụ. Ưu tiên ngữ cảnh mới. Không tạo agent riêng cho mỗi hàm. Gộp các luồng có chung rủi ro trong một lượt. Agent đánh giá không tự giao tiếp việc này cho agent khác.

1. Cung cấp phạm vi, phiên bản gốc, bằng chứng thô, quyết định người dùng và đường dẫn code clone. Không gợi ý kết luận, danh sách lỗi dự đoán hoặc yêu cầu xác nhận rằng bản clone đã đúng. Không ghi file, điều khiển máy hay chạy build đồng thời với người giữ tài nguyên.
2. Yêu cầu reviewer tự dựng danh sách kỳ vọng từ phía gốc trước khi đọc cách triển khai. Sau đó so với code, bảng nhánh và test để tìm cả những nhánh chưa từng có trong bảng. Kiểm tra các giao điểm giữa module, hành vi bị rút gọn, đường gọi mất kết nối và kết quả test không đủ sức phân biệt.
3. Trả từng phát hiện theo `mức ảnh hưởng | mã nhánh hoặc mục mới | căn cứ gốc | file và symbol clone | sai khác hoặc điểm chưa rõ | ca tái hiện`. Nếu chưa phát hiện lỗi, nêu phạm vi đã đọc và khoảng trống kiểm chứng.
4. Agent chính xác minh từng phát hiện, ghi kết luận có căn cứ, bổ sung mã còn thiếu, sửa đúng phần và chạy lại ca liên quan. Không đóng phát hiện chỉ vì người triển khai không đồng ý. Chỉ rà lại phần đổi và phụ thuộc của nó.

Nếu thiếu agent hoặc không được phép giao việc, agent chính tự rà hai lượt theo thứ tự trên và ghi rõ là tự rà. Không báo đã có đánh giá độc lập. Việc thiếu reviewer không cản trở triển khai và kiểm tra khả thi.

### Tích hợp kết quả

Agent chính hợp nhất [bảng nhánh](logic-parity.md) và kiểm tra cả điểm chuyển giao giữa các agent. Đối chiếu danh sách đầu vào với kết quả trả về. Truy lại mã bị thiếu, mục bị gộp và nhánh mới phát hiện trước khi kết luận phạm vi đã đủ.

Agent bàn giao ngắn:

```text
Đã đổi: <file và symbols/asset records>
Hành vi/output: <kết quả cụ thể>
Bằng chứng: <nguồn/artifact>
Đã kiểm tra: <lệnh và kết quả; chưa chạy thì nói chưa chạy>
Còn thiếu/rủi ro: <dependency hoặc giới hạn>
```

Main kiểm tra diff và output thật, không chỉ tin phần tóm tắt. Loại thay đổi ngoài scope, kiểm tra user edits được giữ, contracts khớp và không có hai nguồn sở hữu cùng state/resource. Format hoặc sửa source sau bàn giao cần làm mới hash/line ranges của nguồn đó.

Main chạy targeted integration checks phù hợp với thay đổi. Không coi “agent báo pass” là full-suite/build/device parity. Không chạy analyzer trừ yêu cầu rõ của người dùng. Ghi bug status theo mức xác minh, rồi bàn giao một kết quả thống nhất cùng phần còn chờ build/runtime.
