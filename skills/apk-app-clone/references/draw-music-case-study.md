# Case study: Draw Music — quy trình tái dựng app từ APK

Ngày chốt gốc: 2026-11-05. Các mục 1–5 giữ snapshot lịch sử; [bổ sung Ads ngày 2026-11-11](#6-bổ-sung-ads-ngày-2026-11-11--trạng-thái-mới-nhất) là trạng thái Ads mới nhất trong tài liệu này. Tài liệu ghi lại một ca thực tế để tham khảo khi clone app Android từ APK, rồi mở rộng thành Flutter và native iOS. Đây là lịch sử và chính sách riêng của Draw Music, không phải checklist tính năng hay mặc định cho mọi ứng dụng.

## 1. Kết quả cần tái dựng

Draw Music cho phép người dùng vẽ trên lưới để tạo nhạc, chỉnh nhạc cụ/nhịp/tốc độ, nghe thử, lưu bản vẽ và xuất âm thanh/video. Mục tiêu không chỉ là ảnh chụp giao diện: cần tái tạo luồng thao tác, artwork, trạng thái lưu, playback và hành vi native đã quan sát được.

Phạm vi ban đầu là Android. Sau đó người dùng xác nhận port đầy đủ iOS. Flutter sở hữu giao diện, state nghiệp vụ và dữ liệu project; Android Kotlin và iOS Swift cung cấp engine âm thanh, playback clock, export và tích hợp file phù hợp hệ điều hành.

## 2. Các giai đoạn đã đi qua

### Giai đoạn A — khảo sát APK và giới hạn bằng chứng

- Xác nhận APK tham chiếu là Android native: không thấy `assets/flutter_assets` hay Flutter libraries trong ZIP đã khảo sát; có DEX và XML resource.
- JADX giải mã được một phần nhưng báo 304 lỗi trong lượt toàn APK. Mã decompile là tài liệu tra cứu, không phải source build lại được.
- Ghi nhận APK khai báo split ABI bắt buộc; một file APK riêng lẻ chưa đủ chứng minh có thể cài trên mọi thiết bị.
- Lập bản đồ manifest, activity, resource, sample project, strings và các khu vực quan trọng. Không suy đoán code bị decompile lỗi.
- Chụp/đối chiếu runtime app gốc ở giai đoạn tiếp theo, trong đó có luồng offline để giảm nhiễu do quảng cáo/mạng. Ảnh tham chiếu cho thấy trạng thái nhìn thấy được, không chứng minh timing hoặc mã nguồn.

Bằng chứng trong workspace Draw Music: `.ai/apk-analysis/REPORT.md`, `.ai/apk-analysis/ANIMATION_AUDIT.md`, `.ai/IMPLEMENTATION_PLAN.md`. Các đường dẫn dự án trong tài liệu này tính từ root workspace Draw Music; không phải đường dẫn tương đối từ thư mục cài skill.

### Giai đoạn B — dựng Flutter Android

- Dựng Home, Library, Settings, onboarding, editor, mẫu bản vẽ, lưu/đổi tên/xóa/import/share và recovery.
- Dùng Riverpod cho state, model project immutable, repository ghi atomic và JSON portable; canvas dùng CustomPainter/Listenable.
- Khôi phục artwork, strings, flags, font, mẫu và motion từ tài nguyên gốc có thể kiểm chứng. Chỉ tái tạo timing khi audit có bằng chứng; animation framework mặc định hoặc code không khôi phục được được để unknown.
- Xây dựng vẽ nét/pixel, eraser, undo/redo, key/scale/BPM/beat/background, sample templates và hướng dẫn lần đầu.
- Dùng Kotlin qua MethodChannel/EventChannel cho audio clock, playback và export; Flutter tiếp tục sở hữu project/editor state.
- Thực hiện regression tests và một số build/cài đặt Android đã ghi trong lịch sử. Các con số test trong README/kế hoạch là mốc lịch sử, không phải cam kết toàn bộ suite hiện tại đã chạy lại ở ngày chốt.

### Giai đoạn C — port native iOS

- Bổ sung Runner/Xcode/Podfile, permission/lifecycle và Swift implementation tương đương Android cho audio, file và export.
- Giữ nguyên ownership của Flutter/Riverpod; platform bridge chọn implementation theo nền tảng.
- Swift syntax/plist/project membership đã được kiểm tra trên Windows. Đây không phải bằng chứng Apple SDK typecheck, XCTest, build, codesign hay chạy trên thiết bị.

### Giai đoạn D — hardening và tích hợp mới

- Thêm Google Mobile Ads test integration/UMP, native ad layouts, cache/lifecycle và optional Remote Config cho cấu hình hiển thị an toàn.
- Thêm native purchase path qua plugin Google Play Billing/StoreKit; cấu hình Firebase telemetry/iOS và cập nhật identity/assets.
- Refactor module dài, duy trì V4 architecture/flow/feature/bridge/symbol indexes riêng cho Flutter, Android, iOS; bug memory ghi các lỗi và xác minh.
- Thay đổi gần đây gồm cấu hình release signing, sửa phản hồi chọn ảnh nền Photo (BUG-0022) và đặt tên file export theo tiêu đề project trong Library (BUG-0023).

## 3. Kiến trúc và luồng hiện tại

### Bootstrap, onboarding và khôi phục

`main → AppTelemetry.initialize → DrawMusicApp → StartupGate → loading splash → splash → onboarding hoặc AppShell`. Startup Premium là nhánh theo entitlement/cấu hình; override Premium hiện tại có thể bỏ qua nhánh này.
Startup khởi tạo service/dữ liệu đồng thời, rồi phân nhánh theo trạng thái. Onboarding lưu lựa chọn ngôn ngữ/tuỳ chọn. Recovery ảnh bị mất có quyền ưu tiên: lấy ảnh cache, khôi phục snapshot còn ảnh, lưu draft rồi mới xóa snapshot; không để paywall chen ngang recovery.

### Shell và project lifecycle

AppShell giữ Home, Library, Settings, thanh điều hướng và Create. Repository là nguồn dữ liệu project và export thuộc app: ghi tuần tự/atomic, JSON import có ID mới, kiểm tra dữ liệu/background, và đường dẫn canonical trong vùng app. Luồng chính: tạo/mở → editor → save/export → Library hoặc share; rename/delete chỉ áp dụng file app sở hữu. Android storage alias từng làm rename/delete thất bại và đã được ghi nhận/sửa trong BUG-0002.

### Editor và playback

EditorController giữ project immutable, undo/redo, lựa chọn âm nhạc và thao tác vẽ. Canvas nhận preview theo gesture; nét là polyline, pixel là trail theo catalog. Eraser preview cập nhật khi rê, commit một lần khi kết thúc. Drawing preview nội suy playhead từ sample clock native theo vsync; pause/dispose dừng ticker. Background sheet giữ draft đến Apply; ảnh người dùng và thumbnail có contract lưu riêng.

Thông số miền riêng của app: project schema version 1, lưới 24 cột × 32 hàng, 13 nhạc cụ, 11 scale và BPM trong khoảng 60–200. Nét/ô được gom thành note events; hàng ánh xạ qua root/scale sang MIDI rồi tần số. Engine theo sample clock, render PCM 44,1 kHz mono; không dùng timer giao diện làm clock phát nhạc. Các con số này phục vụ tương thích Draw Music, không áp cho app khác.

Luồng người dùng: chọn mẫu/tạo mới → vẽ/tẩy/undo/redo → chỉnh mode/beat/key/scale/BPM/nhạc cụ/nền → Play/Stop. Save lưu draft; Export chọn MIDI/WAV/MP4/project JSON → nhập tiêu đề → ghi project và render/file portable → lưu retained file → Library hoặc Share. Background Color/Photo/Camera có draft/opacity/Apply; Gallery và Camera đi qua picker riêng, có cancel/error/recovery.

Gần đây BUG-0022 sửa Photo tiles: thumbnail có trạng thái selected và semantics; thay đổi vẫn là draft đến Apply, đóng sheet thì bỏ draft. BUG-0023 sửa export: MIDI/WAV/MP4/JSON được lưu bằng tên an toàn dựa trên tiêu đề project, giữ Unicode/extension và thêm hậu tố nếu trùng; controller/share nhận đường dẫn cuối cùng do repository giữ.

### Ranh giới Flutter ↔ native

| Luồng | Flutter | Android | iOS |
| --- | --- | --- | --- |
| Audio/playback | EditorController, AudioEngine, project snapshot | `draw_music/audio`, `draw_music/playback`, Kotlin DSP/engine | `draw_music/audio`, `draw_music/playback`, AVAudioEngine/DSP |
| Project/file | FileActions, ProjectRepository | `draw_music/files`, picker/document/share | `draw_music/files`, security-scoped document/share |
| Ads | Riverpod AdsService, consent/cache/coordinator | Google Mobile Ads factory/layout | Google Mobile Ads factory/layout UIKit |
| Premium native | PremiumController/gateway | plugin BillingClient boundary | plugin purchase UI/restore + Swift StoreKit2 entitlement query |

Payloads đi qua MethodChannel/EventChannel; Flutter giữ state và cập nhật UI từ kết quả/callback. AudioProject là snapshot rời, được validate trước khi native dùng. WAV/MIDI/MP4 được tạo native; Flutter repository nhận file để nhớ trong Library và chia sẻ. iOS xử lý picker recovery riêng vì Android lost-data API không áp dụng.

### Ads, Firebase và Premium

- Snapshot 2026-11-05: Ads dùng Google test unit IDs, UMP, cache có lease, single-flight/invalidation và giới hạn foreground. Rewarded chỉ cấp quyền khi SDK gửi earned-reward callback. Cấu hình production, placement và các đường gọi đang hoạt động đã thay đổi; xem [bổ sung Ads 2026-11-11](#6-bổ-sung-ads-ngày-2026-11-11--trạng-thái-mới-nhất). Remote Config là tùy chọn của app này; không gọi backend/APIs riêng của app gốc.
- Firebase telemetry tùy thuộc cấu hình native thực tế. iOS plist đã được đặt vào project; backend receipt/report thực tế vẫn chưa được xác minh.
- Snapshot 2026-11-05 từng đặt `forcePremiumForThisRelease=true`: mọi người dùng có Premium ngay, không gọi store/sandbox, không expiry hay persisted grant. Đây là override tạm theo yêu cầu người dùng, không phải thiết kế entitlement cuối cùng. Đối chiếu `lib/core/premium/purchase_config.dart` ngày 2026-11-11: cờ đã là `false`, native store/sandbox lại là nguồn kiểm tra entitlement; không tiếp tục coi người dùng nào cũng có Premium.
- Nhánh plugin đã khóa dùng BillingClient 7.1.1 theo ghi chú dự án; trước phát hành cần đối chiếu lịch hỗ trợ và nâng cả Flutter/plugin tương thích, không ép riêng BillingClient. Product/base plan/store transaction thật chưa được xác minh.

### Ngôn ngữ và nội dung

App hiện dùng 12 locale, catalog Flutter JSON và AppLanguages dùng chung cho onboarding/Settings; imported APK strings được giữ namespace `original`, giữ placeholder và fallback English khi chưa có đối ứng. 78 mẫu artwork và 78 project JSON là dữ liệu app; số lượng/ma trận riêng của Draw Music, không phải yêu cầu clone tổng quát.

## 4. Kiểm chứng và giới hạn tại ngày chốt

- Snapshot index V4 ghi 69 nguồn Flutter/1476 symbols, 8 Android/139 symbols và 10 Swift/317 symbols; manifests/shards riêng có bridge links. Tra `.ai/indexes/CODE_INDEX_FLUTTER.md`, `CODE_INDEX_ANDROID.md`, `CODE_INDEX_IOS.md` và manifests tương ứng trong workspace gốc. Khi dùng lại, đọc số liệu hiện tại thay vì coi snapshot là bất biến.
- BUG-0022 và BUG-0023 có targeted widget/unit regression tests và trạng thái FIXED; build/native runtime cho hai thay đổi chưa được xác minh trên thiết bị.
- BUG-0021 vẫn INVESTIGATING. Trên máy hiện tại, release build thật dừng ở validateSigningRelease vì keystore path cấu hình không tồn tại. Một Gradle unsigned diagnostic bundle tạm thời build được và có symbol entries cần thiết; điều này chỉ cô lập kiểm tra strip, không phải APK/AAB ký để phân phối. Lỗi strip do người dùng báo chưa tái hiện được, và được báo xảy ra trên máy khác. Trạng thái SDK license từ `flutter doctor` trên Windows không giải thích lỗi máy kia.
- Android signing configuration đọc `android/key.properties`; credentials/path hiện không hợp lệ trên host đang khảo sát. Cần build với keystore đúng trên đúng máy và giữ verbose log nếu lỗi strip còn xảy ra.
- iOS cần macOS/Xcode để xác minh pod resolution, Apple SDK typecheck, XCTest, build/codesign và chạy thiết bị. Audio latency/timbre, camera, video orientation/audio decode và document/share runtime cũng cần thiết bị phù hợp.
- Số test trong README, plan và các ghi chú từng ngày là kết quả từng đợt. Không coi đó là lần chạy full-suite mới nhất trừ khi có log tương ứng cho đúng revision.
- Không chạy Flutter/Dart analyzer tự động; analyzer chỉ chạy khi người dùng yêu cầu.

## 5. Cách dùng ca này cho một app khác

1. Xác định APK/ABIs/build type và mức độ giải mã được; tách sự kiện quan sát khỏi suy luận.
2. Tạo evidence map cho screens, resources, strings, storage, native APIs, permissions và lifecycle; ghi confidence/unknown.
3. Ghi phạm vi từ yêu cầu và quyết định đã xác nhận; chỉ hỏi phần còn mơ hồ ảnh hưởng triển khai. Không đòi duyệt lại việc đã cho phép hoặc tự áp các tính năng đặc thù của app này.
4. Thiết kế ownership/state/repository/platform bridges trước; sau đó triển khai theo luồng dọc nhỏ có thể kiểm tra.
5. Kiểm tra hành vi qua tests, build đúng signing context và thiết bị thật cho phần phụ thuộc camera/audio/store/ads; ghi chính xác loại kiểm tra đã chạy.
6. Cập nhật source indexes, symbol maps, bridge/feature flows và bug memory cùng mọi thay đổi; tránh dùng README hoặc số liệu cũ làm trạng thái hiện hành.
7. Không tái sử dụng private backend, secret, tài khoản hay dữ liệu người dùng từ APK/device. Không hardcode Drawing grid, số instrument hoặc ads/Premium policy thành quy tắc chung.

## 6. Bổ sung Ads ngày 2026-11-11 — trạng thái mới nhất

Đối chiếu source Draw Music đã push `origin/v2` tại commit `f980852`. Mục này thay thế các mô tả Ads/Premium tạm ở snapshot 2026-11-05 khi hai phần khác nhau. Các quyết định không preload fullscreen, không timeout fullscreen, không cooldown app-open và giữ preload/refresh native là yêu cầu riêng đã được người dùng xác nhận cho dự án này. Với app khác, áp dụng cách kiểm tra trong [ads-orchestration.md](ads-orchestration.md), rồi xác định policy theo yêu cầu và bằng chứng của app đó.

### Cấu hình và ownership

- `AdsConfig.forceTestAds=false` và Gradle `forceTestAds=false` đã được khôi phục trước push: release dùng cấu hình production; debug/profile vẫn chọn inventory test theo `AdsConfig.forBuild`. Không lưu account/ad unit ID thô vào case study.
- `forcePremiumForThisRelease=false`. AdsService còn yêu cầu SDK/consent sẵn sàng, placement bật và người dùng không có Premium. Bỏ qua vì entitlement, consent hoặc foreground không đồng nghĩa lỗi load.
- Mọi interstitial, rewarded và app-open chỉ tải tại điểm gọi show, không preload/refill tự động và không có caller timeout. Loading giữ đến SDK success/failure, đóng trước SDK show; splash dùng chính màn loading, không chồng dialog. SDK không trả callback có thể giữ loading/busy lâu; đây là giới hạn của policy hiện tại, không phải bằng chứng đã được SDK bảo đảm kết thúc.
- Single-flight theo platform + unit + format ngăn request SDK trùng khi đang tải. Native layout/banner width thuộc cache key; các layout của cùng unit/format vẫn được tuần tự hóa. Lease quản lý inline ownership; ad chưa có impression có thể vào pool tương thích, ad đã dùng hoặc bị invalidate được dispose. Không suy ra một placement có request riêng chỉ từ việc enum khai báo key: một số placement dùng chung unit.

### Bảng placement và đường gọi hiện hành

Các thời gian dưới đây là default trong source; native/inline vẫn có caller deadline riêng. Interstitial giữ cooldown chung 20 giây; cờ remote app-open cooldown cũ còn trong config nhưng service bỏ qua. Không áp timeout/cooldown của native sang inter/reward/app-open.

| Placement | Trigger và điều kiện | Load / preload | Chờ / cooldown | Grant / follow-up |
| --- | --- | --- | --- | --- |
| `interOpen` | Lần đầu, trước giới thiệu LINE; chưa hoàn tất mode intro, không recovery/Premium | Tải tại `beforeModeIntroduction`; không preload | Chờ SDK; cooldown inter chung; loading splash | Không thưởng, không native follow-up |
| `interSplash` | Startup gate sau các bước tutorial/ngôn ngữ cần thiết, trước màn START/main; không recovery/Premium | Tải tại `startup`; không preload | Chờ SDK; cooldown inter chung; loading splash | Không thưởng, không native follow-up |
| `interLanguage` | Apply lựa chọn ngôn ngữ, cả first-run và Settings | Tải tại thao tác; không preload | Chờ SDK; cooldown inter chung; dialog loading | Nếu inter đã show thì `nativeFullMain`, rồi mới hoàn tất/pop Language |
| `interBack` | Navigator quay về từ PageRoute thông thường; loại ad routes, popup và route đã xử lý back riêng | Tải tại back; không preload | Chờ SDK; cooldown inter chung | `nativeFullMain` được thử cả khi inter bị skip; không cấp quyền |
| `interTutorial`, `interDraw` | Có enum/ID nhưng không có call site đang dùng | Không request chỉ vì có key | Không có lượt show hiện hành | Tutorial dùng native; Editor Exit đã save rồi thử `nativeFullMain` trực tiếp |
| `rewardHome` — sound selections | Hết 5 lượt chọn âm thanh ban đầu, chọn Watch Ads trong limit dialog | Coordinator tải tại thao tác; không preload | Chờ SDK, dialog đóng trước show; chặn thao tác lặp | Chỉ earned mới nhận thêm 20 lượt toàn cục, một lần |
| `rewardHome` — frames | Chạm giới hạn 5 frame, chọn thưởng; Premium-only không có nút thưởng | Coordinator tải tại thao tác; không preload | Chờ SDK; route/project/session guards | Chỉ earned mở giới hạn 20 frame cho project; Premium cho 100 |
| `rewardHome` — beat genre | Chọn genre khóa, ví dụ House, rồi Watch Ads | Coordinator dùng context của popup genre đang sở hữu route; không dùng editor root bị popup che | Chờ SDK; loading đóng trước route guard/show | Chỉ earned unlock genre cho project; cancel/unearned giữ project |
| `rewardHome` — template | Đường `requestTemplatePremium` có sẵn, nhưng Home hiện mở thẳng mẫu vì `PremiumPolicy.sample(id)==false`, không đi qua reward gate này | Chỉ tải nếu đường gọi thực sự được mở lại | Chờ SDK; không preload | Chỉ earned cho phép mở mẫu; sau SDK dismissal có thể thử `nativeFullMain` kể cả unearned; không follow-up khi load/show thất bại |
| `appOpen` | `paused → resumed` sau `enterMainSession`; `inactive → resumed` riêng lẻ không kích hoạt | Tải tại foreground; không preload/refill | Không timeout, không cooldown; còn busy, consent/Premium, external-flow và guard 2 giây sau external flow | Không thưởng; kiểm lại khả năng trình bày sau load; resume bị gate bỏ qua không tự lên lịch retry |
| `nativeFullOpen` | Prewarm lúc coordinator initialize; dùng sau PIXEL, trước tutorial | Giữ preload ban đầu; tại PIXEL chỉ lấy cache | `maxWait=0` tại PIXEL: cache chưa ready thì bỏ qua, không đợi/tạo load mới ở bước này | Không thưởng; không refill sau đóng |
| `nativeLanguage` | Footer Language trước khi đổi lựa chọn | Prewarm onboarding khi first-open chưa hoàn tất; acquire khi surface cần | Inline deadline mặc định 5 giây; không cooldown inter | Không thưởng; layout medium |
| `nativeLanguageSecondary` | Footer Language sau khi người dùng đổi ngôn ngữ | Cùng điều kiện prewarm first-open; đổi placement khi selection đổi | Inline deadline 5 giây | Không thưởng; có thể dùng chung unit với native khác |
| `nativeFullTutorial` | Khi chuyển qua lại ranh giới tutorial trang 2/3 | Prewarm first-open; acquire khi trigger | Acquire tối đa 2 giây | Native overlay, không phải `interTutorial` |
| `nativeTutorial` | Inline tại tutorial trang 4 | Prewarm first-open; acquire khi surface mount | Inline deadline 5 giây | Không thưởng; layout medium |
| `nativeFullMain` | Prewarm khi vào main; generic back, Editor Exit, export khác project và template follow-up; sau interLanguage đã show | Giữ prewarm ban đầu; không có cache thì acquire theo nhu cầu, không refill tự động | Acquire mặc định 2 giây; native cooldown 30 giây chỉ áp khi caller yêu cầu `enforceCooldown` | Không thưởng; Exit/export save hoặc export trước, rồi native, rồi điều hướng |
| `nativeHome` | BaseScreen của cả Home/Library/Settings, khi Shell không đang mở project | Acquire khi surface active; native collapse dùng lease | Khi expanded và đủ điều kiện: refresh sau 15 giây; collapsed giữ ad và có thể re-expand sau 15 giây | Re-expand chỉ đổi mode của cùng lease; không đồng nghĩa request mới |
| `nativeHomeForeground` | Editor từ lần ghé thứ 2 được lưu; chặn khi wheel/tutorial/guide/export/leaving không phù hợp | Acquire khi surface đủ điều kiện; bắt đầu expanded | Cùng chu kỳ refresh/re-expand 15 giây như collapse ở Shell | Không thưởng; không hiển thị chỉ vì request từng load thành công |
| `bannerSplash`, `bannerHome` | Có khai báo nhưng production ID rỗng trên Android/iOS | Production không request; `HomeAdFooter` hiện không được các screen gọi | Native/banner vẫn giữ inline timeout; không kế thừa wait vô hạn của fullscreen SDK | Không có banner production đang hoạt động chỉ từ sự tồn tại của class/enum |

Nguồn đối chiếu chính trong workspace: `lib/core/ads/ads_providers.dart`, `ads_service.dart`, `parts/ads_fullscreen_presentation.dart`, `parts/ads_loading.dart`, `lib/shared/ads/native_ad_surfaces.dart`, `lib/shared/base_screen.dart`, `lib/features/onboarding/`, `lib/features/editor/`, `lib/features/shell/app_shell.dart`, `lib/features/premium/parts/premium_routes.dart` và `lib/core/premium/premium_policy.dart`.

### Cache, unused pool và ownership thực tế

Phần này mô tả implementation tại `f980852`, không chỉ chính sách UI. Cache/pool/lease/flight/cooldown map đều trong RAM của AdsService, không persist ad object vào file/preferences hoặc qua restart. Cờ onboarding, lượt ghé Editor và quyền đã thưởng là persistence nghiệp vụ riêng.

| Kho | TTL | Capacity trong source | Vai trò |
| --- | --- | --- | --- |
| `_interstitials` | 55 phút | Mỗi key: default 1, cấu hình clamp 1–4 | Staging cho load-and-show; mỗi lần show mới bỏ completed cache exact key rồi tải theo yêu cầu |
| `_rewarded` | 55 phút | Mỗi key: default 1, clamp 1–4 | Staging; không phải preload/reward inventory được reuse giữa các lần bấm |
| `_appOpen` | 4 giờ | Luôn 1 mỗi key | Staging; TTL còn trong cấu trúc không có nghĩa app-open được tải trước hay giữ để show lần sau |
| `_natives` | 55 phút | Mỗi key: default 1, clamp 1–4 | Ready inventory theo unit/layout; reusable khi chưa impression |
| `_banners` | 55 phút | Mỗi key: default 1, clamp 1–4 | Ready inventory theo unit/width; reusable khi chưa impression |
| `_unusedNatives` | Tuổi slot gốc dưới 55 phút | Toàn pool native: default 8, clamp 1–8 | Reuse exact key/type cho native consumer đã release nhưng chưa có impression |
| `_unusedBanners` | Tuổi slot gốc dưới 55 phút | Toàn pool banner: default 8, clamp 1–8 | Độc lập với pool native: có thể chứa 8 native và 8 banner, không phải tổng cả hai là 8 |
| `_leases` | Theo vòng đời consumer | Không có cap tổng riêng | Registry identity của inline consumer đang giữ response; không phải inventory còn trong cache |
| `_inFlight` | Đến callback SDK terminal | Một operation theo flight group | Khóa concurrency; không bị xóa chỉ vì caller timeout hoặc generation đổi |

Capacity là giới hạn chứa, không phải mục tiêu tải đầy. Không có tổng capacity chung cho mọi key trong 5 ready cache; số active lease cũng không được chặn bởi maxAdsPerKey. Không gọi toàn hệ thống là cache tối đa 8 ad.

**Key và thứ tự.** Cache key là `(platform, unitId, format)`, trong đó format chứa `native:<layout>` hoặc `banner:<width>`. Tên placement không nằm trong key. Flight key bỏ hậu tố layout/width, còn `(platform, unitId, baseFormat)`. Cùng key/generation join Future; khác variant hoặc generation chờ operation cũ kết thúc rồi xét tiếp. Không có bảo đảm fairness/FIFO cho thứ tự các request đang chờ chỉ từ cấu trúc này; FIFO ở đây là thứ tự entry trong cache/pool.

AdCache `put` thêm cuối, evict đầu khi đầy và bỏ qua cùng object identity đã tồn tại trong cache instance, kể cả key khác. `take` xóa entry khỏi queue trước khi chuyển quyền sở hữu. `removeWhere` dispose phần khớp và giữ thứ tự phần còn lại; `clear` dispose entries và tăng generation riêng của cache. Service dùng `_generation` của chính nó để kiểm callback; `beginGeneration/isCurrentGeneration` của primitive hiện không có caller trong product code.

**TTL kiểm tra lười.** `count/contains/take/put` prune key được truy cập, không có timer quét. `_prune` chỉ bỏ queue head không hợp lệ đến khi gặp head hợp lệ. `_valid` yêu cầu `0 ≤ now-loadedAt < lifetime` và `isReusable`; đúng TTL đã hết hạn. Native/banner dùng predicate `!hasImpression`, không có một check `slot.disposed` độc lập trong predicate ready cache. Clock mặc định DateTime.now, inject được; slot loadedAt được đặt khi SDK load trả kết quả thành công.

Unused pool có semantics hơi khác: prune quét mọi slot và bỏ disposed/impression/tuổi ≥55 phút, nhưng source hiện không loại tuổi âm. `_offerUnused` prune pool cũ trước rồi mới thêm slot; slot vừa offer đã quá TTL có thể chỉ bị loại ở lần prune sau. Reuse pool giữ nguyên slot.loadedAt. Đây là các đặc điểm source được ghi nhận qua đọc code, chưa phải bug runtime đã tái hiện hoặc đã sửa.

**Đường acquire/release inline.** Acquire thử `cache.take → pool exact-key/type → tạo lease`. Nếu chưa có inventory, chỉ chờ load trong tổng deadline còn lại đo bằng Stopwatch. Deadline 0 vẫn lấy cache/pool sẵn có nhưng không khởi động request mới. Khi hai consumer cùng chờ một load thành công, người lấy trước sở hữu object; người còn lại mới tải object khác trong thời gian còn lại. Chỉ retry trường hợp tranh chấp sau load success; no-fill/error/timeout không tạo vòng retry vô hạn.

Release đánh dấu lease released, xóa listener và loại khỏi registry trước khi xử lý slot. Ad đã impression, service không ready hoặc slot disposed thì không được reuse; ad chưa impression mới vào đúng unused pool. Release và `_AdSlot.dispose` có guard idempotent. SDK dispose chạy unawaited với lỗi được catch, không đồng nghĩa tài nguyên native đã được giải phóng đồng bộ ngay tại dòng gọi. Subtree cũ cần unmount trước khi ad được tái sử dụng.

Impression được ghi cả khi callback đến trước lúc slot được tạo. Lease listener đăng ký sau khi đã impression được gọi ngay; callback listener thông thường là one-shot. Callback impression muộn khi slot còn nằm trong unused pool sẽ đánh dấu rồi loại/dispose slot khỏi pool. Không dùng mounted hoặc load success làm cờ ad đã dùng/chưa dùng.

**Invalidation không phải cancel.** `_invalidateAll` tăng service generation, clear 5 ready cache, clear 2 pool và dispose/mark-released các inline lease. Nó không xóa `_inFlight`, không hủy SDK request, không complete load waiter, không reset `_lastShown` và không complete `_activeShow`. Callback stale/not-ready về sau sẽ dispose response thay vì cache; request generation mới vẫn đợi real SDK lock cũ được nhả.

| Event | Hành vi source |
| --- | --- |
| `updateConfig` | Luôn invalidate rồi tạo lại cache, kể cả config tương đương; notify listener |
| `setPremium(true)` | Invalidate khi giá trị đổi sang true; false không tự preload |
| `setConsentAllowed(false)` | Invalidate khi giá trị đổi sang false; true không tự preload |
| `showPrivacyOptions` | Cập nhật snapshot; không cho request thì invalidate |
| `initialize` | Single-flight initialization cập nhật readiness/consent; không tự gọi invalidate như các setter trên |
| `dispose` service | Complete activeShow(false), bỏ showing flag, invalidate; pending load vẫn đợi callback SDK thật |

Service không tự preload khi readiness quay lại; widget đang active có thể acquire thông qua listener. Fullscreen slot đã hand-off không nằm trong inline lease set: invalidation không trực tiếp đóng presentation SDK. Service disposal có thể kết thúc Future presentation trước; slot vẫn do callback presentation thu hồi. Callback lặp chỉ dispose idempotent, không cấp thưởng hay hoàn tất navigation hai lần.

**Staging fullscreen và các loại failure.** Ba `show*` bỏ completed cache exact key, await load không caller timeout, `take`, kiểm tra owner và hand-off cho callback SDK. Guard/preparation thất bại trước hand-off dispose slot trong finally. Riêng guard đầu của `_show*` gặp busy/not-ready trước lệnh SDK show sẽ put slot trở lại cache; lần show mới vẫn discard theo policy fresh-load. Nhánh requeue này không truyền loadedAt nên tuổi cache entry bắt đầu tại lần put mới, còn slot.loadedAt vẫn là giờ load gốc. SDK failed-to-show/dismiss thực sự đều dispose slot, không trả lại cache.

**Retry và refill.** Chỉ preload native/banner dùng tối đa 3 attempt, chờ 250 rồi 500 ms, dừng khi thành công, not-ready hoặc generation đổi. Fullscreen không retry/refill sau dismiss/failure. Acquire/release inline không refill. Timer native 15 giây ở widget gọi acquire mới; nó không phải cache tự làm đầy. Native/banner caller timeout không hủy flight; kết quả muộn còn hợp lệ có thể nằm trong cache cho một cơ hội sau, không được ép show cho màn đã rời đi.

Nguồn cache cần đọc: `lib/core/ads/ad_cache.dart`, `ads_service.dart`, `parts/ads_cache_ownership.dart`, `parts/ads_loading.dart`, `parts/ads_types.dart` và widget acquire/release trong `lib/shared/ads/native_ad_surfaces.dart`. Hướng dẫn dùng lại: [ads-cache-ownership.md](ads-cache-ownership.md); code mẫu Dart core được liên kết ở đó có invariant tuổi thống nhất và không phải bản sao drop-in của implementation này.

### Chỗ từng gây hiểu sai và cách đọc số liệu

- Load thành công chưa bảo đảm được show: route có thể hết current, app về background, consent/config/generation đổi, Premium bật hoặc owner dispose. Có các chốt trước và sau khi đóng loading; không bỏ chốt chỉ để tăng show rate. Lỗi House đã xác nhận là dùng sai route context: popup còn current nhưng callback lấy editor root, nên tải được rồi không qua `onReadyToShow`. Context popup và regression earned/cancel hiện đã sửa.
- Log debug `request_start` đếm lượt bắt đầu request SDK; `load_join` không phải request mới. `request_loaded` không phải impression; `show_attempt` cũng chưa phải SDK xác nhận đã hiển thị. Callback `onAdImpression` hiện đánh dấu slot nhưng chưa có log impression riêng; `show_attempt` không mang request ID để nối chính xác từng lượt. `request_no_fill` còn gộp các lỗi load do driver chuyển failure thành null. Vì vậy không gọi tỉ lệ request/show là lỗi nếu chưa phân loại failed load, safety skip, SDK show failure và impression thực.
- Native prewarm/inline refresh có thể làm request nhiều hơn lượt người dùng đến surface. Các timer chỉ chạy khi route/lifecycle/active/SDK đủ điều kiện; collapsed/re-expanded là trạng thái UI, không phải một impression mới được chứng minh. Đánh giá theo unit/format/layout và caller đang hoạt động, không lấy mọi enum hoặc số request làm số ad đã xem.

### Mức kiểm chứng và trạng thái bàn giao

- Đợt trước có 88 targeted tests; sau thay đổi bỏ cooldown app-open đã chạy 41 targeted tests. Đây là hai mốc theo revision/phạm vi, không cộng thành một lần full-suite đã chạy trên commit cuối. Có regression cho pending 45 giây, gọi lặp không spam, loading đóng trước show, callback success/failure, reward earned/unearned, House popup context và config cooldown cũ bị bỏ qua.
- Một số luồng Android đã được kiểm tra runtime và người dùng xác nhận hoạt động; không suy rộng thành mọi placement, callback mạng thật hoặc mediation đều được kiểm chứng. iOS ads runtime chưa được xác minh trong đợt này.
- APK debug dùng inventory test đã cài để kiểm tra có thể vẫn nằm trên thiết bị. Source release production đã được khôi phục và push `f980852`; push source không tự biến APK đang cài thành bản release production và không chứng minh một production APK/AAB mới đã được build/cài.
- Lần cập nhật case study này chỉ sửa tài liệu và kiểm tra nội dung/UTF-8; không chạy analyzer, build, test ứng dụng hay runtime mới.
