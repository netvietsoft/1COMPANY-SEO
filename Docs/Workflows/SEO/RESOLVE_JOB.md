# Khôi phục job SEO sau khi kiểm tra nguyên nhân

`resolve-job` áp dụng cho queue SQLite trên máy vận hành. Tạo hồ sơ sau khi người chịu trách nhiệm đã kiểm chứng nguyên nhân hoặc kết quả ở nguồn. Mọi thao tác ghi của lệnh chỉ diễn ra trong queue cục bộ. Quyền cấp thêm ngân sách và quyền gọi nhà cung cấp phải xét riêng.

| Trạng thái hiện tại | Kết luận kèm bằng chứng | Kết quả |
| --- | --- | --- |
| BLOCKED | FIX_CONFIRMED · đã sửa nguyên nhân được ghi ở lần thử này | READY nếu còn lượt thử |
| RECONCILE | NOT_EXECUTED · nguồn đối soát xác nhận thao tác chưa xảy ra | READY nếu còn lượt thử |
| RECONCILE | EXECUTED · xác nhận thành công, có phiên và đầu ra cùng digest | SUCCEEDED sau khi kiểm mở lại đầu ra. Trạm kế được mở |

Queue giữ số attempt, trần ba lần và nhật ký trước đó. Khi cạn trần, chủ nhiệm phải xem lại campaign. Cùng hồ sơ chạy hai lần cho cùng kết quả quyết định. Hồ sơ trỏ một attempt cũ bị từ chối nếu chưa được áp dụng.

## Quyền của người giải quyết

Chủ máy thiết lập thư mục `<store>/operator-resolutions/` bằng quyền hệ điều hành. Riêng người phụ trách cấp quyền được sửa `operators.json`; người đối soát được đặt hồ sơ trong thư mục riêng này. Worker thông thường chỉ được đọc phần cần thiết. Cần tách tài khoản hệ điều hành khi các bên không hoàn toàn tin cậy nhau. Người có quyền sửa trực tiếp DB vẫn nằm bên trong ranh giới tin cậy của triển khai một máy.

Tệp `operators.json` chứa các phần tử `{"actor":"…","tenant":"…","campaign":"…"}` trong mảng `grants`. CLI lấy actor từ phiên Windows hiện tại hoặc UID hiệu lực trên POSIX. Lấy giá trị để cấp grant bằng `python -c "from src.seo.resolve import operator_identity; print(operator_identity())"`. Chỉ cấp cho đúng tenant và campaign đã phê duyệt.

## Hồ sơ và cách áp dụng

Đọc station, attempt và `brief_sha256` từ queue đã xác minh. Tạo hai JSON UTF-8 trong kho riêng, tính SHA-256 trên byte thực tế sau khi lưu.

1. Trong `operator-resolutions/evidence/<sha256>.json`, ghi `tenant`, `campaign`, `station` và `attempt` dạng số nguyên cho hai trường cuối, `input_version` bằng digest brief, `outcome` theo bảng, `reference` trỏ tới bằng chứng đã được người vận hành mở và đối soát. Với EXECUTED, ghi thêm `session_id` và `artifact_sha256` đúng đầu ra của trạm. Lưu tài liệu gốc tại vị trí riêng đủ quyền truy xuất.
2. Trong `operator-resolutions/<sha256>.json`, ghi lại các trường phạm vi, lần thử, input và outcome ở bước 1, cùng `actor`, `evidence_sha256`, `reason` ngắn gọn, `retry_policy="remaining_attempts"` và `additional_external_budget=0`. Với EXECUTED, ghi cùng `session_id` và `artifact_sha256`. Không cần đưa hồ sơ cá nhân hoặc khóa vào lý do.
3. Chạy `python scripts/seo-v2.py resolve-job --store <private-store> --tenant <tenant> --campaign <campaign> --record <sha256-hồ-sơ>`. Lưu digest hồ sơ cùng kết quả, rồi đọc trạng thái hoặc chạy tiếp worker đã được giao quyền.

Ví dụ AUTH đã được chủ tài sản khôi phục quyền đọc. Bằng chứng ghi FIX_CONFIRMED đối với đúng lần bị chặn và tham chiếu đến biên bản thử quyền thực tế. Nếu chưa thể xác định trạng thái thao tác bên nhà cung cấp thì giữ job ở RECONCILE.

## Giám sát sau khi khôi phục

Để tick chiến dịch cụ thể, cung cấp đủ `SEO_V2_STORE`, `SEO_V2_TENANT` và `SEO_V2_CAMPAIGN` cho watchdog. Chỉ cấu hình một trong hai ID khiến monitor báo INVALID_SCOPE. Bỏ cả hai ID giữ chế độ fixture cho cấu hình cũ.

* `GET /api/v1/live` xác nhận tiến trình trả lời được.
* `GET /api/v1/ready` trả 503 nếu campaign cấu hình còn thiếu, kiểm DB lỗi, tick hết hạn, output sai hoặc tick thành công gần nhất quá hai chu kỳ cộng 30 giây. Một tick thành công làm endpoint trở lại 200.
* `GET /api/v1/health` có `live`, `ready` và `reason`. Trước khi tạo store, `WAITING_FOR_CAMPAIGN` là trạng thái chờ thông thường, health 200 và ready 503. BLOCKED/RECONCILE trong một queue đọc được là kết quả nghiệp vụ để người vận hành xử lý; dùng trạng thái từng job để quyết định lượt thực thi.
