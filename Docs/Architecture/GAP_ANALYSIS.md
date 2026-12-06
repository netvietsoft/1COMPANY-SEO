# Điểm xuất phát của SEO Engine V2

Khảo sát ngày 05/12/2026 trên Windows. Git HEAD trùng snapshot `104de011cc48f889018c6ad44b6fab89581f1bfb`, 316 tệp được theo dõi trước lần nâng cấp. Tài liệu điều phối nội dung Mắt Ánh Sáng trong working tree được giữ riêng. Phạm vi lần đầu là ví dụ web chạy từ đầu đến cuối theo mục 20. [Đặc tả gốc](../../1COMPANY_SEO_V2_AUTONOMOUS_PRODUCTION_REVENUE_ENGINE%20%281%29.txt)

| Vấn đề | Bằng chứng trước khi nâng cấp | Phép kiểm cần có |
| --- | --- | --- |
| 01 · Bàn giao | `spawn-pipeline --execute` chỉ gọi `ao` cho S1 | Chạy sáu bước, khởi động lại và kiểm số lần thực thi |
| 02 · Watchdog | Cấu hình 127.0.0.1:4790, chu kỳ 300 giây. Lúc bắt đầu khảo sát không có listener | Đọc health, thử lease hết hạn và phân biệt lịch đã cài với cấu hình |
| 03 · Kiểm bằng chứng | `auditSeoReports` đọc trường, tệp khác rỗng và tên người làm | Đối chiếu tenant, session, nội dung và digest từng lần bàn giao |
| 04 · Công cụ SEO | Audit trước đây lưu kết quả HTTP trong CSV | Crawler có giới hạn và ví dụ có lỗi đã biết |
| 05 · Dữ liệu kinh doanh | Chiến dịch bệnh viện có 7 URL công khai trong CSV. Thiếu GSC, GA4 và số lịch xác nhận | Kiểm quyền, kỳ, định nghĩa và mẫu số trước khi kết luận |
| 06–07 · Tri thức và định tuyến | 407 URL nguồn gồm 339 URL ở luồng web và 68 URL chuyển sang video. 452 là số lượt trích dẫn. Có 141 mã lỗi và sáu router SEO | Chọn skill theo brief, đối chiếu mã lỗi với test, giữ profile Studio cho lệnh cũ |
| 08 · Dữ liệu riêng | Kho Git công khai, có quy tắc bỏ qua secrets. Tệp SQLite và xuất dữ liệu khách cần kho riêng | Duyệt phạm vi, hash, dữ liệu đưa lên Git, tách khách |
| 09–10 · Kỳ đo và năng lực thương mại | Chưa có cohort hay kỳ đo chứng minh tăng lịch hẹn, doanh thu hoặc sức tải nhiều khách | Nghiệm thu riêng baseline, biến can thiệp, chi phí, kết quả và tải thật |

Toolchain đã kiểm gồm Node 20.20.2, Python 3.13.17, SQLite 3.50.4 và ao 0.15.3. Đường dẫn executable `ao` chỉ xác nhận khả năng gọi CLI. Bản đầu sử dụng thư viện chuẩn có sẵn. Quyền tài khoản, hạn mức mô hình và API của bệnh viện cần xác nhận riêng. [Kiểm kê nguồn](../Knowledge/SEO_WEB_SOURCES.md) · [Audit trước nâng cấp](../../PROJECTS/matanhsang/AUDIT-CONG-KHAI.md)
