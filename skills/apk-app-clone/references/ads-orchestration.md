# Ads: placement, loading, callback và kiểm chứng

Đọc khi quảng cáo thuộc phạm vi clone hoặc khi sửa request/show, rewarded, app-open, native hay cấu hình test/release. Các con số và ngoại lệ riêng của Draw Music nằm ở [case study](draw-music-case-study.md); không dùng chúng làm mặc định cho app khác.

## ATT trên iOS

- Khi tích hợp SDK dùng IDFA hoặc theo dõi người dùng qua ứng dụng hay website của công ty khác, thêm `NSUserTrackingUsageDescription` vào `Info.plist` của target phát hành. Viết lý do theo mục đích sử dụng dữ liệu thực tế. Với Flutter dùng `permission_handler` qua CocoaPods, bật `PERMISSION_APP_TRACKING_TRANSPARENCY=1` cho pod `permission_handler_apple`.
- Với Google Mobile Ads và UMP, chờ luồng consent hoàn tất và kiểm tra `canRequestAds`. Nếu UMP đã xử lý ATT, dùng kết quả của hệ thống. Nếu trạng thái vẫn là `notDetermined`, chờ ứng dụng active và các hộp thoại quyền khác đóng rồi mới gọi ATT. Các luồng khởi tạo đồng thời nên cùng chờ một kết quả trước khi khởi tạo SDK quảng cáo.
- Chỉ bật tracking khi ATT trả về `authorized`. Nếu người dùng từ chối hoặc thiết bị hạn chế tracking, tiếp tục chức năng chính. Quảng cáo có thể chạy khi UMP và cấu hình SDK cho phép phân phối mà không tracking.
- Khi xác minh trên iPhone, kiểm tra lần đầu khi quyền chưa được quyết định, nhánh từ chối và lần mở lại sau khi đã chọn. Ghi riêng kết quả kiểm tra cấu hình, test giả lập SDK và hành vi thực tế trên thiết bị.

## Chốt chính sách trước khi triển khai

### Bảng theo placement

Trước khi code Ads, ghi một hàng cho mỗi tổ hợp placement, nền tảng và ngữ cảnh có hành vi riêng. Dùng mã ổn định để nối các bảng. Nếu nhiều route có cùng hợp đồng, liệt kê đủ từng route và giữ kết quả kiểm tra riêng. Nếu cùng unit nhưng khác trigger hoặc owner, tách hàng. Không đưa khóa hoặc thông tin tài khoản vào báo cáo.

| Mã | Format, route và vị trí | Trigger và điều kiện | Load, preload và cache | Show và loading | Kết quả, tiếp tục và dọn dẹp | Căn cứ, quyết định và ca thử |
| --- | --- | --- | --- | --- | --- | --- |
| ADS-HOME-01 | Native collapse, Home, nổi sát đáy phủ tab | Ghi caller, điều kiện consent và Premium | Ghi owner, khóa dùng chung, số lượng và refill | Ghi lúc gắn view và bằng chứng impression | Ghi cách đóng, mốc reset, hành vi khi rời route | Liên kết symbol, mã nhánh và kết quả theo build |

Đây là mẫu điền cho một vị trí. Dùng các thuộc tính dưới đây để hoàn thiện mỗi hàng, có thể tách chi tiết theo mã. Với mỗi ô chưa xác định, ghi chưa rõ cùng cách kiểm tra. Chỉ ghi không áp dụng khi có lý do. Không suy ra chính sách từ tên format.

Dùng yêu cầu mới nhất và source hiện tại để điền bảng sau. Giữ quyết định đã được xác nhận; chỉ hỏi lại phần thiếu làm thay đổi hành vi. Phân biệt tên placement trong app, tên trên dashboard và unit ID thực tế.

| Thuộc tính | Điều cần xác định |
| --- | --- |
| Placement và nền tảng | Format, unit ID theo Android/iOS, App ID native, alias dùng chung unit, placement đã bật nhưng chưa có caller |
| UI và route | Placement tương ứng màn riêng hay trạng thái trên cùng màn; thao tác nào đổi lựa chọn, commit hoặc điều hướng |
| Vị trí và trạng thái | Overlay, inline, trên hoặc dưới, thành phần sở hữu bố cục, inset, thứ tự lớp, vùng nhận chạm, mở, thu gọn và ẩn |
| Cache và quyền sở hữu | Khóa cache, unit dùng chung, chủ request, giới hạn đồng thời, ai nhận và trả quảng cáo, điều kiện vô hiệu hóa |
| Show và hiển thị thực | Nơi gọi show hoặc gắn view, điều kiện foreground, callback đã hiện, impression và trường hợp tải xong nhưng không dùng |
| Refresh và dọn dẹp | Mốc bắt đầu, reset, dừng, resume, owner timer, xử lý request đang chạy, callback cũ, giải phóng khi rời màn hoặc đổi Premium |
| Trigger | Cold start, quay lại từ nền, Next/Apply/Back, explicit Watch ads hoặc native gắn vào màn; lần đầu/lần sau |
| Điều kiện | Consent, Premium, global/placement flags, session ready, route/lifecycle, trạng thái pending/fullscreen |
| Load | Theo yêu cầu hay preload; ngoại lệ nào được phép; refill sau tiêu thụ có thực sự được yêu cầu không |
| Phạm vi preload | Owner/trigger, số lượng response cần, một lần theo session/service/first-run hay generation; điều kiện re-arm, retry từng key và batch còn sống sau deadline hay không |
| Loading | Màn hiện tại tự có loading hay cần route riêng; ai mở, ai đóng và đóng ở callback nào |
| Thời gian | Timeout tải có hay không; cooldown thuộc format nào, mốc request/show/dismiss, đơn vị ms/giây, owner/lifetime/reset của timestamp; refresh native là chính sách riêng |
| Kết quả | Load fail, show fail, dismiss chưa earned, earned, đổi route, về nền, config/entitlement đổi, dispose |
| Tiếp tục | Hành động/điều hướng nào được chạy sau ad; có native follow-up hay không; phạm vi quyền nhận thưởng |

ID tồn tại không chứng minh có điểm gọi. Truy ngược caller thực trước khi nói placement đang hoạt động. Nhiều placement có thể dùng chung unit; đếm theo tên placement sẽ khác số request SDK thật khi cache/single-flight hợp nhất.

Không coi preload, refill, timeout hoặc một mốc cooldown cụ thể là yêu cầu SDK mặc định. Nếu người dùng đổi từ preload sang load-and-show, rà cả khởi tạo SDK, vào main session, entry point, callback dismiss/failure và API preload tổng quát. Bỏ các call site tải sẵn vẫn chưa đủ nếu một caller khác hoặc service còn tự warm/refill. SDK/consent initialization có thể chạy sớm mà không tải ad.

### Kiểm tra xung đột giữa các placement

Từ các hàng dùng cùng unit, cache, màn hoặc bộ điều phối toàn màn hình, xác định ai có quyền load, show và tiếp tục thao tác. So chính sách gốc hoặc quyết định đã chốt cho các trường hợp liên quan:

- Rebuild hoặc vào lại route trong lúc preload đang chạy. Đếm riêng số yêu cầu, số response, lần lấy cache, show, impression và release. Kiểm tra cả trường hợp preload thành công nhưng không có caller sử dụng.
- Đóng native trước mốc refresh, chuyển route khi đang tải, đổi Premium hoặc đưa app về nền. Đảm bảo callback cũ không gắn nhầm view, bật lại timer sai hoặc nuốt thao tác.
- Interstitial hoặc rewarded làm app pause rồi resume. Kiểm tra app-open có đủ điều kiện theo chính sách, thời điểm tiếp tục điều hướng, thứ tự dismiss và earned. Không tự áp cooldown chung cho mọi app.
- Load fail, show fail, mất mạng hoặc đóng sớm. So trạng thái loading, việc giải phóng tài nguyên, số lần điều hướng và cấp thưởng. Không dùng callback giả làm bằng chứng SDK thật.

Chỉ kết luận theo từng mốc quan sát được. Một placement chỉ hoàn tất khi các nhánh trong phạm vi đã đối chiếu, kể cả các nhánh không được phép hiển thị. Giữ riêng mục bị chặn bởi SDK, thiết bị hoặc cấu hình.

### Preload hữu hạn và phạm vi một lần

Khi được yêu cầu tải trước đủ inventory, xác định số response độc lập cần cho luồng, không chỉ danh sách tên placement. Placement alias dùng chung test unit vẫn có thể cần nhiều response; xem [hợp đồng batch hữu hạn](ads-cache-ownership.md#batch-preload-hữu-hạn).

- Chốt nghĩa của “lần đầu”: một lần mỗi app session/service, lần cài mới hay phần first-run chưa hoàn tất. Phân biệt cờ hoàn tất lưu trong preferences, guard một lần trong RAM và generation của consent/cache; không dùng chúng thay nhau.
- Đặt guard trước khi schedule/await. Nếu owner là Splash/bootstrap, rebuild, chọn ngôn ngữ, Next/Back, vào lại route hoặc resume không tự tạo quyền chạy batch lần nữa. Chỉ đăng ký tại các caller đã được cho phép.
- Chốt số lượng, ngân sách retry và kết quả từng key. Với batch best-effort, lỗi một key không nên làm bỏ các key độc lập còn lại; retry phải theo chính sách đã xác nhận.
- Tách hoàn tất batch khỏi tiêu thụ inventory. Lấy một ad ra dùng không tự mở lại batch hoặc tải bù nếu người dùng chỉ cho phép một kế hoạch hữu hạn.

## Hợp đồng load-and-show

Luồng theo yêu cầu thường là:

```text
Trigger hợp lệ → loading thuộc đúng màn/route → request SDK single-flight
→ callback load success/failure → kiểm tra owner còn hợp lệ
→ đóng loading và đợi overlay được gỡ → gọi SDK show
→ show/impression/earned/dismiss/failure → tiếp tục hành động phù hợp
```

- Kiểm tra gate trước request. Bị cooldown, Premium hoặc đang có fullscreen thì không được tính thành request SDK mới.
- Chặn tap lặp và resume lặp khi đang chờ; không tạo nhiều loading hoặc request cho cùng một lần thao tác.
- Loading phải hiện tại nơi người dùng vừa yêu cầu show. Nếu splash đã là loading surface thì không tự chồng thêm dialog chỉ vì tái sử dụng helper interstitial.
- Route loading chỉ được đóng chính route nó sở hữu; đợi overlay hoàn tất removal trước SDK show. Không `pop` tùy tiện khiến popup bên dưới hoặc màn sản phẩm bị đóng.
- Kiểm tra lại generation/config, mounted owner, route hiện hành, consent/Premium, lifecycle và fullscreen sau mỗi await có thể làm đổi quyền sở hữu.
- Không tự show từ callback load muộn sau khi caller đã hết hạn hoặc rời luồng. Cache/release/dispose kết quả theo hợp đồng; đổi màn không phải lý do ép show để tăng tỷ lệ.

### Prefetch quảng cáo nối tiếp từ sự kiện SDK

Nếu hợp đồng yêu cầu tải Native khi inter bắt đầu hiển thị, nối hook vào callback SDK thực như `onAdShowedFullScreenContent`; không thay bằng request, load success, `show_attempt` hoặc dismiss. Hook phải đúng một lần theo SDK operation/lease, kiểm tra generation, active SDK slot và route owner, rồi khởi chạy tải nền. Preload lỗi không được kết thúc presentation đang chạy hoặc giải phóng fullscreen lease sớm.

Giữ riêng lúc bắt đầu preload và lúc trình bày follow-up. Chỉ nối Native cho các placement đã được yêu cầu; ngoại lệ Splash/resume theo từng dự án. Khi inter đóng, chốt rõ cache miss sẽ cached-only, chờ flight đang chạy hay được tải mới; không để helper âm thầm phục hồi load tại dismiss trái yêu cầu. Kiểm tra số request thực và thứ tự `SDK showed → preload start → dismiss → follow-up`, gồm callback trùng, show fail và owner đã mất.

### Popup lồng nhau và reward

Context của `State` màn cha có thể không còn là current route khi genre/frame/menu popup đang mở. Truyền context của popup sở hữu hành động, hoặc thiết kế hand-off route rõ ràng. Không nới bỏ current-route guard chỉ để chữa triệu chứng “load được nhưng không show”. Khi trigger đến từ lifecycle host nằm trên `MaterialApp`, dùng Navigator/overlay context phù hợp để tạo loading; không giả định mọi context đều có Navigator.

Reward chỉ cấp quyền từ callback earned theo đúng hợp đồng của phiên bản SDK đang cài. Dismiss, load success, show success, loading đóng hoặc native follow-up không thay thế earned. Giữ kiểm tra project/session và tính idempotent của khoản thưởng. Reuse layout limit chung khi semantics tương thích, nhưng không đồng nhất quyền thưởng giữa sound credits, frame, genre, template và Premium toàn app.

### Timeout và cooldown

- Nếu không timeout: giữ một request/loading đến callback cuối của SDK; kiểm tra chờ lâu và tap lặp. Báo rõ busy có thể kéo dài nếu SDK không kết thúc. Không đổi ý bằng cách giữ deadline ẩn trong service hoặc helper.
- Nếu có timeout: timeout caller không hủy request SDK; giữ single-flight đến callback thật và xử lý kết quả muộn. Không mở request thứ hai chỉ vì Future của caller đã timeout.
- Nếu yêu cầu bỏ cooldown: kiểm tra cả gate service và Remote Config. Giá trị cấu hình cũ phải không âm thầm bật lại cooldown; test với giá trị cũ khác 0.
- Chặn quảng cáo chồng và suppression của picker/payment/share là điều kiện ownership riêng. Nếu có khoảng chặn sau external flow, ghi rõ nó; không gọi đó là app-open cooldown đã bỏ.
- Phạm vi thay đổi cần chính xác: bỏ timeout inter/reward/app-open không tự cho phép xóa deadline của native/banner, consent initialization hoặc fetch cấu hình.

## App-open và vòng đời

Xác định callback lifecycle thực sự dùng: cold start, `paused → resumed`, hay cả `inactive → resumed`. Không đồng nhất đóng notification shade hoặc system dialog với quay lại từ nền. Cold start có thể dùng inter splash thay vì app-open theo thiết kế của app.

Tách guard trình bày UI khỏi guard preload không có UI. SDK AdActivity có thể đang foreground trong khi Flutter báo `paused`; dùng lại pre-show foreground guard cho hook actual Showed có thể chặn nhầm preload. Nếu policy cho phép hook này, ràng buộc nó với SDK flight/generation, lease, route owner, consent và trạng thái disposed/prank còn hợp lệ. Không nới guard show hoặc app-open theo đó. `paused` một mình không đủ phân biệt SDK overlay với người dùng đưa app xuống nền sau hand-off; ghi rõ giới hạn này hoặc dùng thêm event trace khi cần phân biệt.

Trace đủ ba lớp: lifecycle host nhận sự kiện → coordinator nhận cơ hội foreground → service xét điều kiện và gọi SDK. Nếu host tiêu thụ sự kiện khi coordinator đang busy/suppress/cooldown, xác định policy có retry hay bỏ lần đó; không tự thêm lịch retry rồi chen ad vào một màn khác.

Ghi lý do bỏ qua ở đúng lớp: session chưa sẵn sàng, pending/fullscreen, external flow, khoảng chặn sau external flow, owner mất, consent/Premium, disabled placement, load failure, show failure. Nhờ đó phân biệt “không có cơ hội gọi”, “bị gate trước request” và “load xong nhưng mất quyền show”. Không sửa một skip hợp lệ thành bug chỉ vì tỷ lệ show thấp.

## Native/banner và request không có impression

Đọc [ads-cache-ownership.md](ads-cache-ownership.md) cho hợp đồng đầy đủ về ready cache, unused pool, lease, single-flight, generation và dispose. Không đồng nhất “không preload” với “không được có cache staging”; cũng không dùng TTL inventory làm timeout tải hoặc cooldown hiển thị.

- Preload theo danh sách được phép, không suy rằng mọi placement đều phải preload. Cache key cần phản ánh unit/format cùng layout hoặc kích thước khi ảnh hưởng khả năng reuse.
- Native cần mount loader trước khi có availability; không bắt `_available=true` rồi mới tạo widget có trách nhiệm load và phát callback đó.
- Không chuyển một ad object cho nhiều platform view cùng lúc. Giữ lease ownership, impression flag và cleanup của subtree cũ trước khi reuse.
- Rà route active, popup/loading che màn, đổi tab, background và disposal trong lúc native đang tải. Native đã có impression, native chưa có impression và response còn trong cache là ba trạng thái khác nhau.
- Tách refresh định kỳ khỏi refill sau tiêu thụ. Đổi expanded/compact có thể giữ cùng lease; không tự tải mẫu mới cho một thay đổi kích thước mà SDK/layout hiện tại đã hỗ trợ.
- Khi request cao, kiểm tra timer refresh có chạy trước impression của mẫu cũ, native bị mount/unmount khi dialog xuất hiện, deadline native và retry/backoff. Không kết luận mỗi request không show là leak: có no-fill, lỗi mạng, thay đổi owner, cache chưa dùng hoặc hủy phiên.

### Collapse, ẩn và refresh

**Mặc định của người dùng cho mọi dự án** — `NativeCollapse`, `native_collapse`, `FAKE_COLLAPSE` và các biến thể native thu gọn là lớp phủ nổi, căn giữa sát đáy vùng an toàn của cửa sổ. Khi mở, lớp này nằm trên nội dung và phủ cả thanh tab của app. Nếu bản gốc khác, ghi nhận khác biệt chủ đích. Chỉ thay đổi mặc định cho placement được người dùng chỉ định rõ. Native inline, native lớn và banner thông thường giữ hợp đồng riêng.

1. Liệt kê mọi route dùng placement, kể cả màn không có tab. Xác định thành phần nào sở hữu toàn bộ vùng màn hình và thanh tab. Đặt quảng cáo ở lớp bao ngoài cả hai. Nếu tab thuộc shell cha, đặt lớp phủ tại shell đó. Một lớp phủ chỉ bao quanh body đã trừ chiều cao tab vẫn sai.
2. Với Compose, dùng `Box` toàn màn hình chứa `Scaffold` trước và host quảng cáo sau, căn `Alignment.BottomCenter`. Với Flutter, dùng `Stack` bao ngoài `Scaffold` và `Align(alignment: Alignment.bottomCenter)` hoặc `Positioned(bottom: 0, left: 0, right: 0)`. Với Android Views, dùng lớp con trên cùng của `FrameLayout` hoặc lớp tương đương. Tôn trọng thứ tự modal và dialog của hệ thống.
3. Chỉ áp dụng inset hệ thống một lần, ví dụ `navigationBarsPadding()` hoặc `SafeArea` nếu cha chưa xử lý. Không cộng chiều cao thanh tab, không truyền padding nội dung của Scaffold cho lớp phủ. Không đặt host vào `bottomBar`, `bottomNavigationBar`, cột chung với tab, danh sách cuộn hoặc spacer dành chỗ. Tăng `zIndex` trong một vùng đã bị giới hạn không sửa được vị trí neo.
4. Khi mở, chỉ vùng quảng cáo thực tế nhận chạm. Khi ẩn, không để lớp trong suốt chặn thao tác hoặc khoảng trống. Giữ nút thu gọn trong vùng chạm được. Không đổi lifecycle, preload, timer hoặc quyền sở hữu quảng cáo chỉ để sửa layout.
5. Kiểm tra cùng màn trước và sau khi mở. Đáy khung quảng cáo trùng đáy vùng an toàn, không dừng ở mép trên thanh tab. Kích thước và vị trí nội dung bên dưới không đổi. Khi ẩn, bấm được tab hoặc công cụ cũ. Khi đổi màn, không để hai host cùng hiện. Ghi kết quả theo từng route và trạng thái, gồm màn có tab, không tab và cửa sổ thấp nếu có trong phạm vi.

Tra bằng chứng riêng cho trạng thái sau khi đóng, kích thước và thời điểm hiện lại. Có app thu thành thanh nhỏ, có app ẩn hoàn toàn. Không tự thêm nút mở lại. Xác định attribution/AdChoices/CTA do Flutter hay native factory hiển thị để tránh nhãn trùng và vùng bấm chồng nhau. Nếu đổi kích thước, native view phải hỗ trợ trạng thái đó thật.

Khi policy giữ cùng creative, duy trì một lease/platform view qua thu/mở; không release rồi acquire chỉ để đổi trạng thái. Với ẩn hoàn toàn, kiểm tra cả paint, hit testing và semantics của platform view, không chỉ chiều cao Flutter. Giữ khung footer khi đang đổi/tải ad nếu bố cục tham chiếu yêu cầu vị trí CTA/danh sách ổn định.

Phân biệt timer refresh creative, timer tự mở lại và refill inventory. Nếu refresh giữ creative cũ trong lúc tải, chỉ thay lease khi response mới còn hợp lệ; release cũ sau khi view cũ rời cây. Người dùng thu gọn, rời route hoặc disposal trong lúc refresh không được bị callback muộn tự mở lại hay thay creative trái policy. Có thể vô hiệu hóa operation tải thay thế mà vẫn giữ lease hiện hành. Kích thước và chu kỳ của Draw Music/Prank chỉ là ví dụ trong case study, không phải mặc định SDK.

## Đếm và kiểm chứng

| Mốc | Ý nghĩa |
| --- | --- |
| Cơ hội/trigger | Người dùng hoặc lifecycle yêu cầu xét ad; có thể bị gate trước request |
| `request_start` | Đã gửi request SDK thật; nối vào in-flight cũ không tính request mới |
| `loaded` / load failure | SDK trả inventory hoặc lỗi; phân biệt no-fill với lỗi khác khi SDK cung cấp mã |
| `show_attempt` | Với log mới, ghi ngay trước lệnh SDK show sau các gate cuối; chưa chứng minh SDK đã hiển thị. Nếu log cũ được ghi sớm hơn, mô tả đúng vị trí đó khi đọc số liệu |
| SDK showed / impression | Callback thực từ SDK; là bằng chứng khác với attempt, screenshot hoặc widget mount |
| Earned / dismiss / show failure | Kết quả quyền thưởng và kết thúc presentation; không thay thế nhau |

Khi cần tỷ lệ định lượng, log phải nối được attempt/request ID, unit/placement/format/layout, generation và kết quả, gồm cả lý do discard/skip. Nếu chưa log impression hoặc chưa có ID xuyên suốt, nói rõ chỉ đếm được request và show attempt; không suy ra tỷ lệ impression chính xác. Giới hạn theo build/session và không gộp bản trước/sau sửa policy; deduplicate các snapshot log trùng nhau.

Chỉ giữ log theo package/PID/event cần thiết. SDK có thể in URL/payload/identifier dài; không lưu toàn bộ verbose output khi chỉ cần `[Ads]` events. Không thu notification hoặc cửa sổ ngoài app để kiểm tra ads.

Chọn regression theo thay đổi thực tế: pending load và tap lặp, callback success/failure, earned/non-earned, current popup owner, suppression, legacy cooldown bị bỏ, no-timeout hoặc timeout/late result theo policy. Đọc callback contract của SDK đang cài trước khi làm fake. Test gọi coordinator trực tiếp không kiểm chứng lifecycle host; test cold/foreground cần source/build hiện tại và event thật trên thiết bị nếu đang khẳng định hành vi runtime.

Với Android, dùng tool tree/selector của dự án và serial đã xác định. Flutter thường cung cấp label trong `description`; đọc lại tree sau navigation. Khi nút đóng ad SDK không có trong tree, ghi rõ thiếu coverage trước fallback bằng ảnh; chỉ chụp app đích và không dùng lại tọa độ từ một creative khác.

## Test inventory, release và bàn giao

Tách ba việc: unit IDs, App ID native và khóa ký APK. Đổi sang test ads không tự đổi signing key; đổi unit IDs không tự cập nhật manifest/AppDelegate. Đối chiếu cấu hình Dart cùng Android Gradle/manifest hoặc iOS plist theo nền tảng được build.

Khi người dùng yêu cầu release test, xác nhận override thực sự áp dụng cho release chứ không chỉ debug. Khi chuyển lại key thật, kiểm tra cả các nhánh cấu hình và staged source; không chỉ một cờ Flutter. Giữ ID/credential riêng của bản clone; không đưa account IDs, private keys hoặc payload thật vào skill dùng chung.

Sau build theo yêu cầu, kiểm tra artifact mới đúng path/variant/hash, App ID, inventory phù hợp và chữ ký; lưu metadata theo từng bản. APK đã gửi không tự thay đổi khi source chuyển test ↔ production. Phân biệt debug reload, APK cài mới, source đã push và artifact đã build.

Khi bàn giao: nêu chính sách hiện hành, caller còn dormant, ngoại lệ preload/refill, điều kiện bỏ show, mức log có thể đếm, tests/runtime đã làm và giới hạn chưa xác minh. Cập nhật index/feature/flow/bug phần bị ảnh hưởng; không chạy analyzer hoặc build lại app chỉ vì sửa skill/tài liệu.
