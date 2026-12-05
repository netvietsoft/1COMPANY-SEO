# Biên bản phản biện SEO-OPS-001

Ngày kiểm 05/12/2026. Người kiểm là subagent websources, độc lập với người sửa điều phối, biên soạn sổ lỗi và thu media. Subagent này cũng biên soạn sổ web, nên phần số liệu web dưới đây là phép kiểm tái lập của tác giả. Biên bản này kiểm việc dựng kho tri thức và quy trình. Kết quả kinh doanh của một chiến dịch cần đo trên tài sản thật.

| Phạm vi | Cách kiểm và kết quả |
|---|---|
| Văn bản | So tập mã `A/W/C/AAPP/G/V/VW/D` giữa bản 141 lỗi trong Task Learning và sổ mới. Khớp 141/141 mã, không thừa hoặc thiếu. [Sổ lỗi](../Docs/Knowledge/SEO_ERROR_REGISTER.md) |
| Nguồn web | Trích URL từ cả tám tệp, khử trùng theo chuỗi nguyên văn và so lại từng dòng. Có 407 URL và 452 lượt dẫn, mọi cặp URL–file–dòng khớp. AppAgent và App Masters Academy phục hồi được qua bản thu thập công khai. Ba nguồn thay thế được ghi URL đọc thực tế. [Sổ nguồn](../Docs/Knowledge/SEO_WEB_SOURCES.md) · [CSV](../Docs/Knowledge/seo-web-sources.csv) |
| Phân loại căn cứ | Đối chiếu trên mẫu Google `noindex`, định nghĩa conversion Apple, tỷ phần thời gian xem trong phép thử YouTube và phạm vi tracked visits Steam. Sổ có đường dẫn đến đúng tài liệu nền tảng. Hướng dẫn nội bộ yêu cầu phân biệt nguồn, quan sát và kết quả có thể quy nguyên nhân. [Luật SEO-02 đến SEO-12](../Docs/rules.md) |
| Audio và SRT | Tính lại SHA-256 trên sáu tệp thực ở máy. MP3, SRT chương Ahrefs và hai cặp audio/SRT Apple khớp biên bản. Apple 10888 có 558 cue. Apple 111460 khớp tiêu đề và nhà xuất bản của ứng viên YouTube nr9nHEZJ7gQ, có 224 cue và 797,919 giây audio do Apple phát hành. Đọc đầu, cuối và các đoạn phân tích cohort, retention và offer của bản 111460. Mốc kết thúc từng cue Apple được suy từ cue kế và độ dài audio. Đọc mẫu SRT của chương Ahrefs, xác nhận bàn về phép đo AI Search. [Biên bản Ahrefs](../Docs/Knowledge/SEO_AHREFS_EPISODE.md) · [Apple 10888](../Docs/Knowledge/seo-media/apple-10888.json) · [Apple 111460](../Docs/Knowledge/seo-media/apple-111460.json) |
| Luật ở điểm vào | Đối chiếu README, AGENTS, task, luật cứng, bản đồ vai trò và trạng thái SEO. Báo lại lỗi link tương đối Windows, profile và bảng việc cũ. Kiểm lại bản sửa: marker chiến dịch trong thư mục thử sinh liên kết `../../../` đúng; state hiện ghi SEO và TODO trỏ vào kho kiến thức mới. |
| Khởi tạo và điều phối | Chạy CLI ở thư mục fixture riêng. Khởi tạo đúng, chạy lại cùng ID thành công, dùng ID khác bị từ chối. Dry-run sinh 6 trạm SEO. `audit-gates` từ chối fixture rỗng và trả `REPORTS_VERIFIED` chỉ khi có đủ 6 biên bản cấu trúc hợp lệ trong phép thử. Lần lượt đổi fixture thành trùng agent, PENDING, lệch task, bằng chứng ngoài thư mục, bằng chứng là chính biên bản; cả 5 lần đều trả INCOMPLETE và exit 1. Tổng 11/11 kỳ vọng của phép thử đạt. Fixture tại `.tmp/seo-qa-b6513ab6a/`; bằng chứng của fixture là dữ liệu kiểm thử. |

## Phạm vi chưa xác nhận

- Lượt `node scripts/verify.mjs` lúc 16:08:33 (UTC+7) có 10 mục đạt và 1 mục thiếu `Docs/Knowledge/SEO_VIDEO_LESSONS.md`. Chạy lại lúc **16:11:00** sau khi tệp đã có, kết quả **11 mục đạt, 0 mục lỗi**. Đây là kiểm định của workspace. Việc xem từng video có số liệu và trạng thái riêng.
- Chưa khởi chạy phiên `ao spawn --execute` thật hoặc nghiệm thu một dự án khách hàng trong bài kiểm này. Lệnh dry-run chứng minh nội dung kế hoạch; lệnh audit kiểm cấu trúc và sự hiện diện của bằng chứng.
- Sổ web còn 15 mục chưa thu được nội dung, 3 mục chỉ có nguồn liên quan và 11 trang Facebook chỉ có phần công khai. Danh sách YouTube có trạng thái theo từng kênh. Audio podcast của nhà xuất bản và bài nói từ Apple Developer giữ nguyên nhãn xuất xứ. [Danh sách YouTube](../Docs/Knowledge/seo-media/youtube-inventory.json)

## Kiểm tra cuối sau khi hợp nhất 20 tập

Lúc **16:23:18 ngày 05/12/2026 (UTC+7)**, `node scripts/verify.mjs` trả **12 mục đạt, 0 mục lỗi**. Đã mở đủ 39 tệp khác nhau trong bảng kê, tính lại SHA-256, đối chiếu số byte từng tệp và đếm cue của 22 tệp SRT. Cả 39 dòng khớp, tổng dung lượng **297.369.370 byte**. Từng đường dẫn tới biên bản bằng chứng mở được trên máy. [Danh mục tệp](../Docs/Knowledge/seo-media/media-files.csv)

Khi gom theo tên tập, có **20 tập riêng biệt**. Đối chiếu biên bản nguồn và định dạng tệp cho thấy 14 tập có audio và phụ đề trên bản thu đã xác nhận. Một tập của Matt Diggity có audio và SRT hết tệp tải được nhưng dài 195,892 giây, trong khi RSS ghi 390 giây. Ba tập chỉ có phụ đề từ nhà phát hành và hai tập chỉ có transcript có mốc thời gian của bên thứ ba. Các tập này giữ nguyên nhãn nguồn và giới hạn kiểm chứng. [Sổ video](../Docs/Knowledge/SEO_VIDEO_LESSONS.md)

Trạng thái workspace là `SEO`, `ready_for_intake`, 0 tác vụ đang chạy và `last_completed_task: SEO-OPS-001`. Bảng việc ghi rõ đang chờ brief khách hàng và vẫn mở hàng đợi bổ sung nguồn. [Trạng thái](../.ai/state.json) · [Bảng việc](../UPDATETODOS.md)
