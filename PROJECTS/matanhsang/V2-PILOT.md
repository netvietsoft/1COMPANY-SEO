# Mắt Ánh Sáng · Kiểm lại mẫu web công khai

**MAS-V2-001 · SEO2-P0-013 · 05/12/2026.** Kiểm tra từ máy vận hành trong khoảng 17:47:52–17:47:56 giờ Việt Nam. Người thực hiện là agent pilot. Mẫu gồm trang chủ, liên hệ và danh mục khúc xạ đã xuất hiện trong lần audit đầu. Phép thử đọc HTML trả về qua HTTPS. Chi phí dịch vụ ngoài ghi nhận cho lượt thử là 0. [Lần audit đầu](AUDIT-CONG-KHAI.md) · [Bốn phản hồi và SHA-256](evidence/V2-http.csv)

| URL | HTTP | Quan sát trên HTML máy chủ |
|---|---:|---|
| `/robots.txt` | 200 | Quy tắc cho user-agent `*` cho phép đọc ba URL trong mẫu. Tệp khai báo sitemap `/wp-sitemap.xml`. |
| `/` | 200 | Có một canonical trỏ về đúng URL trang chủ. Số meta description có nội dung là 0. |
| `/lien-he/` | 200 | Có một canonical trỏ về đúng URL liên hệ. Số meta description có nội dung là 0. |
| `/category/lasik/` | 200 | Số thẻ canonical và số meta description có nội dung đều là 0. |

Agent ghi được mã HTTP và các thẻ của ba trang tại kỳ kiểm. Kết quả về canonical và description khớp với audit trước trên phần URL giao nhau. Những quan sát này chưa xác định canonical Google chọn, trạng thái index, snippet hiển thị hay mức ưu tiên sửa. Muốn ưu tiên danh mục khúc xạ, bệnh viện cần xác nhận trang đích và đối chiếu truy vấn cùng số click của URL trong Search Console. [Trang khúc xạ](https://matanhsang.com/category/lasik/) · [Lần audit đầu](AUDIT-CONG-KHAI.md)

## Đầu vào để chuyển sang chiến dịch

| Chủ sở hữu | Việc bàn giao | Quyết định mở được |
|---|---|---|
| Điều hành và lễ tân | Chốt một dịch vụ, địa bàn tiếp nhận, giờ làm việc, số đặt lịch, URL đích và người xác nhận lịch. | Chốt brief và đường đi từ trang dịch vụ đến đặt lịch. |
| Bác sĩ phụ trách | Duyệt từng nhận định y tế cùng nguồn, phạm vi áp dụng, điều kiện, tên người duyệt và ngày duyệt. Bệnh viện xác nhận chức danh và quyền dùng ảnh. | Cho phép người viết dùng thông tin đã được duyệt trong bản nháp. Trước đó giữ trạng thái `REVIEW_REQUIRED`. |
| Quản trị web và đo lường | GSC/GA4 đúng property ở chế độ xem hoặc bản xuất tổng hợp. Phân quyền bản nháp CMS khi cần. | Lấy baseline và chuẩn bị bản nháp cho người được bệnh viện ủy quyền. |
| Lễ tân và người quản dữ liệu | Bản xuất tổng hợp theo tuần, dịch vụ và nguồn, kèm quy ước gán nguồn, loại lịch trùng, ghi nhận đổi/hủy. Giữ riêng nhóm chưa biết nguồn. | Theo dõi KPI lịch đã xác nhận. |

Đề xuất chốt baseline trên bốn tuần trọn vẹn ngay trước ngày thay đổi đầu tiên, cùng múi giờ Asia/Ho_Chi_Minh. **KPI chính** là số lịch khám riêng biệt được lễ tân xác nhận và quy cho tìm kiếm tự nhiên trong tuần, theo dịch vụ. Tỷ lệ xác nhận dùng số lịch xác nhận chia cho số yêu cầu đặt lịch riêng biệt cùng nguồn, cohort và dịch vụ, sau khoảng chờ mà lễ tân thống nhất. Nhấn gọi, click GSC và phiên GA4 là chỉ số theo dõi riêng. Baseline, tỷ lệ và doanh thu hiện ở trạng thái **UNKNOWN**. Ngày đọc lại đầu tiên do bệnh viện chốt cùng thời điểm dữ liệu đủ độ trễ. [Bảng chuẩn bị quyền và nội dung](CONTENT-VA-KENH-PHAN-PHOI.md)

## Tái kiểm

Chạy đoạn dưới trong PowerShell với Python 3 và `curl.exe`. Lệnh xuất CSV ra màn hình. Mỗi lần chạy sẽ có giờ và có thể có hash mới khi HTML thay đổi. Phép thử GET tuần tự chỉ dùng bốn URL cố định, không theo chuyển hướng và dừng khi gặp phản hồi ngoài HTTP 200 hoặc robots cấm. Dữ liệu lưu trong CSV là metadata công khai. Biểu mẫu và hồ sơ người bệnh nằm ngoài phạm vi của lượt kiểm này.

```powershell
@'
import csv, hashlib, subprocess, sys, time
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser

origin = "https://matanhsang.com"
paths = ["/robots.txt", "/", "/lien-he/", "/category/lasik/"]
agent = "1CompanySEO/2.0"
rules = RobotFileParser()
delay = 1
class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.desc = []
        self.canons = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and (a.get("name") or "").lower() == "description":
            self.desc.append(bool((a.get("content") or "").strip()))
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canons.append(a.get("href") or "")

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["checked_at_utc","url","status","content_type","bytes","sha256",
              "descriptions_with_text","canonical_count","self_canonical"])
for i, path in enumerate(paths):
    url = origin + path
    if i:
        if not rules.can_fetch(agent, url):
            raise SystemExit("Robots disallows sample")
        time.sleep(delay)
    data = subprocess.check_output(["curl.exe","--silent","--show-error","--max-time","15",
        "--proto","=https","--max-filesize","2097152","-A",agent,"-w","\n%{http_code}|%{content_type}",url])
    body, meta = data.rsplit(b"\n",1)
    status, ctype = meta.decode("ascii").split("|",1)
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if status != "200":
        raise SystemExit("Stopped at HTTP " + status)
    tags = ["","",""]
    if i == 0:
        if not ctype.lower().startswith("text/plain"):
            raise SystemExit("Expected robots.txt")
        rules.parse(body.decode("utf-8-sig").splitlines())
        delay = max(1,rules.crawl_delay(agent) or 0)
    elif ctype.lower().startswith("text/html"):
        head = Head()
        head.feed(body.decode("utf-8-sig"))
        head.close()
        tags = [sum(head.desc),len(head.canons),str(head.canons == [url]).lower()]
    out.writerow([at,url,status,ctype,len(body),hashlib.sha256(body).hexdigest(),*tags])
'@ | python -
```
