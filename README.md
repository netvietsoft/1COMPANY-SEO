# 1COMPANY-SEO

Công ty SEO một người của Chủ tịch Tony. CEO điều phối các agent nghiên cứu và cải thiện khả năng người dùng tìm thấy website, ứng dụng, game và video. Mỗi nhiệm vụ phải trả lời được ba câu hỏi: tài sản nào cần thay đổi, bằng chứng nào dẫn đến quyết định đó và khi nào biết thay đổi có ích.

## Điểm bắt đầu

| Việc cần làm | Tài liệu |
| --- | --- |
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
