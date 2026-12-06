# Backlog thực thi V2

Mốc 06/12 đã triển khai runtime có giám sát, phiên bản dataset, QA theo bản nháp và phục hồi theo báo cáo audit. Xem [đối chiếu UPG-01–12 và D01–24](../../AGENT-BAO-CAO/SEO-UPG-20261206.md) để biết trạng thái mới nhất. Các bảng bên dưới ghi mốc xuất phát.

Đọc cùng biên bản chạy ở cuối README. Các ID tương ứng mục 18 và các phép thử T01–T48 ở mục 19 của đặc tả. Một phần đã chạy với fixture được nghiệm thu riêng với tính năng production.

| SEO2-P0 | Chủ trì · phụ thuộc | Phạm vi tệp và bằng chứng nghiệm thu |
| --- | --- | --- |
| 001 | S1/S6 · đầu tiên | `Docs/Architecture/` · kiểm kê, khoảng trống, quyết định kho dữ liệu |
| 002 | Security · 001 | Runtime riêng, đường dẫn, lược đồ tenant · thử chéo tenant và ranh giới quyền |
| 003 | Core · 001–002 | `src/seo/queue.py` · giao dịch, resume, lịch sử, migration |
| 004 | Core/CEO · 003 | Worker + CLI · fixture sáu trạm đúng thứ tự, lặp an toàn. Kế tiếp là đăng ký harness có danh tính thật |
| 005 | Infra · 003–004 | Watchdog, lease, lịch kỳ đo · kiểm health, restart và chống trùng |
| 006 | Security · 002–003 | Policy và budget · kiểm hash, thu hồi, hạn dùng, giữ tiền đồng thời và đối soát trước khi mở executor |
| 007 | S5/S6 · 002–003 | Gate và evidence · thử mất tệp, sai dữ liệu, sai hash, trùng phiên |
| 008 | Integration · 002–003, 007 | `src/seo/metrics.py` · CSV tổng hợp, schema, dedup, provenance. API riêng chờ quyền |
| 009 | S3 · 002, 007 | `src/seo/crawl.py` · audit HTML, robots và link trên mẫu, thử giới hạn. Live cần giới hạn mạng riêng |
| 010 | S2 · 007–008 | Intent, rule registry và SEO skills · kiểm nguồn, volume thiếu, intent mơ hồ, drift |
| 011 | S4/S5 · 006–007, 009–010 | Brief, claim/source, draft và rollback · kiểm chuyên môn với claim y tế |
| 012 | S1/S5 · 007–008 | Metric, lịch đo, baseline, chi phí · thử mẫu số, refund, dữ liệu thiếu và giới hạn suy luận |
| 013 | CEO/S6 · 004–012 | `tests/seo_v2/`, `AGENT-BAO-CAO/`, `PROJECTS/matanhsang/` · E2E fixture và pilot theo quyền từng bước |

Giới hạn chi phí chạy mẫu là 0 cho API, media và xuất bản. Dừng worker và giữ bản DB cùng bằng chứng khi cần hoàn tác. Phép kiểm và kết quả của lần triển khai gắn trong README. Công việc tiếp theo chỉ nhận dữ liệu riêng qua kho ngoài Git.

### Trạng thái sau lượt web đầu tiên

| Đã có bằng chứng | Phần còn mở |
| --- | --- |
| 001–004 · Kiểm kê, quyết định kiến trúc, schema SQLite, lease, giao dịch, phục hồi, sáu trạm chạy trên fixture | ACL theo người dùng, registry tài sản thực, xác thực session của harness và chuyển trạm thực tế qua ao |
| 005–007 · Watchdog foreground, lịch đo bền vững, kiểm staging bằng SHA-256 và phát lại, cổng ngân sách/dedup biên nhận trong mô phỏng | Khởi chạy bền vững sau reboot, danh tính người duyệt có xác thực ngoài máy, kiểm quyền với provider thật |
| 008–009 · Hai hợp đồng nhập CSV tổng hợp, audit trên capture HTML/robots/sitemap, pilot GET thực tế giới hạn | Connector GSC/GA4 được cấp quyền, live crawler tổng quát có giới hạn theo từng khách |
| 010–011 · Skill web, 141 dòng tham chiếu có kiểm neo nguồn, map intent, draft sửa theo finding, đối chiếu claim theo nguồn và phiên bản được chuyên gia duyệt | Đối thủ/SERP thực, thẩm định nội dung và tài khoản chuyên môn của khách. Một liên kết đến sổ lỗi chưa tương đương kiểm tự động được toàn bộ 141 lỗi |
| 012–013 · Kỳ đo, CTR, chi phí/hoàn tiền, nhập lịch khám theo cohort; phục hồi snapshot đã kiểm cả bằng chứng và sổ duyệt | Baseline, kỳ hậu kiểm, doanh thu thực, phân bổ tác động. P1/P2 và phát hành production chờ điều kiện đợt tiếp |

| Đợt kế | Mã theo đặc tả | Bằng chứng cần trước khi mở rộng |
| --- | --- | --- |
| P1 nghiên cứu và nội dung | 001 đối thủ, 002 content/link, 003 theo dõi, 009 backlink | SERP/export có quyền, kiểm đúng locale, draft có nguồn và lịch so sánh |
| P1 theo nền tảng | 004 ASO, 005 game, 006 video, 007 local/quốc tế | Dữ liệu sản phẩm thật, quyền nền tảng và người duyệt từng loại tài sản |
| P1 tri thức và kế thừa | 008 ingest, 010 profile | Provenance, drift và kiểm CLI legacy |
| P2 thương mại | 001 portfolio, 002 báo cáo, 003 GEO, 004 attribution, 005 dịch vụ, 006 đánh giá fine-tuning | P0/P1 liên quan đạt, có cohort, benchmark tải, ngân sách và quyền sử dụng dữ liệu |
