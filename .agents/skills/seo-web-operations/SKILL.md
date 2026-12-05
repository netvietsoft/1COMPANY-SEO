---
name: seo-web-operations
description: Lập bản đồ truy vấn web, chuyển phát hiện audit thành đề xuất sửa và kiểm nguồn cho bản nháp SEO của 1COMPANY-SEO.
---

# Nghiên cứu và biên tập SEO web

Trạm 2 nhận truy vấn, locale, nguồn và các giả thuyết về intent. Dùng `src.seo.content.map_queries` để lập bản đồ. Với truy vấn còn mơ hồ, lưu các giả thuyết và chọn mẫu kết quả cần đối chiếu. Volume có số cần nguồn, thị trường và kỳ đo. Kết quả `null` biểu thị chưa có số liệu.

Trạm 4 đọc bản bàn giao S3. `draft_changes` trả URL, quan sát trước khi sửa, hướng xử lý và dòng trong sổ lỗi khi khớp. Với canonical hoặc URL bị chặn, xác nhận mục đích của trang trước khi đề nghị đổi cấu hình. Dùng `load_rule_registry` để tìm tiêu chí kiểm nghiệm gốc theo mã lỗi. [Sổ lỗi](../../../Docs/Knowledge/SEO_ERROR_REGISTER.md)

Đối với bài viết, lập danh sách từng khẳng định và vị trí trong bằng chứng. Người biên tập xác minh nội dung rồi đưa câu được chứng thực vào `verified_statements` của nguồn thuộc đúng tenant và tài sản. `review_content` nhận bản nháp, danh mục nguồn và phân loại ngành của tài sản. Nguồn, phân loại và phiếu duyệt do người phụ trách cung cấp độc lập với người viết. Tài sản y tế cần bác sĩ duyệt đúng digest của bản nháp. Thay đổi nội dung sau duyệt tạo digest mới.

Trạm 5 kiểm lại mẫu nguồn và khả năng áp dụng theo ngành. Giao bản nháp, các vấn đề mở và hồ sơ quyền cho người chịu trách nhiệm phát hành. [Luật SEO](../../../Docs/rules.md)
