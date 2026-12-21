---
name: adapt-legacy-ui
description: Rà soát và sửa tăng dần giao diện Flutter hoặc Android cũ để dùng được trên điện thoại, tablet, máy gập và cửa sổ đổi kích thước. Dùng khi bảo trì layout đa kích thước, dialog bị cắt, app mất trạng thái lúc gập/mở hoặc chuẩn bị đánh giá chất lượng adaptive trên Google Play.
---

# Bảo trì giao diện đa kích thước

## Khoanh vùng theo tác vụ người dùng

- Nếu người dùng yêu cầu rà soát, trả danh sách phát hiện với route, symbol, thao tác gây lỗi, mức ảnh hưởng và cách kiểm chứng. Nếu yêu cầu sửa, lập kế hoạch ngắn trong chat rồi triển khai đến bước kiểm tra. Với cả app, đi theo luồng người dùng: ưu tiên thao tác bị chặn hoặc mất dữ liệu, sau đó đến phần bị cắt và bố cục chưa tận dụng chiều rộng.
- Đọc AGENTS.md, tra symbol và feature index của nền tảng đang sửa. Lần theo nơi sở hữu state, navigation, dialog và callback trước khi thay bố cục. Với lỗi đã báo, dùng bug memory của dự án. Xác định build đang chạy trước khi dùng kết quả runtime để sửa source.
- Chọn một thao tác có kết quả quan sát được, ví dụ nhập bản nháp → mở bàn phím → thu hẹp cửa sổ → lưu. Ghi kích thước cửa sổ theo dp/logical pixels, chiều cao khả dụng, insets và kỳ vọng sau mỗi chuyển đổi. Giữ giao diện điện thoại dọc hiện có làm mốc so sánh.

## Chọn thay đổi nhỏ nhất giải quyết được lỗi

- Đo vùng cha thực cấp cho nội dung. Chọn breakpoint từ chiều rộng tối thiểu để nội dung và thao tác còn dùng được. Kiểm tra cả chiều cao khi nằm ngang hoặc mở bàn phím. Dùng khoảng cách và cỡ điều khiển ổn định, giới hạn độ rộng nội dung đọc; dành phần co giãn cho danh sách, ảnh hay canvas. Đặt mục tiêu chạm Android khoảng 48 dp và giữ text scaling theo hệ thống.
- **Flutter.** Dùng LayoutBuilder cho vùng bố cục và MediaQuery cho insets, text scaling hoặc thông tin cửa sổ. Với ScreenUtil, kiểm tra phiên bản và cấu hình fontSizeResolver, minTextAdapt, splitScreenMode trước khi sửa. Thay các chỗ dùng .sp cho kích thước hộp hoặc scale theo toàn bộ màn hình trong phạm vi lỗi. Nếu chỉnh resolver toàn app, phải truy được ảnh hưởng tới các màn dùng chung.
- **Android native.** Kiểm tra merged manifest của Activity liên quan, target SDK, khóa hướng, tỉ lệ, resize và xử lý configuration change. Với Compose, dùng kích thước cửa sổ hoặc constraints của pane. Với Views, dùng layout co giãn hay resource theo chiều rộng khả dụng như layout-w600dp khi phù hợp. Giữ cùng ID, binding và hành vi ở các biến thể. Chọn API tương thích với phiên bản thư viện đã cài.
- **Dialog và sheet.** Giới hạn theo vùng an toàn còn lại sau IME. Cho phần nội dung dài cuộn, giữ nút đóng và xác nhận trong tầm thao tác. Với dialog nhiều nội dung, chỉ chuyển sang hai cột khi từng cột vẫn đủ rộng cho chữ lớn và bản dịch dài.
- **Một luồng, nhiều bố cục.** Đặt controller/ViewModel và công việc đang chạy ở scope sống qua lần đổi bố cục. Giữ route, mục chọn, bản nháp, scroll, phát media hoặc tài liệu đang sửa theo nhu cầu màn hình. Kiểm tra lifecycle khi Activity được tạo lại. Với bố cục danh sách–chi tiết, giữ mục đang xem và hành vi Back khi quay về một cột. Resize/rebuild có thể diễn ra liên tục; kiểm tra không phát lại điều hướng, gọi API, mở quảng cáo hay ghi dữ liệu lần hai.
- **Máy gập.** Khi bản lề chia vùng hoặc che nội dung, đọc display features mà runtime cung cấp (Flutter MediaQuery.displayFeatures hoặc Android WindowManager FoldingFeature). Đổi hệ tọa độ sang vùng của component nếu cần. Đặt nội dung và nút chính trong pane sử dụng được. Chỉ thêm bố cục riêng cho tư thế gập một phần khi tác vụ thực sự hưởng lợi.

## Khi người dùng yêu cầu thiết kế lại toàn bộ UI ngang

Xác định phạm vi là một màn, một luồng hay cả app. Với cả app, lập bản đồ ngắn theo route gồm điều hướng chính, tác vụ ưu tiên, công cụ phụ và các dialog/sheet phát sinh. Đề xuất bố cục ngang cho một luồng đại diện trước khi nhân rộng, giữ cùng ngôn ngữ hình ảnh và hành vi Back xuyên suốt. Giữ bố cục dọc làm mốc hồi quy trừ khi người dùng cũng yêu cầu đổi nó.

Có thể thay toàn bộ cách sắp xếp: chuyển điều hướng dưới thành thanh bên, đặt danh sách cạnh chi tiết, chuyển công cụ chỉnh sửa sang cạnh vùng làm việc, hoặc dùng panel cho phần phụ. Chọn theo tác vụ và không gian thực của từng pane. Phác riêng hai tình huống ngang thấp và ngang rộng/cao; kiểm tra vùng nội dung còn lại sau khi trừ thanh công cụ và insets. Trong split-screen, chuyển về bố cục gọn khi pane không đủ rộng.

Khi hai bố cục khác biệt đáng kể, tách cây trình bày dọc/ngang tại cùng route. Đặt state, callback nghiệp vụ và điều hướng dùng chung ở cấp phía trên. Kiểm tra chuyển dọc → ngang → dọc ngay giữa tác vụ, gồm dialog hoặc mục chi tiết đang mở, focus và dữ liệu chưa lưu. Đánh giá bố cục ngang mới bằng khả năng hoàn tất tác vụ và xác nhận lại luồng dọc sau thay đổi.

## Kiểm tra đúng hành vi vừa sửa

Chọn kiểm tra theo phạm vi, rủi ro và thiết bị khả dụng. Khi tác vụ liên quan đến máy gập ba, thử cùng một tác vụ từ màn ngoài hẹp sang màn trong mở hết ở chiều ngang, rồi thu cửa sổ bằng split-screen và quay lại toàn màn hình. Nếu thiết bị hỗ trợ xoay, kiểm tra thêm tư thế dọc. Chọn số cột theo chiều rộng mỗi vùng nội dung và chiều cao còn lại. Số tấm gập không quyết định số pane. So sánh hai trường hợp cùng hướng ngang: điện thoại thấp cần giữ nút thao tác trong tầm với; màn lớn đủ rộng và cao có thể đặt danh sách hoặc công cụ cạnh nội dung. Chỉ thử tư thế mở một phần nếu thiết bị và hệ điều hành hỗ trợ dùng app ở tư thế đó.

| Điều cần chứng minh | Cách kiểm tra |
| --- | --- |
| Layout đổi đúng lúc | Chọn cửa sổ hẹp, ngang thấp, cửa sổ rộng và hai phía sát breakpoint đã sửa. Có thể bắt đầu với chiều rộng 360, 600, 840 dp. Thử chữ lớn, bản dịch dài hoặc IME với màn có liên quan. Kiểm tra nội dung, vùng chạm, nút chính và khả năng cuộn đến cuối. |
| State sống qua resize hoặc gập/mở | Trên cùng phiên app, tạo trạng thái dễ nhận biết, kéo đổi kích thước hoặc vào split-screen rồi trở lại. Dùng thiết bị/AVD foldable để gập → mở → gập trong khi thao tác. So sánh dữ liệu, mục chọn và số lần callback. Các cửa sổ mở nhiều Activity hoặc preview vuông chỉ cung cấp bằng chứng về bố cục ở từng kích thước. |
| App dùng được trên màn lớn | Hoàn tất luồng chính, xác nhận app dùng đầy vùng cửa sổ, kiểm tra letterboxing tại biên cửa sổ app. Với luồng phù hợp, kiểm tra Tab/focus, chuột hoặc bút. Nếu có bản lề, kiểm tra được thao tác ở cả hai phía. |

Dùng fixture và SDK của dự án. Chỉ thêm regression test khi nó bắt được lỗi cụ thể. Khi cần xác minh trực quan, dùng runtime-ui-inspection, ghi đúng serial/build, so ảnh trước–sau cùng kịch bản và chỉ giữ bằng chứng của app. Với dự án Flutter tuân thủ quy ước chỉ chạy analyzer khi người dùng yêu cầu.

## Bàn giao và những lần bảo trì sau

Ghi theo từng luồng: phần đã sửa, viewport/tư thế đã thử, state đã kiểm chứng, kết quả trên thiết bị và phần còn thiếu. Tách kết quả widget test khỏi xác minh trên thiết bị. Cập nhật các shard index, symbol và bug record liên quan theo quy ước dự án sau thay đổi code. Khi nhiều màn có cùng nguyên nhân, sửa component chung sau khi kiểm tra các caller và giữ một ca hồi quy đại diện.

Khi đánh giá phát hành, tra lại **ngày hiệu lực, loại ứng dụng, target SDK và tiêu chí áp dụng** từ nguồn hiện hành. Kiểm tra riêng yêu cầu ảnh listing, hành vi hệ điều hành theo target SDK và mức chất lượng UX. Ghi ngày đối chiếu trong đánh giá. Chỉ kết luận đạt những tiêu chí đã kiểm chứng trong phạm vi được giao. [Thông báo Google Play](https://developer.android.com/blog/posts/google-play-adaptive-quality-standards) · [Checklist và bài thử theo tier](https://developer.android.com/docs/quality-guidelines/adaptive-app-quality) · [Hành vi resize trên Android 17](https://developer.android.com/about/versions/17/changes/ff-restrictions-ignored) · [Hướng dẫn adaptive của Flutter](https://docs.flutter.dev/ui/adaptive-responsive/best-practices)
