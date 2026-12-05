# Sổ lỗi cần tránh của 1COMPANY-SEO

Mỗi mã bên dưới là một **rủi ro cần kiểm tra**. Chỉ ghi sự cố vào nhật ký dự án khi có tài sản bị ảnh hưởng, lần quan sát và bằng chứng cụ thể. Khi nhận việc, agent chọn các nhóm áp dụng, mở mã tương ứng trong sổ gốc và lưu kết quả cho đúng phạm vi. [Sổ tay gốc với 141 bộ dấu hiệu, cách khắc phục, điều kiện kiểm định và tham chiếu](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt)

Ví dụ khi nhập nguồn mới: nếu kênh và podcast chỉ trùng tên người dẫn, đối chiếu trang chính chủ và một tập cụ thể trước khi gán tác giả. Trong đợt 05/12, feed *Growth Vertical* và một show tiếng Tây Ban Nha dùng tên MoZ đều bị loại khỏi bằng chứng cho Neil Patel và Moz. Tham chiếu tập đã xác minh nằm trong [sổ media](SEO_VIDEO_LESSONS.md). Khi có nhiều bản dựng, ghi rõ mốc thuộc bản YouTube, podcast hay bài nói trên trang nhà xuất bản.

## Ghi nhận và xử lý

- **P0** — Khoanh vùng, dừng thay đổi đang gây hại và báo người phụ trách khi có nguy cơ mất truy cập diện rộng, hại tài khoản hoặc lộ dữ liệu. Đính kèm phạm vi cùng phương án phục hồi. **P1** — Tạo việc sửa với mẫu đại diện và thời điểm đo lại. **P2** — Đưa vào backlog cải tiến. Mức trong sổ là gợi ý ban đầu, phải xét môi trường và thiệt hại quan sát.
- **PASS** khi phép kiểm tra đạt trên mẫu, phiên bản và điều kiện đã ghi. **FAIL** khi bằng chứng cho thấy sai lệch. **UNKNOWN** khi thiếu dữ liệu, quyền truy cập hoặc khả năng xác nhận. **N/A** khi điều kiện áp dụng không có, kèm lý do.
- Mỗi phát hiện cần có mã, tài sản/mẫu, thị trường và phiên bản, thời điểm, trạng thái mong muốn, quan sát, bằng chứng đã che dữ liệu nhạy cảm, người chịu trách nhiệm, biện pháp sửa và kết quả tái kiểm. Ghi số lượng thật sự được kiểm tra trước khi kết luận ảnh hưởng toàn bộ tập.

Ví dụ giả định cho W-001. Trong đợt kiểm tra một mẫu danh mục sau khi đưa lên production, 3/3 URL được chọn trả HTTP 200 nhưng HTML chứa chỉ thị `noindex`. Lưu HTML hoặc header của đúng ba URL, đối chiếu danh sách trang cần index và tìm cấu hình dùng chung. Sau khi sửa, kiểm tra lại cùng ba URL, một URL khác cùng template và một URL vẫn cần loại khỏi chỉ mục. Tách kết quả kiểm tra cấu hình khỏi lần Google thu thập lại.

## Định tuyến kiểm tra

| Nhóm | Chọn khi nào | Bằng chứng tối thiểu thích hợp |
| --- | --- | --- |
| A · 12 | Chọn nhu cầu, kênh, thị trường hoặc KPI | Bản đồ nhu cầu gắn với một đích, tín hiệu thị trường, nguồn dữ liệu và hành động có giá trị. |
| W · 25 | Audit website, release, migration, giảm hiển thị | Trạng thái HTTP, chỉ thị index/crawl, canonical, bản render, liên kết và mẫu trang đối chứng. |
| C · 22 | Sửa nội dung, catalog, liên kết, markup hoặc local | Ý định, nguồn xác thực khẳng định, đối chiếu dữ liệu hiển thị với schema/feed, bằng chứng tại điểm mua. |
| AAPP · 22 | Tối ưu App Store hoặc Play | Listing đúng store/locale/release, phép thử tác vụ thật, chính sách cụ thể, dữ liệu store và kích hoạt. |
| G · 14 | Mobile game, Steam, web game | Gameplay đúng phiên bản, hành trình trang → chơi/mua, thông tin nguồn thu hút và nhóm người chơi. |
| V · 18 | YouTube và feed video ngắn | Packaging, đoạn nội dung tương ứng, phụ đề, nguồn traffic, định nghĩa chỉ số và quyền sử dụng. |
| VW · 10 | Video trên website | URL trang xem và player/media, thumbnail, trạng thái index riêng, quyền lãnh thổ và phép thử phát. |
| D · 18 | Báo cáo, thay đổi có rủi ro và hành động của agent | Baseline, mẫu số, phạm vi quyền, nhật ký thay đổi, nhiễu và người kiểm tra lại. |

## Các tình huống ưu tiên

| Mã | Tại thời điểm phát hiện | Điều kiện đóng |
| --- | --- | --- |
| W-002, W-004, W-008, W-011 | Lấy mẫu trang đang có traffic và trang loại trừ. So cấu hình trước/sau release, mã phản hồi, đích canonical/redirect và nhật ký hạ tầng. | Mẫu quan trọng truy cập đúng, URL đích hợp lệ và vùng không liên quan vẫn hoạt động theo thiết kế. |
| AAPP-003, AAPP-004, AAPP-007, AAPP-012 | So từng trường listing với chính sách store, bằng chứng quyền sử dụng thương hiệu và chức năng đã phát hành. Dừng thay đổi vi phạm. | Đã sửa đúng tài sản và xác minh trên đúng store, locale, phiên bản. Lưu quyết định của nền tảng nếu có. |
| V-003, V-010, V-013 | Mở đúng đoạn audio/video để kiểm tra lời hứa, lời nói hoặc tài sản có quyền. Giữ timecode cho kết luận. | Người rà soát xác nhận title/thumbnail, phụ đề hoặc quyền sử dụng tương ứng với nội dung. |
| C-008, C-010, C-016, C-018 | Lấy mẫu nhiều trang cùng template. So khẳng định với bằng chứng sản phẩm và đối chiếu giá, tồn kho hoặc rating giữa giao diện và dữ liệu máy đọc. | Nguồn dữ liệu đã khớp trong mẫu và giá trị riêng trên trang có thể kiểm chứng. |
| D-001, D-015 | Khi thay đổi vượt phạm vi đã được giao hoặc báo cáo chứa dữ liệu nhạy cảm, dừng thao tác liên quan. Ghi mô tả đã lược bỏ bí mật, thông báo cho chủ tài sản và xử lý quyền/thông tin bị lộ theo phạm vi. | Đã xác nhận phạm vi, khôi phục quyền phù hợp và kiểm tra lại bản xuất đã làm sạch. |
| D-009, D-012, D-017 | Yêu cầu dữ liệu gốc, nhóm so sánh, người rà độc lập và giải thích các yếu tố cùng kỳ. | Kết luận phản ánh đúng phạm vi quan sát. Gắn UNKNOWN cho những chỉ số chưa có dữ liệu. |

## Chỉ mục 141 mã

Mã mở đúng dòng trong tệp UTF-8 gốc. Nếu trình xem không hỗ trợ liên kết theo dòng, tìm nguyên mã kèm dấu cách và dấu `[`. Mã tham chiếu **Q** trong sổ gốc biểu thị khuyến nghị của người biên soạn. Các mã nguồn W/A/G/V ở cuối mỗi phiếu dẫn đến danh mục tài liệu gốc.

### Chiến lược và nghiên cứu

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [A-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L52) | P1 | Chạy theo top từ khóa mà không có mục tiêu kinh doanh |
| [A-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L58) | P1 | Chọn từ khóa chỉ vì search volume lớn |
| [A-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L64) | P1 | Hiểu sai search intent |
| [A-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L70) | P1 | Dùng dữ liệu Google để kết luận nhu cầu App Store hoặc Steam |
| [A-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L76) | P1 | Tin điểm keyword difficulty hoặc traffic ước lượng là số chính xác |
| [A-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L82) | P1 | Chỉ xem một đối thủ rồi sao chép |
| [A-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L88) | P1 | Không có bản đồ từ khóa – tài sản |
| [A-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L94) | P2 | Gộp từ khóa chỉ vì giống nhau về ngữ nghĩa |
| [A-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L100) | P1 | Dịch máy hàng loạt rồi coi là nghiên cứu thị trường |
| [A-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L106) | P1 | SEO cho sản phẩm chưa thực hiện được lời hứa |
| [A-011](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L112) | P2 | Đặt KPI sản lượng bài, link, video thay cho hiệu quả |
| [A-012](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L118) | P1 | Không tính chi phí nội dung, công cụ và bảo trì |

### Kỹ thuật website

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [W-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L129) | P0 | Để noindex của staging trên production |
| [W-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L135) | P0 | Chặn nhầm Googlebot bằng robots.txt, WAF hoặc CDN |
| [W-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L141) | P1 | Dùng robots.txt để xóa URL khỏi chỉ mục |
| [W-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L147) | P0 | Canonical toàn site về homepage hoặc URL sai |
| [W-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L153) | P1 | Dùng canonical như lệnh bắt buộc hoặc để thay redirect |
| [W-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L159) | P1 | Sitemap có URL 404, redirect, noindex hoặc phiên bản trùng không mong muốn |
| [W-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L165) | P2 | Cập nhật lastmod giả cho toàn bộ URL mỗi ngày |
| [W-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L171) | P0 | Chuyển domain hoặc cấu trúc URL mà không lập mapping |
| [W-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L177) | P1 | Redirect chain, loop hoặc redirect sai ngữ cảnh |
| [W-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L183) | P1 | Soft 404: trang lỗi vẫn trả 200 hoặc chuyển về homepage |
| [W-011](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L189) | P0 | Bỏ qua 5xx, DNS, TLS và lỗi hạ tầng |
| [W-012](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L195) | P1 | Website chỉ hiện shell JavaScript, nội dung tải lỗi |
| [W-013](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L201) | P1 | Link điều hướng chỉ là onclick hoặc thiếu href hợp lệ |
| [W-014](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L207) | P1 | Nội dung chỉ xuất hiện sau click, cuộn hoặc đăng nhập không cần thiết |
| [W-015](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L213) | P1 | Infinite scroll không có URL phân trang truy cập được |
| [W-016](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L219) | P1 | Canonical tất cả trang phân trang về page 1 |
| [W-017](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L225) | P1 | Bộ lọc và sort sinh vô hạn URL |
| [W-018](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L231) | P1 | Không kiểm soát URL http/https, www/non-www, dấu slash và tham số |
| [W-019](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L237) | P1 | Trang quan trọng bị orphan hoặc quá sâu |
| [W-020](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L243) | P1 | Website mobile thiếu nội dung hoặc chức năng chính |
| [W-021](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L249) | P1 | Chỉ nhìn Lighthouse score mà bỏ dữ liệu trải nghiệm thật |
| [W-022](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L255) | P1 | Tối ưu lazy-load, cache hoặc JS làm mất ảnh chính/CTA |
| [W-023](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L261) | P1 | Hreflang sai locale, thiếu đối ứng hoặc trỏ URL không hợp lệ |
| [W-024](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L267) | P1 | Index nội dung riêng tư hoặc dữ liệu staging |
| [W-025](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L273) | P1 | Không giám sát lỗi sau deploy |

### Nội dung và thương mại

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [C-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L284) | P1 | Title bị rỗng, trùng hàng loạt hoặc không phản ánh trang |
| [C-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L290) | P2 | Coi meta description là yếu tố bảo đảm tăng hạng |
| [C-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L296) | P2 | Áp luật cứng 60 ký tự title, 160 ký tự description, đúng một H1 |
| [C-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L302) | P1 | Nhồi keyword hoặc đặt mật độ keyword bắt buộc |
| [C-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L308) | P2 | Tối ưu meta keywords như công việc chính |
| [C-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L314) | P1 | Tạo bài dài theo số chữ bắt buộc nhưng thiếu câu trả lời |
| [C-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L320) | P1 | Nhiều trang cạnh tranh cùng ý định nhưng không có khác biệt |
| [C-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L326) | P1 | AI viết hàng loạt bài không có giá trị mới |
| [C-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L332) | P1 | Copy nội dung hãng/đối thủ hoặc dịch lại để tạo số lượng |
| [C-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L338) | P1 | Bịa kinh nghiệm, tác giả, review hoặc chuyên môn |
| [C-011](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L344) | P1 | Đổi ngày đăng để giả nội dung mới |
| [C-012](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L350) | P1 | Mua backlink, trao đổi link hàng loạt để thao túng thứ hạng |
| [C-013](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L356) | P1 | Tự động spam bình luận, forum hoặc backlink profile |
| [C-014](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L362) | P2 | Coi DA/DR và số backlink là điểm Google chính thức |
| [C-015](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L368) | P1 | Disavow link hàng loạt chỉ vì tool báo toxic |
| [C-016](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L374) | P1 | Dùng schema sai nội dung, rating giả hoặc FAQ không hợp lệ |
| [C-017](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L380) | P1 | Trang sản phẩm thiếu giá, tồn kho, size, chất liệu hoặc chính sách mua |
| [C-018](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L386) | P1 | Product schema hoặc feed khác giá/tồn kho hiển thị |
| [C-019](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L392) | P1 | Biến thể màu/size được index hoặc canonical không có chiến lược |
| [C-020](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L398) | P1 | Xóa toàn bộ trang hết hàng ngay lập tức |
| [C-021](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L404) | P1 | Alt ảnh nhồi keyword, thiếu mô tả ảnh có ý nghĩa |
| [C-022](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L410) | P1 | Làm local SEO bằng địa chỉ hoặc review giả |

### ASO

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [AAPP-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L421) | P1 | Áp một bộ metadata giống nhau cho Android và iOS |
| [AAPP-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L427) | P1 | Nhồi từ khóa, chữ hoa, ký tự đặc biệt vào title hoặc developer name |
| [AAPP-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L433) | P0 | Dùng '#1', giải thưởng, giá khuyến mại trong trường Play bị cấm |
| [AAPP-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L439) | P0 | Dùng tên, logo đối thủ hoặc thương hiệu không được phép |
| [AAPP-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L445) | P1 | Lãng phí keyword field iOS vào từ lặp hoặc không liên quan |
| [AAPP-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L451) | P2 | Dùng promotional text iOS để nhồi keyword với kỳ vọng tăng hạng |
| [AAPP-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L457) | P0 | Hứa tính năng không có, không hỗ trợ hoặc luôn miễn phí |
| [AAPP-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L463) | P1 | Screenshot đẹp nhưng không chứng minh tác vụ chính |
| [AAPP-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L469) | P1 | Icon gây nhầm, sao chép đối thủ hoặc khó đọc |
| [AAPP-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L475) | P1 | Bản địa hóa chỉ thay text nhưng ảnh và UI không khớp |
| [AAPP-011](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L481) | P1 | Chọn sai category hoặc targeting thiết bị/quốc gia |
| [AAPP-012](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L487) | P0 | Mua installs, review, rating hoặc ép đánh giá 5 sao |
| [AAPP-013](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L493) | P1 | Bỏ review 1–2 sao hoặc trả lời mẫu vô nghĩa |
| [AAPP-014](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L499) | P1 | Chỉ tối ưu listing trong khi crash, ANR hoặc pin rất xấu |
| [AAPP-015](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L505) | P1 | So crash rate của Crashlytics với Android vitals như cùng công thức |
| [AAPP-016](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L511) | P1 | Nhầm click Install với lượt cài thành công |
| [AAPP-017](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L517) | P1 | So conversion rate iOS và Play như cùng mẫu số |
| [AAPP-018](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L523) | P1 | Đổi title, icon, screenshot, mô tả cùng lúc không có thiết kế test |
| [AAPP-019](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L529) | P1 | Dừng thử nghiệm khi vừa thấy chỉ số tốt |
| [AAPP-020](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L535) | P1 | Dùng listing tùy chỉnh nhưng không kiểm tra đúng audience |
| [AAPP-021](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L541) | P1 | Tối ưu lượt tải nhưng onboarding thất bại hoặc subscription gây bất ngờ |
| [AAPP-022](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L547) | P1 | Tự động publish metadata toàn bộ app mà không review |

### Game

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [G-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L558) | P1 | Gọi game bất kỳ là casual, RPG hoặc multiplayer để lấy traffic |
| [G-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L564) | P1 | Trailer Steam đầu tiên chỉ có cinematic, logo hoặc intro dài |
| [G-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L570) | P1 | Capsule, icon hoặc screenshot không giống gameplay |
| [G-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L576) | P1 | Steam tags thiếu, sai hoặc chỉ chọn tags phổ biến |
| [G-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L582) | P1 | Tin số wishlist bảo đảm thuật toán Steam đẩy game |
| [G-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L588) | P1 | Mua traffic Steam để kỳ vọng tăng visibility trực tiếp |
| [G-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L594) | P1 | Đọc điểm review Steam như thước đo ranking tuyến tính |
| [G-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L600) | P1 | Không bản địa hóa game nhưng ghi hỗ trợ nhiều ngôn ngữ |
| [G-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L606) | P1 | Chỉ chạy SEO sau ngày phát hành game |
| [G-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L612) | P1 | Không gắn UTM hoặc dùng một mã chung cho tất cả creator |
| [G-011](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L618) | P1 | Mobile game chỉ tối ưu install, bỏ D1/D7 và first play |
| [G-012](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L624) | P1 | Web game chỉ có canvas hoặc iframe không có nội dung mô tả |
| [G-013](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L630) | P1 | Web game sinh hàng nghìn trang thay tên hoặc keyword |
| [G-014](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L636) | P1 | Game web có traffic nhưng tải lâu, crash WebGL hoặc quảng cáo chặn chơi |

### YouTube và video ngắn

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [V-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L647) | P1 | Dùng một công thức SEO cho Search, Browse, Suggested và Shorts |
| [V-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L653) | P1 | Chọn chủ đề nhiều search nhưng không đúng audience kênh |
| [V-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L659) | P0 | Title/thumbnail hứa điều video không có hoặc mạo danh |
| [V-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L665) | P1 | Thumbnail quá nhiều chữ, chi tiết nhỏ hoặc không có trọng tâm |
| [V-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L671) | P1 | Dành quá nhiều công sức cho tags và hashtag |
| [V-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L677) | P1 | Mở đầu dài, logo và lời chào không liên quan |
| [V-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L683) | P1 | Kéo dài video bằng đoạn lặp để tăng watch time |
| [V-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L689) | P1 | Coi CTR cao là video tốt hoặc CTR giảm là thumbnail lỗi |
| [V-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L695) | P1 | So view của Shorts với video dài hoặc nền tảng khác trực tiếp |
| [V-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L701) | P1 | Không sửa phụ đề tự động sai |
| [V-011](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L707) | P2 | Description và chapters không giúp tìm nội dung |
| [V-012](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L713) | P1 | Mua view, sub, like hoặc comment |
| [V-013](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L719) | P1 | Reupload nội dung người khác, nhạc/ảnh không có quyền |
| [V-014](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L725) | P1 | Lặp video AI hàng loạt chỉ thay tiêu đề hoặc giọng |
| [V-015](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L731) | P1 | Đăng một bản y hệt cho YouTube, Shorts, TikTok, Reels |
| [V-016](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L737) | P1 | Xóa và đăng lại video chỉ vì vài giờ đầu view thấp |
| [V-017](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L743) | P1 | Thay title/thumbnail liên tục không lưu phiên bản |
| [V-018](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L749) | P1 | Không đo bước tiếp theo sau video |

### Video trên website

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [VW-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L760) | P1 | Một URL duy nhất đổi tập bằng JavaScript |
| [VW-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L766) | P1 | Coi trang index đồng nghĩa video đã index |
| [VW-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L772) | P1 | Video là phần phụ nhỏ hoặc bị che trong trang cần video result |
| [VW-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L778) | P1 | Video thumbnail đổi URL liên tục hoặc bị chặn |
| [VW-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L784) | P1 | Player hoặc stream công khai cần cho tìm kiếm bị chặn bởi cấu hình kỹ thuật |
| [VW-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L790) | P1 | VideoObject khai báo sai thumbnail, uploadDate, duration hoặc URL |
| [VW-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L796) | P1 | Video sitemap chứa video đã xóa, sai tập hoặc URL không ổn định |
| [VW-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L802) | P1 | Mọi tập phim có title và description giống nhau |
| [VW-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L808) | P1 | Player quá nặng, quảng cáo hoặc overlay cản phát |
| [VW-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L814) | P1 | Nội dung phim không có quyền phân phối theo khu vực |

### Đo lường và quản trị agent

| Mã gốc | Mức gợi ý | Lỗi cần kiểm tra |
| --- | --- | --- |
| [D-001](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L825) | P0 | Agent có quyền sửa robots, canonical, DNS, redirect hoặc publish toàn bộ mà không có cổng duyệt |
| [D-002](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L831) | P1 | KPI chỉ nhìn clicks/impressions và không đo doanh thu |
| [D-003](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L837) | P1 | Nhầm clicks Search Console với sessions GA4 |
| [D-004](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L843) | P1 | Dùng average position như thứ hạng cố định |
| [D-005](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L849) | P1 | Không phân biệt branded, non-branded, paid và organic |
| [D-006](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L855) | P1 | So sánh tuần/tháng không tương đương hoặc bỏ mùa vụ |
| [D-007](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L861) | P1 | Kết luận core update ngay khi traffic giảm |
| [D-008](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L867) | P1 | Sửa hàng loạt khi ranking dao động nhỏ |
| [D-009](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L873) | P1 | Tuyên bố chiến thắng chỉ vì số liệu sau thay đổi tăng |
| [D-010](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L879) | P1 | Tính lift tương đối nhầm thành điểm phần trăm |
| [D-011](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L885) | P1 | Không lưu baseline và changelog |
| [D-012](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L891) | P1 | Agent bịa số search volume, backlink hoặc đối thủ |
| [D-013](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L897) | P1 | Tin tool audit 100% mà không kiểm tra ngữ cảnh |
| [D-014](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L903) | P1 | Để nội dung crawl từ đối thủ điều khiển agent |
| [D-015](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L909) | P0 | Gắn API key, token store hoặc dữ liệu khách hàng vào file báo cáo |
| [D-016](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L915) | P1 | Coi model embedding hoặc AI Overview là công cụ biết thuật toán ranking |
| [D-017](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L921) | P1 | Không có kiểm định độc lập hoặc chỉ để cùng agent tự duyệt |
| [D-018](../../Task%20Learning/So_tay_141_loi_SEO_ASO_Game_Video.txt#L927) | P2 | Tích lũy bài học dưới dạng ghi chú không có phiên bản |
