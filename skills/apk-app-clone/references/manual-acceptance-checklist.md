# Checklist tự kiểm tra bản clone

## Độ đầy đủ của logic

- [ ] Đã đối chiếu [kiểm kê chéo](apk-investigation.md#kiểm-kê-chéo) với [bảng nhánh](logic-parity.md), gồm xử lý nền và điểm vào phụ thuộc cấu hình. Mục chỉ có ở một nguồn đã được truy tiếp hoặc ghi rõ còn mở.
- [ ] Đã kiểm tra [quyết định còn hiệu lực](project-decisions.md) và ngoại lệ đúng phạm vi. Không tự coi khác biệt chưa giải thích là yêu cầu người dùng.
- [ ] Với module phức tạp, ghi ai thực hiện [rà soát độc lập](multi-agent-orchestration.md#rà-soát-độc-lập) hoặc lý do tự rà. Mỗi phát hiện có kết luận hoặc mã còn mở.
- [ ] Đã rà lại [ca hồi quy](logic-parity.md#chọn-ca-hồi-quy) từng đạt có phụ thuộc thay đổi, bao gồm màn dùng chung code. Giữ bằng chứng riêng cho từng build.
- [ ] Từng nhánh có điều kiện, kết quả mong đợi, căn cứ và đường gọi trong bản clone. Phần thiếu hoặc suy đoán được ghi riêng.
- [ ] Đã thử ca phân biệt giữa logic đầy đủ và cách rút gọn, gồm cả những tác dụng phụ không được xảy ra.
- [ ] Đã tách kết quả chỉ chạy ở clone khỏi kết quả đối chiếu hai bản. Các thay đổi chủ đích có dẫn chiếu tới yêu cầu.

Sao chép checklist cho từng bản cần nghiệm thu. Ghi phiên bản app gốc, phiên bản/build của bản clone, thiết bị và hệ điều hành. Tích ô khi đã quan sát kết quả mong đợi. Với ô còn trống, ghi **Lỗi**, **Chưa thử** hoặc **Không áp dụng**. Khi đối chiếu hai app, dùng cùng dữ liệu đầu vào và tính đến các thay đổi đã chủ động yêu cầu.

## Một lượt kiểm tra nhanh trên máy

- [ ] **Đúng bản cài.** Mở thông tin ứng dụng hoặc màn hiển thị phiên bản. Đối chiếu package/bundle ID, version và build với bản được giao.
- [ ] **Lần đầu và lần sau.** Mở app trên thiết bị hoặc hồ sơ thử nghiệm mới, hoàn tất onboarding, đóng rồi mở lại. Màn khởi động và lựa chọn đã lưu đúng với từng lần.
- [ ] **Luồng chính từ đầu đến cuối.** Làm cùng một tác vụ trên app gốc và bản clone. So kết quả thực tế, thứ tự màn hình và thao tác Quay lại. Với Draw Music có thể vẽ một đoạn ngắn, phát, lưu rồi mở lại để nghe.
- [ ] **Lưu, hủy và khôi phục.** Sửa một giá trị dễ nhận biết, bấm Hủy rồi mở lại để kiểm tra giá trị cũ. Làm lại với nút Lưu, đóng hẳn app rồi mở để kiểm tra giá trị mới.
- [ ] **Giao diện và tương tác.** So cùng một màn và trạng thái ở hai app. Kiểm tra chữ, ảnh, vị trí nút, hiệu ứng và phản hồi khi bấm. Mở dialog, cuộn đến cuối, thử nút chính, nút đóng và Quay lại.
- [ ] **Không gian hiển thị.** Trên các kích thước và hướng màn hình dự án hỗ trợ, mở bàn phím hoặc tăng cỡ chữ ở màn có nhập liệu. Các nút vẫn bấm được. Khi xoay, tab, nội dung đang nhập và tác vụ đang chạy giữ đúng trạng thái.
- [ ] **Gián đoạn và lỗi.** Đưa app xuống nền rồi quay lại giữa tác vụ. Với tính năng cần mạng, thử mất mạng rồi kết nối lại. App có đường tiếp tục, thử lại hoặc hủy; thao tác chỉ tạo một kết quả.

## Kiểm tra khi tính năng thuộc phạm vi

- [ ] Đã thử [nâng cấp và khôi phục](implementation-and-validation.md#cài-mới-nâng-cấp-và-khôi-phục) khi thay đổi ID hoặc dữ liệu. Ghi riêng kết quả cài mới, cài đè và migration bằng fixture.
- [ ] Đã so [bảng từng placement](ads-orchestration.md#bảng-theo-placement) với caller thực, kể cả dùng chung unit, load thành công nhưng không show, điều kiện chặn và xung đột giữa các quảng cáo.

- [ ] Đã rà từng màn có native collapse hoặc fake collapse. Khi mở, quảng cáo nổi sát đáy vùng an toàn và phủ lên thanh tab nếu có. Nội dung không co lại hoặc dịch lên. Bố cục xếp quảng cáo ngay phía trên thanh tab là lỗi trừ khi người dùng yêu cầu riêng.
- [ ] Đã thử thu gọn, chuyển màn và hiện lại theo chính sách của app. Khi ẩn hoàn toàn, không còn khoảng trống hoặc vùng chặn chạm. Đã kiểm tra tab và công cụ bên dưới vẫn bấm được.

- [ ] **Ảnh và video trên Android.** Nếu chỉ chọn tệp, dùng Photo Picker và dự phòng bằng trình chọn tài liệu hệ thống. Thử chọn, huỷ và chọn lại trên Android mới và bản cũ có hỗ trợ. Không hiện yêu cầu đọc cả thư viện. Kiểm tra `READ_MEDIA_IMAGES`, `READ_MEDIA_VIDEO` và `READ_EXTERNAL_STORAGE` trong manifest đã gộp của bản release và APK/AAB bàn giao. Xoá khai báo thừa trong app, chỉ dùng `tools:node="remove"` khi cần chặn quyền do thư viện thêm.
- [ ] **Quyền thiết bị.** Kích hoạt tính năng cần camera, ảnh hoặc thông báo. Thử cả cho phép và từ chối. Kiểm tra lời giải thích, hành vi sau mỗi lựa chọn và khả năng tiếp tục sử dụng app.
- [ ] **Tệp và chia sẻ.** Nhập một tệp hợp lệ, thử tệp lỗi và hủy trình chọn. Xuất một tệp rồi mở bằng ứng dụng khác để kiểm tra nội dung, định dạng và khả năng sử dụng.
- [ ] **Ngôn ngữ.** Đổi sang ngôn ngữ có chuỗi dài, mở dialog và màn có giá hoặc số lượng. Chữ có dấu hiển thị đúng, giá trị được điền đủ và các nút còn nhìn thấy.
- [ ] **Quảng cáo.** Với ID thử nghiệm, đi qua từng vị trí đã thiết kế. Kiểm tra đúng thời điểm hiện, đóng xong trở về đúng màn, mất mạng vẫn thoát được loading. Với rewarded, thử đóng sớm và xem đủ; phần thưởng chỉ cấp một lần khi SDK báo đủ điều kiện.
- [ ] **ATT trên iPhone.** Nếu app có tracking, thử trên thiết bị cho phép app hỏi quyền và trạng thái ATT chưa được quyết định. Kiểm tra thứ tự consent → ATT → khởi tạo quảng cáo theo cấu hình dự án. Từ chối rồi mở lại để xác nhận chức năng chính vẫn dùng được và hộp thoại không lặp. [Hướng dẫn ATT](ads-orchestration.md#att-trên-ios)
- [ ] **Premium.** Dùng tài khoản sandbox để thử mua, hủy và khôi phục. Đối chiếu giá, kỳ hạn và quyền lợi. Khi giao dịch còn chờ hoặc đã hủy, tài khoản giữ đúng trạng thái; sau khôi phục, quyền lợi và quảng cáo phản ánh giao dịch hợp lệ.
- [ ] **Push, Firebase hoặc backend.** Gửi một thông báo hoặc sự kiện thử trên đúng môi trường. Với push, kiểm tra nhận và chạm mở đúng màn. Với Analytics, Crashlytics hoặc API, đối chiếu sự kiện trên dashboard hoặc phản hồi thực tế từ máy chủ.

## Trước khi bàn giao

- [ ] **Cấu hình bản giao.** Đối chiếu package/bundle ID, chữ ký, môi trường dịch vụ, App ID/unit ID quảng cáo và product ID với cấu hình đã chốt. Trên iOS, rà `Info.plist` và entitlements theo các API thực sự dùng. Cài và mở đúng bản đã đóng gói trên từng nền tảng trong phạm vi.
- [ ] **Kết quả còn mở.** Ghi rõ mục đã thử trên thiết bị, mục mới chỉ qua test hoặc build, và lỗi còn tái hiện. Nếu bàn giao mã nguồn, đối chiếu các file/symbol đã đổi với index, flow và bug record liên quan.

Khi báo lỗi, ghi theo mẫu **build và thiết bị → màn và trạng thái ban đầu → thao tác → kết quả mong đợi → kết quả thực tế**. Đính kèm ảnh cho lỗi hiển thị hoặc đoạn log đúng thời điểm cho lỗi callback.
