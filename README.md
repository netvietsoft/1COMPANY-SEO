# 1COMPANY-SEO

Công ty SEO một người của Chủ tịch Tony. CEO điều phối các agent nghiên cứu và cải thiện khả năng người dùng tìm thấy website, ứng dụng, game và video. Mỗi nhiệm vụ phải trả lời được ba câu hỏi: tài sản nào cần thay đổi, bằng chứng nào dẫn đến quyết định đó và khi nào biết thay đổi có ích.

## Điểm bắt đầu

| Việc cần làm | Tài liệu |
| --- | --- |
| Chạy chiến dịch web có giám sát trên dữ liệu được cấp quyền | [Hướng dẫn từ nhập dữ liệu đến kiểm bản nháp](Docs/Workflows/SEO/CAMPAIGN.md) · [Pilot đã thực hiện ngày 06/12](PROJECTS/matanhsang/2026-12-06-pilot.md) |
| Chạy SEO Engine V2 trên một máy | [Hướng dẫn chạy và giới hạn](#chạy-seo-engine-v2) · [Kế hoạch V2](Docs/Architecture/MASTER_PLAN_V2.md) |
| Chuẩn bị dữ liệu cho Mắt Ánh Sáng | [Pilot và chủ sở hữu từng đầu vào](PROJECTS/matanhsang/V2-PILOT.md) · [Mẫu CSV lịch khám](Docs/Contracts/organic-appointments-weekly-v1.csv) |
| Nhận việc, phân vai và bàn giao | [Luật agent](AGENTS.md) · [Hợp đồng bằng chứng](Docs/rules.md) |
| Chọn cách làm theo nền tảng | [Cẩm nang vận hành SEO](Docs/Knowledge/SEO_OPERATING_PLAYBOOK.md) |
| Tìm lỗi, phép thử và điều kiện đạt | [Sổ lỗi SEO](Docs/Knowledge/SEO_ERROR_REGISTER.md) |
| Kiểm tra nguồn web và video đã học | [Nguồn web](Docs/Knowledge/SEO_WEB_SOURCES.md) · [Bài học theo video](Docs/Knowledge/SEO_VIDEO_LESSONS.md) |
| Tìm nguyên bản và danh mục kênh | [Task Learning](Task%20Learning/) |

Đợt nhập 05/12/2026 đã đối chiếu 8 tệp đầu vào và 141 mã lỗi, lập sổ cho 407 URL, chưng cất 20 tập có phụ đề. Phạm vi đã đọc và các nguồn còn chờ được ghi tại [bảng nguồn web](Docs/Knowledge/seo-web-sources.csv), [bài học video](Docs/Knowledge/SEO_VIDEO_LESSONS.md) và [danh sách tệp media](Docs/Knowledge/seo-media/media-files.csv).

## Khởi tạo chiến dịch

Từ thư mục gốc, chạy `node scripts/1company-orchestrate.mjs init-project "PROJECTS/<slug>" "<id>"`. Xem kế hoạch bằng `node scripts/1company-orchestrate.mjs spawn-pipeline "<id>" "<brief>"`. Cờ `--execute` giao trạm đầu cho dự án đã đăng ký với `ao`. CEO điều phối các bàn giao tiếp theo. Khi đủ biên bản, chạy `node scripts/1company-orchestrate.mjs audit-gates "PROJECTS/<slug>"`. Lệnh này kiểm cấu trúc, mã nhiệm vụ, sự tách biệt người thực hiện và tệp bằng chứng. Agent phản biện chịu trách nhiệm kiểm nội dung từng bằng chứng.

Script điều phối dùng hồ sơ SEO mặc định. Cấu hình Watchdog của repo dành riêng cổng localhost 4790 và chu kỳ 5 phút. Lịch tự khởi động trên Windows dùng tên riêng `1CompanySeoWatchdogDaemon` khi người vận hành cài đặt.

Workspace kế thừa worktree, khóa, bộ nhớ lỗi, watchdog và quy trình phản biện từ Studio. Các hồ sơ phim, Android và game cũ được giữ để tham khảo khi nhiệm vụ SEO liên quan đến đúng loại tài sản.

## Chạy SEO Engine V2

Từ gốc repo, với Node và Python 3.13 trên PATH, chạy các lệnh dưới đây. `fixture` dùng website và số liệu tổng hợp giả lập trong Git. Sáu trạm chạy lần lượt trong các tiến trình riêng và ghi kết quả vào `.tmp/seo-v2`. Chạy lại lệnh để tiếp tục một lượt bị ngắt. Chọn `--store <thư-mục-mới>` khi thay đổi đầu vào.

```powershell
node scripts/1company-orchestrate.mjs seo-v2 fixture
python scripts/seo-v2.py status
python scripts/seo-v2.py verify
python scripts/seo-v2.py snapshot --to .tmp/seo-v2-backup
python scripts/seo-v2.py verify --store .tmp/seo-v2-backup/store
python -m unittest discover -s tests/seo_v2
```

`step` nhận một trạm sẵn sàng. `status` đọc tiến độ. `verify` mở lại sáu báo cáo, tái tạo nội dung từ đầu vào, đối chiếu SHA-256, sổ từ chối xuất bản và lịch đo. `snapshot` cần một đích mới. S2 ghi nhận ý định tìm kiếm còn mơ hồ, S3 kiểm website mẫu, S4 lập đề xuất sửa gắn với phát hiện và S5 tính số đo từ CSV. Tệp JSON từng trạm nằm trong `artifacts/demo/web-pilot/<sha256>.json` thuộc kho đã chọn. `FIXTURE_VERIFIED` xác nhận kết quả chạy mẫu. Việc dùng danh tính agent thật và quyền production nằm ở đợt kế.

Watchdog V2 có chế độ chỉ kiểm hàng đợi. Trong cửa sổ PowerShell foreground, đặt `$env:SEO_V2_STORE=(Resolve-Path .tmp/seo-v2).Path` và `$env:SEO_WATCHDOG_STATE_DIR=(Join-Path $PWD '.tmp/seo-watchdog')`, rồi chạy `node infra/studio-daemon/watchdog-daemon.mjs --queue-only`. Đọc `http://127.0.0.1:4790/api/v1/health` để xem kết quả tick. Chu kỳ mặc định là 300 giây. Ctrl+C dừng tiến trình. Lần nghiệm thu đã thử health và khởi động lại. Chạy nền thường trực vẫn chờ cơ chế khởi chạy được phép trên máy.

### Nhập dữ liệu được cấp quyền

Với website bán hàng, `import-csv --help` mô tả tham số cho bản xuất tổng hợp ngày UTC. Dùng cấu trúc cột trong [mẫu số liệu](tests/fixtures/seo-v2/metrics.csv), điền `source_kind=authorized-export` cho dữ liệu thật và giữ tệp ở kho nội bộ ngoài Git. Định nghĩa conversion của hợp đồng này là đơn hàng đã thanh toán.

Với Mắt Ánh Sáng, lễ tân có thể điền [CSV lịch khám theo tuần](Docs/Contracts/organic-appointments-weekly-v1.csv). Mỗi dòng ứng với tuần **xác nhận** và một dịch vụ. `confirmed` đếm lịch riêng biệt từ organic theo quy ước gán nguồn đã thống nhất. `attended` đếm số lịch trong chính nhóm đó đã đến khám tính đến `as_of`. Dùng cùng ngày chốt cho toàn bộ tệp, tuần bắt đầu thứ Hai, múi giờ `Asia/Ho_Chi_Minh`. Ghi `UNKNOWN` khi thiếu số. Mẫu không yêu cầu tên, số điện thoại hay thông tin bệnh án.

Ví dụ lệnh dưới đây minh họa một kỳ nhập bốn tuần. Điền mã dịch vụ, tenant, campaign, asset và source đã thống nhất với chủ dữ liệu. Các cột hằng là `definition=organic-appointments-weekly-v1`, `source_kind=authorized-export`, `channel=organic-search`.

```powershell
python scripts/seo-v2.py import-appointments "D:/private/lich-kham.csv" --tenant matanhsang --campaign mas-web --asset matanhsang.com --source crm-aggregate --service khuc-xa --start 2026-11-02 --end 2026-11-23 --as-of 2026-11-30
```

Đã kiểm 59 phép thử V2 trên Windows, gồm khôi phục, tranh chấp job và ngân sách, bằng chứng bị sửa, phân tách dữ liệu, nhập CSV và lease của watchdog. Phạm vi pilot thực tế và phần chưa có dữ liệu được ghi riêng. [QA tích hợp](AGENT-BAO-CAO/SEO2-V2-QA.md) · [Nghiệm thu độc lập](AGENT-BAO-CAO/SEO2-V2-RELEASE.md) · [Pilot Mắt Ánh Sáng](PROJECTS/matanhsang/V2-PILOT.md)
