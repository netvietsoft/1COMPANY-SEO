# Kiểm chéo nâng cấp vận hành · 06/12/2026

Phiên kiểm `/root/ops06` trên Windows, khoảng 17:25 giờ Việt Nam. Mã nền `b777a5c`, working tree của nhánh `work/seo-v2-engine`. Phạm vi phản biện độc lập gồm snapshot, KPI lịch khám, đối soát khoản vượt dự phòng và phát lại capture. Phiên này đồng thời là tác giả phần readiness/resolve nên số liệu tự kiểm hai phần đó được ghi riêng. Mã bàn giao và xác nhận từ checkout sạch ghi ở kết quả release.

| Phạm vi | Kết quả tự tái hiện của reviewer |
| --- | --- |
| UPG-06 · D18–19 | Chạy sáu trạm tổng hợp vào kho tạm, tạo snapshot, mở lại và so đủ sáu digest. Đổi một byte manifest làm `verify` từ chối. Lượt đầu phát hiện HEAD của working tree có thể khác code thật đem đóng gói. Bản mới thêm phân loại COMMITTED/WORKTREE/UNVERSIONED bên cạnh digest mã nguồn. Việc xác nhận clean checkout dùng bằng chứng gắn commit riêng. |
| UPG-08 · D21 | Hai cohort tổng hợp tuần 02 và 09/11, ngày chốt 18/11, cửa sổ tám ngày. Hệ thống ghi lần lượt MATURE và IMMATURE; cả hai tỷ lệ gộp là null. Regression của chủ module kiểm thêm trường hợp mature với 8/20 lịch xác nhận và 6/8 đã đến. |
| UPG-10 · D23 | Kho ngân sách mô phỏng giới hạn 10 VND. Giữ 10, đưa sang RECONCILE, thu hồi quyền rồi mở lại DB sau hạn duyệt. Áp một receipt actual=11 hai lần. Kết quả spent=11, held=0, available=−1, cap=10, excess=1. Dùng cùng receipt với actual khác bị từ chối. Hệ thống chỉ ghi nhận số đã xác minh trên ledger thử. |
| UPG-07 · D20 | Chạy lại `capture-replay` qua CLI Node trên kho private đã thu, parser `server-head-html-v1`, capture `992b14d56bd8f2fa2747e2aa45a2991f67b765b22b99c3aba02f31ce7af2b45e`, tenant `matanhsang`, asset `matanhsang.com`, campaign `mas-audit-20261206`. Bốn phản hồi trong bản chụp có status 200. Cả ba trang HTML có 0 meta description có nội dung. Trang chủ và liên hệ có 1 canonical tự trỏ mỗi trang, danh mục LASIK có 0 canonical. Reviewer chỉ đọc lại bytes đã lưu. Chưa có dữ liệu index, chuyển đổi hoặc doanh thu. |

`python -m unittest discover -s tests/seo_v2 -p test_upgrade_contracts.py -v` đạt 3/3 trên working tree ở lượt này. Hành vi đối soát và tính KPI dùng bộ số liệu tổng hợp, capture dùng dữ liệu công khai tại thời điểm đã ghi trong từng phản hồi.

## Phần do phiên này triển khai

* UPG-04 · D15. Bốn test watchdog đạt, có HTTP thực qua loopback trong môi trường kiểm thử. Khi store còn trống, readiness trả 503. Khi DB hỏng, liveness vẫn 200, readiness/health trả 503. Thay bằng DB hợp lệ, tick sau trả readiness 200. Test monitor riêng kiểm timeout, output sai, scope thiếu và tick cũ.
* UPG-05 · D16–17. Mười ba test queue và hai test `resolve-job` qua CLI đạt. Hết hạn lease, cấp nhầm quyền, bằng chứng sai hash, hết retry và xác nhận thành công thiếu artifact đều có tình huống bị chặn. Hồ sơ hợp lệ giữ attempt và replay idempotent, job xác nhận đã thành công mở đúng trạm kế. Bằng chứng về quyền trong thử nghiệm dựa trên principal hệ điều hành và grant cục bộ. [Hướng dẫn phân quyền và phục hồi](../Docs/Workflows/SEO/RESOLVE_JOB.md)
