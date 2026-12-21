# Quy trình điều tra APK cho dự án clone

Tài liệu này chuẩn hóa việc thu thập bằng chứng từ APK trước khi triển khai lại ứng dụng. Nó không quy định kiến trúc sản phẩm hay công nghệ đích; giữ các quyết định đó trong kế hoạch dự án.

## 1. Xác định đầu vào và danh tính gói

1. Ghi đường dẫn đầu vào trong hồ sơ nội bộ; không đưa đường dẫn cá nhân, tên tài khoản hay dữ liệu riêng vào tài liệu tái sử dụng.
2. Tính SHA-256 cho từng APK nhận được. Ghi tên tệp, kích thước, hash và thời điểm nhận; đừng gộp các biến thể có hash khác nhau.
3. Liệt kê archive trước khi giải mã: `AndroidManifest.xml`, `classes*.dex`, `lib/<abi>/*.so`, `assets/`, `res/`, `resources.arsc` và dấu vết `assets/flutter_assets/`.
4. Trích xuất package, version, min/target SDK, launcher, permissions, `split`, `uses-split`, ABI và cờ split bắt buộc từ manifest / metadata.
5. Với bộ APK split, lập bảng từng split: tên, hash, loại (base/config/feature), ABI hoặc locale/density được khai báo. Ghi rõ bộ có thiếu split bắt buộc hay không.
6. Không kết luận một APK đơn lẻ cài/chạy đủ chỉ vì nó giải nén được. Cũng không kết luận thư viện native bị thiếu chỉ dựa trên cờ split.
7. Xác định nền tảng bằng nhiều dấu hiệu: Flutter assets/engine/libs, DEX, Android resources, native libraries. Ghi kết luận là xác nhận hay suy luận và dẫn chứng cụ thể.
8. Không áp đặt số phiên bản JADX, SDK hay thiết bị từ một dự án lên dự án khác. Dùng công cụ đang có và ghi phiên bản đã dùng trong hồ sơ lần điều tra.

Với Flutter release AOT, `libapp.so`, Flutter assets và platform wrappers không phải bộ source Dart có thể phục hồi đầy đủ. Dùng assets, quan sát, wrapper/native interfaces và dữ liệu có bằng chứng để tái triển khai; ghi rõ phần logic không khôi phục được. Với native obfuscated code cũng không hứa lấy lại tên source hoặc cấu trúc dự án gốc.

## 2. Chọn công cụ có mục tiêu

1. Trước tiên kiểm tra công cụ sẵn có (`jadx`, `apktool`, `aapt`/`aapt2`, `apkanalyzer`, `adb`, parser ZIP). Ghi lệnh hoặc nguồn đầu ra để có thể lặp lại.
2. Chọn công cụ theo câu hỏi: JADX cho cấu trúc Java/Kotlin được khôi phục và tham chiếu; apktool cho manifest/resource smali; aapt/apkanalyzer cho metadata và tài nguyên gói; đọc DEX/smali khi cần luồng lệnh chính xác.
3. Bắt đầu từ manifest, entry point, navigation, layout/resource liên quan và package sản phẩm. Không rà toàn bộ cây decompile bằng tìm kiếm chung: phần lớn kết quả có thể đến từ SDK quảng cáo, analytics hoặc AndroidX.
4. Thu hẹp bằng tên activity/fragment, resource ID/string, callback, method/channel, URL/schema, hoặc package app-owned. Tách mã ứng dụng khỏi thư viện trước khi kết luận.
5. Dùng `rg` trên thư mục đã giới hạn và câu hỏi cụ thể. Với danh sách archive lớn, ưu tiên liệt kê ZIP hoặc `resources.arsc` thay vì mở mọi tệp.
6. Đừng lấy số lượng màn hình, chuỗi hay animation của SDK làm số liệu của ứng dụng.

## 3. Xử lý mã khôi phục không hoàn chỉnh

1. Lưu log giải mã và tổng số lỗi; JADX tạo được Java không có nghĩa mã đó biên dịch được hoặc phản ánh nguyên văn source.
2. Khi gặp `Method not decompiled`, `UnsupportedOperationException`, nhánh thiếu, vòng lặp đáng ngờ hoặc control flow bất khả tín, đánh dấu symbol là chưa xác nhận.
3. Mở smali/bytecode của đúng class/method để kiểm tra thứ tự nhánh, hằng số, invoke, register và exception edges. Dùng đây làm bằng chứng hành vi khi Java khôi phục sai.
4. So sánh với call sites, interface/callback, resource và hành vi runtime có liên quan. Không “sửa” mã JADX bằng trực giác rồi trích nó như nguồn gốc.
5. Ghi riêng điều quan sát trực tiếp trong bytecode, cách diễn giải, và phần còn chưa biết. Tên obfuscated là nhãn snapshot; không gán thành tên domain gốc.
6. Nếu dữ kiện không đủ, giữ `unknown`; đừng điền giá trị thời gian, điều kiện mở khóa, âm sắc hay lỗi giả định.

### Kiểm kê chéo

Lấy hợp các dấu vết từ bốn nguồn trong phạm vi. Ghi nguồn chưa có quyền truy cập hoặc chưa chạy được. Đừng bắt đầu bằng danh sách màn đã có ở clone.

| Mã tính năng | APK và điểm vào | Mã và nơi gọi | Tài nguyên hoặc cấu hình | Quan sát runtime | Mã nhánh | Kết luận và việc còn lại |
| --- | --- | --- | --- | --- | --- | --- |
| F-DL | Receiver nhận thao tác hủy | Handler và tác vụ đang tải | Chuỗi Hủy trong thông báo | Chưa thử | DL-01, DL-02 | Cần kiểm tra hủy khi màn đã đóng |

1. Liệt kê entry point từ manifest, shortcut, deep link, notification, service, worker và route nội bộ. Đối chiếu với callback, nơi đọc ghi dữ liệu và SDK. Tách mã thư viện khỏi tính năng sản phẩm.
2. So ngược menu, chuỗi lỗi, style, asset, cấu hình và các trạng thái thực tế với danh sách trên. Tìm đường gọi bị che bởi lần đầu, ngôn ngữ, quyền, đăng ký trả phí, cờ cấu hình hoặc dữ liệu đặc biệt.
3. Mục chỉ có tài nguyên cần tìm nơi dùng, kể cả tra theo tên động. Mục chỉ thấy trên máy cần truy điều kiện kích hoạt. Mục chỉ thấy trong code cần kiểm tra đường gọi còn hoạt động. Giữ trạng thái chưa rõ khi chưa đủ căn cứ. Không tự triển khai mọi tài nguyên thừa.
4. Hợp nhất alias có cùng hành vi nhưng giữ từng đường vào có điều kiện khác. Phân loại đã truy, chưa rõ, không còn đường gọi có bằng chứng hoặc ngoài phạm vi có lý do. Khi đổi APK hoặc tiếp tục dự án, so phần thêm, mất và đổi với lần kiểm kê trước. Không xóa dấu vết cũ trước khi xác minh.
5. Trước bàn giao, rà mục trong phạm vi thiếu mã nhánh, nhánh thiếu tính năng cha và tính năng clone không có căn cứ. Ghi rõ số mục chưa khảo sát. Mọi dòng mẫu ở đây chỉ minh họa cách ghi.

## 4. Truy vết luồng và đặc tả hành vi

1. Bắt đầu từ entry point và navigation graph; đi theo route tới màn hình, UI event, state owner, repository/service và callback kết quả.
2. Với mỗi thao tác trọng yếu, ghi chuỗi caller → callee và trạng thái trước/sau. Bao gồm đường lỗi, hủy, back, lifecycle và điều kiện không khả dụng khi tìm được.
3. Tách dữ liệu giao diện khỏi logic miền: model/schema, giới hạn, đơn vị, giá trị mặc định và migration/versioning.
4. Lập catalog màn hình theo route và trạng thái: lần đầu, rỗng, đang tải, thành công, lỗi, bị khóa, dialog/sheet và trạng thái sau thao tác. Chỉ ghi trạng thái có bằng chứng.
5. Ghi catalog hành vi: trigger, kết quả, side effect, lưu trữ, quyền/mạng cần dùng và cách quay lui. Không suy tính năng từ tên nút đơn thuần.
6. Lập catalog motion theo trigger/target/property/from/to/unit/duration/delay/curve/repeat/lifecycle. Nếu giá trị đến từ framework hoặc thiếu do decompile, giữ symbolic/unknown.
7. Lập bản đồ dữ liệu: schema, key, kiểu, đơn vị, miền hợp lệ, file mẫu, nơi đọc/ghi, giới hạn, tương thích phiên bản và hành vi khi dữ liệu sai.
8. Lập bản đồ localization: locale thật, fallback, key app-owned, placeholders, plural/format và tài nguyên flag. Tách chuỗi SDK khỏi danh sách app.
9. Ghi dimensions, colors, styles, font families/weights, density qualifiers, vector/raster và animation assets theo resource ID cùng nơi sử dụng.

## 5. Tài nguyên và quyền sở hữu

1. Chỉ trích xuất tài nguyên cần thiết cho phạm vi đã chọn; ghi đường dẫn archive, hash, định dạng, kích thước và tham chiếu sử dụng.
2. Phân biệt tài nguyên app-owned với SDK. Xác nhận qua nơi tham chiếu, package/resource namespace và layout/flow; tên tệp chứa “ad” tự nó không chứng minh thuộc SDK.
3. Với raster, vector, Lottie, font hoặc audio được đưa vào bản dựng mới, giữ nguyên alpha/transparency, kích thước và biến thể density cần thiết.
4. Tạo accessor/manifest tài nguyên có tên ổn định và thuộc tính rõ ràng (ví dụ: nguồn, loại, kích thước/hash, alpha, màn hình dùng). Tránh hardcode đường dẫn giải mã vào mã runtime.
5. Không làm phẳng vector hoặc nền trong suốt thành ảnh opaque nếu việc đó đổi hiển thị. Soát thử nền sáng/tối khi alpha có ý nghĩa.
6. Không đưa toàn bộ assets SDK vào sản phẩm chỉ vì đã giải mã được. Giữ nguồn gốc và phạm vi sử dụng của từng asset app-owned.

## 6. Đối chiếu runtime khi phù hợp

1. Khi clone đầy đủ, chủ động khảo sát app gốc trong môi trường phù hợp để lập kịch bản đối chiếu. Với yêu cầu hẹp, kiểm tra runtime khi được yêu cầu hoặc khi bằng chứng tĩnh chưa đủ. Nếu không có app gốc chạy được, ghi rõ chưa kiểm tra và tiếp tục phần độc lập có đủ bằng chứng.
2. Trước khi thay đổi mã sản phẩm, chụp ảnh BEFORE mới cho đúng màn hình/trạng thái cần chẩn đoán; chỉ lưu bằng chứng liên quan trong thư mục inspection có timestamp.
3. Ghi thiết bị/emulator, API, density, locale, hướng, cỡ chữ, build/package/split và bước tái hiện. Ảnh một cấu hình không chứng minh mọi thiết bị.
4. Chụp phần UI của app có liên quan. Không lưu notification, cửa sổ khác, thông tin cá nhân hoặc màn hình ngoài luồng.
5. Tái hiện state bằng thao tác có kiểm soát; ghi video/ảnh, UI hierarchy, log hoặc file đầu ra chỉ khi cần trả lời câu hỏi cụ thể.
6. Phân biệt app đã cài với APK đang phân tích bằng package, version, split và hash nếu có thể. Cùng package không chứng minh byte-for-byte giống nhau.
7. Build thành công chỉ chứng minh khả năng build. Không coi đó là bằng chứng runtime parity; so sánh cùng scenario trên app gốc và bản mới khi runtime verification nằm trong phạm vi.
   Nếu quảng cáo/mạng làm sai lệch quan sát, tách kịch bản offline và online khi phù hợp. Ghi rõ môi trường mạng, không suy từ offline rằng app không có ads, paywall hay luồng server.
8. Không gọi backend riêng của ứng dụng gốc, không phát lại request có xác thực, không dùng token/credential hay dữ liệu tài khoản. Ghi các chức năng phụ thuộc backend là chưa xác minh hoặc ngoài phạm vi.

## 7. Mức độ bằng chứng

Dùng đúng một nhãn chính cho từng kết luận:

- **Xác nhận**: trực tiếp thấy trong manifest/resource/bytecode/schema hoặc tái hiện được runtime. Ghi nguồn, symbol/resource, vị trí hoặc artifact.
- **Suy luận**: giải thích hợp lý dựa trên bằng chứng gián tiếp. Nêu dữ kiện dẫn tới suy luận và điều kiện có thể làm nó sai.
- **Chưa biết**: chưa có bằng chứng đủ hoặc công cụ không phục hồi được. Không chuyển thành mặc định sản phẩm mà không ghi quyết định.

Ví dụ bản ghi ngắn:

```yaml
claim: "Nút Play bắt đầu phát tuần tự các note trong lưới"
status: confirmed
source: "DrawMusicView.onTouchEvent -> Sequencer.start"
location: "decoded/sources/.../DrawMusicView.java:940; bytecode checked: no"
runtime: "not checked"
notes: "Chưa xác nhận âm sắc nghe được tương đương"
```

```yaml
claim: "Cài APK base đơn lẻ là đủ"
status: unknown
source: "Manifest yêu cầu base__abi split"
next_evidence: "Kiểm tra bộ split cài sẵn hoặc thử cài trong emulator được phép"
```

## 8. Gói bàn giao điều tra

Tạo các artifact tối thiểu phù hợp với phạm vi; tránh bản chép toàn bộ cây giải mã:

- `REPORT.md`: đầu vào/hash, công cụ, phương pháp, phát hiện, giới hạn và liên kết artifact.
- `screen-state-catalog.md` và `behavior-flow.md`: route/state cùng caller/callee, kết quả và lỗi đã xác nhận.
- `motion-catalog.json` hoặc bảng tương đương: trường motion có nguồn và trạng thái bằng chứng.
- `data-schema.md`, `localization-map.csv` và `asset-manifest.csv` khi các miền này thuộc phạm vi.
- `evidence/`: ảnh/clip/log/file tối thiểu, đặt tên theo scenario và timestamp; ghi môi trường, không chứa dữ liệu ngoài luồng.
- `unknowns.md`: câu hỏi chưa giải quyết, tác động nếu cần triển khai và bằng chứng cụ thể cần bổ sung.

Ví dụ asset manifest:

```csv
asset_id,archive_path,type,sha256,alpha,owner,evidence,used_by
editor_grid,res/drawable/editor_grid.xml,vector,<hash>,yes,app,layout/fragment_draw.xml,Editor
wait_animation,assets/loading.lottie,lottie,<hash>,yes,app,export dialog reference,Export progress
```

Trước khi bàn giao, rà lại mọi khẳng định để đảm bảo mỗi dòng xác nhận có nguồn; mọi suy luận được ghi nhãn; unknown không bị thay bằng con số ước lượng; tài nguyên có ownership; kết luận runtime nêu đúng môi trường và giới hạn.

## 9. Thứ tự thực hiện và dừng đúng lúc

1. **Nhận gói**: hash từng file, inventory archive và ghi rõ split có sẵn.
2. **Định vị nền tảng**: kiểm tra dấu vết Flutter/native, entry point và tài nguyên app-owned.
3. **Lập câu hỏi**: ưu tiên màn hình/luồng được yêu cầu; không giải mã sâu phần không ảnh hưởng phạm vi.
4. **Truy vết**: từ route tới event, state, model, lưu trữ và side effect; mở bytecode khi source khôi phục không đáng tin.
5. **Lập catalog**: màn hình + state, hành vi, motion, schema, locale và asset theo mức liên quan.
6. **Đối chiếu** theo mục 6 và [bảng nhánh](logic-parity.md). Chụp trạng thái liên quan trước khi sửa lỗi hình thức.
7. **Bàn giao**: cập nhật báo cáo, bằng chứng, unknowns và danh sách luồng chưa kiểm tra.

Mỗi vòng điều tra nên trả lời một câu hỏi có thể kiểm chứng. Ví dụ: “Tap Save ghi JSON ở đâu?”, “Màn hình mở khi dữ liệu rỗng trông thế nào?”, “Motion có timing cụ thể trong XML hay chỉ dùng cấu hình framework?”. Nếu kết quả chỉ là một tập lớn file dump, hãy thu hẹp lại theo route, symbol hoặc resource ID.

Không cần hoàn tất mọi màn hình trước khi báo cáo một luồng độc lập. Ghi phạm vi đã khảo sát và phần còn lại để người triển khai biết mức bao phủ. Các hằng số tìm được trong một app (kích thước grid, BPM, tên locale, định dạng project, tên file) là dữ liệu của app đó; không biến chúng thành mặc định dùng chung cho APK khác.

Quyết định consequential còn thiếu như nền tảng đích, phạm vi feature, yêu cầu offline, mức tương thích dữ liệu hoặc hành vi monetization cần được nêu thành câu hỏi cụ thể trước khi tạo code. Những lựa chọn nhỏ về tên artifact hay định dạng bảng có thể giải quyết theo mặc định hợp lý và ghi lại.

### Mẫu ghi nhận một scenario runtime

```yaml
scenario: "Mở draft đã lưu"
status: confirmed
apk_identity: "package/version; split set recorded"
environment: "device/API/density/locale/orientation"
steps: ["Library", "Drafts", "tap Bear draft"]
observed: "Editor hiển thị cùng nét và BPM đã lưu"
evidence: ["evidence/2026-11-03/open-draft.png"]
limits: "Một thiết bị, locale en-US; chưa thử dữ liệu lỗi"
```

### Mẫu flow có nhánh lỗi

```text
UI event: Export WAV
  -> validate project [confirmed: source method]
  -> snapshot/save draft [confirmed: storage call]
  -> render audio [confirmed: renderer; sound quality unknown]
  -> success: open Library [runtime confirmed on device/API]
  -> failure: show message [inferred from callback; not reproduced]
```

Chỉ giữ artifact cần cho tái hiện và review; xóa hoặc loại khỏi gói bàn giao các dump chứa dữ liệu không liên quan. Dùng placeholder cho hash trong ví dụ, còn giá trị thật chỉ ghi ở hồ sơ dự án có kiểm soát.
