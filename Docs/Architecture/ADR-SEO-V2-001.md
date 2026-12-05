# ADR SEO-V2-001 · Trạng thái chiến dịch trên một máy

Áp dụng cho lượt thử web ngoại tuyến. CLI Node hiện hữu và sáu router tiếp tục phục vụ các dự án cũ. CLI mới sử dụng Python 3 và SQLite qua thư viện chuẩn, nhờ vậy crawler, bộ đọc CSV và giao dịch hàng đợi chạy trong cùng môi trường đã kiểm. Bản đầu không cài gói npm hoặc pip.

Mỗi job thuộc một tenant, campaign và trạm. SQLite WAL trên đĩa cục bộ lưu trạng thái, lần thử, lease và lịch sử. Giao dịch ghi tuần tự bảo vệ claim. Mỗi báo cáo lưu vào vùng riêng và được đối chiếu SHA-256 trước bàn giao. Fixture có nhãn nguồn, quyền đọc và ngân sách dịch vụ ngoài bằng 0. Quyền sửa DB/file của hệ điều hành vẫn là ranh giới tin cậy. Đối với máy nhiều người dùng cần thêm ACL, danh tính và quyền riêng cho từng tenant.

Migration được bổ sung cho kho V2 mới. Bản cũ dùng journal và file riêng. Khi quay lại CLI cũ, dừng worker V2 trước và giữ nguyên kho V2 để điều tra hoặc tiếp tục sau. Khi sao lưu nóng phải dùng SQLite backup API cùng bản sao artifact tương ứng, hoặc dừng tất cả writer, checkpoint và sao lưu đồng bộ. Không sao chép riêng tệp chính khi WAL đang hoạt động. Multi-host, kho chứng cứ bất biến và queue phân tán chờ benchmark.
