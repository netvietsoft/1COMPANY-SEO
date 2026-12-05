# Sổ đối chiếu nguồn web của 1COMPANY-SEO

Ngày đọc 05/12/2026. Agent dùng sổ này để chọn phép kiểm tra và giải thích kết quả cho khách hàng. Bảng CSV đi kèm lưu từng URL nguyên văn, tệp và dòng xuất hiện, cách truy cập, tiêu đề và dấu vết nội dung. Mỗi dòng là một URL, kể cả hai đường dẫn khác nhau dẫn đến cùng trang. [Danh mục nguồn](seo-web-sources.csv)

### Độ phủ và cách đọc sổ

Tám tệp đầu vào chứa **407 URL khác nhau**. Trong đó **68** URL dẫn tới kênh hoặc trang tìm kiếm YouTube và được chuyển sang luồng đọc video. Trang YouTube Creators là một cổng hướng dẫn, được xếp vào luồng web. Kết quả trên **339 URL web** như sau.

| Trạng thái trong CSV | Số URL | Phạm vi chứng cứ |
|---|---:|---|
| `page-extracted` | 264 | Tải được HTML và trích xuất văn bản. Trang chủ và danh mục chỉ cho biết nội dung công khai ở đúng URL đó. |
| `browser-rendered` | 5 | Đã chạy trình duyệt và đọc DOM sau khi trang dựng bằng JavaScript. |
| `browser-index-excerpt` | 38 | Trình đọc web cung cấp văn bản từ bản thu thập công khai. Trong đó có danh mục bài của AppAgent và danh mục khóa học App Masters Academy. Thời điểm thu thập có thể khác ngày đọc. |
| `source-file-read` | 3 | Đã mở mã hoặc README của ứng dụng Hugging Face Space. Riêng aiqcamp/SEO-checker khai báo `app.py` trong README nhưng đường dẫn mã trả 404. |
| `public-profile-preview` | 11 | Chỉ đọc được phần giới thiệu hoặc nội dung công khai của trang/nhóm Facebook, không dùng làm bằng chứng chính sách nền tảng. |
| `related-publisher-source` | 3 | Chưa đọc được URL đầu vào. Đã đọc nguồn khác do cùng tổ chức xuất bản hoặc lưu trữ – trang giới thiệu Think Media, tài liệu phương pháp đo Semrush và trích đoạn PDF về LTV tại Business of Apps. Cột `access_url` chỉ đúng tài liệu thay thế. |
| `http-or-network-error`, `insufficient-body` | 15 | Gồm 13 liên kết tìm nhóm Facebook trả 404, SEO Cộng Hưởng và Thế Giới SEO. Hai website sau chưa cho nội dung có thể đọc và xác thực. |

Kết luận trong các mục dưới đây dẫn thẳng tới trang đã đối chiếu. Lượt tải thành công, số ký tự và hash giúp kiểm tra việc thu thập. Chúng không chứng minh mọi phát biểu trong một website đã qua thẩm định. Cột `first_http` ghi lần gọi HTTP đầu, do đó một nguồn có thể lỗi tại lần đầu và đọc được qua trình duyệt ở lần sau.

## Web và AI Search

| Tình huống | Cách agent quyết định | Bằng chứng cần giữ |
|---|---|---|
| URL vẫn xuất hiện sau khi thêm `noindex` | Kiểm tra Googlebot có truy cập được URL và đọc được chỉ thị trong HTML hoặc HTTP header. Nếu robots.txt đang chặn, xác định lại mục tiêu kiểm soát crawl và mục tiêu gỡ khỏi chỉ mục. | Status, robots.txt, HTML/header trả về, kết quả URL Inspection và ngày Google crawl lại. [Google về noindex](https://developers.google.com/search/docs/crawling-indexing/block-indexing) |
| Hai URL có cùng nội dung | Chọn URL chính theo ý định và cấu trúc site. Đồng bộ canonical, liên kết nội bộ và sitemap. Dùng chuyển hướng vĩnh viễn khi loại bỏ bản trùng. | Ánh xạ cặp URL, chuỗi chuyển hướng và URL Google chọn nếu có dữ liệu. [Google về canonical](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) |
| Click giảm sau khi đổi website | So kỳ tương đương, tách theo trang và truy vấn. Kiểm tra mẫu ở nhóm giảm, dữ liệu lập chỉ mục và mùa vụ trước khi quy nguyên nhân cho một lần cập nhật. | Bảng chênh lệch theo nhóm và mốc thay đổi. [Chẩn đoán giảm traffic](https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops) |
| Đề xuất mở rộng hàng loạt nội dung bằng AI | Kiểm tra một mẫu có trả lời nhu cầu cụ thể bằng kinh nghiệm, dữ liệu gốc hoặc thông tin cần thiết. Nếu nhiều trang dẫn về cùng đích và nội dung gần trùng để nhắm biến thể từ khóa, dừng mở rộng và sửa mẫu. | Ví dụ nhu cầu, giá trị riêng và nguồn trên từng loại trang. [Chính sách spam](https://developers.google.com/search/docs/essentials/spam-policies) · [Nội dung hữu ích](https://developers.google.com/search/docs/fundamentals/creating-helpful-content) |
| Khách hàng muốn hiện rich result | Đối chiếu dữ liệu đánh dấu với nội dung nhìn thấy, thử đúng loại schema và lưu kết quả. Ghi riêng lần rich result thực sự xuất hiện. | URL mẫu, bản markup, kết quả kiểm tra và báo cáo hiển thị sau phát hành. [Quy tắc structured data](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) |
| Muốn tăng khả năng được dẫn nguồn trong tính năng AI của Google | Kiểm tra URL được index, đủ điều kiện snippet và phạm vi tham gia của property. Ưu tiên nội dung có nguồn gốc, kinh nghiệm hoặc dữ liệu riêng. Google không yêu cầu schema đặc biệt hay `llms.txt` cho tính năng này. | Lưu ngày, property, điều kiện hiển thị và báo cáo khả dụng. Dữ liệu AI trong báo cáo chuyên biệt có giao với dữ liệu Web, cộng hai tổng sẽ đếm trùng. [Hướng dẫn AI Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) · [Phạm vi số liệu](https://support.google.com/webmasters/answer/16984139) |

Quy tắc Bing cũng yêu cầu nội dung có giá trị riêng và markup khớp thông tin hiển thị. Với một đề xuất GEO cho Bing/Copilot, reviewer kiểm tra cả nội dung ẩn nhằm tác động mô hình và trang nhân bản thiếu biên tập. [Bing Webmaster Guidelines](https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a)

## App Store và Google Play

- **Biên tập listing.** Kiểm tra tên, icon, ảnh, mô tả theo đúng phiên bản sản phẩm người dùng nhận được. Gỡ cụm lặp, huy hiệu tự phong hoặc thông tin thứ hạng ở các trường Google Play cấm. Lưu ảnh chụp listing theo ngôn ngữ cùng bản build dùng đối chiếu. [Google Play Metadata](https://support.google.com/googleplay/android-developer/answer/9898842?hl=en)
- **Chẩn đoán lượng cài giảm.** Tách hiển thị, mở trang, tải mới, tải lại và chất lượng sau cài. Khi đánh giá Android, xem crash/ANR người dùng thực sự gặp theo phiên bản và thiết bị. Play có thể giảm khả năng hiển thị khi vượt ngưỡng chất lượng. Trên Apple, ghi đúng mẫu số và phạm vi chỉ số của bảng đang dùng. [Android vitals](https://developer.android.com/google/play/vitals) · [Định nghĩa App Store Connect](https://developer.apple.com/help/app-store-connect-analytics/reference/metrics-definitions/)
- **Thử nghiệm ảnh, icon hoặc preview.** Ghi giả thuyết trước, thị trường, đối chứng, các biến thể và chỉ số chính. Đọc khoảng bất định hoặc trạng thái nền tảng trả về trước khi áp dụng. Apple phân phối biến thể ngẫu nhiên cho nhóm đã chọn. Trên Play, lưu cả mức tác động tối thiểu có thể phát hiện và kết luận “cần thêm dữ liệu” nếu xuất hiện. [Apple PPO](https://developer.apple.com/help/app-store-connect/create-product-page-optimization-tests/overview-of-product-page-optimization/) · [Play Store Listing Experiments](https://support.google.com/googleplay/android-developer/answer/12053285?hl=en)

## Khám phá game trên Steam

- **Tag và trailer.** Kiểm tra các tag đầu danh sách phản ánh thể loại, cơ chế chơi và góc nhìn thực tế. Steam dùng 20 tag đầu cho các bề mặt duyệt theo tag. Đặt trailer gameplay sớm, cho thấy người chơi làm gì trong game. QA đọc lại danh sách tag và xem trailer ở chế độ tắt tiếng. [Steam Tags](https://partner.steamgames.com/doc/store/tags) · [Steam Trailers](https://partner.steamgames.com/doc/store/trailer)
- **Đo chiến dịch.** Đối chiếu impressions, visits theo vị trí hiển thị, lượt wishlist và mua; gắn UTM theo nguồn ngoài. Steam giải thích traffic vào trang tự thân không làm tăng store visibility. Tracked visits chỉ bao phủ người dùng đăng nhập theo điều kiện của Steam. Báo cáo tỷ lệ chuyển đổi phải ghi rõ mẫu số và phần khó quy kết khi người chơi đổi thiết bị hoặc ứng dụng. [Steam Visibility](https://partner.steamgames.com/doc/marketing/visibility) · [Steam UTM](https://partner.steamgames.com/doc/marketing/utm_analytics)

## YouTube và video trên website

- **Tìm kiếm trên YouTube.** Đối chiếu truy vấn với lời hứa trong tiêu đề, thumbnail và phần nội dung thực sự giải đáp. Search có xét độ phù hợp, tương tác và chất lượng, kết quả còn phụ thuộc người xem. Dành thời gian cho metadata có tác động đến quyết định xem. Tags hữu ích nhất cho cách viết dễ sai. [YouTube Search](https://support.google.com/youtube/answer/16090438) · [YouTube Tags](https://support.google.com/youtube/answer/146402)
- **Đọc kết quả đổi tiêu đề hoặc thumbnail.** So CTR theo nguồn impressions, tuổi video và nhóm khán giả. Kiểm tra thời lượng xem và kết quả thí nghiệm gốc. YouTube dùng tỷ phần thời gian xem cho A/B test và có kết luận bất phân thắng bại. Lưu biến thể, khoảng đo và kết quả nguyên văn. [CTR theo bề mặt](https://support.google.com/youtube/answer/16767369) · [A/B test trên YouTube](https://support.google.com/youtube/answer/16391400?hl=en)
- **Học từ phụ đề tự động.** Khi kết luận dựa vào con số, từ phủ định, ngôn ngữ chuyên ngành hoặc lời trích, nghe lại đoạn có timestamp và ghi rõ cách tạo phụ đề. [Giới hạn của phụ đề tự động](https://support.google.com/youtube/answer/6373554?hl=en)
- **So sánh với TikTok.** Ghi nguồn phân phối, thị trường và trạng thái cá nhân hóa khi chụp kết quả tìm kiếm. TikTok cho biết lịch sử tương tác có thể ảnh hưởng tới nội dung hệ thống phân phối. Ảnh chụp từ một tài khoản chỉ mô tả trải nghiệm của tài khoản đó. [TikTok về đề xuất nội dung](https://support.tiktok.com/en/using-tiktok/exploring-videos/how-tiktok-recommends-content)
- **Video trên website.** Kiểm tra trang xem chuyên biệt, khả năng truy cập thumbnail và tài nguyên video. Tách trạng thái index của trang và trạng thái index của video. Lưu URL mẫu cùng lý do trong báo cáo Video indexing. [Google Video SEO](https://developers.google.com/search/docs/appearance/video) · [Video indexing report](https://support.google.com/webmasters/answer/9495631?hl=en)

## Công cụ và nguồn tham khảo

| Tài nguyên đã xem | Dùng kết quả vào việc gì |
|---|---|
| [Lighthouse](https://github.com/GoogleChrome/lighthouse) | Chẩn đoán và tái hiện lỗi trên cùng cấu hình. Chạy lặp vì điểm hiệu năng dao động ngay cả khi mã nguồn giữ nguyên. |
| [BGE-M3](https://huggingface.co/BAAI/bge-m3) | Thử gom nhóm hoặc truy hồi tài liệu theo ngữ nghĩa. Kiểm tra độ đúng trên một mẫu truy vấn gắn nhãn tiếng Việt trước khi giao tên cụm cho biên tập viên. |
| [Phương pháp đo AI Visibility của Semrush](https://www.semrush.com/kb/1607-semrush-ai-visibility-data) | Báo cáo hiện diện AI theo đúng bộ prompt, nền tảng, địa phương và chu kỳ quan sát của nhà cung cấp. Ghi riêng dữ liệu truy cập hoặc chuyển đổi của khách hàng. |
| [Space SEO Agent](https://huggingface.co/spaces/0xnu/seo-agent/blob/main/app.py) · [ASO scoring](https://github.com/facundoolano/aso) | Prompt của Space yêu cầu mô hình ước lượng volume và competition. Thư viện ASO tự tính traffic score. Gắn nhãn “ước lượng của mô hình/công cụ” nếu dùng để đề xuất thử nghiệm. Muốn báo số đo phải có dữ liệu nguồn, thị trường, thời gian và đơn vị. |
| [Pytrends](https://github.com/GeneralMills/pytrends) · [Google Play scraper](https://github.com/facundoolano/google-play-scraper) · [DataForSEO MCP cũ](https://github.com/dataforseo/mcp-server-typescript-deprecated) | Pytrends đã lưu trữ; tác giả scraper cảnh báo bộ phân tích phụ thuộc giao diện; MCP cũ đã dừng duy trì. Kiểm tra tình trạng bảo trì và một mẫu có kết quả biết trước khi chấp nhận đầu ra vào báo cáo. |
| [Ahrefs Blog](https://ahrefs.com/blog/) · [VietMoz](https://vietmoz.edu.vn/) · [Cộng đồng TechSEO](https://www.reddit.com/r/TechSEO/) | Dùng để tìm tình huống, từ vựng khách hàng và giả thuyết. Khi ghi bài học, dẫn đến bài viết hoặc thảo luận cụ thể rồi kiểm tra trên tài sản của khách hàng hoặc tài liệu nền tảng. Trang chủ và danh mục chỉ xác lập nơi tìm nguồn. |

Các nguyên tắc trên là kết quả đối chiếu tài liệu. Khi áp dụng cho một khách hàng, agent phải ghi nguồn dữ liệu thực đo của chính tài sản đó. Đọc được trang giới thiệu công cụ chưa xác nhận công cụ đã chạy hay số liệu bên trong đã đúng.
