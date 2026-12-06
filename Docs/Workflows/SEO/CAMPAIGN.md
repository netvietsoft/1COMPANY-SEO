# Vận hành chiến dịch web có giám sát

Lệnh `campaign-*` nhận tenant, chiến dịch và kho dữ liệu riêng. Sáu trạm dùng sáu tiến trình công cụ Python cục bộ, ghi session, lần thử, thời gian, phiên bản dữ liệu và hash báo cáo. Đường `fixture` vẫn phục vụ kiểm hồi quy. CLI `spawn-pipeline` kế thừa dùng cho việc điều phối qua ao. [Lượt pilot thực tế](../../../PROJECTS/matanhsang/2026-12-06-pilot.md)

## Chạy ví dụ từ checkout sạch

Ví dụ dưới dùng số liệu **tổng hợp giả lập** và một bản nháp dịch vụ mẫu. Từ gốc repo, trên Windows với Python 3.13, Node 20 và Git, chạy trong PowerShell. Tham số `--store` trỏ đến ổ cục bộ thuộc người vận hành. Lưu dữ liệu khách hàng ngoài Git với quyền truy cập của hệ điều hành phù hợp.

```powershell
$store = Join-Path $env:LOCALAPPDATA '1CompanySEO/example-06'
$scope = @('--store', $store, '--tenant', 'sample-store', '--campaign', 'december')
python scripts/seo-v2.py dataset-register @scope --dataset organic --asset sample.invalid --kind metrics --source sample-aggregate --source-kind fixture --start 2026-12-01 --end 2026-12-01 --file examples/seo-campaign/organic.csv
python scripts/seo-v2.py campaign-init @scope --manifest examples/seo-campaign/brief.json
python scripts/seo-v2.py campaign-run @scope
python scripts/seo-v2.py campaign-verify @scope
python scripts/seo-v2.py campaign-tick @scope
```

Lượt nhập đầu trả version 1. Nhập lại cùng dữ liệu trả cùng version. Khi nguồn cập nhật, lưu version mới và giữ bản gốc để tái kiểm. Manifest cố định version dùng cho baseline. `campaign-step` xử lý trạm kế tiếp để tiếp tục sau gián đoạn. `campaign-status` hiển thị queue. `campaign-verify` kiểm lại dữ liệu, biên nhận và đầu ra sáu trạm. Trong ví dụ, S3 sẽ ghi thiếu capture và S6 chỉ kiểm bản nháp cùng nguồn do người vận hành cung cấp.

Với xuất dữ liệu được ủy quyền, dùng `--source-kind authorized-export` và khớp tên nguồn, kỳ, tenant, campaign, asset ngay trong CSV. Nhập số liệu theo dõi thành version tiếp theo cùng định nghĩa rồi chạy `campaign-tick @scope --measurement-version N` với N là số version thực tế. Khi đến hạn mà chưa có dữ liệu so sánh, consumer ghi lý do chờ. `MEASURED` là đã đọc kỳ quan sát. Việc quy tác động cho hoạt động SEO cần phân tích riêng.

## Bản nháp và quyền thực thi

Người vận hành ghim phân loại tài sản, danh mục nguồn, người duyệt lâm sàng, bản nháp và phiếu duyệt trong manifest. Người viết giao đủ tiêu đề, nội dung, CTA, bảng và chú thích. S6 kiểm các trường sẽ hiển thị và dấu vết của đúng phiên bản. Bản y tế còn thiếu bác sĩ duyệt sẽ trả `REVIEW_REQUIRED`. Các danh tính/phiếu do người có quyền trên máy xác minh trước khi nạp. Lượt này chưa tích hợp hệ danh tính bệnh viện hoặc dịch vụ model trả phí.

`release-plan @scope` trả hash payload, asset version và scope của bản nháp đủ điều kiện biên tập. Với thử nghiệm xuất bản cục bộ, người vận hành chuẩn bị sổ `release-policy.sqlite3` qua `PolicyLedger.set_budget` và `approve` và ghi phiên bản đích vào `release-target.json` trong thư mục chiến dịch. `release-simulate` kiểm lại QA, exact bytes, phiên bản đích, hạn duyệt và khả năng chi ngay trước khi mô phỏng. Dùng `--help` để xem tham số. Nếu kết quả chưa rõ, người vận hành mở receipt provider đã xác minh rồi dùng `PolicyLedger.reconcile` với cùng request. Chi vượt số giữ chỗ được ghi vào ledger và chặn lần chi sau. [Ví dụ đầy đủ có kiểm thử](../../../tests/seo_v2/test_upgrade_contracts.py)

## Lịch khám

Bản v1 tính tỷ lệ đến khám trên số lịch xác nhận, nhóm theo tuần xác nhận. Bản v2 nhóm các **yêu cầu duy nhất theo tuần tiếp nhận**. Lễ tân thống nhất quy tắc gán nguồn, loại trùng và số ngày theo dõi rồi mới xuất. `confirmed` và `attended` đếm số yêu cầu trong cùng nhóm đã đi đến từng bước trước ngày chốt. `canceled`, `rescheduled`, `pending` cần cùng quy ước của bệnh viện. Một yêu cầu có thể từng đổi lịch và sau đó đến khám. Giữ các cột riêng. [Mẫu v2](../../Contracts/organic-appointment-requests-weekly-v2.csv)

Importer nhận diện phiên bản từ header và kiểm trường `definition`. Với v2, điền `organic-appointment-requests-weekly-v2`. Hai tỷ lệ lần lượt là confirmed/requests và attended/confirmed. Tuổi cohort tính theo số ngày từ Chủ nhật cuối tuần đến ngày chốt. Khi còn tuần chưa đủ `followup_days`, kỳ có nhãn `IMMATURE` ở cohort tương ứng và hai tỷ lệ tổng ở trạng thái chưa xác định. Giữ `UNKNOWN` cho số liệu thiếu.

## Giám sát, phục hồi và hoàn tác

Đặt đồng thời `SEO_V2_STORE`, `SEO_V2_TENANT`, `SEO_V2_CAMPAIGN` cho watchdog ở chế độ `--queue-only`. `/live` xác nhận tiến trình đang trả lời. `/ready` trả 503 khi không xử lý được queue, khi tick quá cũ hoặc đang chờ campaign được tạo. Khi job bị chặn, ghi biện pháp và bằng chứng của người có quyền để tiếp tục đúng trạm. [Quy trình giải quyết job](RESOLVE_JOB.md)

Lệnh `snapshot` hiện đóng gói **fixture** gồm hai DB, sáu báo cáo, toàn bộ đầu vào kiểm thử, rule registry, config và manifest có commit cùng digest mã engine. Chọn nguồn ở trạng thái `COMMITTED` cho bàn giao. Giữ nguyên thư mục `store` trong archive, checkout đúng commit trên máy phục hồi và chạy `python scripts/seo-v2.py verify --store <store>`. Kho cũ chưa có manifest cần phiên bản CLI đã tạo bản sao. Sao lưu campaign thực bằng cách dừng các worker và giữ nguyên toàn bộ kho riêng trước khi nâng schema. Muốn quay lại mã cũ, mở bản sao dữ liệu trước migration bằng đúng checkout trước đó. Kho snapshot và nội dung thô được quản lý riêng với Git.
