# Kiểm độc lập phạm vi phát hành V2

**SEO2-P0-013 · S6 · 05/12/2026.** Người kiểm là phiên `/root/releasev2`. Phạm vi ghi của phiên là biên bản này. Kiểm trên Windows, nhánh `work/seo-v2-engine`, với kho SQLite tạm riêng và ngân sách dịch vụ ngoài bằng 0.

| Mẫu và phép thử đã chạy | Quan sát |
| --- | --- |
| `node scripts/1company-orchestrate.mjs spawn-pipeline SEO2-S6 "audit CLI"` | CLI kế thừa trả `DRY_RUN_PLAN` gồm sáu trạm |
| `node scripts/1company-orchestrate.mjs seo-v2 fixture --store <thư-mục-tạm>` | CLI Node mới gọi Python, hoàn thành sáu trạm và trả `FIXTURE_VERIFIED` |
| `python -m unittest discover -s tests/seo_v2 -q` | 54 kiểm thử đạt ở lượt kiểm đầu, gồm fixture, queue, crawler, metric, policy, content và watchdog |
| Phục hồi thiếu dữ liệu ở lượt kiểm đầu | Trong kho thử riêng đã hoàn tất, chuyển tệp policy sang tên khác và bỏ dòng lịch đo. Kiểm tra lại vẫn báo `FIXTURE_VERIFIED`. Đã chuyển phát hiện cho người triển khai |
| `seo-v2 import-appointments` qua CLI Node, dữ liệu giả lập tổng hợp | Tuần bắt đầu 23/11/2026, 8 lịch xác nhận và 6 lượt đến trong cùng nhóm cho tỷ lệ 0,75. Thêm cột ngoài hợp đồng bị từ chối, giá trị thử trong cột không xuất hiện ở stdout/stderr. Lần đầu thử header CSV lỗi cú pháp, chương trình trả mã lỗi 1 kèm traceback. Đã giao lại để chuẩn hóa lỗi JSON |

## Tái kiểm sau khi sửa

S6 tạo lượt chạy mới và sao chép thành hai kho thử lỗi độc lập. Kho thiếu tệp policy bị từ chối với `Fixture approval receipt unavailable`. Kho thiếu dòng kỳ đo bị từ chối với `Measurement schedule differs from S5`. Cả hai lệnh kiểm trả mã 1.

S6 chạy `seo-v2 snapshot --store <nguồn> --to <thư-mục-mới>`, rồi `seo-v2 verify --store <snapshot_store>`. Kho phục hồi trả `FIXTURE_VERIFIED` và đủ sáu digest trùng lượt gốc. Header CSV lỗi cú pháp của lệnh nhập lịch hẹn nay trả lỗi JSON, mã 1. Bộ kiểm thử cuối phiên đạt **59/59**. Phần web mô phỏng trên một máy đủ bằng chứng để bàn giao.

Phạm vi đã xác minh là quy trình chạy dữ liệu web mô phỏng trên một máy, dùng router thật và session tổng hợp. Kết quả kinh doanh của bệnh viện còn thiếu kỳ đo, mẫu số và nguồn đối soát. Việc kết nối API riêng, cấp quyền xuất bản và chạy agent có xác thực vẫn cần nghiệm thu theo từng tài sản. [Quyết định kiến trúc](../Docs/Architecture/ADR-SEO-V2-001.md) · [QA tích hợp](SEO2-V2-QA.md)
