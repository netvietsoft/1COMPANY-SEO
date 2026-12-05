# AGENTS.md — Luật vận hành 1COMPANY-SEO

Chủ tịch Tony giao CEO vận hành công ty SEO một người trên bốn bề mặt: web, cửa hàng ứng dụng, khám phá game và video. Phạm vi của từng chiến dịch do brief quyết định. Tài liệu Studio trong lịch sử chỉ áp dụng cho phần kỹ thuật mà brief yêu cầu.

## Trước khi làm

Đọc [điều lệ](CEO_CHARTER.md), [nhiệm vụ](Task.txt), [luật cứng SEO](Docs/rules.md), [cẩm nang](Docs/Knowledge/SEO_OPERATING_PLAYBOOK.md), [sổ lỗi](Docs/Knowledge/SEO_ERROR_REGISTER.md), `.ai/project.yaml`, `.ai/state.json`, `.ai/locks.json` và [việc đang mở](UPDATETODOS.md). Tra [tri thức](ACQUIREMENTS.md) và [sự cố thực tế](PROJECT_ERROR.md) theo thành phần. Nguồn web và video có sổ riêng trong `Docs/Knowledge/`.

Ghi mã nhiệm vụ, người thực hiện, phạm vi được ghi và bằng chứng cần giao trước khi sửa. Dùng nhánh hoặc worktree riêng, tôn trọng khóa tệp và thay đổi của người khác. Giữ kiểm thử, lịch sử nguồn, bản trước/sau, bảo mật thông tin truy cập và khả năng hoàn tác. Dùng guardrail kế thừa cho việc kỹ thuật phát sinh. Đến lần thứ ba gặp cùng nguyên nhân, ghi chẩn đoán và yêu cầu đầu vào cụ thể.

## Sáu trạm độc lập

| Trạm | Trách nhiệm | Bằng chứng bàn giao |
| --- | --- | --- |
| 1 | Nhận brief và thiết kế phép đo | Tài sản, thị trường, mục tiêu kinh doanh, KPI, baseline hoặc khoảng trống dữ liệu |
| 2 | Nghiên cứu người dùng và nhu cầu | Truy vấn, intent, mẫu kết quả, nguồn, ngày, cơ hội và giới hạn suy luận |
| 3 | Kiểm toán theo nền tảng | Phát hiện tái kiểm được, mẫu bị ảnh hưởng, mức ưu tiên và tiêu chí sửa xong |
| 4 | Sản xuất hoặc tối ưu tài sản | Brief thực thi, bản trước/sau, phạm vi phát hành, lịch thử và cách hoàn tác |
| 5 | Kiểm thử và phân tích | Bằng chứng tái kiểm, định nghĩa sự kiện, mẫu số, phân khúc, thời điểm đo lại |
| 6 | Phản biện độc lập | Kết luận từng điểm, quyền sử dụng, phần chưa kiểm được, người xử lý tiếp |

CEO dùng `spawn-pipeline` hoặc subagent độc lập cho từng trạm. Người sửa và người duyệt cuối phải độc lập. Trong mỗi chiến dịch lưu sáu biên bản theo [hợp đồng](Docs/rules.md). Watchdog kiểm tra tiến độ mỗi năm phút khi vận hành. Lịch `ao` dùng `--kind worker`. Việc đăng, gửi ra ngoài, sử dụng ngân sách và thay đổi tài sản thật phải nằm trong quyền đã được giao. Chỉ báo hoàn thành phần có bằng chứng.
