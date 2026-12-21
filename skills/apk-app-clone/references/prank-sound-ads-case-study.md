# Prank Sound: trạng thái màn, preload hữu hạn và collapse

Ví dụ từ luồng clone được người dùng kiểm tra ngày 2026-11-11. Đây là cấu hình của Prank, không phải invariant SDK hay hành vi đã xác minh 1:1 từ APK gốc. Các nguyên tắc dùng lại nằm ở [ads-orchestration.md](ads-orchestration.md), [ads-cache-ownership.md](ads-cache-ownership.md) và [implementation-and-validation.md](implementation-and-validation.md).

## Placement không đồng nghĩa route

`native_language` và `native_language_click` là hai trạng thái trên **một** màn Language. Ban đầu first-run chưa chọn; người dùng cũ mặc định locale hiện tại. Tap chỉ cập nhật draft và placement trong cùng widget có key ổn định. Continue mới commit một lần rồi vào onboarding hoặc pop về Settings một lần. Tạo Language2 rồi bỏ animation vẫn sai hợp đồng một màn.

Onboarding dùng pager/dots và handler chung cho Next/swipe, thích nghi từ Draw Music nhưng giữ ba trang và placement của Prank. Native Full nằm giữa các trang theo yêu cầu; guard ngăn thao tác lặp/bypass khi đang chờ Ads hoặc animation. Chỉ nút hoàn tất cuối ghi completion. Không sao chép năm trang, stage nhạc cụ, thứ tự first-run hoặc commercial policy của Draw Music.

## Hai loại preload riêng biệt

| Luồng Prank | Trigger/owner | Số lượng và lifetime |
| --- | --- | --- |
| Inventory Language/Onboarding | Một lần tại Splash sau services/consent; guard thuộc AppServices | 2 Language media + 3 onboarding media + 2 onboarding full; cờ hoàn tất lọc bước còn cần |
| Native nối tiếp inter in-app | Actual SDK `onAdShowedFullScreenContent`, một lần theo lease/request | Preload `native_full` nền khi inter đang hiện; không áp cho Splash/resume |

Batch không chạy lại ở entry Language/Onboarding, chọn ngôn ngữ, Next/Back hoặc resume. Guard một lần trong RAM khác với cờ hoàn tất lưu trong preferences. App restart không thể phục hồi SDK ad object từ preferences; policy của kế hoạch còn lại phải được xác định theo scope first-run/session.

Các Google test placement dùng chung native unit ID. Nhu cầu của gói vì thế là **5 media + 2 full response riêng**, không phải một response chung sau khi hợp nhất alias. Cache FIFO theo actual unit/layout; mỗi response chỉ thuộc một owner. Batch tính số đã sản xuất, không tải bù khi bị tiêu thụ. Trong Prank, caller hết hạn sau 12 giây chỉ thôi chờ; finite plan/SDK flight tiếp tục cache-only. Key lỗi dừng riêng, không retry ngầm, các key khác tiếp tục. TTL 55 phút, deadline và số lượng là lựa chọn dự án.

Hook prefetch inter không chờ dismiss và không giải phóng fullscreen lease. SDK AdActivity có thể làm Flutter paused; guard non-UI kiểm current SDK slot/generation/lease/route thay vì dùng lại pre-show foreground guard. Guard trình bày UI và app-open vẫn giữ nguyên. Khi inter đóng, code hiện có dùng cache/flight và còn fallback acquire best-effort; không diễn giải ví dụ này thành cached-only nếu chưa sửa hợp đồng đó.

## Collapse theo reference, với ngoại lệ được yêu cầu

Draw Music có expanded 220 dp và compact 70 dp. Người dùng yêu cầu Prank **bỏ dạng nhỏ**:

- Khối 220 dp neo đáy SafeArea, phủ trên nội dung/navigation; một badge Ad ở native, CTA tối và nút chevron Flutter.
- Bấm đóng ẩn toàn bộ qua Offstage nhưng giữ cùng lease/platform view; không có mini bar hay nút mở rộng.
- Đang ẩn: sau 15 giây mở lại cùng creative. Đang mở: sau 15 giây tải mẫu thay thế, giữ mẫu cũ trong lúc chờ.
- Nếu đóng/rời route trong khi refresh, response mới đến muộn không tự mở hoặc thay lease đang được giữ. Lease cũ chỉ release sau khi view cũ rời cây khi có swap hợp lệ.
- Route/background/prank/fullscreen/active state kiểm soát chu kỳ. Kích thước, 15 giây và việc tự mở lại là policy Prank; app khác cần hợp đồng riêng.

## Kiểm chứng và giới hạn

53 test mục tiêu được chạy theo phạm vi: core/mapping 27, inventory 13, widget 13. Các case quan trọng gồm route/widget Language giữ nguyên khi chọn, Apply/Back một lần, stock đủ số lượng với alias, batch một lần/không rolling refill, failure theo key, Showed khác show attempt, SDK-owned pause, collapse giữ view/lease và callback refresh stale.

SDK trace thực quan sát được `showed → native_preload_start → dismiss → native_followup`. Native collapse đã được quan sát ở trạng thái mở, ẩn toàn bộ và hiện lại; người dùng xác nhận test bản cuối. Test fake chứng minh counter/identity/timeout theo hợp đồng nhưng không thay đo số request hoặc identity SDK object trên thiết bị. Không suy ra mọi lifecycle/no-fill/server case đã được kiểm chứng.

Trong lúc kiểm tra, APK canonical bị một lượt build khác thay sau triển khai. Digest file hiện tại không trùng bản đang cài, dù trace của bản đang cài có hook preload mới. Giữ tách artifact/digest/session; không khẳng định byte parity hoặc release parity từ tên file hay BUILD SUCCESSFUL.
