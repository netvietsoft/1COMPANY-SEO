# Mắt Ánh Sáng · Audit SEO công khai lần đầu

**Mã nhiệm vụ MAS-SEO-001 · 05/12/2026.** Giả định làm việc là tăng số lịch khám được xác nhận từ tìm kiếm tự nhiên tại Hà Nội. Bệnh viện cần chọn dịch vụ ưu tiên. Mẫu gồm trang chủ, liên hệ, ưu đãi mổ cận và hai danh mục dịch vụ. [Kết quả HTTP](evidence/http.csv)

| Ưu tiên | Quan sát | Hành động và cách nghiệm thu |
| --- | --- | --- |
| 1 · Thông tin để đi khám | Cùng địa điểm ở ngõ 208 Trần Cung xuất hiện với hai cách ghi phường ngay trên trang liên hệ. Trang ưu đãi niêm yết giờ đặt khám theo hai ca và hotline riêng, trong khi chân trang liên hệ ghi hoạt động 24/24. | Lễ tân xác nhận địa chỉ, giờ tiếp nhận từng dịch vụ và chức năng từng số. Cập nhật trang liên hệ, form, chân trang và đối chiếu Google Business Profile. Kiểm trên điện thoại xem bệnh nhân có thể chọn đúng số, đúng giờ và mở đúng điểm đến. [Liên hệ](https://matanhsang.com/lien-he/) · [Đặt khám](https://matanhsang.com/uu-dai-mo-can/) |
| 1 · Thông tin y tế | Phần giới thiệu và danh sách bác sĩ trên trang chủ ghi chức danh giám đốc khác nhau. Trang ưu đãi dùng thông điệp tuyệt đối về biến chứng và tái cận. | Bệnh viện xác nhận chức danh. Bác sĩ chịu trách nhiệm chuyên môn duyệt lại lời hứa điều trị, phạm vi áp dụng và ngày rà soát trước khi tái sử dụng cho SEO. [Trang chủ](https://matanhsang.com/) · [Ưu đãi mổ cận](https://matanhsang.com/uu-dai-mo-can/) |
| 2 · Từ tìm dịch vụ đến đặt lịch | Hai mục dịch vụ trong menu dẫn tới danh sách bài viết. Trang ưu đãi lại có thông tin phương pháp và form hẹn. | Chọn một dịch vụ làm thí điểm. Dùng dữ liệu truy vấn để quyết định cải thiện URL hiện có hay xây trang dịch vụ riêng. Từ menu, người bệnh cần tìm được người phụ trách, quy trình khám, chi phí đã duyệt và nút đặt lịch. [Xóa cận](https://matanhsang.com/category/lasik/) · [Phaco](https://matanhsang.com/category/phaco/) |

## Bằng chứng kỹ thuật

- Năm trang HTML trong mẫu đều trả HTTP 200. Robots cho phép thu thập các đường dẫn công khai được kiểm, khai báo một sitemap index. Tám sitemap con liệt kê 110 mục, gồm 67 bài viết. Số URL Google thực tế đã lập chỉ mục cần tra trong Search Console. [Robots](https://matanhsang.com/robots.txt) · [Sitemap](https://matanhsang.com/wp-sitemap.xml)
- Trong HTML máy chủ của trang chủ, liên hệ và hai danh mục, cả bốn thiếu meta description. Hai danh mục thiếu thẻ canonical; trang chủ và liên hệ có canonical tự trỏ. Xem canonical do Google chọn và các truy vấn có hiển thị trước khi ưu tiên thay đổi mẫu trang.

## Đo tác động

Lấy baseline theo tuần cho từng dịch vụ. Theo dõi riêng lượt nhấn gọi, gửi form thành công, lịch được lễ tân xác nhận và lượt đến khám. Lần rà soát này chỉ đọc trang công khai. Chưa thử gửi form, chưa có dữ liệu Search Console, GA4 hoặc lịch hẹn để kết luận về traffic hay chuyển đổi. Khi nối số liệu, dùng báo cáo tổng hợp theo tuần, nguồn và dịch vụ.
