# Cache quảng cáo: identity, ownership, concurrency và cleanup

Đọc khi triển khai hoặc audit cache/pool/reuse, TTL, single-flight, invalidation/dispose và request tải xong chưa show. Bắt đầu từ chính sách placement trong [ads-orchestration.md](ads-orchestration.md); số TTL/capacity thực tế của Draw Music nằm trong [case study](draw-music-case-study.md). Những giá trị đó không phải mặc định cho app mới.

## Quy tắc đọc và tách trách nhiệm

1. Đọc symbol của service/adapter, cache primitive, acquire/release, load registry, impression và dispose trước. Sau đó đọc caller UI/route; một class tên Cache không chứa toàn bộ chính sách.
2. Ghi các kho bên dưới, key, owner, đường vào/ra và điều kiện hủy. Kiểm tra cả object đang được SDK hiển thị, không chỉ những object đang trong map.
3. Phân biệt hành vi source thực có với invariant mong muốn. Khi chỉ tổng hợp tài liệu, ghi rõ điểm bất đối xứng; không âm thầm sửa runtime rồi coi là đã kiểm chứng.
4. Chỉ dùng code mẫu khi cần làm mới hoặc thay phần tương ứng. Nó minh họa inline ownership/concurrency, không thay adapter SDK, route, consent, rewarded hay toàn bộ AdsService.

| Kho/trạng thái | Nội dung và owner | Điều không được suy ra |
| --- | --- | --- |
| Ready cache | Response chưa được chuyển cho consumer; key có thể theo platform/unit/format/layout/width | Có cache không đồng nghĩa có preload hoặc cache tự tải thêm |
| Unused pool | Response consumer trả lại nhưng vẫn đủ điều kiện reuse; service sở hữu | Pool không phải danh sách mọi ad từng show; không trộn loại/layout không tương thích |
| Active lease | Consumer/platform view đang sở hữu một response, được ghi trong registry | Một object không được đưa đồng thời vào cache/pool hoặc cấp cho view khác |
| In-flight registry | Future/SDK operation đang tải; khóa request concurrency | Caller timeout/dispose không đồng nghĩa SDK operation đã kết thúc |
| Active fullscreen | Presentation đã hand-off cho SDK và callback kết thúc riêng | Không giả định fullscreen nằm trong inline lease set hoặc clear cache sẽ đóng AdActivity |

Các ad object thường chỉ tồn tại trong RAM của service. Tách với preferences lưu lượt ghé màn, cờ onboarding hoặc quyền đã thưởng; không serialize response SDK để coi là cache qua restart.

## Identity và single-flight

Tách **cache key** và **flight group**:

- Cache key phải chứa đủ yếu tố quyết định compatibility: nền tảng, unit ID, format và biến thể layout/width nếu có. Placement có thể chỉ là tên nghiệp vụ; hai placement alias không nhất thiết cần hai object cached khác nhau.
- Flight group có thể gộp các biến thể cùng unit/format nếu hợp đồng SDK/dự án yêu cầu tải tuần tự. Khác cache key không có nghĩa được gửi đồng thời.
- Cùng exact key và generation có thể join Future đang tải. Khác layout hoặc generation chỉ chờ lượt cũ kết thúc rồi kiểm tra lại; không nhận nhầm response dành cho layout cũ.
- Invalidate generation không được xóa khóa request SDK còn chạy rồi gửi một request cạnh tranh. Chỉ gỡ registry khi operation thật hoàn tất, và chỉ gỡ nếu registry vẫn trỏ đúng operation đó.
- Hai consumer cùng chờ load thành công không được chia sẻ cùng ad object/lease. Consumer lấy trước chuyển ownership; consumer còn lại cần một response khác hoặc trả thiếu inventory theo hợp đồng, không trả cùng object lần nữa.

Không dùng số lần gọi helper acquire/preload làm số SDK requests. Cache hit, pool hit và join flight không phải request mới; contention có thể cần load tiếp sau khi response đầu đã chuyển cho consumer khác.

## Batch preload hữu hạn

Khi có yêu cầu preload theo số lượng, coi đầu vào là nhu cầu có số lần xuất hiện, không phải set placement. Hai placement alias cùng actual unit/layout có thể cần hai response riêng để dùng liên tiếp hoặc đồng thời. Join một flight giúp tránh request trùng đang chạy nhưng không tự đáp ứng toàn bộ số lượng đó; inventory cần queue/capacity tương ứng và mỗi lần take chuyển một response độc quyền.

Tách các đại lượng: mục tiêu kế hoạch, số response thành công đã được tính vào kế hoạch, ready chưa dùng, leased và operation đang tải. Capacity là giới hạn lưu, không phải mục tiêu phải luôn lấp đầy. Với batch hữu hạn không refill, consumer lấy ad không được làm giảm bộ đếm hoàn thành rồi khiến scheduler tải bù liên tục. Chốt response đã cached/in-flight trước batch được tính vào ngân sách như thế nào; không tăng mục tiêu theo mỗi waiter.

Ghi owner/lifetime và điều kiện re-arm. Đăng ký lặp phải join hoặc bị từ chối theo hợp đồng, không tự chạy lại batch đã hoàn tất. Deadline của caller có thể kết thúc quyền chờ trong khi kế hoạch hữu hạn tiếp tục cache-only; vẫn giữ khóa SDK đến terminal callback. Không dùng waiter timeout làm SDK failure để khởi động request mới.

Chốt terminal status và retry budget theo key. Với batch best-effort, lỗi key hiện tại kết thúc phần đó theo policy và để các key độc lập tiếp tục; không fail-fast toàn gói ngoài ý muốn. Generation/consent/dispose vẫn phải loại kết quả stale và dừng phần chưa được phép. Ad object chỉ trong RAM; guard một lần theo service và cờ first-run được persist là hai hợp đồng khác nhau.

## TTL, capacity và FIFO

- Ghi rõ TTL tính từ lúc nào: SDK load thành công, lần put, lần acquire hay lần reuse. Nếu tuổi phải theo response ban đầu thì giữ nguyên timestamp; không vô tình trẻ hóa ad mỗi khi trả pool/requeue.
- TTL, deadline tải/acquire, cooldown show, refresh UI và khoảng chặn sau external flow là các đồng hồ độc lập. Ghi đơn vị, clock, owner, lifetime và lúc reset của từng loại.
- Định nghĩa biên thời gian: đúng TTL đã hết hạn hay vẫn hợp lệ; clock lùi tạo tuổi âm xử lý thế nào. Dùng clock inject trong kiểm tra để không phải ngủ thật.
- Capacity **mỗi key**, **toàn pool của một format**, **tổng mọi key** và **số lease đang active** là các giới hạn khác nhau. Cap mỗi key không giới hạn tổng RAM nếu số key không bị chặn. Một capacity lớn hơn 1 không có nghĩa phải tự tải cho đầy.
- FIFO bỏ phần tử cũ ở đầu; đó không phải LRU. `contains`/`count` không tự làm mới tuổi hay độ ưu tiên nếu source không triển khai điều đó.
- Lazy expiry chỉ dọn khi kho được truy cập. Xác định prune một key hay toàn bộ kho, chỉ đầu queue hay mọi phần tử; không khẳng định có timer quét nếu không có.
- Chặn cùng object identity được store hai lần. Dedupe trong một cache instance không thay thế contract ownership giữa cache, pool, active view và fullscreen.

## Chuyển ownership và impression

```text
SDK response → ready cache → take (xóa khỏi cache) → active lease
  → release chưa impression, còn hợp lệ → unused pool → acquire tương thích
  → release đã impression / invalid / hết TTL → dispose
```

`take` là chuyển quyền sở hữu, không phải đọc tham chiếu để nhiều view dùng chung. Trước khi reuse, subtree/platform view cũ phải ngừng sử dụng response. Sau release, lease cũ không còn được thao tác như một owner hợp lệ.

Impression, không phải chỉ mounted/load success, quyết định “đã dùng” khi policy chỉ reuse unseen ads. Kiểm tra impression đến trước lúc wrapper được tạo, khi đang leased, sau release vào pool và khi đã bị invalidate. Nếu callback đến muộn và làm slot trong pool thành used thì loại/dispose slot đó, không cấp lại.

Release và dispose cần idempotent. Gỡ listener/registry và đánh dấu trạng thái trước thao tác SDK có thể callback hoặc lỗi. Xác định adapter dispose đồng bộ hay trả Future, ai chịu trách nhiệm ghi nhận lỗi; đừng tạo Future lỗi bị bỏ quên hoặc dispose cùng SDK object nhiều lần.

## Generation, invalidation và chờ tải

Chốt bảng event riêng cho dự án, ít nhất gồm đổi config, Premium bật/tắt, consent đổi, privacy form, service initialization và service disposal. Với mỗi event ghi:

| Câu hỏi | Điều cần xác định |
| --- | --- |
| Generation nào thay đổi? | Service generation, cache-local generation hoặc cả hai; callback so với nguồn authoritative nào |
| Kho nào được clear? | Ready cache, pool, inline leases; có recreate cache instance không |
| Flight có bị cancel thật không? | SDK có API cancel hay chỉ caller dừng chờ; giữ lock tới terminal callback nếu SDK chưa dừng |
| Waiter kết thúc khi nào? | Invalidate có complete waiter không, hay đợi SDK callback rồi reject stale result |
| Fullscreen đang show ra sao? | ActiveShow completer, slot SDK và inline leases có cùng owner hay khác nhau |
| Trạng thái ngoài cache? | Cooldown timestamp, session flags, timer refresh và entitlement có reset không |

Callback success chỉ cache response khi generation và policy còn đúng; response stale phải được giải phóng. `initialize` không mặc nhiên có cùng semantics với `updateConfig` hoặc `setConsentAllowed`. Đổi config tương đương cũng có thể đang flush inventory nếu source luôn invalidate; ghi đúng hành vi trước khi đề xuất tối ưu.

Caller timeout chỉ hết quyền chờ của caller. Nếu SDK chưa kết thúc, giữ registry; callback muộn có thể vào cache nếu còn hợp lệ nhưng không tự show cho màn đã rời đi. Với acquire có vòng retry do contention, dùng một tổng deadline còn lại, không reset deadline sau mỗi vòng; phân biệt retry contention với retry SDK no-fill.

Cache/pool có thể trả kết quả ngay cả khi deadline bằng 0; cache miss với deadline 0 không được vô tình bắt đầu request mới nếu contract là cached-only. Với no-timeout, không giấu deadline trong tầng cache/helper; giữ single-flight và quy định disposal của owner khi SDK không trả callback.

## Fullscreen load-and-show vẫn có cache nội bộ

Một service có thể nhận SDK response vào cache tạm rồi `take` ngay để hand-off; đó là staging, không phải tự preload để dành cho lần show sau. Rà entry point nào discard completed cache để buộc fresh load và entry point nào được reuse theo policy.

Phân biệt ba loại trả về:

1. Gate trước SDK show không qua: chưa có presentation; source có thể requeue slot hoặc dispose theo policy.
2. SDK đã được gọi show nhưng failed-to-show/dismiss: response đã được tiêu thụ theo contract; không tự cache lại chỉ vì chưa thấy impression.
3. Service invalidate/dispose khi presentation còn active: xác định completer nào được kết thúc và slot nào còn đợi callback SDK; không gọi “clear toàn bộ” nếu thực tế chưa thu hồi active presentation.

Timestamp và TTL của cache staging cũng cần đọc đúng, kể cả policy fresh-load sẽ bỏ entry đó ở lần gọi sau. Không xóa cấu trúc cache/lease chỉ vì user bỏ preload; cũng không dùng staging làm lý do âm thầm phục hồi warmup/refill.

## Kiểm tra và code mẫu

Code mẫu: [owned_inline_cache.dart](../assets/ads-cache/owned_inline_cache.dart); kiểm tra chạy trực tiếp: [check_owned_inline_cache.dart](../scripts/check_owned_inline_cache.dart). Chỉ dùng Dart core và fake resource, không phụ thuộc Flutter/Google SDK. TTL/capacity/clock/policy được truyền vào; mẫu minh họa inline cache/pool/flight/lease, không cung cấp màn loading, rewarded hoặc fullscreen show.

Mẫu dùng một invariant tuổi hợp lệ thống nhất cho ready cache/pool. Đây là lựa chọn minh họa có chủ đích; source Draw Music hiện có một số bất đối xứng được ghi trong case study, nên không gọi mẫu là bản sao drop-in. Khi dùng cho app khác, giữ các số và quyết định sản phẩm theo hợp đồng của app đó.

Mẫu không cung cấp scheduler batch theo số lượng hoặc guard first-run. Không giả định gọi `warm` nhiều lần sẽ tạo đủ nhiều response khi các lần gọi đang join cùng flight; phần batch cần tích hợp riêng theo hợp đồng ở trên.

API cần đọc khi áp dụng mẫu:

| API | Hợp đồng |
| --- | --- |
| `OwnedInlineCache<T>(...)` | Truyền TTL, capacity, clock, eligibility, loader và disposer; không có SDK adapter mặc định |
| `offer(key, value, loadedAt: ...)` | Chuyển object đang do caller sở hữu vào cache, giữ giờ load gốc; policy từ chối thì dispose |
| `warm(key)` | Tải theo lệnh gọi rõ ràng; không tự refill hoặc tạo timer preload |
| `acquire(key, deadline: ...)` | Trả lease độc quyền; deadline null là không giới hạn, zero là cached-only; timeout không cancel flight |
| `markImpression(lease)` | Latch impression; callback muộn sau release vẫn loại entry đang trong pool hoặc đánh dấu entry đang được lease lại |
| `release(lease)` | Idempotent; chỉ entry chưa impression và còn hợp lệ được vào pool |
| `invalidate()` / `dispose()` | Thu hồi ready/pool/lease, tăng generation; giữ flight đến khi loader thực sự kết thúc |

Loader/offer phải giao object mới mà cache chưa sở hữu. Registry identity chặn cùng object có hai owner: duplicate offer ném StateError mà không dispose owner cũ; loader vi phạm làm Future của flight báo lỗi và vẫn giữ owner cũ. Adapter phải xử lý lỗi này như lỗi tích hợp. Khi consent/Premium/config đổi, caller phải gọi invalidate; `canUse` chỉ kiểm quyền tại thao tác, không đăng ký listener thay caller.

Mẫu chạy trong một isolate, dùng disposer đồng bộ và bắt lỗi disposer để tiếp tục thu hồi các entry khác; tích hợp SDK dispose trả Future cần adapter theo dõi Future/lỗi riêng. Mẫu prune toàn queue, áp dụng cùng TTL cho ready/pool và cho phép pool capacity bằng 0. Source Draw Music hiện prune ready theo head, pool có quy tắc tuổi khác và clamp pool tối thiểu 1; không thay các khác biệt đó âm thầm khi clone.

Chạy bằng Dart SDK dự án đang cấu hình:

```text
dart <skill-dir>/scripts/check_owned_inline_cache.dart
```

Ưu tiên kiểm tra các hành vi có ý nghĩa: key alias/variant, FIFO/capacity và TTL boundary, pool hit/release/impression, duplicate release/dispose, hai consumer lấy hai object, serialization khác variant, generation đổi khi SDK pending và caller timeout không nhả flight lock. Không dùng test chỉ so tên helper hay số dòng code. Mẫu qua kiểm tra không chứng minh callback SDK/device thật.

Nếu có batch hữu hạn, thêm kiểm tra alias vẫn tạo đủ response độc lập, consume trong lúc fill không gây rolling refill, đăng ký lại không tăng ngân sách, một key lỗi không chặn key khác và caller hết hạn không nhả flight. Không chạy lại các kiểm tra không liên quan chỉ vì bổ sung tài liệu.

Khi audit traffic, bổ sung cache hit/pool hit/miss, flight join, lease transfer/release, expiry/eviction/invalidation/dispose reason và request ID nếu cần. Ghi rõ các event đó đã có trong app hay chỉ là instrumentation đề xuất; cache hit và lease mới không tự chứng minh impression mới.
