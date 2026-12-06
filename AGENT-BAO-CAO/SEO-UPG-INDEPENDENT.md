# Kiểm định độc lập lần nâng cấp ngày 06/12/2026

Người kiểm là phiên `/root/audit06final`. Phạm vi ghi của phiên gồm biên bản này. Đầu vào gồm bản thu HTML công khai đã lưu, kho riêng của pilot, checkout nhánh `work/seo-v2-engine` và số liệu tổng hợp giả lập khi thử các trường hợp biên. Mốc so sánh là `b777a5c`.

| Đối tượng | Lệnh hoặc phép thử | Kết quả quan sát |
| --- | --- | --- |
| Pilot Mắt Ánh Sáng | Qua Node CLI, chạy `seo-v2 campaign-verify` cho tenant `matanhsang` và chiến dịch `mas-audit-20261206-r2` trong kho đã lưu | Sáu biên nhận thuộc sáu phiên công cụ Python khác nhau, mỗi phiên một lần thử. Chi phí dịch vụ ngoài ghi 0, cả sáu báo cáo ghi `model_used=false`. Sổ có lần đo hẹn ngày 13/12/2026. Kết quả kinh doanh là `UNKNOWN` |
| Cổng bản nháp | Kiểm lại báo cáo S6 cùng cặp tenant/campaign qua CLI | Bản nháp có digest `817f8aa52110ebc826d39a653d3da762fdfd3018e63233ef03a62d434d7f4e32`. Kết luận `REVIEW_REQUIRED` với lý do `CLINICAL_REVIEW_REQUIRED`, `publish_allowed=false` |
| Cổng phát hành | `seo-v2 release-plan` trên cùng lượt pilot | CLI trả 1 và báo thiếu duyệt biên tập hoặc lâm sàng. Lượt kiểm dùng dữ liệu cục bộ |
| Kiểm thử Windows | `python -m unittest discover -s tests/seo_v2 -q` | 78/78 đạt ở lượt phản biện đầu. Phạm vi gồm CLI campaign, cách ly dataset, fixture, lease/resolve, readiness, khôi phục, QA, mẫu số cohort và mô phỏng phát hành/chi phí |
| Số liệu 0 hợp lệ | Trong store tạm, nhập hai kỳ giả lập đã chốt có mọi số đếm bằng 0. Kiểm chất lượng và đọc kỳ theo dõi | Parser cho CTR chưa xác định với 0 impressions và ghi số click/conversion bằng 0. Bản đầu trả `WAITING_DATA` dù các số đếm đầy đủ. Đã báo người thực hiện để xử lý D07/D11 |

Các biên nhận chứng minh công cụ cục bộ đã xử lý bằng chứng của đúng chiến dịch. Pilot còn thiếu dữ liệu lịch khám tổng hợp, baseline, kỳ hậu kiểm và phiếu duyệt chuyên môn của bệnh viện. Phép thử hóa đơn và phê duyệt dùng simulator. Bàn giao xác thực provider và xuất bản thực tế cần phạm vi riêng từ chủ tài sản. [Bản thu và biên bản pilot](../PROJECTS/matanhsang/2026-12-06-pilot.md) · [Phép kiểm vận hành, phục hồi và đối soát](SEO-UPG-OPS-REVIEW.md)

### Tái kiểm D07/D11

Sau bản sửa, phiên kiểm định tạo hai cặp kỳ tổng hợp mới trên đĩa tạm. Kỳ web có 0 impressions và 0 click trả `MEASURED`, CTR là `null`. Tuần lịch khám đủ tuổi theo dõi có 0 yêu cầu, 0 lịch xác nhận và 0 lượt đến cũng trả `MEASURED`, với hai tỷ lệ là `null`. Tất cả số đếm vẫn bằng 0. Bốn kiểm thử trong `test_runtime.py` đạt tại lượt tái kiểm. Dữ liệu thử không được dùng để tính KPI của bệnh viện.

Phản biện còn phát hiện trường hợp chiến dịch có giám sát trùng tên `demo/web-pilot` với fixture. Bản sửa chọn bộ xác minh bằng digest brief đã ghim. Phiên kiểm chạy lại `test_supervised_resolution_when_ids_coincide_with_fixture` và hai kiểm thử của `test_resolution_cli.py`; cả ba đều đạt.
