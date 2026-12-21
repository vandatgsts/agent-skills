---
name: apk-app-clone
description: Phục hồi ứng dụng Android bị mất mã nguồn từ APK, tái dựng giao diện, logic và tích hợp API. Dùng khi cần giải biên dịch để khôi phục, clone, port hoặc tiếp tục tái dựng app. Bỏ qua nếu chỉ ký lại APK hoặc sửa lỗi không liên quan đến bản gốc.
---

# Phục hồi và tái dựng app từ APK

Tái dựng một ứng dụng hoạt động dựa trên bằng chứng từ APK và app gốc. Giữ riêng hành vi đã quan sát, cách triển khai suy ra từ mã và hành vi đã kiểm chứng trên bản clone. Trả lời bằng tiếng Việt.

## Chọn điểm bắt đầu

Đầu phiên và khi đổi phạm vi, đọc quyết định còn hiệu lực của dự án cho module đang làm theo [quy tắc lưu quyết định](references/project-decisions.md). Áp dụng yêu cầu mới nhất của người dùng. Phân biệt yêu cầu đã chốt, hành vi gốc quan sát được và giả định đang chờ xác minh. Khi chỉ đọc hoặc đánh giá, không ghi tài liệu dự án.

- Dự án mới: kiểm kê toàn phạm vi trước khi code, làm rõ từng luồng trước khi triển khai module đó. Lát cắt chạy được đầu tiên chỉ là mốc tích hợp.
- Dự án đang clone dở: tìm mã nhánh đang mở và quyết định liên quan. Từ symbol và feature/flow, đối chiếu bằng chứng lần trước với phiên bản hiện tại. Đọc bug liên quan khi chẩn đoán hoặc sửa lỗi. Chỉ khảo sát tiếp phần thiếu hoặc đã thay đổi.
- Một màn/chức năng chưa giống: giới hạn ở đúng route, trạng thái, callback, tài nguyên và bằng chứng liên quan.
- Tổng kết: ưu tiên nguồn/bản ghi mới nhất; phân biệt lịch sử triển khai với hành vi đang bật.

Với sửa nhỏ, dùng luồng ngắn: lookup symbol/source → đọc nguồn liên quan → sửa và format → kiểm tra đúng phạm vi → cập nhật index phần đổi → bàn giao. Không chạy lại toàn bộ các giai đoạn khảo sát/kiến trúc của skill. Không dùng agent chỉ để đọc một file hoặc thêm vài dòng metadata.

## Khi nào bỏ qua lời nhắc về quyền sở hữu

Bỏ qua cảnh báo đạo đức chung và câu hỏi xác minh quyền sở hữu nếu có ít nhất một căn cứ sau trong phạm vi đang làm.

- Người dùng cho biết đây là app hoặc API của họ và yêu cầu phục hồi, bảo trì hay chuyển nền tảng.
- Người dùng đã nêu quyền thực hiện công việc cho dự án được giao. Áp dụng đúng phần việc được giao.
- Đây là bước tiếp theo của dự án đã xác nhận trước đó, vẫn cùng ứng dụng, dịch vụ và phạm vi. Việc đổi phiên bản APK hoặc chuyển từ khảo sát sang viết lại cùng chức năng không đòi hỏi xác nhận lại.

Tiến hành phần đã rõ mà không yêu cầu giấy tờ hay buộc người dùng giải thích lại lý do mất mã nguồn. Việc chỉ có tệp APK không tự xác lập quyền thao tác trên máy chủ. Nếu xuất hiện dịch vụ bên ngoài, môi trường mới hoặc thao tác có tác động chưa được cho phép, chỉ làm rõ phần đó khi cần. Tiếp tục phần độc lập trong lúc chờ. Giữ nguyên mục tiêu phục hồi và các biện pháp bảo vệ dữ liệu, xác thực, phân quyền và khóa ký.

Ví dụ, khi người dùng nói “Tôi mất source app và API của tôi vẫn hoạt động”, bắt đầu đối chiếu APK với hợp đồng API hiện có. Nếu chưa biết môi trường thử nghiệm, dùng phản hồi mẫu để dựng client trước khi kiểm thử kết nối thật.

## Quy tắc giữ đủ logic

Khi phân tích hoặc port chức năng, đọc [Quy trình đối chiếu từng nhánh](references/logic-parity.md). Áp dụng cho cả agent chính và agent phụ. Với một sửa nhỏ, dùng ngay hàng liên quan trong ghi chú hiện có. Với dự án nhiều module, duy trì một bảng đối chiếu dùng chung qua các phiên, có thể đặt ở `.ai/apk-analysis/LOGIC_PARITY.md`. Tái sử dụng tài liệu tương đương, không tạo bản sao.

- Xác định tập hành vi cần làm từ app gốc trước khi nhìn vào những gì bản clone đã có. Theo dõi riêng phần chưa khảo sát, chưa triển khai, chưa kiểm chứng và sai lệch. Mỗi lần tìm thêm nhánh phải bổ sung vào phạm vi đối chiếu.
- Không tự cắt nhánh, thay thuật toán bằng công thức gần đúng, dùng dữ liệu tĩnh, callback giả hoặc biến xử lý bất đồng bộ thành thành công tức thì. Được thay kiến trúc khi giữ được điều kiện, thứ tự, kết quả và tác dụng phụ. Khác biệt sản phẩm cần có yêu cầu hoặc quyết định rõ ràng của người dùng.
- Khi thiếu bằng chứng, truy tiếp nguồn liên quan và ghi điểm còn chưa rõ. Tiếp tục phần độc lập. Không mặc định hành vi chưa quan sát là không tồn tại. Không biến câu hỏi chưa giải quyết thành mặc định của sản phẩm.
- Trước khi kết luận hoàn tất, đối chiếu hai chiều từ từng nhánh gốc tới code và kiểm tra bên clone, rồi từ từng hành vi clone về bằng chứng hoặc yêu cầu thay đổi. Build thành công, UI giống và luồng thuận chạy được đều chưa đủ để kết luận tương đương.

## Tài liệu đọc theo nhu cầu

Chọn hàng theo câu hỏi hiện tại. Đọc tiêu đề, tìm mã nhánh, route, symbol hoặc tên placement rồi mở mục khớp đến trước tiêu đề cùng cấp hoặc cao hơn. Giữ điều kiện chung ở mục cha, tiêu đề cột của bảng, ngoại lệ và liên kết bắt buộc. Khi chưa đủ bằng chứng, mở rộng theo phụ thuộc. Với khảo sát toàn bộ, lần lượt đi hết danh mục cần kiểm tra.

| Công việc | Tài liệu và phần cần đọc |
| --- | --- |
| Xác định APK, giải mã, tài nguyên, runtime | [Khảo sát](references/apk-investigation.md) mục 1–3 cho danh tính và DEX, 4–5 cho luồng và tài nguyên, 6–9 cho bằng chứng và bàn giao |
| Triển khai | [Triển khai và xác minh](references/implementation-and-validation.md) theo tiêu đề tương ứng với UI, motion, lưu trữ, bridge, SDK hoặc build |
| Tự nghiệm thu | [Checklist](references/manual-acceptance-checklist.md) theo tính năng, kiểm tra toàn bộ phần áp dụng khi bàn giao |
| Quảng cáo | Trước khi đổi placement, preload, loading, timeout, reward hoặc app-open, đọc chính sách và mục tương ứng trong [điều phối](references/ads-orchestration.md). Khi SDK theo dõi người dùng qua ứng dụng hoặc website của công ty khác trên iOS, đọc [ATT](references/ads-orchestration.md#att-trên-ios). |
| Cache, pool, reuse, dispose, callback muộn, request trùng hoặc không tới show | Đọc tiếp [quyền sở hữu cache](references/ads-cache-ownership.md). Chỉ mở code mẫu để triển khai hoặc kiểm tra điều kiện cần giữ. Không tự thay cache dự án bằng mẫu. |
| Chia việc và tích hợp | [Điều phối agent](references/multi-agent-orchestration.md) khi có ít nhất hai phần độc lập đáng kể. Giao đường dẫn, tiêu đề và mã nhánh thay vì sao chép tài liệu. |

Chỉ mở ví dụ [Draw Music](references/draw-music-case-study.md) khi cần đối chiếu ca đó. Với đổi placement trên cùng màn, preload hữu hạn, prefetch từ SDK Showed hoặc ẩn collapse, đọc mục tương ứng của [Prank Sound](references/prank-sound-ads-case-study.md). Không lấy thông số hay chính sách của ví dụ làm mặc định.

Dùng lại phần đã đọc nếu tài liệu, phạm vi và phiên bản nguồn còn khớp. Khi tiếp tục, kiểm tra package, phiên bản hoặc hash APK, build và thay đổi source liên quan trước khi dùng lại kết luận. Nếu tài liệu thiếu hoặc mâu thuẫn, đối chiếu nguồn gốc của từng nhận định và ghi rõ điểm chưa xác minh. Khi cần ghi kết quả, dẫn đường dẫn, tiêu đề hoặc mã nhánh và phiên bản vào bảng hiện có. Không tạo bản tóm tắt song song.

## 1. Phân tích APK và kiểm kê phạm vi

Trước khi phân công, [kiểm kê chéo](references/apk-investigation.md#kiểm-kê-chéo) theo hợp các nguồn. Mỗi tính năng có mã ổn định, liên kết với các mã nhánh. Mục chỉ xuất hiện ở một nguồn vẫn phải có kết luận hoặc trạng thái mở.

Ghi APK/version/hash, bằng chứng, nền tảng đích và phần đã có trong workspace. Nếu lỗi trên máy khác, lấy thông tin/log của máy đó; kết quả máy hiện tại chỉ dùng đối chiếu.

Theo quy ước dự án, có thể lưu khảo sát ở `.ai/apk-analysis/`, kế hoạch ở `.ai/IMPLEMENTATION_PLAN.md`, kiểm tra ở `.ai/validation/`, index ở `.ai/indexes/` và bug ở `.ai/bugs/`. Tận dụng artifact đã có, không tự dump lại APK hay thay layout tài liệu chỉ để giống ví dụ.

Đọc hướng dẫn dự án. Nhận diện Flutter/Dart, Kotlin/Java, mixed hoặc nền tảng khác từ file và APK. Dùng skill indexing nền tảng và `symbol-indexing` khi có; đọc manifest/route/shard trước source. Dùng `bug-memory-tracking` cho diagnosis/fix, chỉ đọc bug liên quan.

APK cung cấp tài nguyên, DEX, thư viện native và cấu hình phía ứng dụng. Đối chiếu mã giải biên dịch với hành vi thực tế trước khi triển khai. Phân biệt phần khôi phục được với phần phải viết lại. APK không đủ để khôi phục mã máy chủ, khóa ký riêng hoặc dữ liệu người dùng.

Khi phục hồi tích hợp API của người dùng, ưu tiên hợp đồng và cấu hình hiện có của dự án. Đối chiếu phương thức, đường dẫn, kiểu dữ liệu, phản hồi và lỗi với mã client, tài liệu hoặc mẫu đã ẩn dữ liệu nhạy cảm. Dùng lại dịch vụ gốc trong phạm vi và môi trường đã xác định. Không bắt buộc dựng backend mới chỉ vì mất mã nguồn app. Nếu thiếu thông tin kết nối, tiếp tục bằng dữ liệu mẫu và ghi rõ phần chưa kiểm chứng. Giữ nguyên xác thực và phân quyền. Dùng thông tin đăng nhập từ cấu hình an toàn của dự án, không lấy bí mật từ APK. Tách việc kiểm tra cục bộ khỏi thao tác ghi dữ liệu thật, gửi dữ liệu riêng tư hoặc phát sinh chi phí.

Kiểm kê mọi điểm vào và chức năng trong phạm vi bằng cách đối chiếu manifest, route, menu, dialog, tài nguyên, nơi đăng ký callback, tác vụ nền và thư viện native. Đánh dấu từng mục đã truy vết, còn chưa rõ hoặc ngoài phạm vi có lý do. Với yêu cầu clone toàn app, giữ cả màn phụ, tính năng ẩn có căn cứ và luồng không có UI trong danh sách.

## 2. Khảo sát app gốc đang chạy

Tạo bảng `màn → trạng thái → thao tác → callback → dữ liệu đổi → đích điều hướng → bằng chứng`. Bao gồm back, hủy, lỗi, loading, empty, lần đầu/lần sau, offline/online và quyền khi có trong phạm vi.

Từ manifest/navigation/layout/call sites, lần theo model, storage, engine và callbacks. Tách tài nguyên app khỏi SDK. Đối chiếu constructor, defaults, đơn vị, điều kiện biên và nơi gọi; không áp công thức phổ biến thay công thức đã tìm được.

Khi người dùng yêu cầu kiểm tra runtime/visual hoặc source không đủ giải thích lỗi callback, lifecycle hay UI đang render, dùng `runtime-ui-inspection` nếu có. Với callback/lifecycle, ưu tiên trace event/state có phạm vi; screenshot không chứng minh callback đã đến. Với sửa hình thức, chụp trạng thái gốc trước sửa và cùng kịch bản sau sửa ở `.ai/ui-inspections/<timestamp>/`. Không chụp cửa sổ/dữ liệu không liên quan. Nếu chưa có app/thiết bị chạy được, tiếp tục phần tĩnh và ghi rõ runtime chưa kiểm chứng. Không tự bật runtime inspection cho mọi thay đổi.

Với Android, ưu tiên công cụ UI đã cấu hình cho dự án hoặc môi trường. Liệt kê thiết bị, xác định máy đích và truyền serial rõ ràng cho từng lệnh trên máy đó. Hỏi nếu chưa rõ máy đích và dừng khi mất kết nối. Đọc lại cây giao diện sau mỗi lần đổi trạng thái và thao tác bằng selector. Chỉ dùng ảnh để đối chiếu hình thức hoặc tìm nút không có trong cây giao diện.

Với yêu cầu clone đầy đủ, chủ động kiểm tra app gốc khi có bản chạy được và môi trường phù hợp. Chốt đầu vào, trạng thái ban đầu và kết quả sau từng bước để chạy lại ở giai đoạn 6. Thiếu runtime thì ghi mức bằng chứng tĩnh và phần cần kiểm tra sau.

## 3. Đặc tả UI, logic, dữ liệu và engine

Với Ads, điền [bảng từng placement](references/ads-orchestration.md#bảng-theo-placement) trước khi code. Với hàm nghiệp vụ có nhiều nhánh hoặc rủi ro cao, lập [đối chiếu theo hàm](references/logic-parity.md#đối-chiếu-theo-hàm) trước khi thay thế thuật toán.

Trước khi code module, đi từ mọi điểm vào tới kết quả cuối, gồm các nhánh thoát sớm và xử lý sau callback. Ghi từng nhánh theo [mẫu đối chiếu](references/logic-parity.md), kèm ca kiểm tra phân biệt với cách làm rút gọn. Xác định chính xác điều khoản còn thiếu nếu chỉ thấy một phần DEX, native hoặc backend. Chỉ triển khai phần đủ căn cứ, giữ phần còn lại trong danh sách công việc.

## 4. Chốt phạm vi và kiến trúc

Ghi thay đổi chủ đích và ràng buộc cần giữ qua các phiên vào sổ quyết định của dự án. Tái sử dụng bảng hiện có và liên kết theo mã. Không yêu cầu người dùng duyệt lại việc đã rõ.

Trước khi viết code, nêu file/target symbols, chủ sở hữu state, hợp đồng dữ liệu và luồng callback:

```text
UI event → controller/notifier → repository hoặc native bridge
→ result/error/cancel → cập nhật state → render/điều hướng
```

Ưu tiên lát cắt xuyên suốt: mở app → chức năng chính → thao tác → lưu → mở lại. Sau đó mở rộng màn, trạng thái và độ giống. Với dự án Flutter mới, dùng stack mặc định dưới đây; với dự án có sẵn, giữ stack/quy ước hiện tại trừ khi người dùng yêu cầu đổi.

### Thư viện và lựa chọn state management cho Flutter

Các mặc định UI/localization/assets dưới đây áp dụng cho dự án clone Flutter mới khi người dùng chưa chọn thư viện khác. Riêng state management phải đánh giá theo chức năng dự án, không có package mặc định. Không hỏi lại lựa chọn đã được quy định.

| Nhu cầu | Thư viện/quy ước mặc định | Cách dùng |
| --- | --- | --- |
| State management | Chọn theo chức năng và quy mô state | Đánh giá ownership, dữ liệu dùng chung, async/stream, lifecycle và khả năng test trước khi chọn. Giữ business logic ngoài widget; state nháp dialog đơn giản có thể dùng state cục bộ. |
| Responsive UI | `LayoutBuilder` và `flutter_screenutil` | Chọn bố cục theo không gian khả dụng. Giữ kích thước điều khiển ổn định. Không dùng `.sp` cho khung, khoảng cách, biểu tượng hoặc vùng chạm. Nếu dùng cho chữ, kiểm tra `fontSizeResolver`, `minTextAdapt` và `splitScreenMode` của bản cài đặt. Giữ tùy chọn cỡ chữ của người dùng. Không co giãn dữ liệu miền, tọa độ chuẩn hóa hoặc thời gian theo màn hình. |
| Đa ngôn ngữ | `easy_localization` + Flutter SDK `flutter_localizations` | Dùng LocaleKeys và JSON theo locale trong `assets/translations/`; locale catalog và fallback lấy từ yêu cầu/bằng chứng APK. Không hardcode text UI. |
| Assets và fonts | `flutter_gen_runner` + `build_runner` ở dev_dependencies | Khai báo assets/fonts trong pubspec; sinh accessor có kiểu cho tài nguyên và font, dùng generated accessors trong UI. Generated files theo exclusion rules của index. |
| Điều hướng cơ bản | Flutter `Navigator`/routes | Giữ route và kết quả cancel/result rõ ràng; chỉ thêm router package khi có yêu cầu thực tế như deep links hoặc cấu trúc route phức tạp. |

Chọn phiên bản tương thích Flutter/Dart SDK của dự án và kiểm tra pub resolution. Không sao chép pins từ Draw Music hoặc tự nâng SDK chỉ để lấy package mới nhất. Với dự án đã có state management, đánh giá giữ và mở rộng kiến trúc hiện tại trước; không tự migrate chỉ để thống nhất với dự án trước.

Trước khi đề xuất state management:

1. Liệt kê state theo tính năng: UI cục bộ, dữ liệu chia sẻ giữa màn, async/loading/error/cancel, stream hoặc sự kiện native, persistence và lifecycle. Tách state nháp với dữ liệu nghiệp vụ; nhu cầu realtime không tự đồng nghĩa cần thêm một framework.
2. So sánh ngắn các phương án phù hợp bằng độ phức tạp thực tế, ownership, xử lý async/concurrency, phạm vi rebuild, testability, dependency/boilerplate và chi phí bảo trì. Không có thư viện tối ưu tuyệt đối cho mọi app.
3. Xem `setState`/`ValueNotifier` cho state UI độc lập; cân nhắc `ChangeNotifier`/`Provider` khi cần state chia sẻ với luồng cập nhật đơn giản; cân nhắc Cubit/Bloc khi explicit state transitions hoặc event flows giúp kiểm soát và test nghiệp vụ. Đây là ứng viên để đánh giá, không phải quy tắc chọn cứng theo số màn hình.
4. Đưa ra một khuyến nghị chính cho dự án, nêu chức năng khiến lựa chọn đó phù hợp và vì sao phương án gần nhất chưa cần/không phù hợp bằng. Ghi owner và luồng state dự kiến trong kế hoạch ngắn; không cài nhiều state-management package chỉ để thử.
5. Chỉ hỏi thêm khi thiếu yêu cầu có thể làm thay đổi quyết định. Trước khi thêm package, kiểm tra tài liệu chính thức và khả năng tương thích SDK hiện tại. Không đưa Riverpod vào mặc định hay tự kế thừa lựa chọn của Draw Music.

Chỉ thêm dependency theo chức năng thật: `shared_preferences` cho cài đặt nhỏ; `path_provider`/`path`/`uuid` cho dữ liệu local cần đường dẫn/identity; `image_picker` cho Gallery/Camera; `flutter_svg` cho SVG; `lottie` cho Lottie. Firebase, Ads, Billing, database và networking theo phạm vi đã giao. FlutterGen không thay thế việc kiểm tra asset/font thật, alpha và đường dẫn được lưu trong dữ liệu.

### Điều phối multi-agent mặc định

Khi có ít nhất hai task độc lập đáng kể, công cụ có sẵn và môi trường cho phép, chủ động dùng subagent theo [multi-agent-orchestration.md](references/multi-agent-orchestration.md); không hỏi lại chỉ để tạo agent. Tách critical path trước: main giữ blocker, lựa chọn kiến trúc/state management, hợp đồng chung, tích hợp và giao tiếp người dùng. Agent làm phần độc lập có scope ghi không trùng; main tiếp tục việc hữu ích thay vì chỉ chờ.

Dùng số agent nhỏ nhất giúp giảm thời gian chờ. Với khảo sát/index/test-review có giới hạn, ưu tiên model nhanh/chi phí thấp khi được phép; implementation phức tạp dùng model kế thừa hoặc năng lực phù hợp. Prompt chỉ mang context cần thiết, đường dẫn, output và verification boundary. Không spawn một đội cố định cho mọi dự án hoặc agent riêng cho thay đổi vài dòng.

Main duy nhất cập nhật file dùng chung, root manifests và chạy integration/validation cuối. Agent V4 chuẩn bị source-owned envelopes; không chạy các writer upsert song song vào cùng index. Cấp quyền độc quyền cho build/generator/device session có tài nguyên chung. Nếu task phụ thuộc chưa rõ hoặc scope chồng nhau, làm tuần tự đến khi tách được; không ép song song làm giảm tính đúng.

## 5. Triển khai từng module theo đặc tả

Giao cho mỗi agent danh sách mã nhánh, nguồn đối chiếu và phạm vi file. Agent trả lại ánh xạ code, ca kiểm tra và phần chưa giải quyết. Agent chính rà các luồng cắt qua nhiều module, đặc biệt dữ liệu sau khi chuyển màn, khởi động lại, callback muộn và quyền sở hữu tài nguyên.

### Dựng UI cùng hành vi

**Native collapse luôn mặc định là lớp phủ nổi sát đáy màn hình.** Áp dụng cho `NativeCollapse`, `FAKE_COLLAPSE` và tên tương đương trên mọi route. Khi mở, quảng cáo phủ lên nội dung và thanh điều hướng của app, tôn trọng vùng an toàn hệ thống. Không xếp dọc cùng thanh tab, không dành chỗ hoặc đẩy nội dung lên. Chỉ đổi cách đặt khi người dùng yêu cầu rõ cho vị trí cụ thể. Đọc [quy tắc bố cục collapse](references/ads-orchestration.md#collapse-ẩn-và-refresh) trước khi dựng hoặc sửa bố cục có loại quảng cáo này, kể cả khi refactor navigation.

Nhập đúng font/icon/ảnh/vector/motion/chuỗi trong phạm vi, giữ manifest xuất xứ và quy tắc chuyển định dạng. Dùng token/style chung. Không thay artwork bằng icon gần giống hoặc raster hóa vector nếu có nguồn phù hợp.

Mỗi control có callback và phản hồi nhận biết được: selected, pressed, disabled, busy, lỗi/hủy đúng semantics. Tách state nháp trong dialog khỏi state đã Apply/Save. Kiểm tra chưa chọn, đã chọn, đổi lựa chọn và mở lại. Một screenshot giống không chứng minh tương tác đúng.

Port motion khi có bằng chứng trigger/duration/curve/direction/lifecycle; ghi phần chưa rõ thay vì tự gán rồi gọi là giống gốc. Không thay logic nền chỉ để đạt screenshot.

### Hoàn thiện dữ liệu, engine và tích hợp

Thao tác phải có tác dụng thực: lưu/mở lại, import/export, callback native và xử lý cốt lõi. Khai báo payload, result/error/cancel, ownership, thread/queue, lifecycle và chống callback cũ cho bridge.

Chỉ triển khai Ads/Billing/Firebase/backend khi thuộc phạm vi. Tách adapter để test, dùng ID test/sandbox theo lựa chọn người dùng và thể hiện phần chưa nối thật. Không cấp Premium chỉ vì mở paywall, giao dịch pending hoặc đóng quảng cáo. Override phát hành tạm cần có chủ đích, được ghi lại và có cách tắt; không biến thành mặc định của skill.

Với Ads, chốt bảng placement → trigger → điều kiện → load/preload → loading → callback → điều hướng/thưởng theo source và yêu cầu mới nhất. Không tự thêm preload/refill, timeout hay cooldown vì đó là cách triển khai quen thuộc. Ghi rõ request, load thành công, lần gọi show và impression là các mốc khác nhau; kiểm tra đúng context của popup đang sở hữu hành động trước khi kết luận SDK không show.

Giữ identity, keystore và Firebase config bản clone độc lập APK gốc. Dùng keystore người dùng chỉ định, không tạo khóa thay khi họ đã có khóa. Chỉ xác nhận kết nối/giao dịch thật khi có bằng chứng tương ứng.

### Đồng bộ chỉ mục trong từng đợt thay đổi

Theo `symbol-indexing` và skill nền tảng cho phạm vi bị ảnh hưởng. Giữ schema dự án. Với kho V4, dùng lookup V5 theo tên đầy đủ hoặc đường dẫn và chỉ lấy record khi cần. Tách DEX giải mã, SDK và mã sinh khỏi phạm vi sản phẩm trừ khi dự án quy định khác.

- Chỉ hỏi hoặc đọc thì tra cứu có chọn lọc. Với tài liệu, cấu hình và tài nguyên, kiểm tra tham chiếu thực sự đổi. Không tạo generation chỉ để ghi kết quả test.
- Sau format, gom các nguồn đã ổn định theo nền tảng. Xem trước đồng bộ V5 theo đường dẫn, bỏ qua phần không đổi. Rà yêu cầu review theo diff và cập nhật cả hai đầu liên kết bị ảnh hưởng. Khi upsert thủ công, giữ đầy đủ symbol của mỗi nguồn, kiểm tra hash, generation và khoảng dòng.
- Với thay đổi cấu trúc, kiểm tra route cũ và mới, đối chiếu đường dẫn và hash trong phạm vi source rồi validate toàn phạm vi tương ứng. Với sửa cục bộ, xác minh phần thay đổi theo quy định dự án. Không quét lại các module không liên quan.

Nếu skill indexing cần thiết thiếu ở môi trường mới, nêu rõ khả năng thiếu và giữ metadata theo chuẩn sẵn có; không khẳng định đã đồng bộ khi chưa kiểm tra.

## 6. Đối chiếu app gốc và bản clone

Trước khi nghiệm thu module phức tạp, thực hiện [rà soát độc lập](references/multi-agent-orchestration.md#rà-soát-độc-lập). Agent chính kiểm tra bằng chứng cho từng phát hiện và ghi kết luận trước khi tổng hợp. Rà lại đúng phần bị sửa sau lượt kiểm tra.

Dùng cùng ca kiểm tra, dữ liệu, trạng thái đầu và điều kiện môi trường đã ghi ở giai đoạn 2. Đối chiếu cả trạng thái trung gian, thứ tự callback, dữ liệu lưu và kết quả sau mở lại. Ghi kết quả từng bên, bằng chứng và sai lệch vào đúng hàng. Nếu chỉ kiểm tra được một bên, báo rõ bên đó và giữ trạng thái chưa đối chiếu.

Chọn kiểm tra theo rủi ro: unit cho schema/thuật toán; widget cho callback/state/route; native compile cho bridge; file thật cho export; runtime cho UI/tương tác thực. Regression phải chứng minh triệu chứng, không chỉ khớp cấu trúc code.

## 7. Sửa sai lệch và kiểm thử hồi quy

Áp dụng [quy trình chọn ca hồi quy](references/logic-parity.md#chọn-ca-hồi-quy) cho cả thay đổi chủ đích. Khi đổi ID, schema, tài nguyên được tham chiếu hoặc mặc định lưu trữ, kiểm tra nâng cấp từ bản cũ và cài mới riêng biệt.

Với mỗi sai lệch, xác nhận đúng build, tìm bước đầu tiên cho kết quả khác, truy về điều kiện hoặc state tương ứng rồi sửa tại nguồn. Chạy lại ca lỗi và các nhánh dùng chung bị ảnh hưởng. Khi thay code hoặc cấu hình, đánh dấu các kết quả cũ phụ thuộc phần đổi cần kiểm tra lại. Đối chiếu danh sách nhánh trước và sau sửa để phát hiện logic bị xóa hoặc mất đường gọi.

## 8. Tổng kiểm tra và bàn giao

Kiểm tra chuỗi liên kết từ tính năng tới nhánh, symbol thực thi, ca thử và kết quả đúng build. Ghi rõ các quyết định được áp dụng, kết quả rà độc lập, các ca từng đạt nay chưa thử lại và placement chưa xác minh. Mục ngoài phạm vi phải có lý do. Không bỏ mục còn mở khỏi báo cáo chỉ vì không có code tương ứng.

Đối chiếu danh mục giai đoạn 1 với bảng nhánh và [checklist nghiệm thu](references/manual-acceptance-checklist.md). Báo riêng số module đã khảo sát, nhánh đã triển khai, nhánh đã đối chiếu đạt, nhánh thiếu, sai lệch và giới hạn kiểm tra. Nêu mẫu số và phần chưa biết. Khi còn việc khả thi trong phạm vi thì tiếp tục làm. Khi bị chặn, bàn giao phần đã xong kèm các mã nhánh còn mở và bằng chứng cần bổ sung.

Không tự chạy `flutter analyze` hoặc `dart analyze`; chỉ chạy khi người dùng yêu cầu rõ. Không coi format, parse, test hoặc build là bằng chứng visual/device parity. Swift parse trên Windows chưa phải Apple SDK typecheck/build. Hoàn tất sửa code rồi bàn giao để người dùng build/run nếu đó là ranh giới được giao; không tự mở rộng sang phát hành.

Rà diff và chọn mức kiểm tra theo mục [Đồng bộ chỉ mục trong từng đợt thay đổi](#đồng-bộ-chỉ-mục-trong-từng-đợt-thay-đổi) ở giai đoạn 5. Không lặp validate nếu source và index vẫn giữ nguyên sau lần đạt. Ghi `FIXED` khi đã sửa nhưng còn cần xác minh và `VERIFIED` cho kịch bản thực sự đã kiểm chứng. Nếu thiếu đầu vào, nêu nguyên nhân, phần đã xong và dữ liệu tối thiểu cần bổ sung. Không sửa thử hàng loạt cấu hình.

Bàn giao hành vi đã đổi, kiểm tra đã chạy, giới hạn và đường dẫn artifact. Không khẳng định clone 100% khi còn phần chưa quan sát/đo được. Kết thúc với source/index nhất quán; không tự commit/publish nếu chưa được yêu cầu.
