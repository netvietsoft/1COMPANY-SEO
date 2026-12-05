# Phản biện lượt chạy thử SEO V2 · 05/12/2026

Nhiệm vụ SEO2-P0-013. Phiên `/root/policyv2` kiểm định độc lập phần tích hợp do các phiên khác viết, gồm runner, queue, crawler, import CSV và bàn giao nội dung. Phiên này cũng viết module policy. Biên bản tự thử policy và lần kiểm tra riêng của người khác được ghi tách ở dưới.

## Tái hiện trên Windows

1. Tạo thư mục mới. Chạy `python scripts/seo-v2.py fixture --store .tmp/<thu-muc-moi>`.
2. Chạy lại cùng lệnh, rồi chạy `verify` và `status` với cùng `--store`. Đọc sáu dòng job trong SQLite qua CLI và mở sáu tệp JSON mà job tham chiếu.
3. Sao chép thư mục đã kiểm sang thư mục thử lỗi. Thêm một byte vào bản sao artifact S3 và chạy `verify` trên bản sao.
4. Chạy `node scripts/1company-orchestrate.mjs spawn-pipeline qa-check "fixture dry run"`.

| Phép kiểm độc lập | Kết quả quan sát |
| --- | --- |
| Chạy từ kho trống | Sáu trạm đúng thứ tự, mỗi trạm một attempt và có session fixture riêng. S6 dẫn đúng năm hash của các trạm trước. Kết quả `FIXTURE_VERIFIED`, `business_outcome=UNKNOWN`, chi phí ngoài bằng 0 |
| Đọc kết quả trạm đo | Tệp S5 ghi 30 click và 450.000 VND đóng góp sau chi phí SEO trên bộ số liệu giả lập |
| Lặp và kiểm lại | Cả sáu hash trùng giữa lần đầu, lần hai và lần `verify`. Lệnh `status` trả `evidence_verification=NOT_RUN` |
| Thay đổi bằng chứng S3 | CLI kết thúc mã 1 và ghi `Modified artifact at S3`. Kho gốc vẫn tái kiểm được |
| CLI hiện hữu | `DRY_RUN_PLAN` liệt kê đủ S1–S6. Lần kiểm này không tạo session ao thực |
| Cổng phát hành và ngân sách | Mở trực tiếp SQLite của lần chạy mới thấy đúng một `RESERVATION_DENIED` gắn `demo/web-pilot/fixture-publish`, ngân sách VND = 0 và số reservation = 0. Chạy lại campaign không sinh thêm lần giữ chỗ |
| Biên nhận trạm S4 | Biên nhận `release_gate` trong JSON khớp sổ giao dịch mở ở chế độ chỉ đọc. Sửa số tiền trong bản sao sổ khiến CLI từ chối với `Fixture approval denial is missing or altered` |
| Kỳ đo | `status` ghi đúng một `fixture-followup`, hạn 09/12/2026 00:00 UTC, trạng thái `SCHEDULED`. Xóa lịch trong bản sao khiến `verify` trả mã 1 với `Measurement schedule differs from S5` |

Bộ chạy độc lập sau khi tích hợp policy và kỳ đo được lưu dưới `.tmp/s6-review-m5r8yy0q/run` trên máy kiểm. Hash báo cáo S6 của lần này là `050bc74146e3931ce527646bae0fa824965c974803fd3fc5508379b69e058f5f`. Mỗi chiến dịch thử mới sinh ID phiên riêng nên hash mới có thể khác. Chuỗi bằng chứng được kiểm theo dữ liệu của chính lần chạy.

## Kết quả review

- Runner đã đổi sang so sánh byte JSON chuẩn và kiểm đường dẫn liên kết trước khi mở brief/config. Việc phát hiện byte thay đổi đã được kiểm qua CLI.
- Đã tái hiện một lỗi giải phóng kết nối SQLite trong test trên Windows. Sau khi sửa và tích hợp đủ các phần, chạy lại `python -m unittest discover -s tests/seo_v2 -q` đạt 59/59.
- Module policy dùng SQLite trong phạm vi mô phỏng. Chủ module chạy `python -m unittest discover -s tests/seo_v2 -p test_policy.py -q`. Mười phép thử đạt, gồm chặn quá hạn, thu hồi, giữ ngân sách đồng thời, đối soát khi chưa rõ kết quả, kiểm trùng receipt và kiểm biên nhận bị sửa. Phiên độc lập `/root/contentv2` đã phát hiện trường hợp dùng cùng biên nhận cho hai thao tác. Bản sửa ràng buộc biên nhận duy nhất trong tenant/campaign và có regression test.
- Cổng fixture cho phép chuyển sang bước đọc/kiểm lại bằng chứng công khai của Mắt Ánh Sáng theo brief. Dữ liệu riêng, quyền thay đổi website, duyệt tuyên bố y tế và kết luận doanh thu vẫn cần chứng cứ riêng từ chủ tài sản.

Người ký kiểm định kỹ thuật: phiên `/root/policyv2`, phạm vi và quan hệ tác giả nêu ở đầu biên bản.
