# Checklist duyệt ứng dụng iOS và iPadOS

Bản [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) Apple ghi cập nhật 16/10/2026. Bao phủ các mã mục trên trang, kể cả mục đã bỏ và điều kiện riêng nền tảng. Mỗi dòng tóm tắt phép kiểm. Mở liên kết để kiểm tra đủ các khoản con, ngoại lệ và bản sửa mới trước khi kết luận. Phạm vi chính là App Store, không thay thế hợp đồng, tư vấn pháp lý hay quy định riêng của từng nước.

**Hồ sơ** · App ___ · Version/build ___ · Ngày kiểm ___ · iOS/thiết bị ___ · Storefront ___ · Kênh ___ · Người kiểm ___

**Cách ghi** · Chỉ tích khi đạt. Với dòng còn lại ghi “Lỗi”, “Chưa xác minh” hoặc “Không áp dụng” kèm lý do. Lưu mã mục, bằng chứng, bước tái hiện, kết quả mong đợi, người phụ trách và lần kiểm lại. Không ghi mật khẩu, ID quảng cáo hoặc dữ liệu người dùng thật.

## Trước khi gửi

- [ ] Đối chiếu [yêu cầu theo ngày](https://developer.apple.com/support/upcoming-requirements/) với [hướng dẫn gửi bản](https://developer.apple.com/app-store/submitting/). Ghi mốc hiệu lực, Xcode, iOS SDK, cấu hình ký, entitlement, bundle ID, version và build thực tế.
- [ ] Kiểm tra [điều khoản hiện hành](https://developer.apple.com/support/terms/), hợp đồng trả phí, thuế, ngân hàng nếu bán hàng, tư cách thương nhân EU, giấy phép địa phương và [khai báo mã hóa](https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance/).
- [ ] Soát [Before You Submit](https://developer.apple.com/app-store/review/guidelines/#before-you-submit). Cài mới và nâng cấp, thử mạng yếu, tài khoản mới/cũ, quyền bị từ chối, thiết bị hỗ trợ và locale khác nhau. Chuẩn bị QR, video hoặc phụ kiện nếu cần.
- [ ] Đối chiếu [App Privacy](https://developer.apple.com/app-store/app-privacy-details/) với dữ liệu thực tế của từng SDK, mediation, máy chủ và app. Ghi loại dữ liệu, mục đích, liên kết danh tính, tracking và bên nhận.
- [ ] Kiểm tra [PrivacyInfo.xcprivacy](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files) trong archive và báo cáo tổng hợp. So khớp tracking domains, dữ liệu thu thập, Required Reason API với lý do được phép và cách dùng thật.
- [ ] Đối chiếu cả SDK đóng gói lại với [danh sách Apple](https://developer.apple.com/support/third-party-SDK-requirements/). Kiểm manifest và chữ ký theo dạng binary, loại submission và điều kiện hiện hành.
- [ ] Kiểm tra [xóa tài khoản](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion) từ Settings, đường dẫn trực tiếp nếu dùng web, xác nhận, thời gian xử lý, dữ liệu phải giữ theo luật, thu hồi token Sign in with Apple và hướng dẫn quản lý gói còn hạn. Chỉ vô hiệu hóa tài khoản là chưa đủ.
- [ ] Với [subscription](https://developer.apple.com/app-store/subscriptions/), chụp paywall theo locale, thử sandbox khi hủy mua, mất mạng, đổi thiết bị và phục hồi. So quyền thực nhận với giá, kỳ hạn và ưu đãi trong Connect.

## Kiểm thử ATT, GDPR và CMP/UMP

Áp dụng 5.1.1(iv), 5.1.2(i) và [hướng dẫn Apple về dữ liệu và quyền riêng tư](https://developer.apple.com/support/user-privacy-and-data-use/). ATT điều chỉnh tracking theo định nghĩa Apple. Quyết định theo từng mục đích của CMP và luật áp dụng là điều kiện riêng. Apple cho phép nhiều cách sắp xếp lời nhắc. Đánh giá cả câu chữ lẫn dữ liệu truyền đi.

| Ca | Thao tác | Kết quả cần kiểm chứng |
|---|---|---|
| A1 | Cài mới, chưa trả lời ATT | Không tracking hoặc truy cập IDFA trước khi được phép. Chỉ xin khi cần, đúng ngữ cảnh, có NSUserTrackingUsageDescription rõ ràng theo ngôn ngữ. |
| A2 | Chọn Ask App Not to Track rồi mở CMP | Không mời bật lại cùng quyền. Nếu vẫn cần lựa chọn pháp lý khác, giải thích rõ phạm vi và việc lựa chọn đó không thay đổi ATT. Thử cả nút đồng ý tất cả. |
| A3 | CMP trước, từ chối mọi mục đích liên quan tracking | Không tiếp tục hỏi ATT cho các mục đích đã từ chối. Không chặn chức năng để ép đồng ý. |
| A4 | CMP đồng ý, ATT denied hoặc restricted | Không tracking qua SDK, email băm, ID khác hoặc server. Không lặp lời nhắc. |
| A5 | ATT authorized nhưng CMP từ chối hoặc rút phép | Dừng các mục đích không còn được phép, cập nhật adapter, hàng đợi và phía máy chủ. |
| A6 | Được phép ở cả hai nơi | Chỉ thực hiện mục đích đã công bố và được phép. Không fingerprinting dù đã có ATT. |
| A7 | Tắt quyền trong Settings, quay lại rồi khởi động lạnh | Đọc lại trạng thái trước khi tiếp tục xử lý. Không dùng kết quả cũ hoặc gửi bù sự kiện bị cấm. |
| A8 | CMP timeout, offline, consent hết hạn hoặc đổi vùng | Kiểm theo từng mục đích. Khi thiếu căn cứ cần thiết, không bật tracking mặc định. Ngoài vùng CMP vẫn kiểm ATT. |
| A9 | App không tracking hoặc chỉ quảng cáo theo ngữ cảnh | Kiểm luồng thực của mọi SDK và adapter. Không suy ra quyền tracking từ canRequestAds, nhãn non-personalized hay IDFA bằng 0. |
| A10 | Thử đóng pre-prompt, từ chối quyền và nhận thưởng | Không thưởng cho cấp quyền, không giả hộp thoại hệ thống, không buộc bật tracking để tiếp tục. |

Ghi thời điểm app mở, khởi tạo SDK, trạng thái ATT, lựa chọn CMP từng mục đích và request đầu tiên. Dùng log đã ẩn thông tin và ảnh đúng màn hình khi được phép. Thiếu quan sát runtime thì ghi chưa xác minh. Với A2, kiểm riêng UI và hành vi mạng, vì UI gây nhầm lẫn vẫn là phát hiện dù chưa thấy tracking.

## 1. An toàn

- [ ] [1.1](https://developer.apple.com/app-store/review/guidelines/#1.1) Rà nội dung có sẵn, đầu ra AI, quảng cáo và nội dung người dùng theo các mục dưới.
- [ ] [1.1.1](https://developer.apple.com/app-store/review/guidelines/#1.1.1) Loại nội dung phỉ báng, kỳ thị, bắt nạt hoặc gây hại cho nhóm người.
- [ ] [1.1.2](https://developer.apple.com/app-store/review/guidelines/#1.1.2) Rà bạo lực chân thực, ngược đãi động vật và hình tượng kẻ thù nhắm vào nhóm cụ thể.
- [ ] [1.1.3](https://developer.apple.com/app-store/review/guidelines/#1.1.3) Loại hướng dẫn nguy hiểm, khuyến khích dùng vũ khí trái phép và giao dịch vũ khí bị cấm.
- [ ] [1.1.4](https://developer.apple.com/app-store/review/guidelines/#1.1.4) Chặn nội dung khiêu dâm, môi giới mại dâm và khai thác tình dục.
- [ ] [1.1.5](https://developer.apple.com/app-store/review/guidelines/#1.1.5) Kiểm tra kích động tôn giáo và trích dẫn sai văn bản tôn giáo.
- [ ] [1.1.6](https://developer.apple.com/app-store/review/guidelines/#1.1.6) Kiểm tra tính thật của dữ liệu, chức năng giả, trò đùa gây hiểu nhầm và định vị giả.
- [ ] [1.1.7](https://developer.apple.com/app-store/review/guidelines/#1.1.7) Không trục lợi từ thảm họa, xung đột hay sự kiện gây tổn thương.

- [ ] [1.2](https://developer.apple.com/app-store/review/guidelines/#1.2) Thử lọc trước đăng, báo cáo, phản hồi kịp thời, chặn người lạm dụng và liên hệ công khai, kể cả AI. Rà chat ngẫu nhiên hoặc ẩn danh và nội dung nhạy cảm từ web.
- [ ] [1.2.1](https://developer.apple.com/app-store/review/guidelines/#1.2.1) Nội dung creator có kiểm duyệt, chỉ rõ phí, nhận diện nội dung vượt tuổi và hạn chế truy cập theo tuổi khai báo hoặc xác minh.

- [ ] [1.3](https://developer.apple.com/app-store/review/guidelines/#1.3) Kids Category có cổng phụ huynh cho liên kết ngoài và mua hàng. Kiểm tra giới hạn dữ liệu, quảng cáo và analytics cùng bằng chứng ngoại lệ.

- [ ] [1.4](https://developer.apple.com/app-store/review/guidelines/#1.4) Thử trường hợp có thể gây tổn thương thể chất, kể cả khi cảm biến trả sai.
- [ ] [1.4.1](https://developer.apple.com/app-store/review/guidelines/#1.4.1) Y tế có phương pháp, bằng chứng độ chính xác, khuyến cáo gặp bác sĩ và hồ sơ quản lý khi cần.
- [ ] [1.4.2](https://developer.apple.com/app-store/review/guidelines/#1.4.2) Tính liều thuốc có nguồn tổ chức đủ điều kiện hoặc phê duyệt phù hợp và kế hoạch duy trì.
- [ ] [1.4.3](https://developer.apple.com/app-store/review/guidelines/#1.4.3) Không cổ súy thuốc lá, vape, ma túy, lạm dụng rượu hoặc hỗ trợ giao dịch bị cấm. Xác minh ngoại lệ có phép.
- [ ] [1.4.4](https://developer.apple.com/app-store/review/guidelines/#1.4.4) Chỉ dùng chốt kiểm tra nồng độ cồn do cơ quan thực thi công bố, không khuyến khích lái xe khi say.
- [ ] [1.4.5](https://developer.apple.com/app-store/review/guidelines/#1.4.5) Không thúc đẩy thử thách nguy hiểm khi dùng thiết bị.

- [ ] [1.5](https://developer.apple.com/app-store/review/guidelines/#1.5) Mở thử Support URL và kênh liên hệ trong app. Đối chiếu thông tin nhà phát triển.

- [ ] [1.6](https://developer.apple.com/app-store/review/guidelines/#1.6) Kiểm tra quyền truy cập, lưu trữ, truyền dữ liệu và bảo vệ dữ liệu khỏi bên thứ ba trái phép.

- [ ] [1.7](https://developer.apple.com/app-store/review/guidelines/#1.7) Ứng dụng báo tội phạm có cơ quan thực thi địa phương tham gia tích cực và chỉ hoạt động tại nơi được hỗ trợ.

## 2. Hiệu năng và kỹ thuật

- [ ] [2.1](https://developer.apple.com/app-store/review/guidelines/#2.1) Thử bản gửi thật trên thiết bị, backend hoạt động, không crash, placeholder hay URL hỏng. Reviewer vào được mọi luồng, kể cả IAP, bằng tài khoản hợp lệ hoặc chế độ demo được chấp thuận.

- [ ] [2.2](https://developer.apple.com/app-store/review/guidelines/#2.2) Đưa bản beta vào TestFlight, kiểm tra quy định thử nghiệm và không thu phí tester trái phép.

- [ ] [2.3](https://developer.apple.com/app-store/review/guidelines/#2.3) Đối chiếu mọi bản dịch, trang sản phẩm và nhãn quyền riêng tư với build.
- [ ] [2.3.1](https://developer.apple.com/app-store/review/guidelines/#2.3.1) Review Notes nêu cụ thể thay đổi và cách truy cập. Không che tính năng, đổi hành vi khi review hay quảng bá sai.
- [ ] [2.3.2](https://developer.apple.com/app-store/review/guidelines/#2.3.2) Chỉ rõ nội dung phải mua thêm. Thử mở và hoàn tất IAP được quảng bá.
- [ ] [2.3.3](https://developer.apple.com/app-store/review/guidelines/#2.3.3) Ảnh chụp thể hiện app đang sử dụng, không chỉ có splash hoặc login.
- [ ] [2.3.4](https://developer.apple.com/app-store/review/guidelines/#2.3.4) Video preview phản ánh trải nghiệm thật, kiểm tra quyền âm thanh và nội dung bổ sung.
- [ ] [2.3.5](https://developer.apple.com/app-store/review/guidelines/#2.3.5) Danh mục chính phản ánh đúng chức năng.
- [ ] [2.3.6](https://developer.apple.com/app-store/review/guidelines/#2.3.6) Khai chính xác bảng tuổi, hạn chế nội dung và yêu cầu phân loại tại từng nước.
- [ ] [2.3.7](https://developer.apple.com/app-store/review/guidelines/#2.3.7) Tên riêng tối đa 30 ký tự. Rà subtitle, từ khóa, nhãn hiệu, giá và tuyên bố gây hiểu lầm.
- [ ] [2.3.8](https://developer.apple.com/app-store/review/guidelines/#2.3.8) Icon, metadata và hình ảnh phù hợp mọi lứa tuổi. Kiểm tra cách dùng từ chỉ trẻ em.
- [ ] [2.3.9](https://developer.apple.com/app-store/review/guidelines/#2.3.9) Có quyền dùng tài sản và dữ liệu giả thay cho thông tin cá nhân thật trên ảnh.
- [ ] [2.3.10](https://developer.apple.com/app-store/review/guidelines/#2.3.10) Không đưa nền tảng khác vào metadata hoặc UI khi không có lý do chức năng được phép.
- [ ] [2.3.11](https://developer.apple.com/app-store/review/guidelines/#2.3.11) Bản đặt trước khớp sản phẩm phát hành và lịch công bố.
- [ ] [2.3.12](https://developer.apple.com/app-store/review/guidelines/#2.3.12) What's New mô tả thay đổi cụ thể, trừ bản sửa lỗi hoặc tối ưu đơn thuần.
- [ ] [2.3.13](https://developer.apple.com/app-store/review/guidelines/#2.3.13) Thử thời gian, loại sự kiện, đối tượng, phí và deep link vào đúng nội dung sự kiện.
- [ ] [2.3.14](https://developer.apple.com/app-store/review/guidelines/#2.3.14) Creative assets đúng thương hiệu và chức năng, phù hợp mọi tuổi, không giá cụ thể hay cam kết thiếu căn cứ.

- [ ] [2.4](https://developer.apple.com/app-store/review/guidelines/#2.4) Lập danh sách thiết bị và phụ kiện được hỗ trợ, thử khi thiếu phụ kiện.
- [ ] [2.4.1](https://developer.apple.com/app-store/review/guidelines/#2.4.1) Thử app iPhone trên iPad nếu tương thích, kiểm tra bố cục và thao tác.
- [ ] [2.4.2](https://developer.apple.com/app-store/review/guidelines/#2.4.2) Đo pin, nhiệt, tài nguyên và tác vụ nền. Không khai thác tiền mã hóa trên thiết bị.
- [ ] [2.4.3](https://developer.apple.com/app-store/review/guidelines/#2.4.3) Chỉ tvOS. Kiểm tra khả năng dùng không cần phần cứng ngoài và khai báo phụ kiện.
- [ ] [2.4.4](https://developer.apple.com/app-store/review/guidelines/#2.4.4) Không yêu cầu khởi động lại thiết bị hoặc thay đổi cài đặt hệ thống không liên quan.
- [ ] [2.4.5](https://developer.apple.com/app-store/review/guidelines/#2.4.5) Chỉ Mac App Store. Rà riêng sandbox, đóng gói, cập nhật và quyền hệ thống nếu có bản Mac.

- [ ] [2.5](https://developer.apple.com/app-store/review/guidelines/#2.5) Đối chiếu binary, extension, SDK và cấu hình máy chủ với hành vi công bố.
- [ ] [2.5.1](https://developer.apple.com/app-store/review/guidelines/#2.5.1) Dùng API công khai đúng mục đích và chạy được trên hệ điều hành hiện hành.
- [ ] [2.5.2](https://developer.apple.com/app-store/review/guidelines/#2.5.2) Kiểm tra sandbox và mã tải về thay đổi chức năng. Chứng minh ngoại lệ nếu áp dụng.
- [ ] [2.5.3](https://developer.apple.com/app-store/review/guidelines/#2.5.3) Loại thành phần gây hại, gián đoạn thiết bị hoặc dịch vụ.
- [ ] [2.5.4](https://developer.apple.com/app-store/review/guidelines/#2.5.4) Mỗi background mode có tính năng tương ứng và ngừng đúng lúc.
- [ ] [2.5.5](https://developer.apple.com/app-store/review/guidelines/#2.5.5) Thử đăng nhập, API, quảng cáo và mua hàng trên mạng chỉ IPv6.
- [ ] [2.5.6](https://developer.apple.com/app-store/review/guidelines/#2.5.6) Dùng WebKit phù hợp hoặc xác minh entitlement trình duyệt thay thế tại đúng khu vực.
- [2.5.7](https://developer.apple.com/app-store/review/guidelines/#2.5.7) Apple để trống mục này.
- [ ] [2.5.8](https://developer.apple.com/app-store/review/guidelines/#2.5.8) Không tạo môi trường màn hình chính thay thế bị cấm.
- [ ] [2.5.9](https://developer.apple.com/app-store/review/guidelines/#2.5.9) Không chiếm nút vật lý, công tắc hay hành vi hệ thống chuẩn.
- [2.5.10](https://developer.apple.com/app-store/review/guidelines/#2.5.10) Apple để trống mục này.
- [ ] [2.5.11](https://developer.apple.com/app-store/review/guidelines/#2.5.11) Siri và Shortcuts có intent, từ vựng và phản hồi đúng tính năng, không chèn quảng cáo.
- [ ] [2.5.12](https://developer.apple.com/app-store/review/guidelines/#2.5.12) Xác minh tiêu chí chặn cuộc gọi/SMS, nguồn dữ liệu và giới hạn dùng dữ liệu CallKit.
- [ ] [2.5.13](https://developer.apple.com/app-store/review/guidelines/#2.5.13) Xác thực khuôn mặt dùng LocalAuthentication khi có thể và có phương án khác cho người dưới 13 tuổi.
- [ ] [2.5.14](https://developer.apple.com/app-store/review/guidelines/#2.5.14) Ghi màn hình, âm thanh, camera hoặc thao tác có đồng ý rõ ràng và chỉ báo nhìn hoặc nghe thấy.
- [ ] [2.5.15](https://developer.apple.com/app-store/review/guidelines/#2.5.15) Trình chọn tệp hỗ trợ Files và iCloud theo yêu cầu.
- [ ] [2.5.16](https://developer.apple.com/app-store/review/guidelines/#2.5.16) Widget, extension và thông báo liên quan nội dung app, kiểm tra vị trí quảng cáo và IAP.
- [ ] [2.5.17](https://developer.apple.com/app-store/review/guidelines/#2.5.17) Matter dùng framework ghép nối của Apple và thành phần được chứng nhận khi cần.
- [ ] [2.5.18](https://developer.apple.com/app-store/review/guidelines/#2.5.18) Quảng cáo hiển thị trong app chính, đúng tuổi, xem được dữ liệu nhắm mục tiêu và báo cáo quảng cáo xấu. Thử nút đóng/bỏ qua dễ thấy, đủ lớn, không click nhầm. Cấm nhắm mục tiêu bằng dữ liệu nhạy cảm.
- [ ] [2.5.19](https://developer.apple.com/app-store/review/guidelines/#2.5.19) Soát tính năng ẩn, mã ngủ, remote config và hành vi không giải trình được trong binary.

## 3. Kinh doanh

- [ ] [3.1](https://developer.apple.com/app-store/review/guidelines/#3.1) Lập bảng từng SKU, nơi tiêu thụ, storefront, kênh phân phối và phương thức thu tiền.
- [ ] [3.1.1](https://developer.apple.com/app-store/review/guidelines/#3.1.1) Mở khóa số dùng IAP trừ ngoại lệ có căn cứ. Thử khôi phục giao dịch phù hợp, tín dụng không hết hạn, xác suất loot box, NFT và điều kiện dùng thử nếu có.
- [ ] [3.1.1(a)](https://developer.apple.com/app-store/review/guidelines/#3.1.1a) Kiểm tra riêng storefront Mỹ và từng vùng khác trước khi đưa link, nút hoặc lời kêu gọi thanh toán ngoài. Xác minh quyền, điều khoản và màn hình công bố.
- [ ] [3.1.2](https://developer.apple.com/app-store/review/guidelines/#3.1.2) Đối chiếu gói tự gia hạn với sản phẩm thật. Thử mua, gia hạn, hủy, hết hạn và khôi phục.
- [ ] [3.1.2(a)](https://developer.apple.com/app-store/review/guidelines/#3.1.2a) Có giá trị liên tục, kỳ hạn ít nhất 7 ngày, dùng được trên thiết bị của người dùng. Bảo toàn quyền đã mua khi chuyển mô hình.
- [ ] [3.1.2(b)](https://developer.apple.com/app-store/review/guidelines/#3.1.2b) Thử nâng/hạ gói, tránh vô tình đăng ký nhiều biến thể trùng nhau.
- [ ] [3.1.2(c)](https://developer.apple.com/app-store/review/guidelines/#3.1.2c) Trước mua hiển thị quyền lợi, thời hạn, giá thực trả, điều kiện sau trial, tự gia hạn và liên kết Terms/Privacy hoạt động.
- [ ] [3.1.3](https://developer.apple.com/app-store/review/guidelines/#3.1.3) Ghi rõ ngoại lệ cho mỗi phương thức khác IAP và kiểm tra giới hạn điều hướng mua ngoài theo vùng.
- [ ] [3.1.3(a)](https://developer.apple.com/app-store/review/guidelines/#3.1.3a) Reader app chỉ dùng ngoại lệ đúng loại nội dung đã mua. Kiểm tra link quản lý hoặc tạo tài khoản.
- [ ] [3.1.3(b)](https://developer.apple.com/app-store/review/guidelines/#3.1.3b) Dịch vụ đa nền tảng đáp ứng điều kiện cung cấp mặt hàng tương ứng qua IAP.
- [ ] [3.1.3(c)](https://developer.apple.com/app-store/review/guidelines/#3.1.3c) Bán trực tiếp cho tổ chức đủ điều kiện, tách bán cá nhân và gia đình.
- [ ] [3.1.3(d)](https://developer.apple.com/app-store/review/guidelines/#3.1.3d) Phân biệt dịch vụ trực tiếp thời gian thực một-một với một-nhiều.
- [ ] [3.1.3(e)](https://developer.apple.com/app-store/review/guidelines/#3.1.3e) Hàng hóa hoặc dịch vụ tiêu thụ ngoài app dùng thanh toán khác IAP.
- [ ] [3.1.3(f)](https://developer.apple.com/app-store/review/guidelines/#3.1.3f) App đồng hành miễn phí đáp ứng giới hạn mua hàng và lời mời mua.
- [ ] [3.1.3(g)](https://developer.apple.com/app-store/review/guidelines/#3.1.3g) Phân biệt công cụ quản lý chiến dịch đa kênh với mua lượt đẩy bài trong chính app.
- [ ] [3.1.4](https://developer.apple.com/app-store/review/guidelines/#3.1.4) Chứng minh phụ thuộc phần cứng và phương án IAP khi cần, không ép mua vật dụng không liên quan.
- [ ] [3.1.5](https://developer.apple.com/app-store/review/guidelines/#3.1.5) Ví, đào từ xa, sàn giao dịch, ICO và thưởng tiền mã hóa đáp ứng từng điều kiện tổ chức, giấy phép, lãnh thổ và nhiệm vụ.

- [ ] [3.2](https://developer.apple.com/app-store/review/guidelines/#3.2) Kiểm tra nguồn doanh thu, chuyển tiền, phần thưởng và điều kiện truy cập.
- [ ] [3.2.1](https://developer.apple.com/app-store/review/guidelines/#3.2.1) Đối chiếu từng ngoại lệ cho giới thiệu app, cho thuê, Wallet, bảo hiểm, quyên góp, quà tặng cá nhân và dịch vụ tài chính có phép.
- [ ] [3.2.2](https://developer.apple.com/app-store/review/guidelines/#3.2.2) Loại cửa hàng mô phỏng, app chủ yếu hiển thị quảng cáo, click giả, gây quỹ sai cách, hạn chế tùy tiện, thao túng xếp hạng, quyền chọn nhị phân và ép đánh giá/tải app. Rà giấy phép phái sinh và giới hạn APR, kỳ trả nợ.

## 4. Thiết kế

- [ ] [4.1](https://developer.apple.com/app-store/review/guidelines/#4.1) Đối chiếu tên, icon, thương hiệu và trải nghiệm với app khác, loại sao chép hoặc mạo danh.

- [ ] [4.2](https://developer.apple.com/app-store/review/guidelines/#4.2) Chứng minh giá trị sử dụng độc lập trên iOS vượt quá đóng gói website.
- [ ] [4.2.1](https://developer.apple.com/app-store/review/guidelines/#4.2.1) ARKit có trải nghiệm AR tích hợp đủ sâu.
- [ ] [4.2.2](https://developer.apple.com/app-store/review/guidelines/#4.2.2) Rà app chỉ gồm quảng cáo, web clipping, danh sách liên kết hoặc tài liệu tiếp thị.
- [ ] [4.2.3](https://developer.apple.com/app-store/review/guidelines/#4.2.3) Thử chạy độc lập. Báo dung lượng và hỏi trước khi tải thêm tài nguyên bắt buộc lúc mở.
- [4.2.4](https://developer.apple.com/app-store/review/guidelines/#4.2.4) Apple để trống mục này.
- [4.2.5](https://developer.apple.com/app-store/review/guidelines/#4.2.5) Apple để trống mục này.
- [ ] [4.2.6](https://developer.apple.com/app-store/review/guidelines/#4.2.6) App dùng template có nội dung khác biệt và bên cung cấp nội dung đứng tên gửi hoặc mô hình tổng hợp hợp lệ.
- [ ] [4.2.7](https://developer.apple.com/app-store/review/guidelines/#4.2.7) Remote desktop đáp ứng điều kiện máy chủ do người dùng sở hữu, kết nối, xử lý trên host, hiển thị và mua hàng.

- [ ] [4.3](https://developer.apple.com/app-store/review/guidelines/#4.3) Không nhân bản Bundle ID theo khách hàng hoặc địa điểm. Chứng minh khác biệt đáng kể trong nhóm bão hòa.

- [ ] [4.4](https://developer.apple.com/app-store/review/guidelines/#4.4) Extension đúng phạm vi, công bố chức năng và hướng dẫn bật, rà quảng cáo và giao dịch.
- [ ] [4.4.1](https://developer.apple.com/app-store/review/guidelines/#4.4.1) Bàn phím nhập được văn bản, chuyển bàn phím, dùng được khi thiếu mạng hoặc Full Access và hạn chế thu thập.
- [ ] [4.4.2](https://developer.apple.com/app-store/review/guidelines/#4.4.2) Safari extension tương thích, xin quyền website tối thiểu và không can thiệp trái phép vào giao diện.
- [4.4.3](https://developer.apple.com/app-store/review/guidelines/#4.4.3) Apple để trống mục này.

- [ ] [4.5](https://developer.apple.com/app-store/review/guidelines/#4.5) Rà từng tích hợp dịch vụ Apple theo điều khoản tương ứng.
- [ ] [4.5.1](https://developer.apple.com/app-store/review/guidelines/#4.5.1) Chỉ dùng nguồn cấp được phép, không thu thập trái phép dữ liệu trang Apple.
- [ ] [4.5.2](https://developer.apple.com/app-store/review/guidelines/#4.5.2) MusicKit có sự đồng ý, điều khiển chuẩn và quyền âm nhạc, không kiếm tiền trái phép từ quyền truy cập.
- [ ] [4.5.3](https://developer.apple.com/app-store/review/guidelines/#4.5.3) Không spam, giả mạo hoặc lừa đảo qua dịch vụ Apple.
- [ ] [4.5.4](https://developer.apple.com/app-store/review/guidelines/#4.5.4) Từ chối push vẫn dùng được app. Không gửi dữ liệu nhạy cảm. Push quảng bá cần đồng ý rõ trong app và có chỗ hủy trong app.
- [ ] [4.5.5](https://developer.apple.com/app-store/review/guidelines/#4.5.5) Game Center ID chỉ dùng đúng mục đích và không công bố trái phép.
- [ ] [4.5.6](https://developer.apple.com/app-store/review/guidelines/#4.5.6) Phân biệt ký tự Unicode hiển thị trên thiết bị với tài sản emoji Apple nhúng hoặc phân phối lại.

- [4.6](https://developer.apple.com/app-store/review/guidelines/#4.6) Apple để trống mục này.

- [ ] [4.7](https://developer.apple.com/app-store/review/guidelines/#4.7) Lập danh mục mini app, game streaming, chatbot, plug-in và phần mềm cung cấp từ xa. Nhà phát triển chịu trách nhiệm cho từng mục.
- [ ] [4.7.1](https://developer.apple.com/app-store/review/guidelines/#4.7.1) Kiểm tra riêng quyền riêng tư, lọc, báo cáo, chặn và thanh toán của từng phần mềm.
- [ ] [4.7.2](https://developer.apple.com/app-store/review/guidelines/#4.7.2) Không mở API native cho phần mềm nhúng khi chưa được Apple cho phép.
- [ ] [4.7.3](https://developer.apple.com/app-store/review/guidelines/#4.7.3) Xin đồng ý rõ cho từng lần chia sẻ dữ liệu hoặc quyền riêng tư với phần mềm nhúng.
- [ ] [4.7.4](https://developer.apple.com/app-store/review/guidelines/#4.7.4) Có chỉ mục và metadata đầy đủ, universal link đến từng phần mềm.
- [ ] [4.7.5](https://developer.apple.com/app-store/review/guidelines/#4.7.5) Hiển thị nội dung vượt mức tuổi và thực thi hạn chế theo tuổi khai báo hoặc xác minh.

- [ ] [4.8](https://developer.apple.com/app-store/review/guidelines/#4.8) Login mạng xã hội cho tài khoản chính có tùy chọn tương đương giới hạn tên/email, cho ẩn email và không thu tương tác để quảng cáo khi chưa đồng ý. Ghi căn cứ ngoại lệ nếu có.

- [ ] [4.9](https://developer.apple.com/app-store/review/guidelines/#4.9) Apple Pay hiển thị thông tin giao dịch trước mua, đúng thương hiệu và công bố đầy đủ khoản định kỳ.

- [ ] [4.10](https://developer.apple.com/app-store/review/guidelines/#4.10) Không bán lại khả năng tích hợp sẵn của thiết bị, hệ điều hành hoặc dịch vụ Apple trái quy định.

## 5. Pháp lý

- [ ] [5.1](https://developer.apple.com/app-store/review/guidelines/#5.1) Đối chiếu dữ liệu app, SDK, backend, quyền hệ thống, chính sách và nhãn App Privacy.
- [ ] [5.1.1](https://developer.apple.com/app-store/review/guidelines/#5.1.1) Kiểm đủ (i)–(x). Privacy Policy trong app và Connect nêu mục đích, bên nhận, lưu giữ, xóa và rút phép. Thu tối thiểu, có lựa chọn khi từ chối, rà Safari, nguồn dữ liệu công khai, pháp nhân và thông tin liên hệ tùy chọn.
- [ ] [5.1.1(v)](https://developer.apple.com/app-store/review/guidelines/#5.1.1v) Không ép đăng nhập khi thiếu tính năng tài khoản đáng kể. Nếu hỗ trợ tạo tài khoản kể cả tự động, thử bắt đầu xóa trong app và xác minh xóa dữ liệu liên quan.
- [ ] [5.1.2](https://developer.apple.com/app-store/review/guidelines/#5.1.2) Kiểm đủ (i)–(vii). Nêu bên nhận kể cả AI bên thứ ba và xin phép rõ trước khi chia sẻ. Rà ATT, đổi mục đích, tái nhận dạng, danh bạ, dữ liệu nhạy cảm và Apple Pay.
- [ ] [5.1.3](https://developer.apple.com/app-store/review/guidelines/#5.1.3) HealthKit và nghiên cứu có kiểm soát mục đích, độ chính xác, nơi lưu, đồng ý tham gia và phê duyệt đạo đức khi áp dụng.
- [ ] [5.1.4](https://developer.apple.com/app-store/review/guidelines/#5.1.4) Kiểm tra luật trẻ em, quyền phụ huynh, giới hạn hỏi tuổi, dữ liệu, quảng cáo, analytics và metadata hướng trẻ em.
- [ ] [5.1.5](https://developer.apple.com/app-store/review/guidelines/#5.1.5) Vị trí liên quan trực tiếp, giải thích trước khi dùng hoặc truyền. Kiểm tra giới hạn dịch vụ khẩn cấp và xe tự hành.

- [ ] [5.2](https://developer.apple.com/app-store/review/guidelines/#5.2) Lập hồ sơ quyền cho mã nguồn, tài sản, dữ liệu, nhãn hiệu và từng lãnh thổ.
- [ ] [5.2.1](https://developer.apple.com/app-store/review/guidelines/#5.2.1) Loại tài liệu bên thứ ba thiếu quyền và thông tin gây nhầm chủ sở hữu.
- [ ] [5.2.2](https://developer.apple.com/app-store/review/guidelines/#5.2.2) Có quyền truy cập, hiển thị và thương mại hóa dịch vụ bên thứ ba, sẵn bằng chứng cho reviewer.
- [ ] [5.2.3](https://developer.apple.com/app-store/review/guidelines/#5.2.3) Thử chức năng tải, lưu, chuyển đổi và phát nội dung nghe nhìn. Chứng minh quyền từ nguồn.
- [ ] [5.2.4](https://developer.apple.com/app-store/review/guidelines/#5.2.4) Không ngụ ý Apple xác nhận, tài trợ hoặc trao giải sai sự thật.
- [ ] [5.2.5](https://developer.apple.com/app-store/review/guidelines/#5.2.5) Không giả giao diện sản phẩm Apple gây nhầm lẫn. Kiểm tra quyền với biểu tượng và hình ảnh Apple.

- [ ] [5.3](https://developer.apple.com/app-store/review/guidelines/#5.3) Phân loại cuộc thi, xổ số và chơi tiền thật theo lãnh thổ.
- [ ] [5.3.1](https://developer.apple.com/app-store/review/guidelines/#5.3.1) Nhà phát triển tài trợ cuộc thi hoặc rút thăm theo quy định.
- [ ] [5.3.2](https://developer.apple.com/app-store/review/guidelines/#5.3.2) Thể lệ có trong app và ghi rõ Apple không tài trợ hay tham gia.
- [ ] [5.3.3](https://developer.apple.com/app-store/review/guidelines/#5.3.3) Không dùng IAP mua tín dụng cho trò chơi tiền thật.
- [ ] [5.3.4](https://developer.apple.com/app-store/review/guidelines/#5.3.4) Cờ bạc tiền thật và xổ số có phép, giới hạn địa lý và phát hành miễn phí.

- [ ] [5.4](https://developer.apple.com/app-store/review/guidelines/#5.4) VPN dùng NEVPNManager, tổ chức đủ điều kiện, công bố dữ liệu trước mua hoặc dùng, cam kết giới hạn sử dụng và chia sẻ, cung cấp giấy phép theo vùng trong Notes.

- [ ] [5.5](https://developer.apple.com/app-store/review/guidelines/#5.5) MDM có capability được phê duyệt, đúng tổ chức, công bố trước sử dụng và giới hạn dữ liệu. Rà riêng configuration profile.

- [ ] [5.6](https://developer.apple.com/app-store/review/guidelines/#5.6) Kiểm tra hành vi với người dùng, reviewer và nền tảng trong suốt vòng đời app.
- [ ] [5.6.1](https://developer.apple.com/app-store/review/guidelines/#5.6.1) Xin đánh giá bằng API Apple, không dùng hộp thoại đánh giá tự thiết kế, không thao túng và phản hồi lịch sự.
- [ ] [5.6.2](https://developer.apple.com/app-store/review/guidelines/#5.6.2) Danh tính, pháp nhân và thông tin liên hệ có thể xác minh và còn hiệu lực.
- [ ] [5.6.3](https://developer.apple.com/app-store/review/guidelines/#5.6.3) Không mua lượt cài, đánh giá, thứ hạng hoặc thao túng tìm kiếm.
- [ ] [5.6.4](https://developer.apple.com/app-store/review/guidelines/#5.6.4) Theo dõi khiếu nại, đánh giá xấu, hoàn tiền và xử lý nguyên nhân suy giảm chất lượng.

## Sau khi gửi

- [ ] Theo dõi [After You Submit](https://developer.apple.com/app-store/review/guidelines/#after-you-submit), trạng thái build, yêu cầu giải trình và lịch phát hành. Nếu bị từ chối, tái hiện đúng build, vùng và tài khoản, ghi mã điều khoản, thay đổi, đường dẫn kiểm lại và bằng chứng đã ẩn dữ liệu.
- [ ] Nếu có căn cứ khác với nhận định của reviewer, cung cấp bằng chứng và dùng kênh phản hồi hoặc kháng nghị phù hợp. Kiểm tra lại cấu hình production sau khi phát hành, theo dõi crash, phản hồi, hoàn tiền và thay đổi SDK.

**Mẫu ghi nhận**

| Mã | Trạng thái | Bằng chứng và bước tái hiện | Cần sửa hoặc xác minh | Phụ trách và ngày kiểm lại |
|---|---|---|---|---|
| A2 · 5.1.1(iv) | Chưa xác minh | Cài mới → từ chối ATT → mở CMP | Kiểm tra câu chữ, nút đồng ý và luồng dữ liệu | ___ |
