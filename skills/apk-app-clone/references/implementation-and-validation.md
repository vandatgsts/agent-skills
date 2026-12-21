# Triển khai và xác minh bản clone

Đọc khi code, sửa tương tác, nối nền tảng hoặc chuẩn bị build. Chọn các mục phù hợp APK và yêu cầu; không biến tính năng của Draw Music thành yêu cầu app khác.

## Kiến trúc và lát cắt chức năng

Lấy các mã trong [bảng nhánh](logic-parity.md) làm đầu vào. Mỗi lát cắt phải chỉ ra nhánh đã nối, nhánh còn thiếu và ca thử phân biệt. So kỳ vọng từ bản gốc với kết quả thực tế trước khi đóng module. Dùng lại cùng mã khi sửa hồi quy.

| Lớp | Hợp đồng cần làm rõ | Kiểm tra phù hợp |
| --- | --- | --- |
| UI/route | Input, phản hồi, điều hướng/đóng/hủy | Widget và runtime cùng kịch bản |
| Controller/state | Ownership, derived state, undo/redo, busy/pending | Unit/widget transitions |
| Model/schema | Version, defaults, giới hạn, migration, đơn vị | Parse/serialize/round-trip fixtures |
| Repository | Atomic writes, ownership, ID/tên, collision | File thật trong root tạm |
| Native/engine | Payload, callbacks, clock/thread/queue, teardown | Targeted native checks và thiết bị |
| SDK/service | Adapter, config, consent, entitlement | Fake tests và SDK/device checks riêng |

Không đưa mọi chức năng vào một màn lớn. Tách module theo trách nhiệm có thật, giữ một chủ sở hữu lifecycle/state khi chỉ chia file. Refactor cập nhật parts/import/routes và symbol ranges.

## Tương tác và dialog

- Lựa chọn nháp có phản hồi nhìn thấy được và semantics selected; kiểm tra đổi lựa chọn và mở lại.
- Placement logic không tự xác định thêm màn/route. Khi bằng chứng yêu cầu một màn đổi quảng cáo theo lựa chọn, giữ draft và widget/route đó; kiểm tra chọn → đổi placement tại chỗ → Apply một lần → lưu cờ → điều hướng một lần. Phân biệt first-run chưa chọn với người dùng cũ có lựa chọn hiện tại.
- Apply/Save commit; Cancel/barrier/back giữ state cũ theo hợp đồng. Chuyển tab không tự commit.
- Kiểm tra mounted/lifecycle khi route/picker trả kết quả. Pop dialog trước route tiếp theo khi workflow yêu cầu.
- Phân biệt tap không chạy với tap có chạy nhưng không hiện state. Disabled/busy cần phản hồi rõ.
- Kiểm tra cancel/error/double-tap/callback muộn/disposal theo rủi ro.
- Khi static không đủ cho layout/hit-testing, chụp màn trước sửa và tái hiện đúng viewport/state sau sửa.

Ví dụ Draw Music: thumbnail Photo đã cập nhật draft nhưng thiếu viền/selected semantics. Sửa phản hồi; không đổi Gallery hay đòi storage permission khi chưa có bằng chứng picker lỗi.

## Assets, text và motion

Lưu mapping nguồn → file sản phẩm → accessor. Giữ dimensions, alpha, color, font weights; xem kỹ launcher corners và nền trong suốt. Chuyển PNG sang WebP cần so decoded pixels khi yêu cầu lossless. Giữ thay đổi recompression của người dùng.

Migration chỉ đổi đúng asset paths cũ đã xác định; ảnh user/thumbnail vẫn giữ hợp đồng riêng. Chạy generator của dự án và cập nhật index khi source đổi; tìm cả paths nhúng trong JSON/model.

Giữ locale/fallback/alias/placeholders và font coverage. Trên Windows ưu tiên patch UTF-8 trực tiếp: pipeline có thể thay dấu tiếng Việt bằng `?` trước khi ghi UTF-8. JSON hợp lệ chưa chứng minh text còn đúng.

Motion có trigger/end/cleanup; dừng animation lặp khi offstage/disposed hoặc reduced motion theo dự án. Một ảnh không cho biết duration/curve.

Với onboarding pager có Ads ở ranh giới, Next và swipe phải dùng chung hợp đồng chuyển trang/guard. Phân biệt chuyển bằng code với swipe đã settled để callback ScrollEnd không kích hoạt Ads hoặc animate lần hai. Kiểm tra dots, busy/scroll lock, callback stale/dispose, Back và thời điểm lưu completion; số trang, boundary, duration/curve theo app, không sao chép nguyên từ case study.

## Storage, picker và export

- Phân biệt app-owned files, picker temp và file ngoài. Chuẩn hóa/copy ảnh vào managed storage trước khi lưu reference lâu dài.
- Recovery khi cần: stage snapshot trước picker; khôi phục/save bền vững rồi mới clear. Chỉ gọi lost-data API ở nền tảng hỗ trợ.
- Serialize thao tác chồng lấn và dùng atomic writes. Import tạo identity mới khi cần tránh đè dự án.
- Canonicalize root/path để xử lý alias; vẫn giới hạn parent, symlink, file type/size/ownership. Không nới traversal check để chữa lỗi alias.
- Portable format mang dữ liệu có thể chuyển máy; không tin private paths từ JSON ngoài. Validate version/schema/limits.
- Tên project và export filename là hai luồng. Khi cần tên đã nhập ở Library/share, sanitize title, giữ Unicode/extension, suffix collisions và trả retained path cuối cùng.
- Kiểm tra header/codec/track/duration, đọc mở lại và OS Save/Open/Share. SnackBar thành công chưa chứng minh file đúng.

### Cài mới, nâng cấp và khôi phục

Áp dụng khi thay đổi schema, ID, giá trị mặc định, đường dẫn hoặc tài nguyên được dữ liệu cũ tham chiếu. Thử trên bản ghi mẫu và môi trường kiểm thử phù hợp. Không xóa dữ liệu người dùng để tạo trạng thái cài mới.

1. Dùng bản clone cũ tạo dữ liệu đại diện gồm bản đã lưu, bản nháp và tùy chọn khác mặc định. Ghi giá trị kỳ vọng, ID và tệp liên quan. Nếu thiếu bản cũ, dùng fixture đúng schema cũ và báo rõ chỉ kiểm tra được migration.
2. Cài đè bản clone mới có cùng định danh, chữ ký tương thích và phiên bản phù hợp. Giữ dữ liệu. Mở lại, chỉnh sửa, lưu và khởi động lại lần hai để phát hiện chuyển đổi lặp, mất liên kết hoặc nhân đôi bản ghi. Không cài đè bản clone lên app gốc.
3. Với ID bị bỏ, kiểm tra nội dung do người dùng tạo còn đọc được và không bị gán nhầm sang tài nguyên mới. Đối chiếu chính sách đã xác nhận khi thiếu tài nguyên. Báo riêng phần không thể khôi phục. Với chuyển đổi gián đoạn, kiểm tra lỗi không làm mất dữ liệu đầu vào bằng fixture an toàn khi có thể.
4. Thử cài mới riêng trên thiết bị hoặc hồ sơ thử nghiệm phù hợp, kiểm tra giá trị mặc định và dữ liệu mẫu. Tách kết quả này khỏi nâng cấp, khôi phục sau đóng tiến trình và khôi phục từ bản sao lưu nếu có hỗ trợ.

## Native bridge và engine

Ghi channel/method/event, payload, error/cancel và result duy nhất. Trace hai chiều: UI/controller → invoke → handler → worker → callback/event → state.

Control/result/UI về main; DSP/render/file dài ở worker phù hợp. Session/generation guards loại kết quả cũ. Pause/stop/dispose/interruption có ownership rõ; không khóa main chờ worker có thể callback về main.

Giữ clock/đơn vị/constants/biên đã xác nhận của thuật toán. Tùy loại app, đối chiếu block partition, progress, release tail, orientation hoặc output codec. Không lấy timer UI làm clock của engine cần độ chính xác sample.

iOS triển khai cùng hợp đồng bằng Apple APIs; kiểm tra Xcode membership/plist/resources/plugin registration. Phân biệt syntax parse với SDK typecheck/build và device runtime.

## Ads, Premium, Firebase và backend

Chỉ làm khi thuộc phạm vi; hành vi APK không tự cho phép dùng tài khoản/backend gốc.

- Ads: đối chiếu bảng placement/trigger và chính sách load, loading, timeout/cooldown đã được chọn; giữ consent, cache/lease ownership, chặn fullscreen chồng và xử lý callback cũ. Không mặc định phải preload hoặc phải có cooldown. Reward chỉ từ callback earned. Đọc [ads-orchestration.md](ads-orchestration.md) khi làm luồng này; Close/dismiss không tự cấp quyền.
- Premium: làm rõ native store/sandbox/phạm vi tạm nếu chưa biết. Startup/in-app/rewarded entry có thể khác; không gom vì artwork giống. Pending/cancel/error không cấp quyền; quy định restore/expiry/revoke. Sandbox local chưa xác minh store thật.
- Firebase: Android thường `android/app/google-services.json`; iOS `ios/Runner/GoogleService-Info.plist`. Kiểm tra app/bundle ID và resource packaging thực tế. Native default initialization có thể đủ; không tự sinh Dart config nếu không cần.
- Telemetry: không có deviceId getter trong app chưa chứng minh SDK không thu identifier. Phân biệt Android/hardware ID, advertising ID, app-instance ID, installation ID; kiểm tra SDK/config trước khi kết luận.
- Config đã chép, SDK init thành công và backend receipt là ba mức xác minh riêng.
- Override tạm và workaround version phải có phạm vi/điều kiện gỡ. Khi phát hành, kiểm tra policy và SDK/plugin compatibility hiện tại, không chép pins cũ sang app mới.

## Build trên đúng máy

1. Xác định host/OS/Flutter/Java/Gradle/SDK/NDK phát sinh lỗi. Build máy này không xác nhận nguyên nhân lỗi trên máy khác.
2. Lấy lệnh/log quanh lỗi đầu tiên; phân biệt compile, dependency, signing, packaging, Flutter post-build check. Chỉ đổi nguyên nhân có bằng chứng.
3. ANDROID_HOME trỏ SDK root chứa platform-tools/build-tools/platforms; `.android` là preferences. `sdk.dir` thuộc máy build. Tránh ANDROID_SDK_ROOT mâu thuẫn; không chép local.properties của máy khác.
4. Kiểm tra tools/platform/NDK theo project. License unknown có thể do parser/tool-output compatibility; đọc stderr, không tự coi là bị từ chối hoặc chấp nhận license hộ user.
5. Keystore có thể là absolute path ngoài project/khác ổ hoặc relative theo resolver dự án. Java properties dùng `/` hoặc escape dấu backslash trên Windows. Giữ credentials/keystore ngoài Git và không in password.
6. Lỗi `failed to strip debug symbols` có thể do apkanalyzer hậu build thất bại/thiếu metadata, không chỉ llvm-strip. Xem log/tool source đúng phiên bản, AAB symbol entries, argv/exit code và NDK trước khi đổi debugSymbolLevel/doNotStrip.
7. Không sửa Flutter SDK/Pub cache hay tắt strip check để che lỗi. Workaround cần evidence, version/scope và cách gỡ.

Unsigned diagnostic artifact có thể cô lập packaging khi phù hợp; nó không xác minh signing và không phải bản phân phối. Đặt trong thư mục bằng chứng rõ ràng; không silently dùng debug key hay thay credentials. Override chẩn đoán tạm không trở thành source config.

## Bằng chứng hoàn thành

Khi cài để đối chiếu, xác định đúng package/variant và giữ riêng app gốc với bản clone theo identity đã chọn. Không tự uninstall/clear data để chữa lỗi build. Nếu app vẫn hiện UI cũ, so artifact/package/version/hash và bản thực sự cài; chỉ force lại tác vụ bị stale khi có bằng chứng. Không mặc định xóa toàn bộ cache hoặc chạy clean cho mỗi lần sửa.

Đường dẫn APK canonical có thể bị lượt build khác ghi đè sau khi cài. Giữ riêng digest/ABI/variant của artifact đã triển khai, bản đang cài và file hiện có trên đĩa; cùng đường dẫn không chứng minh cùng byte. Nếu chúng khác nhau, giới hạn kết luận theo session/trace và xác nhận người dùng thực có, không gán bằng chứng runtime cho artifact mới chưa chạy. Không ghi đè phiên app hoặc artifact của công việc khác chỉ để làm báo cáo khớp.

| Khẳng định | Bằng chứng tương ứng |
| --- | --- |
| Thuật toán/schema đúng ở cases đã thử | Fixtures/assertions có đầu vào và output có ý nghĩa |
| Callback/state/route hoạt động | Interaction test, không chỉ instantiate widget |
| Native compile | Compiler/build task đúng variant/toolchain |
| File dùng được | Metadata và decode/open output thật |
| UI giống ở kịch bản đã thử | Before/after cùng route/viewport/state |
| Lifecycle/hardware đúng | Thực thi trên nền tảng/thiết bị phù hợp |
| SDK/store/backend thật hoạt động | Bằng chứng SDK/device/backend/store tương ứng |
| Có release ký | Artifact ký đúng key/variant; unsigned không đủ |

Không suy từ BUILD SUCCESSFUL sang mọi hàng. Khi targeted checks qua, chỉ mở rộng/repeat tests nếu có thay đổi, failure hoặc rủi ro chưa giải quyết. Sau sửa: format, targeted checks, đồng bộ index/symbol/flow/bug, review diff. Không tự chạy Flutter/Dart analyzer. Bàn giao rõ phần user cần build/run và phần chưa kiểm chứng.
